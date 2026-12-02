# Remote capabilities

Skills name remote tools by capability, not by product. Before the first call, say which session
tool provides the capability. Never improvise credentials and never print a token.

| Capability | Meaning | Used by | When absent |
| --- | --- | --- | --- |
| `tracker-read` | Read one issue of the project's tracker (Jira, GitHub, GitLab): fields, body, update time, links. | sw-craft, sw-ship | Ask for pasted issue data; mark unread fields UNKNOWN. |
| `tracker-search` | Search issues (JQL, labels, the `specwright:` marker), only when a read is not enough. | sw-craft, sw-ship | Ask for a pasted list. |
| `wiki-read` | Read a Confluence page or page tree. | sw-craft | Ask for an export; mark unread fields UNKNOWN. |
| `tracker-write` | Execute a confirmed publish or status plan. | sw-ship only | Stop after the dry-run; write nothing. |

## Who provides them

| Tracker | Session tool | CLI (GitHub and GitLab only) |
| --- | --- | --- |
| Jira | a Jira MCP server | none: no Jira reader or writer ships in an installed skill |
| GitHub | the GitHub MCP server (issues, sub-issues; the `projects` toolset for status) | `gh`, logged in: `gh issue view N --json title,body,labels,updatedAt`; writes only through `tracker_apply.py` and `status_sync.py` |
| GitLab | the GitLab MCP server (`work_items` toolset) | `glab`, logged in: `glab issue view N --output json`; writes only through `tracker_apply.py` and `status_sync.py` |

A Specwright source checkout holds a reference Jira REST adapter; it is an integration seam, not
part of an installed skill. A CLI uses its own login: never read, print or store its token. When
nothing supplies `tracker-read`, ask for pasted issue data. When nothing supplies `tracker-write`,
nothing can be written: stop after the dry-run (`_shared/references/tracker.md`).

## Wiki fallback

sw-craft ships a read-only wiki puller (its `wiki_pull` script). It needs `SPECWRIGHT_WIKI_SITE`,
`SPECWRIGHT_WIKI_EMAIL` and `SPECWRIGHT_WIKI_TOKEN`; check that they are set (names only, never the
values). Exit 4 means the pull is incomplete: never import it as whole. If they are unset, ask for an
export instead.
