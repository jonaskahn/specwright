# er

## Best for

Conceptual entities and relationship multiplicity.

## Not this type

Use sw-craft for physical storage requirements; state for lifecycles.

## Layout conventions

Entity boxes have headers and fields. PK marks a key, FK a reference. Cardinalities appear at both ends. Accent can
identify a spec-linked aggregate root.

## Complexity budget

Nine entities, four fields each; split by aggregate.

## JSON additions

Nodes add fields as identifiers optionally prefixed PK or FK. Edges need from_card and to_card, each 1, N, 0..1 or 1..*.
Never infer physical settings.
Common contract and CLI codes: references/style.md. Examples are illustrative, not approved policy.

## Output

Shell: `assets/er.html`. Run and checks: `style.md`.
