# Candidate extraction contract

Each worker writes exactly one file, `analysis/candidates/CAND-NNN--<area>.md`, which
`scripts/candidates.py assign` creates for it. Intake claims arrive the same way:
`intake.py record` writes `CAND-NNN--batch-<n>.md` and its assignment rows. The script also
writes `assignment.tsv`, which records which worker reads which snapshot. Do not create, rename
or edit any other file.

## File shape

The skeleton fixes the front matter: `id`, `type: candidates`, `covers` (your snapshots), `count`,
`status`. Set `count` to the number of table rows when you finish. The body has these sections:

- `## Covered`: your snapshots, as listed. Read only those.
- `## Candidates`: one table, columns exactly `# | Kind | Topic | Claim | Citation | Status | Note`.

## Rows

| Column | Rule |
| --- | --- |
| `#` | 1, 2, 3 ... in order, no gaps. The item key is `CAND-NNN.<#>`. |
| Kind | `rule`, `number`, `actor`, `term`, `constraint` or `other`. |
| Topic | A short, stable name for the claim's subject. Conflicts are found by matching topics across workers, so reuse wording. |
| Claim | A summary in at most 40 words. Never paste source text; `cite.py quote` copies exact text. |
| Citation | `SRC-0001:L12-L14#a1b2`, one or more, all from your own snapshots. Get the hash from `cite.py stamp`. |
| Status | `raw`. Only the lead changes it (`accepted`, `rejected`, `merged`). |
| Note | Empty, or the `CAND-NNN.n` a merged claim joined. |

The body stays under 2,500 words. A claim you cannot cite does not go in the table.

## Checks and trust

`scripts/candidates.py check` confirms that every snapshot was assigned once, each worker's
`covers` matches the assignment, every citation resolves with its hash and names only your
snapshots, numbering and `count` agree, and every claim is short. Until it passes, treat every
claim as unverified. A pass proves the citations exist, not that the claim is right: a named
person reviews accepted claims.

Before any question is raised, `scripts/candidates.py conflicts` lists differing claims on the
same topic, with both citations. Raise each consequential one with
`record.py q new --raised-from CAND-001.3 --raised-from CAND-002.1`.
