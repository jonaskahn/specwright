# Stack advisor

Most owners are not technical. Never ask them to pick a language or a framework first. Ask
about the app, then propose complete stacks they can understand and compare. `stack.yaml` keeps
the answers and options under `advisor` (`kitlib/stack_advisor.py`).

## When

- **sw-start**, for a project with no build files to read (`stack.advise` is true): offer it
  once. The owner may answer now or say "decide later" (`stack.py advise defer`).
- **sw-forge**, before the first plan of a feature that writes code: `forge.py scope` returns
  `gate: stack` while the stack is not locked. A deferred or open decision runs the advisor now;
  show a proposed stack and lock it on yes. Documentation-only features (`code: false`) never
  wait. No "not now" here: a plan names the stack's commands.
- A project with build files uses `stack.py detect --write` instead. The advisor covers what
  cannot be read from code.

## 1. Understand the app

`stack.py advise questions` lists the questions in plain words, with the choices to offer:
who uses it, where (browser, phone, computer), offline, how many at once, what it keeps, how
people sign in, other services, live updates, monthly budget, who builds and looks after it,
company rules, and when a first version is needed. `users`, `devices`, `data` and `people` are
required.

- Ask in two rounds or fewer, with the choices as tappable options (limits: `stop-and-ask.md`).
- Skip a question an earlier answer settles ("only me" settles sign-in and scale).
- When an answer is vague, ask one follow-up in everyday words. Never use a tech term in a
  question. If the owner uses one, accept it as an answer.
- Save each round: `stack.py advise answer users="our customers" devices="web, phone" ...`.

## 2. Propose two or three stacks

Research first: check current stable versions and any recent change (pricing, end of
support) on the official pages. A version from memory is not enough.

Each option is a complete stack with:

| Field | What |
| --- | --- |
| `id`, `name` | `A`, `B`, `C`; a short name in plain words ("One web app, phone-friendly") |
| `summary` | two sentences a non-technical owner understands |
| `layers` | per layer: `language`, `version`, `framework`, `framework_version`, `with` (the libraries that shape the code, `prisma 6`), `build`, `test` (one app with one framework is one layer) |
| `hosting` | where it runs and the rough monthly cost for the stated scale |
| `good_for` | what this choice does well, tied to the answers |
| `tradeoffs` | `cost`, `speed` (to a first version), `hiring` (finding people), `hosting`, `lock_in`, `risk`: one plain sentence each |
| `why` | why it fits this owner, naming their answers |
| `sources` | the pages that confirm the versions |

Make the options differ in a way the owner can feel (fastest to launch, lowest running cost,
easiest to hire for), not three spellings of one stack. Prefer one app over several when the
answers allow it. Treat the company rules answer as a hard limit.

Save: `stack.py advise options --file options.json` (refused unless the required answers exist
and every field, tradeoff and source is filled). Show the options side by side. Recommend one
with one sentence why, and ask the owner to pick.

## 3. Choose and lock

`stack.py advise choose B` makes that option the proposed profile and records why in
`history`. Then show `stack.py lock` and, on the owner's fresh yes, run
`stack.py lock --confirm <hash>`. A later change works like any locked stack: a change with
`--reason` unlocks it; it locks again on yes.
