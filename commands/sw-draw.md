---
name: sw-draw
description: Decides whether a story needs a picture and draws it offline as an SVG embedded in the story: picks one of the diagram types (flowchart, state, sequence, swimlane, journey, ER and more), renders it from a JSON spec that cites the story's criteria and rules, checks borders and offline use, and embeds it. Use when asked to draw, diagram or illustrate a feature or flow, when sw-spec reaches its illustration step, or when an illustration chip says a picture is needed or stale. Do NOT use for writing criteria (use sw-spec) or for mockups and UI design.
---

Load and follow the Specwright skill at `${CLAUDE_PLUGIN_ROOT}/skills/sw-draw/SKILL.md`. Treat this invocation as `/sw-draw` and keep all runtime references anchored to that skill directory.
