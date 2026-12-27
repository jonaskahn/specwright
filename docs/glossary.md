# Glossary

| Term | Meaning |
|---|---|
| Business objective | `BO-NNN`. The outcome a feature exists for. A BO has many features; a feature serves one or more BOs, named in its own `bo:`. |
| Group | What a feature belongs to: a free-text label for features that are worked together. It is the folder `work/<group>/` and a line under `groups:` in `project.yaml`; the list is the order in which features are written. The foundation group and the group `technical` never hold another group's features, accepts or tasks; they hold business plans only. |
| Milestone | When a feature is delivered: `milestone: m1` in its feature front matter, the order in `milestones:` in `project.yaml` (goal, optional due date). The earliest milestone with a feature not yet done or settled is recommended first; it never blocks a later one, and the preview offered when a milestone is done is not a gate. |
| Tag | A free label on a feature, a word (`beta`) or `key:value` (`area:billing`), in its feature's `tags:`. Never changes the order of work; travels to the tracker as a label. |
| Identity | Who a person is to the kit: `~/.specwright/identity.json` on their own machine (username and display name, never an email), set with `identity.py set`. Named on every history line and sign-off beside the agent that typed it (`via`). A repository whose own git identity differs is named that way. |
| History log | `<file>.history.jsonl` beside every idea brief, feature, tasks file, plan and record: one line per change (who, via which agent, what, when, hashes before and after). Written by the kit, merged by git with `merge=union`, shown in the console on the item. In `agents` git keeps this history instead, while checkpoints are on. |
| Touched | A feature with a started task (`in-progress`, `done`, `blocked`), or whose feature is `in-development`, `done` or `shipped`. Changes to it go through a nested CR. |
| Change request | `CR-NNN`, opened by `record.py change`; the feature keeps its FEAT ID. Untouched feature: `subtype: in-place`, then the feature, tasks and plans are updated top down and accepted again. Touched features, or several at once: one nested CR in `work/<group>/FEAT-NNN/changes/CR-NNN/` of the first (Delta, tasks and its own plan), listing every feature in `affects`; each feature's text takes the change when it is built, or at the accept when nobody started it. A change never sets a group's round back. |
| Skeleton | The thinnest running version of one app, with no business logic: layout, navigation between the screens of its screen map, shared states, API client and error format, health endpoint or command structure. One feature per app (`kind: skeleton`, `app: <layer>`) in the group `foundation` beside FEAT-000, reserved with it at setup (FEAT-001, FEAT-002 …); built before the business features. |
| Screen map | `work/foundation/FEAT-NNN/screen-map.md`: every screen a UI app's features need, its route, where it is reached from, its milestone and whether it needs a signed-in user. Accepted with the skeleton feature. |
| Material profile | `.metadata/material/profile.json`: what batch intake learned about a project's material, so every later import starts from it: categories (the project's own), rules (folder, extension and name words → category, topic, tags, each with how often it was right), topics, glossary, named things, source trust, conflict hints, gaps, and each batch's novelty and rule accuracy. |
| Material map | `analysis/material/MAP.md`, rebuilt from the profile: the picture of the material Discover starts from. Never requirements. |
| Learning, filing | The two modes of batch intake: learning reads every file; filing lets confident rules file what they know and reads only the rest. |
| Feature | `FEAT-NNN`. Its specification is `FEAT-NNN.feature.md`. It lands as a Jira `Story`, a GitHub issue of type Feature or a GitLab issue (`tracker.md`). |
| Acceptance criterion | `AC-<feature number>-<n>`. A Given/When/Then observable criterion inside a FEAT. |
| Task | `TASK-<feature number>-<n>`. An agent-executable unit in the `## Tasks` section of `work/<group>/FEAT-NNN/FEAT-NNN.feature.md`. |
| Round, wave | A group's round is a summary, never a gate: `empty` (no feature), `features` (a feature is still open), `tasks` (every feature accepted; some tasks not confirmed) or `done`. A feature's tasks are written with it and confirmed by its accept; tasks changed after an accept are confirmed on their own. A wave is display and recommendation order only, never a gate: the first wave depends on nothing in the group, the second on the first (`depends_on` on a feature, `Depends on:` on a task). Each item starts once the items it depends on are settled. |
| Board | The generated `INDEX.md` of a folder: six header lines (path, Up, Holds, Owner, State, Next) and one row per child. Never edited. `fusion` only; in `agents` a command answers instead. |
| Plan | `work/<group>/FEAT-NNN/plans/*.plan.md`. Covers a whole feature, one task or a set of tasks (`covers:`). |
| Spec root | The `.specwright/` folder of a repository; every spec path is relative to it. |
| Program | Several projects sharing one spec root, with `projects/<SCOPE>/project.yaml` per project. |
| Knowledge graph | The derived, git-ignored map under `.metadata/generated/graph/` that links every item with provenance. |
| Alias | Another name an item goes by: a legacy ID, a remote page ID, a tracker key, a former title. `graph.py show <alias>` finds the record. |
| Master index | `.metadata/generated/index.tsv` and, in `fusion`, `INDEX.md`: one generated row per artifact (name, aliases, origin, status, parent, links). Never edited by hand. |
| Crosswalk | `.metadata/generated/CROSSWALK.tsv`: every legacy or external item mapped to its internal key, with unmatched items listed on both sides. |
| Baseline | An existing set of capabilities the business already runs under its own IDs, imported as a legacy register and shaped into features. |
| Batch | One bulk import. Its manifest (`inputs/sources/imports/<batch>/manifest.json`) records expected and received counts and a status per item. |
| Candidate | A claim a worker extracted from a snapshot, with a citation. It is unverified until `candidates.py check` passes and a person reviews it. |
| Citation | `SRC-0001:L12-L14#a1b2`: lines of a saved snapshot plus a hash of the quoted text, checked by `cite.py verify`. |
| Amendment | `AMD-NNN`. A tracked wording change an answered question implies; it blocks the review gate until applied or rejected. |
| Provenance amendment | An attributed correction of a snapshot's source, version or URL, recorded beside the snapshot, which stays untouched. |
| Station | Where an item sits: `shape`, `spec`, `review`, `tasks`, `plan`, `publish`, or `inactive` (withdrawn or superseded). Publish is entered only on an explicit request. |
| Condition | The state inside a station: `not-started`, `in-progress`, `blocked`, `complete` or `unknown`. |
| Chip | A feature's illustration status: `needs illustration`, `no illustration`, `illustrated` or `check illustration`. |
| Visual reference | A mockup, Figma link, screenshot or diagram (asset kinds figma, mockup, image, diagram, or a drawing in `diagrams/`) that shows what to build. The feature lists it in `assets:` and UI/UX; UI tasks cite it in `Visuals:`. |
| Design review | One line of the Feature DoD when a feature has screens and the owner named a design skill: that skill compares the running screens with the mockups and DESIGN.md, and the owner picks what changes. Its record is `design/review.json`. |
| Layer | The delivery area of a task, written as a title prefix: backend, frontend, mobile, devops, data, qa, design or docs. One layer per task. |
| Scope root | One project's folder: the spec root when flat, `projects/<SCOPE>/` in a program. |
| Checkpoint | The git commit, and push when a remote is set up, that ends every skill command that changed the spec. Mode `checkpoint: push` (default), `commit` or `off`. |
| Active approval | An accept line or formal sign-off whose hash still matches the current feature. A content change makes it stale. |
| Lead, worker | In a parallel batch the lead guards the writes and saves shared state; a worker is a sub-agent that writes one item's files. |
| TRANSITION token | `TRANSITION <SCOPE>:FEAT-NNN <action> <digest>`. sw-start previews it; the agent passes permitted local transitions under the selected flow. It is never approval. |
| PUBLISH token | `PUBLISH <SCOPE>:FEAT-NNN <short-hash>`, bound to one displayed publish plan. |
