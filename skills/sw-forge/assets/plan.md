---
feat: FEAT-NNN
type: plan
status: draft
tasks: [TASK-NNN-1]
plan_format: 2
plan_hash: <draft hash of the story the plan was written from>
assets: []
---

## Approach

<How the work will be done, in terms of observable behaviour.>

## Visual references

<Each ASSET ID or diagram from the story's UI/UX list with the tasks that build from it, or None with a reason.>

## Constraints

<Rules and limits taken from BR and NFR items, with their IDs.>

## Dependencies

<Other features, systems or decisions this work needs, or None with a reason.>

## Evidence from the codebase

<File paths backing each claim, or UNKNOWN.>

## Open Dev questions

<Questions for the product owner or QA, linked to Q records (`--stage dev`), or None. An
answered question is replaced by `None — resolved:` and a `- Q-001 → DEC-004: <answer>` line.>

## Tasks

### TASK-NNN-1 — [<layer>] <the task's title, copied>

Files: <code-root>/<path> (new|changed) · …
Change: <the behaviour and shape; the AC or BR it satisfies>
Test: <the test that proves Done when, with concrete values>
Command: <test command for this layer from stack.py show>
DoD: <observable conditions that make this task done, with concrete values>
Accepts: <the AC IDs from the task's Traces to, each as the check that passes>
Coverage: <what the tests must cover: metric and target, e.g. line 80%, branch 70% on the changed files>
Order: <what must exist first; which tasks depend on this>
Stop and ask if: <the one condition to stop rather than guess>
