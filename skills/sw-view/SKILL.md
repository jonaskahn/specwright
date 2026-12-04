---
name: sw-view
description: Opens the local read-only console: a home dashboard (what is next, groups, what needs a person), the work board, features, records, and a connected page per group and per feature. Use when opening the console, showing the dashboard or board, browsing work, or checking progress. Never advances an item. Do NOT use for requirements or approval (use sw-craft), implementation plans (use sw-forge), or publishing (use sw-ship).
---

# sw-view

Open a local, read-only web console over `.metadata/generated/data/`. Not a station; never advances an item.

Rules: `_shared/references/kernel.md` (read once per session). Artifacts follow
`_shared/references/agent-style.md`.

## Writes

Only `<spec root>/console/` (git-ignored). Never data files, specs or a tracker.

## Live

The open page updates on its own: it polls the server's `/live` every 2 s, shows each item of
an open run (a batch of features that sw-craft or sw-forge works on) as Working, Check failed or Just updated, and reloads
the data whenever a run settles an item or `forge.py status` records a task. Nothing to run.

## Steps

0. `sh _shared/scripts/runtime.sh check`.
1. `scripts/view.py doctor --cwd <project>` (exit 1 Node missing or console damaged; 4 data stale).
2. Node missing → show `runtime.sh plan node`; install only after a yes in this session.
3. Stale data → name the owning skill and offer its export; sw-view writes no data file.
4. `scripts/view.py prepare --cwd <project>`. Local changes in console/ → ask keep or `--force`.
5. Start `view.py serve --cwd <project>` in the background; give the printed address and how to stop.

## Stop when

Node not approved; console/ has local changes; packed console fails its checksum.

## Finish

Report the address and what each screen reads. Then return to the run (`start.py` `handoff`).

## Load only when

| Need | File |
| --- | --- |
| Screens and their data | references/console.md |
| Data format and owners | _shared/references/data-format.md |
| Runtime consent | _shared/references/runtime.md |
| A step above is unclear or a script errors | references/procedure.md |
