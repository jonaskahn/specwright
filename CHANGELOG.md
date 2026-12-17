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
