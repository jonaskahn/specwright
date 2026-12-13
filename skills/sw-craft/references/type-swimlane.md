# swimlane

## Best for

Ownership and handoffs between named actors.

## Not this type

Use flowchart when ownership is irrelevant; sequence for message timing.

## Layout conventions

Vertical lanes name actors and the flow reads top to bottom. Each step belongs to exactly one lane; crossing lanes means a handoff. Narrative order
reads left to right.

## Complexity budget

Nine steps, six actors; split by responsibility boundary.

## JSON additions

Add actor to every node using a declared actors name. Edges describe handoffs.
Common contract and CLI codes: references/style.md. Examples are illustrative, not approved policy.

## Output

Shell: `assets/swimlane.html`. Run and checks: `style.md`.
