# Initiative Loop · iniciativa com memória e limites

Um agente pode adiantar trabalho sem transformar toda conversa em tarefa? Este laboratório separa observar, pensar, preparar, decidir se vale interromper e verificar o resultado. Funciona com uma pasta local. Não requer um segundo cérebro, fornecedor de IA ou canal de mensagens para a demonstração.

**Exemplo:** uma oficina precisa de materiais. O agente pode preparar a conferência, mas não convidar pessoas. Se o organizador pausar a oficina depois da reflexão, a proposta desaparece antes do resumo. O exemplo é fictício.

## Experimente em Linux, Python 3.11+ e fuso IANA disponível

Em uma pasta extraída, execute:

```sh
python3 -m unittest -v
python3 loop.py init
export INITIATIVE_ADAPTER='python3 adapters/demo.py'
python3 loop.py run
python3 loop.py status
python3 loop.py run
python3 loop.py status
```

O adaptador de demonstração é determinístico e não usa IA. O primeiro ciclo gera uma proposta, o segundo não duplica a mesma revisão. `run` é silencioso; veja `cards` em `status`. Troque `Ativo` por `Pausado` no Estado da Oficina em `local/Projetos`: `status` deve mostrar zero cartões atuais. Não edite `example` para mudar o ambiente criado. `init` recusa uma pasta já existente.

## O ciclo

1. **Observar** somente responsabilidades ativas e eventos autorizados. A lista positiva fica em `local/Compromissos.md`. Uma ideia não é uma autorização.
2. **Revisar** após pausa. Com a configuração de exemplo, esperar 30 minutos desde o último evento elegível. Com carteira ativa, um compromisso pode ser revisto mesmo sem conversa. O relógio só conhece os eventos integrados.
3. **Sonhar** entre 02h e 06h locais. Uma reflexão distinta por noite, sem ferramentas. Confrontar pendências, correções e alternativas. O modelo não altera a base por conta própria.
4. **Filtrar** por fonte, versão, prazo, mudança durante a execução e semelhança textual. No máximo dois cartões por chamada. O limite padrão é de quatro inferências por dia, incluindo falhas. Os cartões expiram após 24 h ou mudança de escopo; a carteira também renova o corte à meia-noite.
5. **Revalidar** antes de apresentar. `briefing` retorna no máximo duas propostas entre 06h e meio-dia, somente se `delivery` for verdadeiro. Não faz envio. O integrador confirma a fonte, elimina repetição e escolhe no máximo uma contribuição útil. Se nada merece atenção, não interrompa.
6. **Aprender** com `python3 loop.py feedback CHAVE útil` (também `incorreto`, `dispensável`, `repetido`). O voto remove o cartão e orienta revisões por até 30 dias. Não é treino de pesos nem comprovação de eficácia.

## Para implantação

- [Base mínima, eventos e instalação](IMPLANTACAO.md) · [roteiro de operação e aprendizagem](OPERACAO.md) · [limites](SECURITY.md).
- `loop.py`: motor de referência. `adapters/`: demonstração offline e ponte opcional Hermes. Outros agentes podem consumir e produzir o mesmo JSON via entrada e saída padrão.
- `example/`: estrutura mínima ICM, com mapa estável e Estado mutável. Para usar outra base, escreva um adaptador que forneça somente compromissos confirmados e os sinais necessários.

A implementação não captura chats automaticamente, não inclui credenciais, não executa propostas e não instala rotinas. Cada implantação define os conectores, a revisão privada, o destino e a prova de entrega. A pasta `local` não deve ser distribuída.

## Licença e créditos

[MIT](LICENSE) · Ramon Gomes (RamonNiisan). Uso comercial, modificação e redistribuição são permitidos. Preserve o aviso de copyright e a licença nas cópias ou porções substanciais. Crédito sugerido: [Initiative Loop, de Ramon Gomes](https://github.com/RamonNiisan/initiative-loop).
