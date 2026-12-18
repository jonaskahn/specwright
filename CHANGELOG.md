# Changelog

## 2.0.0

### Breaking
- Sign-off is always optional. The `governance.signoff` setting and `workspace.py init
  --signoff` are gone: the owner accepts a feature in plain words, and a formal sign-off from
  an approver still counts when someone gives one. No project setup asks for approvers.
- Support for workspaces and records from 1.x is dropped. Gone: the separate
  `FEAT-NNN.tasks.md` file, the retired standalone and layered layouts, `_meta/`, the
  vocabulary migration (`migrate.py`, `migrate.sh`), the registry migration, the old skeleton
  group, debate tables without a Reply column, the top-level `jira:` block and other old
  fallbacks. `workspace.py upgrade` only refreshes the generated helper files now. Start 2.0
  work in a new workspace, or finish 1.x work with a 1.x kit first.
- A new logo drawn from the old ring: flat crimson and rose blades around an octagonal opening, in the README and the console.

### Fewer documents before code
- Tasks live in the feature: a `## Tasks` section and `tasks_meta`, both outside the draft
  hash, so writing tasks never stales an accept. `chain.py tasks-stamp` seals them, and
  `review.py accept` confirms fresh tasks with the feature.
- Plans come one session at a time: a big feature plans only its next session
  (`FEAT-NNN--session-N.plan.md`), after the one before is built. The shared header is
  written once, in the first plan.
- A feature needs only Goal and Acceptance criteria; every other section is written only when
  it has content. A brief needs Purpose card, People, Problem, Success, Out of scope and
  Proposed slices (and Mockup map with mockups).
- A question answered in the conversation is one row of a `## Decisions` table in the brief
  or feature. Question and decision records stay for open or waiting questions, Dev
  questions, source conflicts and changes after review.
- One critic reviews each feature, at any depth.
  Lenses and personas only for a real risk. The reviewer replies only to a rebutted blocker.
- Only features and plans are asked for a brief.

### Review
- Persona reviewers: `persona:<role>`, taken only from the People of the agreed idea brief.
  `debate.py lenses` lists them. At most two, and they do not count against the three lenses;
  both caps are enforced by the scripts.
- One reply on a rebuttal: the Findings table has a Reply column. When the author rebuts a
  blocker or major, the reviewer answers once: `withdrawn`, or `holds` with evidence.
  `debate.py rebuttals` lists the ones still waiting, `check` fails until they are answered,
  and the pack shows both sides of each finding that holds for the owner to decide.
- No feature skips review: at light depth one critic reviews each feature, and
  `review.py accept` waits for it unless `--skip-debate "<reason>"` is recorded.

### Console
- Feature page: a Map / Details switch. Map shows the feature on a mind map under its station
  bar: sources, acceptance criteria, tasks, questions, decisions and change requests, plus
  dependencies, diagrams, assets, the tracker issue, manual test cases and code links when it
  has them. Details shows the cards and the Next step box.
- Home: a project map under the station rail, with groups in work order, the group being worked
  on tagged "Working now", and each feature's stage, status and milestone.
- Both maps pan, zoom (pinch or Ctrl + scroll), fit to frame and go full screen, and refit
  whenever the canvas changes size.
- The details drawer and the floating preview close on a click outside them; they stay open
  while the map is dragged, when another file is opened, and while the preview is docked.
