# state

## Best for

Legal lifecycle transitions of one object.

## Not this type

Use flowchart for work steps; sequence for participant messages.

## Layout conventions

Rounded states, filled start dot, ringed terminal dot. Transitions read event [guard] / action. Self-loops route above
the state.

## Complexity budget

Nine states; at most twice as many transitions.

## JSON additions

Edges are transitions; first node is initial, last is terminal. Avoid duplicated error arrows: record one shared * to
Error condition in source context instead. Ask before assuming guards or terminal status.
Common contract and CLI codes: references/style.md. Examples are illustrative, not approved policy.

## Output

Shell: `assets/state.html`. Run and checks: `style.md`.
