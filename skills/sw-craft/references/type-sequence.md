# sequence

## Best for

Order of participant exchanges.

## Not this type

Use swimlane for responsibility; state for lifecycle.

## Layout conventions

Participants sit above dashed lifelines. Calls are solid with filled heads, returns dashed with filled heads, async
dashed with open heads. Receiving work has activation bars.

## Complexity budget

Nine participants, twice as many messages, two frames.

## JSON additions

Nodes are participants. Edge kind is call, return or async. Optional frames have kind alt, opt or loop, label, start and
end inclusive zero-based message indexes. Frames must not cross. Use separate drawings for nested alternatives; no
free-floating if/else arrows.
Common contract and CLI codes: references/style.md. Examples are illustrative, not approved policy.

## Output

Shell: `assets/sequence.html`. Run and checks: `style.md`.
