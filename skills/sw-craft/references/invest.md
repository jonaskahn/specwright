# Slicing: fewer, clearer slices

The aim is the **fewest** slices that each deliver value on their own, not a slice per screen.

## Default first slice

Start with one thin **end-to-end** slice: the smallest path through the whole flow for one
actor (and the other side of the flow if there is one), on one happy path. Example: one pilot
shop, a customer orders, the shop accepts, the customer picks up. Everything else is a later
slice or a non-goal.

## One test per slice

For each proposed slice ask: **can it be built, tested and shown to the owner alone, and
does someone get value from it?**

- Yes → keep it.
- Needs another slice to be useful → merge them. A slice that only needs another to be built
  first is fine: record it as `depends_on`.
- Too big to finish in one release of the chosen appetite → split by path (happy path first,
  exceptions next), by rule, or by data, never by layer (UI / API / database).

## How many

- `depth: light`: usually one group of 1–3 features.
- `depth: full`: as many as the outcome needs, but challenge every slice past five: could
  two of them be one?

## The table in the brief

The brief lists slices in a simple table: title (verb first), actor, outcome, ships alone
(yes/no + why), depends on, milestone (`m1` first). The older six-column INVEST table (`scripts/invest.py check`) is
still accepted and shown on the board, but it is optional.

## Smells

- Slices that mirror mockup screens one to one.
- A slice whose outcome is "has a page" or "stores data".
- A slice nobody would demo.
- "Setup", "infrastructure" or "admin" as a slice of its own before any user value.
