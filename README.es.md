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
  <img src="docs/diagrams/how-it-works.svg" alt="Cómo funciona Specwright, de izquierda a derecha: describir la idea, resolver las preguntas, aceptar la funcionalidad (todavía no: vuelve a cambiarse), planificar las sesiones, construir una sesión, comprobar los criterios (no se cumplen: siguiente sesión), terminado con evidencias." width="960" />
</p>

## Demostración

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Por qué

<p align="center">
  <img src="docs/diagrams/two-ways.svg" alt="Dos formas de construir. La habitual: una idea en un mensaje de chat, el agente adivina los huecos, la revisión los encuentra y el trabajo da otra vuelta. Con Specwright: primero se resuelven las preguntas, aceptas el texto exacto, se planifican las sesiones, el agente construye una sesión y el código se comprueba con los criterios." width="820" />
</p>

Un agente de programación construye lo que adivina. Cuando la petición es un mensaje de chat, los huecos se rellenan en el código y los encuentras en la revisión. Specwright hace primero las preguntas, escribe las respuestas en una funcionalidad con criterios de aceptación y tareas, y vincula tu aceptación al texto exacto. Tu agente construye a partir de eso, una sesión cada vez, y el código se comprueba con los mismos criterios. Todo queda en `.specwright/` en tu repositorio, como Markdown que puedes leer, comparar y confirmar en git, y funciona en Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot y más.

Para un arreglo de una línea no hace falta: pídeselo directamente a tu agente.

## Instalación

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

## Casos de uso

Pídeselo a tu agente de programación en tu repositorio, con tus propias palabras. Las líneas de abajo son ejemplos; Specwright se detiene cuando una decisión te toca a ti.

### Convertir una idea en funcionalidades

```text
start a spec for the refunds flow
```

Specwright hace las preguntas que tu agente adivinaría, unas pocas cada vez, y escribe las respuestas en un brief que apruebas. Después divide el trabajo en hitos y funcionalidades, cada una con criterios de aceptación y tareas. Di `make the process light` para una conversación más corta.

### Cambiar lo que ya hace un repositorio existente

<p align="center">
  <img src="docs/diagrams/existing-repository.svg" alt="En un repositorio existente: pides la funcionalidad, Specwright lee lo que hace el código, confirmas lo que está hecho, Specwright escribe la versión 1 y después el cambio, y aceptas el cambio." width="720" />
</p>

```text
add partial refunds to the checkout
```

Cuando una petición cambia, corrige o completa algo que el código ya hace, Specwright lee primero el código y te pide confirmar lo que está hecho. Eso se convierte en la versión 1 de la funcionalidad, y tu petición pasa a ser un cambio encima, para que nada de lo que hoy funciona se sobrescriba por accidente.

### Aceptar exactamente lo que se construye

```text
accept FEAT-001
```

Tu aceptación queda vinculada al texto exacto de la funcionalidad. Si después cambia una palabra, Specwright vuelve a preguntarte. Los planes solo se escriben a partir de funcionalidades aceptadas.

### Cambiar algo cuando el trabajo ya empezó

<p align="center">
  <img src="docs/diagrams/change-request.svg" alt="Un cambio sobre trabajo construido: pides el cambio, Specwright abre una solicitud de cambio, la aceptas, el agente de programación construye sus tareas y después Specwright actualiza el texto de la funcionalidad." width="820" />
</p>

```text
change FEAT-001: allow refunds up to 30 days
```

Antes de que nadie empiece, la funcionalidad se edita en el sitio y vuelves a aceptarla. Una vez empezado el trabajo, el cambio se convierte en una sola solicitud de cambio con sus propias tareas y su plan, y la funcionalidad toma el nuevo texto cuando termina la última de esas tareas. Un cambio cubre todas las funcionalidades que dicen las mismas palabras.

### Pasar el trabajo a tu agente de programación

```text
plan FEAT-001
```

sw-forge divide una funcionalidad aceptada en sesiones de programación, cada una con un prompt en `plans/prompts/SESSION-1.md`. Dale a tu agente una sesión cada vez. Varias personas pueden planificar tareas distintas a la vez, y `session` en los ajustes fija el tamaño de una sesión.

### Comprobar que el trabajo está terminado

```text
verify FEAT-001
```

Comprueba el código construido con los criterios de la funcionalidad y la Definition of Done, registra las evidencias y ofrece mostrar la funcionalidad en marcha.

### Seguir donde lo dejaste y preguntar por qué

```text
continue
explain FEAT-001
what if we allow 30 days?
```

`continue` lee el estado guardado y sigue donde se detuvo el trabajo. `explain` responde qué, por qué y qué pasaría sobre cualquier funcionalidad, regla, tarea o decisión: dónde está, qué falta y a qué alcanzaría un cambio. Nunca cambia nada.

### Dibujar una imagen cuando la quieras

```text
draw FEAT-001
draw the refund flow as a swimlane in Rail
```

sw-craft dibuja una imagen de una funcionalidad, un grupo o cualquier cosa que describas, con el estilo de tu proyecto o con uno de los diez que nombres, y la comprueba. Va dentro de una funcionalidad en borrador; una funcionalidad aceptada la guarda junto al texto. Con `audience: agents` eliges si guardarla y dónde. Cada imagen de este README se dibujó así, con el estilo Rail.

### Compartirlo con tu equipo

```text
open the console
publish FEAT-001 to Jira
```

La consola es una página local en `http://127.0.0.1:4173` donde tu equipo recorre el trabajo, responde preguntas abiertas, acepta funcionalidades y confirma tareas. La publicación en Jira, GitHub o GitLab solo ocurre cuando la pides, tras una prueba en seco que confirmas.

### Escribir casos de prueba manuales

```text
/sw-proof FEAT-001
```

sw-proof escribe casos de prueba para testers a partir de una funcionalidad aceptada, cubriendo cada criterio, cada límite de regla y cada estado de la interfaz, en CSV o JSON. Solo se ejecuta cuando lo nombras.

### Trabajar solo con agentes

`audience: fusion` (por defecto) escribe para ti, tu equipo y el agente de programación. `audience: agents` mantiene cada pregunta y cada aceptación pero escribe menos para personas: sin consola, sin publicar en el tracker e imágenes solo cuando las pides.

## Las siete skills

Rara vez necesitas sus nombres: sw-start envía tus palabras a la correcta. Llama a una directamente con `/sw-start`, `/sw-craft`, etc.

| Skill | Qué hace |
| --- | --- |
| `sw-start` | Prepara `.specwright/`, guarda tus ajustes y retoma el trabajo (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Importa fuentes, da forma a la idea, la divide en funcionalidades, escribe criterios y tareas, dibuja imágenes, dirige la revisión y aplica cambios. |
| `sw-forge` | Planifica sesiones de programación, registra el avance y verifica una funcionalidad terminada. |
| `sw-ship` | Publica en Jira, GitHub o GitLab, solo cuando lo pides, tras un ensayo que confirmas. |
| `sw-view` | Consola local: explorar, responder preguntas, aceptar, confirmar tareas. |
| `sw-proof` | Casos de prueba manuales (CSV o JSON) a partir de funcionalidades aceptadas, solo cuando la nombras. |
| `sw-explain` | Respuestas de solo lectura sobre qué, por qué y qué pasaría con cualquier elemento. |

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
