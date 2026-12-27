---
feat: FEAT-NNN
type: plan
status: draft
tasks: [TASK-NNN-1]
covers: all
tasks_hash:    # written by tasks.py --mark-ready
assets: []
---

<!-- A later session plan (FEAT-NNN--session-N.plan.md) keeps only the front matter and its
     task sections: the header below lives once, in the feature's first plan. -->

## Context

Approach: <two to four lines: how the feature is built, in terms of the code's shape>
Read first: <path:line — what to copy or reuse> · <at most five anchors>
Commands: test `<from stack.py show>` · gate `make check`
Shared shapes: <signatures or types more than one task uses, or None>
Rules: <BR and NFR IDs that constrain the code; the prompt pulls their text>

## Contract

<Only when another feature names this one in `needs_contract`: the endpoints, messages and shapes it calls, exactly as this plan builds them (path, method, fields and types, errors). It is fixed once the plan is ready; a change goes through a DEC. Delete this section otherwise.>

## Feature DoD

- <what is true when every task is done: criteria proven, gate green, nothing else changed>
- Design review: <design skill> compares the running screens with the mockups and DESIGN.md; every difference is fixed, or kept with a reason

<Design review only when the feature has screens and the owner named a design skill (the plan check prints the line); `Design review: None — <why no task changes a screen>` when this work leaves them alone. Delete the line otherwise.>

## Design docs

<UI features with design documents only: each confirmed design file and the task that builds from it, or None with a reason. No task draws or changes one. Delete this section otherwise.>

## Verify

Format: `<format check from stack.py show>`
Lint: `<lint command>`
Test: `<test command>`
Coverage: `<coverage command>` · floor <the project floor>%
Gate: `make check`
E2E: `make e2e`
Map: `skeleton.py map-check --dir .` · changes the row of <shared part>

<Every line from the locked stack and the foundation; `None — <reason>` for a check the project does not have (never the Gate). E2E only when the foundation chose end-to-end tests: then each acceptance criterion that is a user or API flow gets an e2e test in a task's Tests line; delete the E2E line when the project has none. Map only when `docs/architecture.md` has the table What a change reaches; `Map: None — <why it changes no shared part>` when this feature touches none of its parts. A task is done with its Format, Lint and Test at exit 0; the feature is done after `forge.py verify` reports every check at exit 0 and every Feature DoD line met.>

## Open Dev questions

<None, or Q records (`--stage dev`) that must be answered before the tasks they block.>

### TASK-NNN-1 — [<layer>] <the task's title, copied>

Files: <path from the repository root> (new|changed) · …
Change: <what changes and its shape: signature, type, field>
Tests: <AC IDs the task meets> · <Done when values, if any> · <one edge> · <one negative>
