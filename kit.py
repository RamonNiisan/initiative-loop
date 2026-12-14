"""Opt-in Markdown onboarding and private actions. Linux, Python 3.11+."""
import argparse
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

import loop

HOME = loop.BASE
CONFIG = HOME/'policy.json'
STOP = HOME/'PAUSED'


def now():
    return dt.datetime.now(loop.TZ)


def show(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def ask(label, choices=None, default=''):
    prompt = label + (' [' + '/'.join(choices) + ']' if choices else '')
    value = input(prompt + (f' ({default})' if default else '') + ': ').strip() or default
    if choices and value not in choices:
        raise ValueError('Escolha inválida: ' + label)
    if any(not c.isprintable() for c in value):
        raise ValueError('Caractere de controle')
    return value


def consent(question):
    return ask(question, ['sim', 'não'], 'não') == 'sim'


def note_path(root, relative):
    path = Path(relative)
    if path.is_absolute() or not path.parts or path.suffix.lower() != '.md':
        raise ValueError('Informe um arquivo Markdown relativo')
    for part in path.parts:
        if part.startswith('.') or not part.isprintable():
            raise ValueError('Caminho restrito')
        root = root/part
        if root.is_symlink():
            raise ValueError('Link simbólico não permitido')
    if not root.is_file() or root.stat().st_nlink != 1 or root.stat().st_size > 1048576:
        raise ValueError('Nota ausente, vinculada ou maior que 1 MiB')
    return root


def discover(root):
    # Only names; never follow links. Selected files can also be typed directly.
    files = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in
                         {'node_modules', 'vendor', 'venv'} and not (Path(folder)/d).is_symlink())
        for name in sorted(names):
            path = Path(folder)/name
            if name.startswith('.') or path.suffix.lower() != '.md' or path.is_symlink():
                continue
            files.append(str(path.relative_to(root)))
            if len(files) >= 2000:
                break
        if len(files) >= 2000:
            break
    files.sort(key=lambda x: (not x.endswith('Estado/Estado atual.md'), x))
    print('Notas encontradas (limite 2000):', len(files))
    for n, file in enumerate(files[:40], 1):
        print(n, repr(file))
    return files


def fields(text):
    # Deliberately not a YAML interpreter. Reject repeated labels at selection time.
    result = {}
    fence = None
    for line in text.splitlines():
        if line.strip().startswith(('```','~~~')):
            marker = line.strip()[:3]
            if fence is None or marker == fence:
                fence = marker if fence is None else None
            continue
        if fence or line.startswith((' ', '\t')):
            continue
        match = re.fullmatch(r'([\w .-]{1,60})::?\s*(.*)', line)
        if match:
            label, value = match.groups()
            result.setdefault(label.strip().casefold(), []).append(value.strip())
    return result


def identity():
    key = ask('Identificador do compromisso, ex. oficina')
    objective = ask('Objetivo autorizado para o agente, sem dados sensíveis')
    if not re.fullmatch('[a-z0-9_-]{1,48}', key) or not 0 < len(objective) <= 240 or loop.SECRET.search(key+' '+objective):
        raise ValueError('Identificador ou objetivo inválido')
    return key, objective


def selection(root, files):
    choice = ask('Número ou caminho relativo da nota que governa a situação')
    if choice.isdecimal() and 1 <= int(choice) <= len(files):
        choice = files[int(choice)-1]
    path = note_path(root, choice)
    if not consent(f'Permite ler {choice} agora e nos ciclos locais até revogar?'):
        return None
    data = fields(path.read_text(encoding='utf-8'))
    print('Campos simples encontrados:', repr(list(data)[:30]))
    label = ask('Campo de situação', default='situação').casefold()
    if len(data.get(label, [])) != 1:
        raise ValueError('Situação ausente ou ambígua. Use uma nota-ponte.')
    print('Valor atual:', repr(data[label][0][:100]))
    active = ask('Valores ativos exatos separados por vírgula', default='Ativo,Contínuo')
    allowed = [v.strip().casefold() for v in active.split(',') if v.strip()]
    nxt = ask('Campo de próximo passo a utilizar (vazio = somente objetivo)').casefold()
    if not allowed or (nxt and (nxt == label or len(data.get(nxt, [])) != 1)):
        raise ValueError('Mapeamento ausente ou ambíguo')
    key, objective = identity()
    return dict(id=key, objective=objective, file=choice, status=label, active=allowed, next=nxt)


