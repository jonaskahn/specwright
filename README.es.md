<p align="center">
  <img src="logo.svg" alt="Logotipo de Specwright" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Especificaciones con las que tu agente puede construir, acordadas antes contigo.</strong><br />
  Siete skills para tu agente de programación. Todo es un archivo Markdown en tu repositorio.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <strong>Español</strong> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <img src="docs/diagrams/traditional-vs-specwright.svg" alt="Dos formas de construir. La habitual: idea, reuniones y chat, un ticket, el agente adivina, la revisión encuentra los huecos, se rehace desde el ticket. Con Specwright: idea, una conversación que resuelve las preguntas, una funcionalidad que aceptas, tareas, planes de sesión, el agente construye y se verifica contra los criterios." width="920" />
</p>

## Demostración

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Por qué

- **Un agente de programación construye lo que adivina.** Si la petición es un mensaje de chat, los huecos se rellenan en el código y los descubres en la revisión.
- **Una especificación que vive en un chat desaparece mañana.** La siguiente sesión, o la siguiente persona, empieza de cero.
- **Nadie sabe qué se acordó.** Un ticket dice lo que alguien quería, no lo que tú aceptaste.

Specwright hace primero las preguntas, escribe las respuestas en una funcionalidad con criterios de aceptación y tareas, y vincula tu aceptación al texto exacto. Tu agente construye a partir de eso, una sesión cada vez, y el trabajo se comprueba con los mismos criterios.

## Cuándo usarlo

| Tienes | Specwright te da |
| --- | --- |
| Una idea de producto nueva | Una conversación corta, un resumen que apruebas y funcionalidades divididas en hitos |
| Una funcionalidad para un repositorio existente | Lo que hace hoy el código y, después, el cambio como funcionalidad |
| Un cambio en algo ya construido | Una solicitud de cambio sobre la misma funcionalidad, con sus propias tareas |
| Trabajo para entregar a agentes de programación | Planes de sesión y prompts, cada uno con sus comprobaciones |
| Un equipo en Jira, GitHub o GitLab | Las funcionalidades y tareas aceptadas, publicadas solo cuando lo pides |

Para un arreglo de una línea no hace falta: pídeselo directamente a tu agente.

## Dónde funciona

- **En tu repositorio,** dentro de `.specwright/`. Markdown sencillo que puedes leer, comparar y versionar.
- **Dentro de tu agente de programación:** Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot y más; el instalador pregunta cuáles.
- **En tu máquina:** la consola es una página local, y el kit escribe en Jira, GitHub o GitLab solo cuando publicas.

## Cómo

### Instalación

```sh
# macOS y Linux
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

Los instaladores preguntan qué agentes configurar, para todos los proyectos por defecto (`--project` / `-Project` para el actual). Vuelve a ejecutarlos para actualizar las skills. Las skills necesitan Python 3.10+ y Git, sin paquetes; la consola necesita Node 24+. Más en [opciones de instalación](docs/install.md).

### Empezar

En tu repositorio, pide a tu agente de programación:

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Ejemplo de conversación desde una idea de reembolsos hasta funcionalidades aceptadas" width="920" />
</p>

### Cada día

Sigue hablando con normalidad o llama a una skill por su nombre (`/sw-start`, `/sw-craft`, …):

| Dices | Qué pasa |
| --- | --- |
| `continue` | Retoma el trabajo donde se quedó y se detiene de nuevo para tus decisiones |
| `accept FEAT-001` | Vincula tu aceptación al texto exacto; una edición posterior vuelve a preguntar |
| `change FEAT-001: allow refunds up to 30 days` | Lo edita en el sitio, o abre una solicitud de cambio si el trabajo ya empezó |
| `draw FEAT-001` | Un diagrama de la funcionalidad, con el estilo de tu proyecto |
| `explain FEAT-001` | Dónde está, qué falta y a qué alcanzaría un cambio |
| `plan FEAT-001` | Sesiones de programación, cada una con un prompt para tu agente |
| `verify FEAT-001` | Comprueba el código construido contra la Definición de Hecho |
| `open the console` | Una página local para explorar, responder preguntas y aceptar |
| `publish FEAT-001 to Jira` | Primero un ensayo y después la publicación que confirmas |

Cuando un plan esté listo, pasa `plans/prompts/SESSION-1.md` a tu agente, una sesión cada vez. Ejecuta `verify FEAT-001` cuando el código esté terminado.

### Para personas o para agentes

`audience: fusion` (por defecto) escribe para ti, tu equipo y el agente. `audience: agents` mantiene cada pregunta y cada aceptación, y escribe menos para personas: sin consola, sin publicar en el tracker y con diagramas solo cuando los pides.

## Las siete skills

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Ciclo de vida de una funcionalidad: definición, especificación, aprobación, planificación y publicación opcional" width="920" />
</p>

| Skill | Qué hace |
| --- | --- |
| `sw-start` | Prepara `.specwright/`, guarda tus ajustes y retoma el trabajo (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Importa fuentes, da forma a la idea, la divide en funcionalidades, escribe criterios y tareas, dibuja diagramas y dirige la revisión. |
| `sw-forge` | Planifica la siguiente sesión de programación, registra el avance y verifica la finalización. |
| `sw-ship` | Publica en Jira, GitHub o GitLab, solo cuando lo pides, tras un ensayo que confirmas. |
| `sw-view` | Consola local en `http://127.0.0.1:4173`: explorar, responder preguntas, aceptar, confirmar tareas. |
| `sw-proof` | Casos de prueba manuales (CSV o JSON) a partir de funcionalidades aceptadas, solo cuando lo pides. |
| `sw-explain` | Respuestas de solo lectura sobre qué, por qué y qué pasaría con cualquier elemento: estado, siguiente paso, qué falta. |

## Espacio de trabajo

```text
your-repo/.specwright/
├── INDEX.md                         # Tablero y siguientes pasos
├── inputs/                          # Fuentes, recursos e instantáneas importados
├── analysis/                        # Mapa de fuentes, resúmenes de ideas, diagramas compartidos
├── design/                          # El conjunto de diseño del proyecto
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Especificación, tareas y evidencias
│   ├── plans/                       # Planes de sesión y prompts
│   ├── review/                      # Registros de revisión
│   └── diagrams/                    # Los diagramas de la funcionalidad
├── records/                         # Preguntas abiertas, decisiones, cambios
└── .metadata/                       # READ-FIRST.md; archivos generados y de ejecución (ignorados)
```

Un espacio con varios proyectos tiene un árbol por proyecto en `.specwright/projects/<SCOPE>/`; referencias como `API:FEAT-003` los enlazan.

## Ajustes

Dilo con tus palabras (`make the process light`, `lock the stack`, `keep the spec local`) o ejecuta `workspace.py governance set <key> <value>`:

- `depth`: `light` (una conversación más corta) o `full` (cada área de preguntas).
- `flow`: traspasos `auto`, `guided` o `step`.
- `session`: prompts de programación `small`, `medium` o `large`.
- `parallel`: `auto`, `on` u `off`.
- `audience`: `fusion` o `agents`.

La firma formal siempre es opcional. Puntos de control de la especificación: `checkpoint.py mode --set push|commit|off` (por defecto `push`).

[Instalación](docs/install.md) · [Seguridad](docs/security.md) ·
[Convenciones](docs/conventions.md) · [Fuentes](docs/sources.md) ·
[Glosario](docs/glossary.md) · [Desarrollo](docs/develop.md) · MIT, consulta [LICENSE](LICENSE) y [NOTICE](NOTICE).
