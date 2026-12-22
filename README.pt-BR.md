<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Transforme ideias em especificações aprovadas, tarefas e planos de implementação.</strong><br />
  Sete skills para agentes de código. O trabalho fica salvo em arquivos que você pode ler, comparar e commitar.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <strong>Português</strong> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

## Demonstração

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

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
# Skills CLI (requer Node)
npx skills add jonaskahn/specwright -g
```

Os instaladores perguntam para quais agentes você quer instalar e, por padrão, aplicam a instalação a todos os projetos.
Use `--project` / `-Project` para instalar só no projeto atual. Execute de novo para atualizar.

**Requisitos:** Python 3.10+ e Git; só a biblioteca padrão do Python. O console local
exige Node 24+. Os instaladores em si não precisam de Python nem de Node.
Veja as [opções de instalação](docs/install.md) para fixar versões e usar os plugins do Claude Code.

## Como usar

No seu repositório, peça ao seu agente de código:

```text
start a spec for the refunds flow
```

O Specwright cria o `.specwright/`, pergunta sobre o escopo e suas preferências de trabalho
e conduz você pelo propósito, pela divisão em funcionalidades, pelas especificações e pelas tarefas.
Você aprova o propósito, a divisão e as funcionalidades, e confirma as tarefas antes do planejamento.

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Exemplo de conversa, da ideia de reembolsos até as funcionalidades aprovadas" width="920" />
</p>

Continue em linguagem natural ou use `/sw-start`, `/sw-craft` e os demais nomes de skill:

```text
import these docs
continue
accept FEAT-001
plan FEAT-001
verify FEAT-001
change FEAT-001: allow refunds up to 30 days
open the console
publish FEAT-001 to Jira
resume REF:FEAT-004
```

Com o plano pronto, entregue o `plans/prompts/SESSION-1.md` ao seu agente de código.
Rode um prompt de sessão por vez; cada um traz verificações e comandos para registrar o progresso.
Depois de implementar, use `verify FEAT-001` para conferir as evidências de conclusão.

## Como funciona

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Ciclo de vida da funcionalidade: modelagem, especificação, aprovação, planejamento e publicação opcional" width="920" />
</p>

- **Funcionalidades (features)** definem resultados, critérios de aceitação, regras e restrições.
- **Tarefas (tasks)** ligam o trabalho de implementação aos critérios de aceitação.
- **Planos (plans)** indicam arquivos, alterações, verificações e prompts de código do tamanho de uma sessão.
- **Grupos (groups)** organizam funcionalidades relacionadas; **marcos (milestones)** definem a ordem de entrega; **tags** rotulam o trabalho.
- **Aprovações** ficam atreladas ao conteúdo exato. Mudanças podem exigir nova aprovação.
- **Conclusão** exige resultados de verificação registrados e conferência com a Definition of Done.

Cada funcionalidade avança de forma independente. O Specwright escreve especificações e planos;
seu agente de código implementa e roda as verificações. A publicação em um gerenciador de issues é opcional
e exige pedido explícito, simulação prévia e nova confirmação.

### `sw-start` — configurar e retomar

Cria o espaço de trabalho, lê o estado salvo e direciona os pedidos. Use para definir a stack,
organizar projetos e marcos ou retomar uma funcionalidade específica. O `continue` avança o escopo atual;
o `resume REF:FEAT-004` mira aquele item.

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="Retomar uma funcionalidade específica a partir do estado salvo" width="920" />
</p>

### `sw-craft` — definir o trabalho

Importa o material de origem, analisa o comportamento existente, esclarece o propósito e divide o escopo em funcionalidades.
Escreve critérios de aceitação, regras, diagramas e tarefas, e depois pede a sua aprovação.
Perguntas sem resposta continuam explícitas; a revisão completa inclui revisores independentes.

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="Analisar o comportamento atual dos reembolsos antes de especificar mudanças" width="920" />
</p>

### `sw-forge` — planejar e verificar

Transforma funcionalidades aprovadas e tarefas confirmadas em planos por arquivo e prompts `SESSION-n.md`.
Registra o progresso da implementação e verifica as evidências de conclusão.
Peça `plan FEAT-001` e, depois das sessões de código, `verify FEAT-001`.

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="Confirmar a stack e gerar um plano de implementação com prompts de sessão" width="920" />
</p>

### `sw-ship` — publicar em um gerenciador de issues

Publica funcionalidades e tarefas aprovadas no Jira, GitHub ou GitLab quando você pedir.
Escolha funcionalidades, tarefas ou ambas, revise as alterações propostas e confirme a publicação.

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="Revisar e confirmar a simulação de uma publicação" width="920" />
</p>

### `sw-view` — navegar e decidir

Peça `open the console` para abrir uma interface web local em `http://127.0.0.1:4173`.
Navegue pelo trabalho, pelas dependências e pela rastreabilidade; responda perguntas, aprove funcionalidades e confirme tarefas.
As ações seguem as mesmas regras de validação dos scripts do agente, e os dados se atualizam conforme os agentes trabalham.

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="Iniciar o console local com os dados atuais do espaço de trabalho" width="920" />
</p>

