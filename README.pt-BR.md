<p align="center">
  <img src="logo.svg" alt="Logo do Specwright" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Especificações para o seu agente construir, combinadas com você antes.</strong><br />
  Sete skills para o seu agente de código. Tudo é um arquivo Markdown no seu repositório.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <strong>Português</strong> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <img src="docs/diagrams/traditional-vs-specwright.svg" alt="Duas formas de construir. A de sempre: ideia, reuniões e chat, um ticket, o agente adivinha, a revisão encontra as lacunas, retrabalho a partir do ticket. Com o Specwright: ideia, uma conversa que resolve as perguntas, uma funcionalidade que você aceita, tarefas, planos de sessão, o agente constrói e tudo é verificado contra os critérios." width="920" />
</p>

## Demonstração

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Por quê

- **Um agente de código constrói o que adivinha.** Quando o pedido é uma mensagem de chat, as lacunas são preenchidas no código e você só as encontra na revisão.
- **Uma especificação que vive num chat some amanhã.** A próxima sessão, ou a próxima pessoa, começa do zero.
- **Ninguém sabe dizer o que foi combinado.** Um ticket diz o que alguém queria, não o que você aceitou.

O Specwright faz as perguntas primeiro, escreve as respostas numa funcionalidade com critérios de aceitação e tarefas, e liga o seu aceite ao texto exato. Seu agente constrói a partir disso, uma sessão por vez, e o trabalho é conferido com os mesmos critérios.

## Quando usar

| Você tem | O Specwright entrega |
| --- | --- |
| Uma ideia de produto nova | Uma conversa curta, um resumo que você aprova e funcionalidades divididas em marcos |
| Uma funcionalidade para um repositório existente | O que o código faz hoje e, depois, a mudança como funcionalidade |
| Uma mudança em algo já construído | Um pedido de mudança na mesma funcionalidade, com tarefas próprias |
| Trabalho para entregar a agentes de código | Planos de sessão e prompts, cada um com suas verificações |
| Um time no Jira, GitHub ou GitLab | As funcionalidades e tarefas aceitas, publicadas só quando você pede |

Para uma correção de uma linha não precisa: peça direto ao seu agente.

## Onde roda

- **No seu repositório,** em `.specwright/`. Markdown simples que você lê, compara e commita.
- **Dentro do seu agente de código:** Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot e outros; o instalador pergunta quais.
- **Na sua máquina:** o console é uma página local, e o kit escreve no Jira, GitHub ou GitLab só quando você publica.

## Como

### Instalação

```sh
# macOS e Linux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
```

```sh
# Skills CLI (Node)
npx skills add jonaskahn/specwright -g
```

Os instaladores perguntam quais agentes configurar, para todos os projetos por padrão (`--project` / `-Project` para o atual). Rode de novo para atualizar as skills. As skills precisam de Python 3.10+ e Git, sem pacotes; o console precisa de Node 24+. Mais em [opções de instalação](docs/install.md).

### Começar

No seu repositório, peça ao seu agente de código:

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Exemplo de conversa de uma ideia de reembolso até funcionalidades aceitas" width="920" />
</p>

### No dia a dia

Continue conversando ou chame uma skill pelo nome (`/sw-start`, `/sw-craft`, …):

| Você diz | O que acontece |
| --- | --- |
| `continue` | Retoma de onde o trabalho parou e para de novo nas suas decisões |
| `accept FEAT-001` | Liga o seu aceite ao texto exato; uma edição depois pede de novo |
| `change FEAT-001: allow refunds up to 30 days` | Edita no lugar, ou abre um pedido de mudança se o trabalho já começou |
| `draw FEAT-001` | Um diagrama da funcionalidade, no estilo do seu projeto |
| `explain FEAT-001` | Onde está, o que falta e até onde uma mudança chegaria |
| `plan FEAT-001` | Sessões de código, cada uma com um prompt para o seu agente |
| `verify FEAT-001` | Confere o código construído com a Definição de Pronto |
| `open the console` | Uma página local para navegar, responder perguntas e aceitar |
| `publish FEAT-001 to Jira` | Primeiro um ensaio, depois a publicação que você confirma |

Quando um plano estiver pronto, entregue `plans/prompts/SESSION-1.md` ao seu agente, uma sessão por vez. Rode `verify FEAT-001` quando o código estiver pronto.

### Para pessoas ou para agentes

`audience: fusion` (o padrão) escreve para você, seu time e o agente. `audience: agents` mantém cada pergunta e cada aceite, e escreve menos para pessoas: sem console, sem publicação no tracker e diagramas só quando você pede.

## As sete skills

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Ciclo de vida da funcionalidade: modelagem, especificação, aprovação, planejamento e publicação opcional" width="920" />
</p>

| Skill | O que faz |
| --- | --- |
| `sw-start` | Prepara `.specwright/`, salva suas configurações e retoma o trabalho (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Importa fontes, dá forma à ideia, divide em funcionalidades, escreve critérios e tarefas, desenha diagramas e conduz a revisão. |
| `sw-forge` | Planeja a próxima sessão de código, registra o progresso e verifica a conclusão. |
| `sw-ship` | Publica no Jira, GitHub ou GitLab, só quando você pede, depois de um ensaio que você confirma. |
| `sw-view` | Console local em `http://127.0.0.1:4173`: navegar, responder perguntas, aceitar, confirmar tarefas. |
| `sw-proof` | Casos de teste manuais (CSV ou JSON) a partir de funcionalidades aceitas, só quando você pede. |
| `sw-explain` | Respostas somente leitura sobre o quê, por quê e e se de qualquer item: estado, próximo passo, o que falta. |

## Espaço de trabalho

```text
your-repo/.specwright/
├── INDEX.md                         # Quadro e próximos passos
├── inputs/                          # Fontes, recursos e snapshots importados
├── analysis/                        # Mapa de fontes, resumos de ideias, diagramas compartilhados
├── design/                          # O conjunto de design do projeto
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Especificação, tarefas e evidências
│   ├── plans/                       # Planos de sessão e prompts
│   ├── review/                      # Registros de revisão
│   └── diagrams/                    # Os diagramas da funcionalidade
├── records/                         # Perguntas abertas, decisões, mudanças
└── .metadata/                       # READ-FIRST.md; arquivos gerados e de execução (ignorados)
```

Um espaço com vários projetos mantém uma árvore por projeto em `.specwright/projects/<SCOPE>/`; referências como `API:FEAT-003` ligam os projetos.

## Configurações

Diga com suas palavras (`make the process light`, `lock the stack`, `keep the spec local`) ou rode `workspace.py governance set <key> <value>`:

- `depth`: `light` (uma conversa mais curta) ou `full` (todas as áreas de perguntas).
- `flow`: passagens `auto`, `guided` ou `step`.
- `session`: prompts de código `small`, `medium` ou `large`.
- `parallel`: `auto`, `on` ou `off`.
- `audience`: `fusion` ou `agents`.

A assinatura formal é sempre opcional. Checkpoints da especificação: `checkpoint.py mode --set push|commit|off` (padrão `push`).

[Instalação](docs/install.md) · [Segurança](docs/security.md) ·
[Convenções](docs/conventions.md) · [Fontes](docs/sources.md) ·
[Glossário](docs/glossary.md) · [Desenvolvimento](docs/develop.md) · MIT, veja [LICENSE](LICENSE) e [NOTICE](NOTICE).
