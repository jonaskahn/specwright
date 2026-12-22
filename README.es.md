<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Convierte ideas en especificaciones aprobadas, tareas y planes de implementación.</strong><br />
  Siete skills para agentes de programación. Tu trabajo se guarda en archivos que puedes leer, comparar y versionar.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <strong>Español</strong> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

## Demostración

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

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
# Skills CLI (requiere Node)
npx skills add jonaskahn/specwright -g
```

Los instaladores te preguntan para qué agentes quieres instalar y, por defecto, lo aplican a todos tus proyectos.
Usa `--project` / `-Project` para instalarlo solo en el proyecto actual. Vuelve a ejecutarlo para actualizar.

**Requisitos:** Python 3.10+ y Git; solo se usa la biblioteca estándar de Python. La consola local
necesita Node 24+. Los instaladores no necesitan ni Python ni Node.
Consulta las [opciones de instalación](docs/install.md) para fijar versiones y usar los plugins de Claude Code.

## Uso

En tu repositorio, díselo a tu agente de programación:

```text
start a spec for the refunds flow
```

Specwright crea `.specwright/`, te pregunta por el alcance y tus preferencias de trabajo,
y te guía por el propósito, la división en funcionalidades, las especificaciones y las tareas.
Tú apruebas el propósito, la división y las funcionalidades, y confirmas las tareas antes de planificar.

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Conversación de ejemplo desde una idea de reembolsos hasta funcionalidades aprobadas" width="920" />
</p>

Sigue en lenguaje natural o usa `/sw-start`, `/sw-craft` y los demás nombres de skill:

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

Cuando el plan esté listo, entrega `plans/prompts/SESSION-1.md` a tu agente de programación.
Ejecuta un prompt de sesión cada vez; cada uno incluye comprobaciones y comandos para registrar el avance.
Usa `verify FEAT-001` después de implementar para revisar las pruebas de que todo está terminado.

## Cómo funciona

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Ciclo de vida de una funcionalidad: definición, especificación, aprobación, planificación y publicación opcional" width="920" />
</p>

- **Funcionalidades (features)**: definen resultados, criterios de aceptación, reglas y restricciones.
- **Tareas (tasks)**: vinculan el trabajo de implementación con los criterios de aceptación.
- **Planes (plans)**: indican archivos, cambios, comprobaciones y prompts de código del tamaño de una sesión.
- **Grupos (groups)** organizan funcionalidades relacionadas; los **hitos (milestones)** fijan el orden de entrega; las **etiquetas (tags)** clasifican el trabajo.
- **Las aprobaciones** quedan ligadas al contenido exacto. Un cambio puede exigir una nueva aprobación.
- **Terminar** requiere resultados de comprobación registrados y una verificación contra la Definition of Done.

Cada funcionalidad avanza por separado. Specwright escribe las especificaciones y los planes;
tu agente de programación implementa y ejecuta las comprobaciones. Publicar en un gestor de incidencias es opcional
y exige una petición explícita, una simulación previa y una nueva confirmación.

### `sw-start` — preparar y retomar

Crea el espacio de trabajo, lee el estado guardado y encamina cada petición. Sirve para definir el stack,
organizar proyectos e hitos o retomar una funcionalidad concreta. `continue` avanza el ámbito actual;
`resume REF:FEAT-004` apunta a ese elemento.

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="Retomar una funcionalidad concreta desde su estado guardado" width="920" />
</p>

### `sw-craft` — definir el trabajo

Importa material de origen, analiza el comportamiento existente, aclara el propósito y divide el alcance en funcionalidades.
Redacta criterios de aceptación, reglas, diagramas y tareas, y después recoge tu aprobación.
Las preguntas sin respuesta quedan visibles; la revisión completa añade revisores independientes.

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="Analizar el comportamiento actual de los reembolsos antes de especificar cambios" width="920" />
</p>

### `sw-forge` — planificar y verificar

Convierte las funcionalidades aprobadas y las tareas confirmadas en planes a nivel de archivo y prompts `SESSION-n.md`.
Registra el progreso de la implementación y verifica las pruebas de finalización.
Pide `plan FEAT-001` y, tras las sesiones de código, `verify FEAT-001`.

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="Confirmar el stack y generar un plan de implementación con prompts de sesión" width="920" />
</p>

### `sw-ship` — publicar en un gestor de incidencias

Publica funcionalidades y tareas aprobadas en Jira, GitHub o GitLab cuando lo pidas.
Elige funcionalidades, tareas o ambas, revisa los cambios propuestos y confirma la publicación.

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="Revisar y confirmar la simulación de una publicación" width="920" />
</p>

### `sw-view` — explorar y decidir

Escribe `open the console` para abrir una interfaz web local en `http://127.0.0.1:4173`.
Explora el trabajo, las dependencias y la trazabilidad; responde preguntas, aprueba funcionalidades y confirma tareas.
Las acciones siguen las mismas reglas de validación que los scripts del agente, y los datos se actualizan mientras los agentes trabajan.

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="Iniciar la consola local con los datos actuales del espacio de trabajo" width="920" />
</p>

