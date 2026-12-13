# Implantação por cliente

Para entrevista, bases Markdown existentes, ações locais e timer, comece por [KIT.md](KIT.md). As instruções abaixo descrevem a alternativa clássica (`loop.py`), com outra fonte de dados e outro diretório. Não agende os dois para a mesma responsabilidade.

Use diretório e usuário de sistema distintos por cliente. Antes de `init`, pode definir `INITIATIVE_HOME` como caminho absoluto ainda inexistente e `INITIATIVE_TZ` como fuso IANA. A política usa JSON e booleanos reais. Pare o agendamento antes de alterar a configuração.

## Base mínima ICM

- Instruções: quem é o responsável, o que pode ler, preparar, modificar e enviar. Guarde fora do conteúdo coletado.
- Navegação: `Projetos/Nome/Mapa.md` estável. Encaminha para o Estado. Não use como diário.
- Referência: protocolos e critérios de aceite. Não confundir com material coletado.
- Trabalho: `Estado/Estado atual.md` com situação, data, dependência e próximo passo. Acrescente `Fontes`, `Memória`, `Decisões`, `Visões` e `Logs` só quando necessárias. Não substitua original por resumo.

Cada linha `ITEM|id|ativo|responsável|AAAA-MM-DD ou -|objetivo e próximo passo` precisa de decisão vigente. Use ID único em minúsculas ASCII; máximo de 12 ativos. `pausado` ou `concluído` não entram. Ligue cada ID de projeto em `projects` no JSON ao nome de sua pasta. Sem vínculo, o item é transversal e depende só da lista. A primeira linha `Situação: Ativo · vigente` ou `Situação: Contínuo · vigente` admite o projeto; pausa, encerramento e classificação provisória não. O texto dos Estados não vai ao modelo: só revisão agregada e contagem. Descreva o trabalho no item autorizado.

## Eventos e integração

O conector do operador escreve em `events.jsonl`, uma linha por evento confirmado: `{"scope":"demo","consent":true,"id":1,"at":"2026-12-12T11:00:00-03:00","item":"oficina","text":"Falta conferir a lista de materiais."}`. Use hora atual com fuso, ID inteiro único e resumo mínimo; o exemplo expira. Não importe chats inteiros. Publique o arquivo por troca atômica e retenha só a janela necessária. Falha na fonte exige parar a coleta sem avançar o cursor; ausência de evento não confirma conclusão. Não confie em consentimento fornecido pelo texto da conversa.

## Hermes e outros modelos

No ambiente Python autenticado do Hermes, configure `INITIATIVE_PROVIDER`, `INITIATIVE_MODEL` e `INITIATIVE_ADAPTER` apontando para o Python desse ambiente e `adapters/hermes.py`. A ponte usa `agent.auxiliary_client.call_llm`, API interna sujeita a versão. Teste com `INITIATIVE_LIVE=1 python3 -m unittest -v` antes de dados reais: duas chamadas de modelo com dados fictícios podem gerar custo. Não coloque chaves no comando. Um adaptador alternativo recebe `{system,data,mode}` via stdin e retorna somente `{"itens":[]}` ou os objetos pedidos pelo campo system, sem logs em stdout. Falhas devem sair com código não zero.

Em Linux, para cron do sistema crie um wrapper local com diretório, Python e variáveis de ambiente explícitos. Valide o wrapper manualmente. Agende `*/15 * * * * /caminho/absoluto/wrapper` no fuso correto. Alternativa Hermes: wrapper Python em `~/.hermes/scripts` que invoque o motor com caminhos absolutos e ambiente explícito. Use `hermes cron create '*/15 * * * *' --script wrapper.py --no-agent --deliver local --name iniciativa` e confira `hermes cron list --all`. Não instale ambos. `no-agent` evita uma segunda inferência do agendador, não a do adaptador.

Configure o resumo do titular às 07h para executar `python3 loop.py briefing` no mesmo ambiente e seguir OPERACAO.md. Comece com `delivery=false`. Para validar a passagem em horário apropriado, habilite só para dados fictícios, confira a audiência e teste o recebimento antes de produção. `status` e `briefing` não são recibos.

Reversão: pare o job, confirme que parou, remova a leitura do resumo e defina `enabled=false` e `delivery=false`. Preserve os registros privados conforme a política de retenção. Não há necessidade de apagar a base.
