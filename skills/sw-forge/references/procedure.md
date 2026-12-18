# sw-forge — detailed procedure

Load this file only when a step in SKILL.md is unclear, a script exits with an error, or the
case is an edge case named below. SKILL.md is the default path. This file does not repeat the
rules SKILL.md reads first (`_shared/references/kernel.md` and the others its Read line names).

## Procedure

0. Run `scripts/forge.py scope` first (read-only). Follow `references/scope-gate.md` for the
   gate, the scope menu, the in-flight confirm and the wave recommendation. Do not write until
   the gate is `proceed` and the user has chosen the scope (a named clean scope needs no extra
   confirm). A generic continue never enters forge by itself: sw-start shows the cross-skill
   menu and the user picks.
1. Resolve scope before any write. Refuse a feature that is not accepted (status
   ready-to-publish, published, ready-for-dev, in-development or done); point to sw-craft. The
   approval must also be current (`_shared/references/governance.md`), and the tasks must not
   be stale: run `scripts/tasks.py --feat FEAT-NNN` and stop on its findings.
2. Read the graph context for the feature (`_shared/references/query-cookbook.md`) and only the
   listed feature, rules, diagrams, records and asset files. Open every local mockup, image or
   diagram; carry a Figma or other link as a link, never fetch it.
3. Read the code each task's steps will change, read-only, in the registered code roots. Note
   `path:line` anchors for the Context's `Read first:` line. A file the plan creates needs a
   registered root whose parent folder exists. Never write inside a code root. A claim about
   code needs a file path as evidence, otherwise UNKNOWN.
4. Fill `assets/plan.md` (`references/plan-detail.md`): Context, Feature DoD, Design docs for
   UI work with design documents (`_shared/references/design-docs.md`), Open Dev questions,
   then one task section (Files, Change, Tests) per task in dependency order. Set
   `Status: planned` on each task as its section is written (`scripts/forge.py plan TASK-001-1`,
   or `scripts/forge.py plan --feat FEAT-NNN`).
5. Run the BA contract check `scripts/tasks.py --feat FEAT-NNN`. It confirms coverage, the
   plan's sections, a Files, Change and Tests line in each planned task's section, and a
   `tasks:` front-matter list of every section. Fix findings and rerun. When it passes, run it
   again with `--mark-ready`. That records coverage and stamps the plan's `tasks_hash`; the
   prompts that finish.py writes need it.
6. Change nothing in the feature's tasks except the progress lines forge.py writes (`Status:`,
   `Status by:`, `Evidence:`, `Checks:`, `Blocked because:`); the BA's text is the contract.
   Withdraw a task only with the user's word, as a `~~TASK-001-3~~` tombstone.
7. `_shared/scripts/finish.py --skill sw-forge` regenerates
   `work/<group>/FEAT-NNN/plans/prompts/` from the ready tasks (`references/task-prompts.md`)
   and reports the stack check.
8. Status: `scripts/forge.py status <TASK> <state>` rewrites the task line, then its plan and the
   feature follow (`_shared/references/status-map.md`). The feature is `in-development` once a
   task starts and `done` only when every task is `done` and every AC has evidence. `done`
   without `--evidence` is refused. Never edit their `status:` by hand.

## Several features

Plans run **in parallel**: across people, machines, sessions and sub-agents. Any of them plans
any eligible feature (`ready`) and any **free** task in it (not-started, its dependencies done
or free too). Planning claims the task in `Status by:` and pushes the claim at once; done and
blocked are pushed too (scope-gate.md, Claims and take-over). `forge.py scope` lists
`open_plans` and who holds what (`taken`); a feature whose free tasks are all gone shows who
holds the rest, and a take-over needs that person's yes. A `blocked` task holds nothing. A
feature whose `depends_on` features are not done or settled waits. When nothing is ready
(`nothing_ready`), say who builds what and what waits, then stop: no plan, no code. When a
group or the whole scope is selected, plan the recommended feature (`suggestion`); sub-agents
may take the other ready ones, one feature each. A dependent feature's plan reuses the
`Shared shapes:` its prerequisite's plan defined.

## After the batch

Report one line per feature: its station and condition, the tasks it marked planned and the
code roots the plan targets. Then run `_shared/scripts/handoff.py next --done sw-forge` and act
on it (`_shared/references/handoff.md`). Planning is the last local station: the answer is
`done`, and the deliverables are the plan, the prompts and the statuses, not code.

## Consumer check

Dev: can each task start from its section alone, with the files, the change, the test, the
command and the order clear? QA: can `Test:` become a test with a concrete input and expected
result? Record each "no" as an open Dev question, not a guess.

## Stop and ask

Stop on an unreviewed or stale feature, a planned task with no plan section, or a plan/feature
conflict. Questions follow `_shared/references/stop-and-ask.md`. Never invent a business rule
or a file path to fill a gap. Record a gap only a developer can settle with
`record.py q new --stage dev --why "<what is unknown>" --affects <FEAT-NNN or TASK-NNN-n>`,
with the options you see (`--option`) and, when one is clearly safer, `--default <letter> --default-why
"…"` so the console's answer form can offer it, and list it under "Open Dev questions". `forge.py plan` refuses a task while a blocking question names it
or its feature. Answer with `record.py q answer ... --no-change FEAT-NNN`, or `--amend` when
the feature's wording must change (that needs fresh approval). The answer is written into the
plan's "Open Dev questions"; it never edits the approved feature.

## Gotchas

- A changed feature makes tasks stale; the hash check reports it. Ask sw-craft to regenerate.
- A task without `Status:` reads as not-started; that is compatible, not an error.
- The plan never writes code and never runs the test command; it states it.
- Ready means covered, not approved; done means proven, and needs `Evidence:`.
- A task in `new:` mode names a new file under an existing registered-root parent;
  the coder creates the file, the plan does not.
