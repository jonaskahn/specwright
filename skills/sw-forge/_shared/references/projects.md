# Several projects

One spec root can hold one project or a program of several (`sw-start/references/layouts.md`).
One project is the default. A program is for apps that are built, released or tracked apart:
`platform/` with `mobile/`, `frontend/` and `backend/`, each its own project with its own code,
groups, features, plans and tracker.

## Setting it up

- **Several apps in one folder.** `start.py` lists them in `surface.apps` from folder names and
  build files alone (nothing is opened), and intake asks once: one project for all (each app a
  code root), or one project per app. One project stays the default. For one project per app,
  run `workspace.py init --mode program --scope MOB --name Mobile --code mobile` once per app,
  with the codes the person confirmed. The spec root stays at the parent: `platform/.specwright/`.
- **A one-project workspace that needs a second project.** `workspace.py program` shows the
  move, `workspace.py program --apply` makes it: the project's folders move to
  `projects/<SCOPE>/` and every ID stays (`REF:FEAT-001`), so no link, registry row or tracker
  key changes. Then add the new project with `init --mode program`. A feature never
  moves between projects; withdraw it and shape it again in the other one.

## A feature belongs to one project

Shape splits work that touches several apps into one feature per project, under the same
group name: "Login" becomes `API:FEAT-003`, `MOB:FEAT-002` and `WEB:FEAT-004`, each in
a group `login`. Each has one owner, one code root, one plan and one tracker project.

- Shape proposes the project of each slice from what it changes (which app's code); the person
  accepts the split as usual. Run `record.py accept-split --scope <S>` once per project. The
  idea brief lives in one project; the others name it with its prefix:
  `--idea API:IDEA-login`. Its Purpose agreement and open questions are checked there.
- IDs are per project: `MOB:FEAT-001` and `API:FEAT-001` are different features. Inside its own
  project an ID needs no prefix; anywhere else it always has one.

## Waiting for another feature

A feature names what it needs in its front matter, with the prefix for another project:

| Field | Waits until | Use when |
| --- | --- | --- |
| `depends_on: [API:FEAT-003]` | that feature is done or settled (every task done or blocked, at least one done) | this feature needs it working: data it writes, a flow it finishes |
| `needs_contract: [API:FEAT-003]` | that feature's plan is ready with a `## Contract` section | this feature only calls it; both can be built at the same time |

- **The contract** is the provider's: sw-forge writes a `## Contract` section in the plan of any
  feature another one `needs_contract` (the plan check refuses it otherwise): endpoints,
  messages, fields and types, errors. It is fixed once the plan is ready. A change is a DEC, and
  the features built against it are told. The dependent feature's prompts carry the text
  word for word, so its builder calls exactly that and never reads the other code.
- **Who waits.** Tasks are written from the feature alone, so neither kind holds tasks back
  across projects. Plans wait: `chain.py gate plans --feat` and `forge.py scope` name each
  dependency that is not met yet. Inside one run (`batch.py`) both kinds order the items.
- **Checks.** Lint L-050 reports a dependency on an unknown project, on a feature with no
  feature, and a cycle through any project. Group order is compared inside one project only.

## Agent files per project

Each project's foundation lands in its own folder: `AGENTS.md`, `DESIGN.md`,
`docs/conventions/`, `docs/design/`, `docs/architecture.md`, the Makefile, CI and hooks are the
project's, and its `AGENTS.md` is complete on its own. The parent folder gets one `AGENTS.md`
and a shared `docs/` for the big picture. That `AGENTS.md` is the index of the projects: their
folders, what each is built with, which file to read for which change, and in which order a
contract between them changes. It repeats no rule of a project (`foundation.md`, Several projects). It is written as
`foundation/program/AGENTS.md` beside each project's feature (`kitlib/program.py`), with the
shared big-picture documents in `foundation/program/docs/` (the same set as for separate
apps). Each project's foundation adds or refreshes its own line; an existing map or document is
merged, never replaced. A project folder may be a git submodule. A project needs its own code folder before
its foundation is drafted.

## The console

In a program the sidebar lists every project with its groups in its own work order, and the
group names the projects share. Work shows one group across projects as lanes by wave, one lane
per project. A feature that still waits says so on its card ("API:FEAT-003 · needs contract").
The feature page lists both kinds with "built first" or "contract only" and whether each is met,
and names the same slice in the other projects. Every ID opens the other project's item. An ID
needs no prefix inside its own project and always carries it anywhere else.
