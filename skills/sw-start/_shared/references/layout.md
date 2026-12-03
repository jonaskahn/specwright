# Work layout: layered or compact

A project breaks its work down in one of two ways. `layout:` in `project.yaml` names it; a
manifest without the key is `layered`. Discover, the split, the clarity gate, review, the plan
and publishing work the same in both. What changes is how many layers are confirmed, and where
a feature's tasks and prompts live.

| | `layered` | `compact` |
| --- | --- | --- |
| Chain | epic → story → tasks → plan | feature → plan |
| Fits | several outcomes, many features or teams, required sign-off | a small project, one team, up to about a dozen features |
| Epic | required; written and confirmed before any story | optional group; never written first, never confirmed, never a gate |
| Feature | story accepted, then its tasks written and confirmed | story and tasks written together and accepted together |
| Human stops | split, each epic, each story, each tasks file | split, each feature |
| Plan gate | every tasks file of the feature's epics is confirmed | the feature's own story and tasks |
| Tasks file | `tasks/FEAT-NNN/FEAT-NNN.tasks.md` | `features/FEAT-NNN/FEAT-NNN.tasks.md` |
| Prompts | `tasks/FEAT-NNN/prompts/` | `plans/FEAT-NNN/prompts/` |
| Folders not used | none | `epics/`, `tasks/` |

A compact feature stands alone: its story carries the purpose, context and scope it needs, and
its tasks sit beside it. Read `features/FEAT-NNN/` for the whole feature and
`plans/FEAT-NNN/` for how to build it. Story, tasks and plan keep their formats, IDs and
statuses in both layouts.

## Stations in the compact layout

| Station | Do |
| --- | --- |
| Shape | `record.py accept-split --idea IDEA-<slug> --item '<Title>'`, no `--epic` and no `--new-epic`. The foundation split reserves FEAT-000 only. No epics layer follows. |
| Spec | One worker per feature writes the story, stamps it (`spec_hash.py --stamp`), then writes the tasks beside it with that hash as `spec_hash`. After any story edit: stamp again, update the tasks and their `spec_hash`. |
| Review | Show purpose, criteria, tasks and the story hash. One yes accepts the feature: `review.py accept` records the story and confirms the fresh tasks with the same `--by`. Stale tasks refuse the accept. `"tasks": "missing"` in its output means the story is accepted and the tasks are still owed. |
| Plan | `chain.py gate plans --feat FEAT-NNN`: the feature's own story and tasks. No sibling holds it. |

`chain.py gate stories` and `gate tasks` always pass. `chain.py confirm FEAT-NNN --tasks`
still confirms tasks written or changed after the accept. A decision (DEC) still flows from
the story to the tasks to the plan.

## Choosing

sw-start asks on a first run and recommends `compact` unless the message names several
outcomes, many features, several teams or formal sign-off. `start.py` reports
`work_layout`: `layout`, `chosen`, `suggested`, `reasons`, `conflicts`.

- `chosen: false` (a workspace older than layouts) and `suggested` differs: offer the switch
  once, with the reasons. Unanswered means no switch.
- `chosen: true`: raise the layout only when the user asks, or names a need the other one
  serves.
- The user may ask for either layout at any time. `suggested` is advice, never a default.

## Switching

A script does all of it. No file content is rewritten by a model.

```sh
../sw-start/scripts/workspace.py layout get                  # layout, advice, conflicts
../sw-start/scripts/workspace.py layout set compact          # dry run: every move, nothing written
../sw-start/scripts/workspace.py layout set compact --apply  # after the owner's yes
```

The script belongs to sw-start; the path above is written from any skill's folder. `--apply`:

1. Moves each tasks file and prompt to its new home. A file already there is never
   overwritten: an identical copy is dropped, a different one is left and reported.
2. Rewrites the paths that name the moved files, in every authored Markdown file. Sources,
   snapshots and generated files are not touched.
3. Sets `layout:` in the manifest.
4. Removes `tasks/` and `epics/` when they are left empty (compact), or creates them
   (layered), and rebuilds the graph and the folder views.

A failure in steps 1–3 undoes the whole switch. Every hash reads the two layouts alike, so no
approval, confirmation or plan link goes stale. Epic files, IDs, statuses and records are
never moved or edited. A file is always read where it lies, so a half-done switch hides no
work. Finish with `finish.py --skill sw-start`.

## After a switch

The script returns `conflicts` and `followups`. `conflicts` are recomputed from the files on
every `start.py` and `layout get`, so a later session sees the same list.

| `kind` | `by` | Do |
| --- | --- | --- |
| `unfinished` | script | Run `layout set <current layout> --apply` again. |
| `duplicate` | agent | Two different files for one item. Tasks: compare them, keep the right content in the layout's home, delete the other, rerun the switch; changed content: `chain.py status`, then confirm what went stale. Prompts (derived, moved as one folder): delete the folder outside the layout's home, rerun the switch, let `finish.py --skill sw-forge` write them again. |
| `link` | agent | A symbolic link was not moved. Replace it with the real file. |
| `no-epic` | agent | Layered only. Propose the epic(s) in sw-craft Shape and ask the owner. Then `record.py accept-split --existing FEAT-NNN --new-epic '<title>'` (or `--epic EPIC-NNN`), set `epic: EPIC-NNN` in each story's front matter, write the epic, `chain.py confirm EPIC-NNN`. |

Settle `by: agent` items before new work in the affected features. Grouping features under an
epic and rewording a story so it stands alone are analysis: propose, ask, then write. Front
matter is outside the hash, so setting `epic:` keeps an accept; a changed story body needs a
new accept.

After a switch to compact, existing epics stay as groups. Check each story that relied on its
epic for outcome or scope, and propose the missing lines for its Context.
