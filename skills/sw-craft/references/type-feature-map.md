# feature-map

## Best for

Activity backbone, walking skeleton and releases by outcome.

## Not this type

Use state for statuses; feature maps are not kanban.

## Layout conventions

Activities read left to right. Cards beneath form a walking skeleton. Outcome slices form rows with heavy release cuts.
No dates or sentiment.

## Complexity budget

Five activities, three slices, twelve cards.

## JSON additions

Declare activities and slices arrays. Every node needs activity and slice matching those names. Cards sharing a cell
stack. Edges are forbidden. HTML or standalone SVG.
Common contract and CLI codes: references/style.md. Examples are illustrative, not approved policy.

## Output

Shell: `assets/feature-map.html`. Run and checks: `style.md`.