def agenda(kind, source=None):
    if kind == 'hermes':
        if not source:
            raise ValueError('Falta caminho de jobs.json')
        path = Path(source).expanduser()
        if path.name != 'jobs.json' or path.is_symlink() or not path.is_file() or path.stat().st_size > 16777216:
            raise ValueError('Escolha o jobs.json do perfil autorizado')
        jobs = json.loads(path.read_text(encoding='utf-8'))['jobs']
        return [dict(name=str(j.get('name',''))[:100], enabled=j.get('enabled'),
                     schedule=str((j.get('schedule') or {}).get('expr','não cron'))[:100]) for j in jobs]
    if kind == 'systemd':
        out = subprocess.check_output(['systemctl','--user','list-timers','--all','--no-pager','--output=json'],text=True,timeout=10)
        return [{k:j.get(k) for k in ('unit','next')} for j in json.loads(out)]
    if kind != 'cron':
        raise ValueError('Fonte desconhecida')
    out = subprocess.run(['crontab','-l'],capture_output=True,text=True,timeout=10)
    if out.returncode:
        raise ValueError('Crontab ausente ou inacessível; não presuma agenda livre')
    slots = []
    for row in out.stdout.splitlines():
        parts = row.split()
        if not parts or parts[0].startswith('#') or re.match(r'^\s*\w+\s*=',row):
            continue
        if parts[0].startswith('@') or len(parts) >= 6:
            slots.append({'schedule':parts[0] if parts[0].startswith('@') else ' '.join(parts[:5])})
    return slots


def collect(config):
    root = Path(config['root'])
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError('Raiz alterada')
    items, versions = [], []
    for rule in config['notes']:
        path = note_path(root, rule['file'])
        text = path.read_text(encoding='utf-8')
        versions.append(loop.digest(text))
        data = fields(text)
        values = data.get(rule['status'], [])
        if len(values) != 1:
            continue
        value = values[0].casefold()
        if rule['status'] == 'situação':
            value = re.sub(r' · vigente(?: · (?:\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2}))?$', '', value)
        if value not in rule['active'] or 'provisóri' in value:
            continue
        objective = rule['objective']
        if rule['next']:
            nxt = data.get(rule['next'], [])
            if len(nxt) != 1 or not nxt[0] or len(nxt[0]) > 240:
                continue
            if nxt[0] != objective:
                objective += ' — ' + nxt[0]
        if not loop.SECRET.search(objective):
            items.append([rule['id'],'agente','-','sem prazo',objective])
    return items, loop.digest(versions)


