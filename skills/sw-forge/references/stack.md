# Stack lock

`stack.yaml` sits beside `project.yaml` (program: also at the root, inherited; a project layer
replaces the program layer of the same name). Features never name technology. Plans, tasks and
agent prompts must use only the locked stack.

## Commands (`_shared/scripts/stack.py`)
| Do | Command |
| --- | --- |
| Propose from build files | `stack.py detect --write` (pom.xml, build.gradle, package.json, pyproject, go.mod, pubspec.yaml, *.csproj, compose, Dockerfile, *.tf, workflows) |
| Show effective profile | `stack.py show` |
| Change a value | `stack.py set backend.framework_version 3.3 --reason "<why>"` |
| Library rules | `stack.py lib allowed|forbidden|needs_approval <name> --reason "<why>"` |
| Convention | `stack.py convention "<rule>"` |
| Lock | `stack.py lock` (prints hash) → show it → on yes `stack.py lock --confirm <hash>` |
| Check tasks | `stack.py check --feat FEAT-NNN` (finish.py runs it for sw-forge) |

Fields per layer: language, version, framework, framework_version, with, build, test, notes,
evidence. `framework` is the main one; `with` lists the other frameworks and libraries, each with
its own version (`stack.py set frontend.with "tailwind 4, prisma 6"`).
Layers: backend, frontend, mobile, data, devops (code layers); qa, design, docs optional.
Record a layer only for an app the project has. One app with one framework (Next.js, Django,
Rails, Laravel, Flutter, a single web or mobile app) is **one** code layer, even with both
screens and server code. Do not add a second "backend" or "frontend" for it.

## Rules
- A locked profile changes only with `--reason`; the change unlocks it and is logged in
  `history`. Lock again after the user's yes.
- The plan's Context names the commands from `stack.py show`; tasks carry no stack line.
- A task or plan section naming a technology outside the profile, or a forbidden library, is a
  finding; finish.py stops the run on it. A needs-approval library is a stop-and-ask.
- Not locked: `forge.py scope` stops at `gate: stack` before the first plan of a feature that
  writes code. Choose with the stack advisor (`_shared/references/stack-advisor.md`) or lock the
  proposed profile. Documentation-only features do not wait.
