# Changelog

## Unreleased

### Review
- Persona reviewers: `persona:<role>`, taken only from the People of the agreed idea brief.
  `debate.py lenses` lists them. At most two, and they do not count against the three lenses;
  both caps are enforced by the scripts.
- One reply on a rebuttal: the Findings table has a Reply column. When the author rebuts a
  blocker or major, the reviewer answers once: `withdrawn`, or `holds` with evidence.
  `debate.py rebuttals` lists the ones still waiting, `check` fails until they are answered,
  and the pack shows both sides of each finding that holds for the owner to decide. Records
  started before this change keep the old behaviour.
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