def setup():
    if HOME.exists():
        raise ValueError('Use INITIATIVE_HOME novo; não sobreponha uma instalação')
    mode = ask('Já existe uma base Markdown? Escolha existente ou crie uma nova', ['existente','nova'])
    notes = []
    if mode == 'existente':
        folder = ask('Pasta autorizável (não use a raiz do disco)')
        if not folder or not consent('Posso listar nomes de pastas e Markdown nesta árvore?'):
            return
        root = Path(folder).expanduser().resolve(strict=True)
        if not root.is_dir() or root == Path('/') or HOME.is_relative_to(root) or root.is_relative_to(HOME):
            raise ValueError('Use pastas separadas para execução e notas')
        files = discover(root)
        while True:
            item = selection(root, files)
            if not item:
                return
            if any(i['id'] == item['id'] for i in notes):
                raise ValueError('ID repetido')
            notes.append(item)
            if len(notes) == 12 or not consent('Mapear mais uma nota?'):
                break
        print('Elegíveis agora:', [i[0] for i in collect(dict(root=str(root),notes=notes))[0]])
    else:
        root = HOME
        key, objective = identity()
        notes.append(dict(id=key, objective=objective, file=f'Projetos/{key}/Estado/Estado atual.md',
                          status='situação', active=['ativo','contínuo'], next='próximo passo'))
    while True:
        kind = ask('Consultar agora uma agenda? Somente metadados, sem alterar jobs',
                   ['nenhuma','hermes','systemd','cron'],'nenhuma')
        if kind == 'nenhuma':
            break
        show(agenda(kind, ask('Caminho do jobs.json autorizado') if kind=='hermes' else None))
        if not consent('Consultar outra agenda?'):
            break
    engine = ask('Motor (local sem IA; demo simula; hermes usa provedor)', ['local','demo','hermes'],'local')
    cfg = dict(root=str(root), notes=notes, engine=engine, timezone=loop.TZ.key)
    if engine == 'hermes':
        cfg['provider'] = ask('Provedor Hermes')
        cfg['model'] = ask('Modelo')
        if not cfg['provider'] or not cfg['model'] or not consent('Autoriza enviar IDs, objetivos, próximos passos, propostas e votos ao provedor indicado?'):
            return
    cfg['action'] = ask('Gravação automática privada em outbox', ['nenhuma','checklist','rascunho'],'nenhuma')
    if engine == 'local' and cfg['action'] == 'rascunho':
        raise ValueError('Rascunho requer demo ou hermes')
    cfg['minutes'] = int(ask('Intervalo desejado em minutos, de 15 a 1440', default='30'))
    if not 15 <= cfg['minutes'] <= 1440:
        raise ValueError('Intervalo inválido')
    show(cfg)
    print('Runtime privado:', HOME, '· sem ativar agenda nem editar notas existentes')
    if ask('Confirma todo o escopo? Digite SIM') != 'SIM':
        return
    HOME.mkdir(parents=True, mode=0o700)
    if mode == 'nova':
        state = HOME/str(notes[0]['file'])
        state.parent.mkdir(parents=True)
        (HOME/'Mapa.md').write_text(f'# Projetos\n\n- [{key}](Projetos/{key}/Mapa.md)\n')
        (HOME/'AGENTS.md').write_text('O Estado governa a situação. Separe fonte, decisão e hipótese. O mapa é uma rota. Propostas não são permissões.\n')
        (state.parent.parent/'Mapa.md').write_text(f'# {key}\n\n[Estado](Estado/Estado%20atual.md)\n')
        state.write_text(f'Situação: Ativo\nÚltima atualização: {now().date()}\nPróximo passo: {objective}\n\n## Conexões\n\n[Mapa](../Mapa.md)\n')
    policy = dict(enabled=True,scope=loop.digest(str(HOME))[:12],kit=cfg,prepare=True,
                  review=True,dream=True,delivery=False,idle_minutes=30,limit_per_day=4)
    CONFIG.write_text(json.dumps(policy,ensure_ascii=False,indent=2)+'\n')
    print('Perfil criado. Execute python3 kit.py plan antes de tick.')


def snapshot(_time):
    policy = json.loads(CONFIG.read_text())
    if STOP.exists() or policy.get('enabled') is not True:
        return policy, [], [], 0
    items, fingerprint = collect(policy['kit'])
    return dict(policy, sources=fingerprint), items, [], 0


def adapter(cfg):
    engine = cfg['engine']
    if engine not in ('demo','hermes'):
        raise ValueError('Motor inválido')
    os.environ['INITIATIVE_ADAPTER'] = shlex.join([sys.executable,str(loop.ROOT/'adapters'/f'{engine}.py')])
    if engine == 'hermes':
        os.environ.update(INITIATIVE_PROVIDER=cfg['provider'], INITIATIVE_MODEL=cfg['model'])


def private_folder(name):
    path = HOME/name
    path.mkdir(mode=0o700,exist_ok=True)
    if path.is_symlink() or path.stat().st_mode & 0o077:
        raise ValueError('Diretório de saída inseguro')
    return path


def publish(path, text):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(text.encode())
        tmp.flush()
        os.fsync(tmp.fileno())
    try:
        try:
            os.link(tmp.name,path)
        except FileExistsError:
            pass
    finally:
        Path(tmp.name).unlink()
    if path.is_symlink() or path.read_bytes() != text.encode():
        raise ValueError('Conflito na saída; não sobrescrevi')


