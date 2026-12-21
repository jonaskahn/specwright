---
name: sw-explain
description: Explains a question about a feature, criterion, task, rule, question, decision or group from what the workspace already holds: what the person is asking, where the item stands, what to do next and which skill does it, which feature records, decisions, sources, design, conventions, code and scripts help, what a change would reach, and what is still missing. Read-only. Use when someone asks what, why, how or what if about an item ("explain FEAT-004", "why does the refund window matter", "what if we allow 30 days?"), or when sw-start gets such a question. Do NOT use for writing or changing a feature (use sw-craft), implementation plans or task status (use sw-forge), the board or dashboard (use sw-view), or publishing (use sw-ship).
---

# sw-explain

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

Answer a question about one item from what the kit already holds. Not a station: it never
advances an item, decides nothing and writes nothing. Both audiences (`fusion`, `agents`).

Read first, once per session: `_shared/references/kernel.md` only; the agent here writes no
artifact. Every other file only when a step or a table below names it.

## Writes

Nothing in the spec, the records or the tracker. `explain.py` may rebuild the derived graph
under `.metadata/generated/` when it is stale. No file is saved for the answer.

## Steps

1. `sh _shared/scripts/runtime.sh check`. No workspace → hand back to sw-start.
2. Find the item. The question names an ID, alias, Tracker key or title → use it. Only plain
   words → `scripts/explain.py search <words> --cwd <project>`. Several candidates (exit 3)
   → list them and ask which one; never pick.
3. `scripts/explain.py pack <ref> --cwd <project> --format json`. One pack: the item, its
   features, state, next steps with their owner skill, what helps, impact, gaps.
4. Read more only for what the question needs: `_shared/scripts/graph.py context <ref>
   --with-text --budget 4000` for the feature's own text, `_shared/scripts/recap.py task
   TASK-NNN-N` for one task (not in `agents`), code pointers with
   `../sw-craft/scripts/analyze.py area <keyword> --cwd <project>` when sw-craft is installed
   and a code root is registered. Open a file only to quote it.
5. Answer in the six parts of `references/answer.md`, in the person's language.

## Stop when

No workspace; the name fits several items or none (ask, with the candidates); the question
asks for a write (say which skill and command does it, then stop: the person chooses).

## Finish

The answer is the reply. Return to the person; never start another skill by itself. When the
person asks to go on, the skill the answer named takes over (or sw-start, for "continue").

## Load only when

| Need | File |
| --- | --- |
| The six parts, what each holds, wording rules | references/answer.md |
| A query the pack does not cover | _shared/references/query-cookbook.md |
| Node and edge names in the pack | _shared/references/graph-model.md |
| Stopping for a person | _shared/references/stop-and-ask.md |
| A script errors | scripts/explain.py --help |
