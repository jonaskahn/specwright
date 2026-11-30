---
name: sw-forge
description: Detects the current state of accepted work, then asks before planning: one task, one feature (story), or every feature and task of an epic. Writes detailed implementation plans and session-sized prompts (small features packed into one, big tasks flagged for splitting) from accepted stories and tasks. Use when planning FEAT-001, generating task order or prompts, or recording task progress and evidence. With no feature named, shows a scope menu instead of planning everything. Do NOT use for stories or task definitions (use sw-craft), publishing (use sw-ship), or writing code.
---

Load and follow the Specwright skill at `${CLAUDE_PLUGIN_ROOT}/skills/sw-forge/SKILL.md`. Treat this invocation as `/sw-forge` and keep all runtime references anchored to that skill directory.