def timer(cfg):
    folder = private_folder('units')
    name = 'initiative-'+loop.digest(str(HOME))[:12]
    def quote(value):
        if not str(value).isprintable() or any(c in str(value) for c in '%$"\\'):
            raise ValueError('Caminho incompatível com unidade')
        return '"'+str(value)+'"'
    service = ('[Unit]\nDescription=Private Initiative Loop\n[Service]\nType=oneshot\nUMask=0077\nNoNewPrivileges=yes\n'
               f'Environment={quote("INITIATIVE_HOME="+str(HOME))}\nEnvironment={quote("INITIATIVE_TZ="+cfg["timezone"])}\n'
               f'ExecStart={quote(sys.executable)} {quote(Path(__file__).resolve())} tick\n')
    minutes = cfg['minutes']
    if type(minutes) is not int or not 15 <= minutes <= 1440:
        raise ValueError('Intervalo inválido')
    schedule = f'[Timer]\nOnActiveSec=1min\nOnUnitInactiveSec={minutes}min\n[Install]\nWantedBy=timers.target\n'
    for suffix, body in [('service',service),('timer',schedule)]:
        publish(folder/f'{name}.{suffix}',body)
    print(folder, name, '· não instalado')


def literal(text):
    # Prevent HTML, embeds and links in private Markdown previews.
    return re.sub(r'([^\w\s])', r'\\\1', ' '.join(text.split()))


def run(command, params):
    before = snapshot(now())
    p, items = before[:2]
    cfg = p['kit']
    if STOP.exists() or p.get('enabled') is not True or not items:
        show([] if command=='current' else ('pausado' if STOP.exists() else 'bloqueado'))
        return
    if command == 'plan':
        show(dict(active=[x[0] for x in items],action=cfg['action'],engine=cfg['engine'],minutes=cfg['minutes']))
        return
    if command == 'preview':
        return show(loop.cycle(now(),snap=snapshot,command=['preview']))
    if command == 'timer':
        timer(cfg)
        return
    reason = 'local'
    if command=='tick' and cfg['engine'] != 'local':
        adapter(cfg)
        reason = loop.cycle(now(),snap=snapshot)
    if snapshot(now()) != before:
        raise ValueError('Escopo mudou durante o ciclo')
    state = loop.cycle(now(),snap=snapshot,command=['feedback',*params] if command=='feedback' else ['status'])
    if command in ('status','feedback'):
        show(state)
        return
    outputs = {}
    if cfg['action']=='checklist':
        for key,_,_,_,text in items:
            outputs[key] = f'# Conferência privada · {key}\n\n- [ ] {literal(text)}\n- [ ] Conferir decisão vigente e dependências antes de agir.\n'
    elif cfg['action']=='rascunho':
        for card in state['cards']:
            outputs[card['key']] = f"# Rascunho não aprovado · {card['id']}\n\n{literal(card['proposta'])}\n\nDescartar se: {literal(card['descartar'])}\n"
    files = []
    for key, body in outputs.items():
        name = loop.digest([p,key,body])[:24]+'.md'
        if snapshot(now()) != before:
            raise ValueError('Autorização ou fonte mudou')
        if command == 'tick':
            publish(private_folder('outbox')/name, body)
        path = HOME/'outbox'/name
        if not path.parent.is_symlink() and not path.is_symlink() and path.is_file() and path.read_bytes()==body.encode():
            files.append(name)
    show(files if command=='current' else dict(result=reason,files=len(files)))


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['setup','agenda','plan','tick','current','status','pause','feedback','timer','preview'])
    parser.add_argument('params',nargs='*')
    args = parser.parse_args()
    if args.command == 'setup':
        return setup()
    if args.command == 'agenda':
        if not args.params or (args.params[0]=='hermes' and len(args.params)!=2):
            parser.error('agenda systemd | cron | hermes CAMINHO/jobs.json')
        return show(agenda(*args.params))
    if args.command == 'pause':
        STOP.touch(exist_ok=True)
        return
    if HOME.stat().st_mode & 0o077 or CONFIG.is_symlink():
        raise ValueError('Perfil precisa ser privado')
    with (HOME/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(args.command,args.params)


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError,EOFError,KeyError,subprocess.SubprocessError,StopIteration) as error:
        sys.exit('Ciclo interrompido: '+str(error))
