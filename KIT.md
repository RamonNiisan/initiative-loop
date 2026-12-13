# Knowledge Starter e Integration Kit

Objetivo: passar de uma pasta vazia ou de notas já existentes para uma tarefa privada repetível, sem dar ao modelo um terminal. Use Linux, Python 3.11+, banco de fusos IANA e diretório privado em disco local. Nenhum serviço é necessário para o fluxo manual offline. Use uma conta de sistema por cliente e um checkout confiável. Para conduzir a entrevista em conversa, carregue [a orientação portátil](skills/initiative-loop/SKILL.md) no agente de sua escolha. Ela não se instala sozinha.

## Antes de ligar

Combine propósito, titular, conteúdo que não deve ser acessado, retenção e como parar. A pessoa deve conhecer e aprovar o plano final. Não cole segredos na entrevista. Comece com dados fictícios. Escolha um caminho **novo**, fora do repositório e da base existente. Repita os exports em cada terminal e use o mesmo interpretador:

```sh
export INITIATIVE_HOME="$HOME/.local/share/initiative-oficina"
export INITIATIVE_TZ=America/Sao_Paulo
python3 kit.py setup
```

O questionário não reaproveita um perfil existente. Antes de `SIM`, pode listar nomes, analisar notas e consultar agendas autorizadas, mas não persiste a configuração. Se errar, cancele e recomece. O perfil e as saídas contêm dados privados em claro.

## Caminho A · nova base

Escolha `nova`, ID `oficina`, objetivo `Verificar a lista de materiais`. O starter cria `AGENTS.md`, mapa raiz, mapa do projeto e `Projetos/oficina/Estado/Estado atual.md`. O Estado guarda data, situação e próximo passo. O mapa é uma rota, não um histórico. O exemplo é uma semente, não uma cópia de um cofre nem uma base vetorial. Atualize o Estado, não o código.

## Caminho B · base existente

Exemplo fictício em `Trabalhos/Feira.md`:

```md
---
status: em andamento
---
Próxima ação:: Conferir a reserva do salão
```

Escolha `existente`, informe a pasta, permita listar os nomes e selecione o caminho relativo. A descoberta lista até 2.000 notas, mostra as primeiras 40 e prioriza Estados ICM; também aceita caminhos digitados. Não use uma pasta que exponha nomes restritos. Autorize a leitura integral local apenas da nota selecionada. Informe `status`, `em andamento`, `Próxima ação`, ID `feira` e um objetivo confirmado. O próximo passo pode ficar em branco para trabalhar apenas com o objetivo. Repita para até 12 compromissos com IDs diferentes.

O perfil grava caminhos e regras; não importa o cofre. Campos são linhas simples sem recuo, com `:` ou `::`, inclusive no frontmatter simples, não YAML completo. Blocos cercados convencionais são ignorados. Não use tabelas, valores multilinha, aspas implícitas, sintaxe complexa ou campos repetidos. Situações aceitas são uma lista positiva sem distinção de caixa; em `Situação` o sufixo ` · vigente` pode conter uma data ` · DD/MM/AAAA` ou ` · AAAA-MM-DD`. Provisórios e valores desconhecidos ficam de fora. **Nunca inclua pausas ou encerramentos na lista positiva.** Se não houver campo confiável, crie uma nota-ponte privada, mantida por você ou por um conector autorizado. Sem sincronização a ponte pode ficar desatualizada. Não há descoberta de bases remotas. Links simbólicos em caminhos selecionados, arquivos com múltiplos vínculos e notas acima de 1 MiB são recusados.

## Agendas e permissões

Na entrevista, `nenhuma` não lê agendas. Cada consulta explícita é local. Também é possível consultar separadamente:

```sh
python3 kit.py agenda systemd
python3 kit.py agenda cron
python3 kit.py agenda hermes "$HOME/.hermes/cron/jobs.json"
```

Systemd lista timers do usuário e próxima execução; cron lê a crontab pessoal e apresenta expressões, sem os comandos; Hermes lê o JSON do perfil autorizado e seleciona nome, ativação e expressão quando disponível. Nomes podem ser sensíveis. Os dados não são anexados às inferências. Falhas não significam agenda vazia. Compare a finalidade das rotinas com o titular; o kit não resolve conflitos semânticos nem altera jobs alheios.

