# RTM contract

The traceability matrix, `.metadata/rtm.md`, is tracked truth: `rebuild` adds its rows from the
spec, but the cells set by hand-run commands live only there. Never edit it by hand. It has one
owner per column; the trace capability owns rows. Enforced in kitlib/rtm.py.

## RTM columns

| Column | Owner |
| --- | --- |
| BO | sw-craft |
| BR/NFR | sw-craft |
| Feature draft | sw-craft |
| Tracker | sw-ship |
| Tracker status | sw-ship |
| Sign-off | sw-craft |
| Drift | sw-ship |
| Test ref | sw-forge |

`_shared/scripts/trace.py set <id> --column <name> --as <skill>` refuses a column the skill does
not own (exit 4). The trace capability creates rows (`rebuild`). Every other skill updates only
its own columns through it.

## Registry columns

The ID registry holds external keys: `Kind`, `Tracker key`, `Confluence id`, `Label`,
`Entity property`, `Last published draft hash`, `Last snapshot`, `State`, and for
reserved items that have no file yet `Title`, `Aliases` (legacy IDs, `|` separated) and
`Source ref` (the remote page or tracker key an imported snapshot came from).
`Tracker key` and `Confluence id` mean "published as"; an import never writes them.

| Writer | May set |
| --- | --- |
| trace capability | Kind |
| sw-craft | Kind, State, Title, Aliases, Last snapshot, Source ref |
| sw-ship | Tracker key, Confluence id, Label, Entity property, Last published draft hash, Last snapshot, State |

## Qualified references

Use `SCOPE:FEAT-NNN` across projects. The matrix resolves against the selected scope; an
unqualified reference to another scope reads as an orphan.
