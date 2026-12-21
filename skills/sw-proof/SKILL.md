---
name: sw-proof
description: Writes manual test cases for testers and QA from accepted features, one file per feature, covering every acceptance criterion, rule boundary, edge case and UI state, handed off as the CSV or JSON the project locked. Optional. Use only when the user explicitly names sw-proof or /sw-proof; never start it from another request, a hand-off or a station. Do NOT use for features or acceptance criteria (use sw-craft), implementation plans, code tests or the Verify gate (use sw-forge), or publishing (use sw-ship).
disable-model-invocation: true
---

# sw-proof

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

Manual test cases a tester runs by hand, written from an accepted feature. Optional: it runs only
when the person calls it by name. It never runs a test, never edits a feature, task or plan, and
never advances an item. A project in the `agents` audience refuses it (`_shared/references/audience.md`).

Read first, once per session: `_shared/references/kernel.md` only; this skill finishes no station.
Every other file only when a step or a table below names it.

## Writes

Only `work/<group>/FEAT-NNN/tests/` (`FEAT-NNN.proof.json`, and `FEAT-NNN.proof.csv` when the
format is csv), a combined file per group or project, and `proof:` in `project.yaml`.

## Steps

Recap before you open a file (kernel.md, Data): `_shared/scripts/recap.py feature FEAT-NNN` (or `task TASK-NNN-N`, `group <name>`); details in `_shared/references/capabilities/knowledge.md`. After you write or change a feature or a plan, write its brief in your own words (tasks, records and snapshots need none): `_shared/scripts/recap.py brief <file> --text "…"`.

0. Scope: `/sw-proof FEAT-004` is one feature, `/sw-proof refunds` one group. Nothing named:
   ask which, and offer the groups (`_shared/scripts/chain.py status`).
1. Format: `scripts/proof.py format`. None locked yet: ask once, csv (spreadsheets, TestRail,
   Zephyr, Qase, Xray import) or json (scripts, other tools), then `scripts/proof.py format set
   csv|json`.
2. Basis: `scripts/proof.py scope --feat FEAT-NNN` (or `--group`). Only accepted features are
   covered; a draft only when the person asks (`--draft`), and say the cases may change.
3. Write `FEAT-NNN.proof.json` per feature by `references/case-design.md`: the techniques that
   turn criteria, rules, states and edge cases into cases, and the short wording rules.
   Existing cases: keep their IDs, change only what the feature changed.
4. `scripts/proof.py stamp --feat FEAT-NNN`, then `scripts/proof.py check --feat FEAT-NNN`.
   Fix every finding in the JSON and check again; never weaken a case to pass.
5. `scripts/proof.py render --feat FEAT-NNN` (or `--group`, or `--all`): the hand-off files.

## Stop when

The feature is not accepted and the person did not ask for a draft; the feature has an open
blocking question; a criterion cannot be tested by hand as written (report it for sw-craft,
write no guessed case).

## Finish

`_shared/scripts/checkpoint.py commit --skill sw-proof --subject "<FEAT-NNN> manual tests"`.
Report per feature: cases, criteria covered, what was set aside and why, and the files to hand
to the tester. Return to the person; never hand off to another skill.

## Load only when

| Need | File |
| --- | --- |
| Turning a feature into cases; wording; the JSON shape | references/case-design.md |
| A step above is unclear or a script errors | scripts/proof.py --help |
| Stopping for a person | _shared/references/stop-and-ask.md |