- `local`: sem IA ou provedor. Ação `checklist` produz um Markdown determinístico por compromisso vigente, inclusive sem rede.
- `demo`: exercício offline de propostas com o primeiro item. Não use o texto fixo como recomendação de produção.
- `hermes`: use o Python do ambiente Hermes autenticado. Confirme provedor e modelo. Requer consentimento para transmitir os dados selecionados. Podem existir custos e retenção no provedor. Os modos demo e Hermes usam o motor de revisão e reflexão entre 02h e 06h, com no máximo quatro tentativas por dia. Sem feed de conversa no kit, não há medição de inatividade humana. O intervalo não garante que se alcance a janela noturna.
- `nenhuma` como ação: sem arquivo de trabalho na outbox; o motor ainda mantém estado e, se autorizado, pode fazer inferência. `rascunho` materializa as propostas em texto privado. Nenhum modo envia, publica ou executa instruções de notas. A ação é comum ao perfil; separe permissões diferentes em perfis distintos.

## Ensaio e aceite

```sh
python3 kit.py plan
python3 kit.py tick
python3 kit.py tick
python3 kit.py current
python3 kit.py status
```

`plan` mostra elegibilidade sem chamar o modelo. `tick` executa um ciclo; `current` lista somente os nomes dos arquivos vigentes em `$INITIATIVE_HOME/outbox`. O nome depende da revisão do conjunto e do texto; não é um contador de novidades. Mudar qualquer nota pode renovar o conjunto. Repetir a mesma revisão não deve duplicar o arquivo. O motor não substitui um arquivo alterado. Com IA, use `python3 kit.py feedback CHAVE útil` com a chave do cartão em `status`. Também há `repetido`, `incorreto` e `dispensável`. Não é treinamento do modelo.

No ensaio, pause o projeto de teste no Estado e confirme que ele sai de `current`. Arquivos antigos continuam privados e não são fila de execução. Se falhar uma leitura, interrompa o consumo em vez de reaproveitar resultados antigos. Um filtro heurístico pode excluir dados e não anonimiza texto. Não confunda `status` com comprovante de entrega.

## Rotina opcional: systemd do usuário

Só depois de validar os horários e aprovar a recorrência. `python3 kit.py timer` gera dois arquivos em `$INITIATIVE_HOME/units` com o Python, caminho, fuso e intervalo escolhidos. Não os instala. O primeiro disparo ocorre após aproximadamente um minuto da ativação, e os próximos contam a partir do fim do serviço. A sessão do usuário precisa manter um gerenciador systemd ativo. Um ambiente interativo e um serviço podem não ter as mesmas credenciais.

```sh
python3 kit.py timer
systemd-analyze --user verify "$INITIATIVE_HOME"/units/*
```

Leia as duas unidades geradas. Se a instalação for autorizada e não houver outra rotina equivalente, use Bash com apenas esse par no diretório:

```sh
units=("$INITIATIVE_HOME"/units/*.timer)
unit=$(basename "${units[0]}" .timer)
systemctl --user link "$INITIATIVE_HOME/units/$unit.service" "$INITIATIVE_HOME/units/$unit.timer"
systemctl --user daemon-reload
systemctl --user enable --now "$unit.timer"
systemctl --user list-timers "$unit.timer"
```

Após o disparo confira `systemctl --user show "$unit.service" -p Result -p ExecMainExitTimestamp` e `python3 kit.py current`. Para outro agendador, invoque `kit.py tick` com os mesmos caminhos absolutos, conta, fuso e ambiente. Nunca agende duas vezes.

## Revogar

`python3 kit.py pause` cria `PAUSED`. Novos ciclos não leem as notas enquanto a pausa estiver em vigor. Uma inferência já transmitida não pode ser recolhida. Desligue o timer com `systemctl --user disable --now "$unit.timer"` e pare o serviço se necessário. Confira a ausência de disparos e os links instalados. Revise o que reter antes de descartar o perfil. Para mudar permissões, prefira novo perfil após desligar o antigo. Para retomar o mesmo escopo, só remova o marcador PAUSED após nova autorização e teste `plan`. Não habilite sistemas externos por inferência.
