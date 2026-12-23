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
  <img src="docs/diagrams/how-it-works.svg" alt="Como o Specwright funciona, da esquerda para a direita: descrever a ideia, resolver as perguntas, aceitar a funcionalidade (ainda não: volta para mudar), planejar as sessões, construir uma sessão, conferir os critérios (não atendidos: próxima sessão), pronto com evidências." width="960" />
</p>

## Demonstração

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Por quê

<p align="center">
  <img src="docs/diagrams/two-ways.svg" alt="Duas formas de construir. A de sempre: uma ideia numa mensagem de chat, o agente adivinha as lacunas, a revisão as encontra e o trabalho dá mais uma volta. Com o Specwright: as perguntas são resolvidas primeiro, você aceita o texto exato, as sessões são planejadas, o agente constrói uma sessão e o código é conferido com os critérios." width="820" />
</p>

Um agente de código constrói o que adivinha. Quando o pedido é uma mensagem de chat, as lacunas são preenchidas no código e você as encontra na revisão. O Specwright faz as perguntas primeiro, escreve as respostas numa funcionalidade com critérios de aceitação e tarefas, e liga o seu aceite ao texto exato. Seu agente constrói a partir disso, uma sessão por vez, e o código é conferido com os mesmos critérios. Tudo fica em `.specwright/` no seu repositório, em Markdown que você pode ler, comparar e commitar, e funciona no Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot e outros.

Para uma correção de uma linha não precisa: peça direto ao seu agente.

## Instalação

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

## Casos de uso

Peça ao seu agente de código no seu repositório, com suas próprias palavras. As linhas abaixo são exemplos; o Specwright para sempre que uma decisão é sua.

### Transformar uma ideia em funcionalidades

```text
start a spec for the refunds flow
```

O Specwright faz as perguntas que o seu agente adivinharia, algumas por vez, e escreve as respostas num brief que você aprova. Depois divide o trabalho em marcos e funcionalidades, cada uma com critérios de aceitação e tarefas. Diga `make the process light` para uma conversa mais curta.

### Mudar o que um repositório existente já faz

<p align="center">
  <img src="docs/diagrams/existing-repository.svg" alt="Num repositório existente: você pede a funcionalidade, o Specwright lê o que o código faz, você confirma o que está pronto, o Specwright escreve a versão 1 e depois a mudança, e você aceita a mudança." width="720" />
</p>

```text
add partial refunds to the checkout
```

Quando um pedido muda, corrige ou completa algo que o código já faz, o Specwright lê o código primeiro e pede que você confirme o que está pronto. Isso vira a versão 1 da funcionalidade, e o seu pedido vira uma mudança por cima dela, para que nada que funciona hoje seja sobrescrito por acidente.

### Aceitar exatamente o que será construído

```text
accept FEAT-001
```

O seu aceite fica ligado ao texto exato da funcionalidade. Mude uma palavra depois e o Specwright pergunta de novo. Planos só são escritos a partir de funcionalidades aceitas.

### Mudar algo depois que o trabalho começou

<p align="center">
  <img src="docs/diagrams/change-request.svg" alt="Uma mudança em trabalho construído: você pede a mudança, o Specwright abre um pedido de mudança, você o aceita, o agente de código constrói as tarefas dele e então o Specwright atualiza o texto da funcionalidade." width="820" />
</p>

```text
change FEAT-001: allow refunds up to 30 days
```

Antes que alguém comece, a funcionalidade é editada no lugar e você a aceita de novo. Depois que o trabalho começou, a mudança vira um único pedido de mudança com tarefas e plano próprios, e a funcionalidade recebe o novo texto quando a última dessas tarefas termina. Uma mudança cobre todas as funcionalidades que dizem as mesmas palavras.

### Entregar o trabalho ao seu agente de código

```text
plan FEAT-001
```

O sw-forge divide uma funcionalidade aceita em sessões de código, cada uma com um prompt em `plans/prompts/SESSION-1.md`. Dê ao seu agente uma sessão por vez. Várias pessoas podem planejar tarefas diferentes ao mesmo tempo, e `session` nas configurações define o tamanho de uma sessão.

### Conferir que o trabalho está pronto

```text
verify FEAT-001
```

Confere o código construído com os critérios da funcionalidade e a Definition of Done, registra as evidências e se oferece para mostrar a funcionalidade rodando.

### Continuar de onde parou e perguntar por quê

```text
continue
explain FEAT-001
what if we allow 30 days?
```

`continue` lê o estado salvo e segue de onde o trabalho parou. `explain` responde o quê, por quê e e se sobre qualquer funcionalidade, regra, tarefa ou decisão: onde está, o que falta e até onde uma mudança chegaria. Nunca muda nada.

### Desenhar uma imagem quando você quiser

```text
draw FEAT-001
draw the refund flow as a swimlane in Rail
```

O sw-craft desenha uma imagem de uma funcionalidade, de um grupo ou de qualquer coisa que você descreva, no estilo do seu projeto ou num dos dez que você nomear, e a confere. Ela vai para dentro de uma funcionalidade em rascunho; uma funcionalidade aceita a guarda ao lado do texto. Com `audience: agents` você escolhe se e onde salvar. Cada imagem deste README foi desenhada assim, no estilo Rail.

### Compartilhar com o seu time

```text
open the console
publish FEAT-001 to Jira
```

O console é uma página local em `http://127.0.0.1:4173` onde o seu time navega pelo trabalho, responde perguntas abertas, aceita funcionalidades e confirma tarefas. A publicação no Jira, GitHub ou GitLab só acontece quando você pede, depois de um teste a seco que você confirma.

### Escrever casos de teste manuais

```text
/sw-proof FEAT-001
```

O sw-proof escreve casos de teste para testadores a partir de uma funcionalidade aceita, cobrindo cada critério, cada limite de regra e cada estado de tela, em CSV ou JSON. Ele só roda quando você o nomeia.

### Trabalhar só com agentes

`audience: fusion` (o padrão) escreve para você, seu time e o agente de código. `audience: agents` mantém cada pergunta e cada aceite, mas escreve menos para pessoas: sem console, sem publicação no tracker e imagens só quando você pede.

## As sete skills

Você raramente precisa dos nomes: o sw-start manda suas palavras para a certa. Chame uma diretamente com `/sw-start`, `/sw-craft` e assim por diante.

| Skill | O que faz |
| --- | --- |
| `sw-start` | Prepara `.specwright/`, salva suas configurações e retoma o trabalho (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Importa fontes, dá forma à ideia, divide em funcionalidades, escreve critérios e tarefas, desenha imagens, conduz a revisão e aplica mudanças. |
| `sw-forge` | Planeja sessões de código, registra o progresso e verifica uma funcionalidade pronta. |
| `sw-ship` | Publica no Jira, GitHub ou GitLab, só quando você pede, depois de um ensaio que você confirma. |
| `sw-view` | Console local: navegar, responder perguntas, aceitar, confirmar tarefas. |
| `sw-proof` | Casos de teste manuais (CSV ou JSON) a partir de funcionalidades aceitas, só quando nomeada. |
| `sw-explain` | Respostas somente leitura sobre o quê, por quê e e se de qualquer item. |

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
