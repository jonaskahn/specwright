---
name: sw-ship
description: Publishes accepted features and tasks to the project's tracker (Jira, GitHub or GitLab issues); groups, milestones and tags become labels. Use only when explicitly asked to ship, publish, push to Jira, GitHub or GitLab, or sync tracker status. Requires a scope choice, a dry-run and fresh confirmation of the exact plan; records remote calls locally. Never starts automatically. Do NOT use for drafting, analysis or approval (use sw-craft), implementation plans (use sw-forge), or bulk tracker edits.
---

Load and follow the Specwright skill at `${CLAUDE_PLUGIN_ROOT}/skills/sw-ship/SKILL.md`. Treat this invocation as `/sw-ship` and keep all runtime references anchored to that skill directory.
