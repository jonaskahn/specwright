---
name: sw-proof
description: Writes manual test cases for testers and QA from accepted features, one file per feature, covering every acceptance criterion, rule boundary, edge case and UI state, handed off as the CSV or JSON the project locked. Optional. Use only when the user explicitly names sw-proof or /sw-proof; never start it from another request, a hand-off or a station. Do NOT use for features or acceptance criteria (use sw-craft), implementation plans, code tests or the Verify gate (use sw-forge), or publishing (use sw-ship).
---

Load and follow the Specwright skill at `${CLAUDE_PLUGIN_ROOT}/skills/sw-proof/SKILL.md`. Treat this invocation as `/sw-proof` and keep all runtime references anchored to that skill directory.