### `sw-proof` — generar pruebas manuales

Ejecuta `/sw-proof FEAT-001` o `/sw-proof refunds` para generar casos de prueba manuales a partir de las funcionalidades aprobadas.
La salida es CSV o JSON, y la consola muestra la cobertura de criterios y las lagunas. Esta skill solo se ejecuta si la pides.

### `sw-explain` — explicar cualquier elemento

Ejecuta `/sw-explain FEAT-001` para obtener respuestas de solo lectura sobre qué, por qué y qué pasaría si de cualquier elemento: estado, siguiente paso, qué ayuda y qué falta.

## Espacio de trabajo generado

Las especificaciones viven en el directorio `.specwright/` de tu proyecto:

```text
your-repo/.specwright/
├── INDEX.md                         # Tablero de trabajo y próximos pasos
├── inputs/
│   ├── sources/                     # Material importado
│   ├── assets/
│   └── snapshots/
├── analysis/
│   ├── material/MAP.md              # Mapa de fuentes
│   └── ideas/                       # Resúmenes de ideas
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Especificación, tareas y pruebas de finalización
│   ├── FEAT-001.card.md             # Resumen de la funcionalidad
│   ├── plans/
│   │   ├── FEAT-001.plan.md
│   │   └── prompts/
│   │       ├── _order.md
│   │       └── SESSION-1.md
│   ├── review/                      # Registros de revisión
│   └── diagrams/                    # Diagramas SVG
├── records/
│   ├── questions/
│   ├── decisions/
│   └── changes/
└── .metadata/
    ├── READ-FIRST.md                # Contexto para la siguiente sesión del agente
    ├── generated/                   # Grafos, datos e informes regenerados; ignorado
    └── run/                         # Archivos temporales de ejecución; ignorado
```

Cada carpeta incluye un tablero `INDEX.md` generado. En un espacio de trabajo con varios proyectos, cada uno
tiene su propio árbol en `.specwright/projects/<SCOPE>/`. Las referencias entre proyectos, como
`API:FEAT-003`, registran dependencias de construcción o contratos compartidos.

## Ajustes

Pídelo en lenguaje natural: `make the process light`, `lock the stack` o `keep the spec local`.
Los ajustes de gobernanza también se cambian con `workspace.py governance set <key> <value>`:

- `depth`: `light` (un crítico revisa cada funcionalidad) o `full` (constructor, tester y los enfoques y perfiles que necesite cada funcionalidad).
- `signoff`: aprobación nominal `optional` o `required`.
- `flow`: traspasos `auto`, `guided` o `step`.
- `session`: prompts de código `small`, `medium` o `large`.
- `parallel`: `auto`, `on` u `off`.

Los puntos de control de las especificaciones tienen su propio comando: `checkpoint.py mode --set push|commit|off` (por defecto `push`).

## Estructura del proyecto

```text
specwright/
├── skills/
│   ├── _shared/                     # Runtime Python y referencias compartidos
│   ├── sw-start/
│   ├── sw-craft/
│   ├── sw-forge/
│   ├── sw-ship/
│   ├── sw-view/
│   ├── sw-proof/
│   └── sw-explain/
├── commands/                        # Envoltorios de comandos con barra
├── console/                         # Código fuente de la consola en Svelte
├── templates/                       # Plantillas de documentos
├── hooks/                           # Hooks de agentes
├── docs/                            # Guías e ilustraciones SVG
├── extras/                          # Recursos adicionales que no se distribuyen
├── tests/                           # Pruebas de la biblioteca de skills
├── workshop/
│   ├── tools/                       # Validación, empaquetado y mantenimiento
│   ├── tests/                       # Pruebas de runtime y de extremo a extremo
│   ├── fixtures/
│   └── evals/
├── install.sh
├── install.ps1
└── Makefile
```

Cada skill distribuida incluye una copia generada de `skills/_shared/`, así que puede funcionar por sí sola.

```sh
make lint        # Formato, Ruff y validación del repositorio
make test        # Pruebas del runtime y de la biblioteca de skills
make console     # Comprobación de tipos y pruebas de la consola (las de Node 24 se ejecutan en Docker)
```

## Más información

[Instalación](docs/install.md) · [Seguridad](docs/security.md) ·
[Convenciones](docs/conventions.md) · [Fuentes](docs/sources.md) ·
[Glosario](docs/glossary.md)

Licencia MIT. Consulta [LICENSE](LICENSE) y [NOTICE](NOTICE).
