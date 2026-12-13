# journey

## Best for

One persona moving through actions and touchpoints.

## Not this type

Use flowchart when feelings lack evidence; blueprint for internal delivery.

## Layout conventions

Stage columns cross actions, touchpoints and owner rows, followed by a mandatory feeling curve. Levels are high,
neutral, low, never numeric ratings.

## Complexity budget

Six stages, three content rows, two pain markers at low points.

## JSON additions

Each node needs feeling, touchpoint and owner. Optional pain is true only at low feeling. One actors entry names the
persona. Mermaid syntax requires ordinal scores; HTML displays named feelings.
Common contract and CLI codes: references/style.md. Examples are illustrative, not approved policy.

## Output

Shell: `assets/journey.html`. Run and checks: `style.md`.
