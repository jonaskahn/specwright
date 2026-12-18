---
name: sw-forge
description: Detects the state of accepted work, recommends the next feature (earliest milestone first), suggests how to cut it into plans by size, then writes detailed implementation plans and session-sized prompts from accepted features and confirmed tasks. Plans run in parallel across people and sessions: each claims the tasks it plans and shares the claim at once. Records task progress and evidence, verifies a finished feature and offers to show it running. Use when planning or re-planning FEAT-001, generating task order or prompts, recording task progress, verifying a feature, or previewing it. With no feature named, shows a scope menu instead of planning everything. Do NOT use for features, task definitions or changes to them (use sw-craft), publishing (use sw-ship), or writing code.
---

Load and follow the Specwright skill at `${CLAUDE_PLUGIN_ROOT}/skills/sw-forge/SKILL.md`. Treat this invocation as `/sw-forge` and keep all runtime references anchored to that skill directory.
