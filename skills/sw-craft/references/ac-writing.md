# Observable acceptance

Given = an existing state. When = one event. Then = an observable result.

- Derive each clause from the agreed Purpose and your analysis.
- Every fact cites a source, an answered Q or a DEC the owner made.
- Never copy a source's wording or proposed solution as a criterion until the owner confirms it.
- A fact nobody gave stays `[NEEDS CLARIFICATION: Q-NNN]`. The feature cannot pass review with it.
- Never invent an event or a number.
- `And` extends a state or result. It never hides a second scenario.
- Plain G/W/T text. No executable Gherkin dependency.

## Layout

One bulleted step per line, keyword in bold. `And` or `But` is its own bullet:

    ### AC-001-1 — Refund inside the window

    - **Given** delivered order R-240 worth 400,000 VND at age 6 days
    - **When** its owner requests a refund
    - **Then** one request is recorded as "Pending approval" for 400,000 VND
    - **And** the owner sees the request number

### Same shape, one table

Three or more criteria that differ only in their values go in one table. The steps they share
stand once above it; each row is one criterion:

    ### Asking for a refund

    - **Given** an order delivered on 1 November
    - **When** its customer asks for a refund

    | ID | Given | When | Then |
    |---|---|---|---|
    | AC-001-1 | paid 1,200,000 VND | on 8 November (day 7) | recorded as "Pending approval" for 1,200,000 VND |
    | AC-001-2 | paid 333,333 VND | on 9 November (day 8) | recorded as "Pending approval" for 166,666 VND |
    | AC-001-3 | paid 1,200,000 VND | on 16 November (day 15) | nothing recorded; the page says "The refund window has ended" |

- The first word of each heading is `ID`, `Given`, `When` or `Then`. More words are read before
  the cell: `Given paid` over `1,200,000 VND`. A `Case` column names the row when the result
  does not.
- Every row still reads as one full Given, When and Then: lint, the prompts, the trace and the
  Gherkin export read it so. A column no row needs is left out; `-` marks an empty cell.
- Tables come first in the section or under their own `###` heading. A withdrawn row keeps its
  ID: `| ~~AC-001-2~~ | withdrawn — CR-001 | | |`.
- A criterion with its own actor, event or several results keeps its own block.

Never run the steps together in one paragraph. Older bare `Given`/`When`/`Then` lines still
pass lint, the card, the export and the illustration count. Put them in this layout when you
amend one.

## IDs

`AC-<feature number>-<sequence>`, for example AC-001-2. Keep numbers across revisions. A removed
criterion keeps a struck-through ID and a withdrawal reason (plus a CR reference once
published). Never reuse an ID for different behaviour.

A nested change request numbers the criteria it writes `CR-<cr number>-AC-<sequence>`, for example
CR-001-AC-1, each under `### CR-001-AC-1 — title` with `Changes: AC-001-2` (or `Changes: new`)
and the steps in the layout above (`change-fix.md`, Nested CR).

## Good examples

    - **Given** an age-8-day order worth 400,000 VND
    - **When** its owner requests a refund
    - **Then** the pending request amount is 200,000 VND under BR-001

    - **Given** an age-15-day order
    - **When** its owner requests a refund
    - **Then** no request is created
    - **And** the agreed window-expired message is returned

## Bad examples

- "Refunds are effortless and speedy." No pass threshold.
- "Given a customer presses a green control and types a value, When the page opens, Then the
  interface works." An action posing as state; undefined result.
- "All failures are handled correctly." Name each known failure, its state and message.

## Coverage

- Name the rule a table proves in its heading: `### BR-001 Window and amount`. The rule then
  needs no example of its own.
- Cover every rule row and each defined error. For BR-001 test ages 0, 7, 8, 14 and 15.
- A negative age is invalid delivery evidence, not a fourth tier. Decide whether it can occur
  and who rejects it before promising error behaviour.
- Boundary values of one rule are the usual criteria table (Layout).

## What reviewers check

QA: amount basis, rounding, calendar and time-zone convention, ownership, prior requests,
refusal messages. Dev: dependencies, observable state changes, the approval boundary (accepting
a request never means money was paid). A missing decision is asked, never guessed: a Decisions
row when answered now, a Q record when it stays open.
Reviewers run these checks (`references/debate.md`); they are not written into the feature.

Reference: https://cucumber.io/docs/gherkin/reference/