### `sw-proof` — gerar testes manuais

Rode `/sw-proof FEAT-001` ou `/sw-proof refunds` para gerar casos de teste manuais a partir das funcionalidades aprovadas.
A saída é CSV ou JSON, e o console mostra a cobertura dos critérios e as lacunas. Esta skill só roda quando você pede.

### `sw-explain` — explicar qualquer item

Rode `/sw-explain FEAT-001` para obter respostas somente leitura sobre o quê, por quê e e-se de qualquer item: estado, próximo passo, o que ajuda e o que falta.

## Espaço de trabalho gerado

As especificações ficam na pasta `.specwright/` do seu projeto:

```text
your-repo/.specwright/
├── INDEX.md                         # Quadro de trabalho e próximos passos
├── inputs/
│   ├── sources/                     # Material importado
│   ├── assets/
│   └── snapshots/
├── analysis/
│   ├── material/MAP.md              # Mapa das fontes
│   └── ideas/                       # Resumos de ideias
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Especificação, tarefas e evidências de conclusão
│   ├── FEAT-001.card.md             # Resumo da funcionalidade
│   ├── plans/
│   │   ├── FEAT-001.plan.md
│   │   └── prompts/
│   │       ├── _order.md
│   │       └── SESSION-1.md
│   ├── review/                      # Registros de revisão
│   └── diagrams/                    # Diagramas SVG
├── records/
│   ├── questions/
│   ├── decisions/
│   └── changes/
└── .metadata/
    ├── READ-FIRST.md                # Contexto para a próxima sessão do agente
    ├── generated/                   # Grafos, dados e relatórios regenerados; ignorado
    └── run/                         # Arquivos temporários de execução; ignorado
```

Cada pasta inclui um quadro `INDEX.md` gerado. Em um espaço de trabalho com vários projetos, cada projeto
tem a sua própria árvore em `.specwright/projects/<SCOPE>/`. Referências entre projetos, como
`API:FEAT-003`, acompanham dependências de build ou contratos compartilhados.

## Configurações

Peça em linguagem natural: `make the process light`, `lock the stack` ou `keep the spec local`.
As configurações de governança também podem ser alteradas com `workspace.py governance set <key> <value>`:

- `depth`: `light` (um crítico revisa cada funcionalidade) ou `full` (construtor, testador e as lentes e personas de que cada funcionalidade precisar).
- `signoff`: aprovação nominal `optional` ou `required`.
- `flow`: repasses `auto`, `guided` ou `step`.
- `session`: prompts de código `small`, `medium` ou `large`.
- `parallel`: `auto`, `on` ou `off`.

Os checkpoints da especificação têm comando próprio: `checkpoint.py mode --set push|commit|off` (padrão `push`).

## Estrutura do projeto

```text
specwright/
├── skills/
│   ├── _shared/                     # Runtime Python e referências compartilhados
│   ├── sw-start/
│   ├── sw-craft/
│   ├── sw-forge/
│   ├── sw-ship/
│   ├── sw-view/
│   ├── sw-proof/
│   └── sw-explain/
├── commands/                        # Wrappers de slash commands
├── console/                         # Código-fonte do console em Svelte
├── templates/                       # Modelos de documentos
├── hooks/                           # Hooks de agentes
├── docs/                            # Guias e ilustrações SVG
├── extras/                          # Recursos adicionais, não distribuídos
├── tests/                           # Testes da biblioteca de skills
├── workshop/
│   ├── tools/                       # Validação, empacotamento e manutenção
│   ├── tests/                       # Testes de runtime e de ponta a ponta
│   ├── fixtures/
│   └── evals/
├── install.sh
├── install.ps1
└── Makefile
```

Cada skill distribuída inclui uma cópia gerada de `skills/_shared/`, para funcionar de forma independente.

```sh
make lint        # Formatação, Ruff e validação do repositório
make test        # Testes do runtime e da biblioteca de skills
make console     # Checagem de tipos e testes do console (os testes do Node 24 rodam no Docker)
```

## Mais

[Instalação](docs/install.md) · [Segurança](docs/security.md) ·
[Convenções](docs/conventions.md) · [Fontes](docs/sources.md) ·
[Glossário](docs/glossary.md)

Licença MIT. Veja [LICENSE](LICENSE) e [NOTICE](NOTICE).
