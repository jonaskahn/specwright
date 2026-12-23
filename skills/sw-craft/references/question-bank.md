# Question bank

Ready-made questions for Discover (`references/discover.md`) and the clarity gate. Pick the
ones the sources leave open, adapt the words to the user, and ask them within the limits in `_shared/references/stop-and-ask.md`.

## Format of every question

```
Q-NNN [blocking | non-blocking] — the question
A) option → what it changes
B) option → what it changes
C) not sure yet → what we do meanwhile (safe default)
Recommended: A — one-line reason
```

Blocking = the answer changes scope, behaviour, data, money or who is involved.
Non-blocking = a detail that does not change the shape (wording, a default value, timing).
Ask it in the conversation. If the owner answers there, that answer is one row of the
document's `## Decisions` table. Save a Q record with `record.py q new` only when the question
stays open or waits for someone not here: blocking by default, `--non-blocking` for a detail;
`--affects IDEA-<slug>` during Discover, `--affects FEAT-NNN` after the split. Owner and due
date are optional. Save the options too, one `--option "<option> -> <what it changes>"` each,
and the recommended one with `--default <letter> --default-why "<one-line reason>"`. The
console's answer form offers the same choices, marks the recommended one and shows why. It is
a suggestion, never applied.

## Purpose and people

- If this works perfectly, what changes, and for whom?
- Who uses it every day? Who pays for it or decides to adopt it? Are they the same person?
- Is there a second side of the flow (shop staff, IT, finance, a manager) that must act?
- Who will be unhappy if this ships? (finds hidden stakeholders and constraints)

## Today and the pain

- What do people do today instead? (spreadsheet, chat app, phone, paper, an existing tool)
- What goes wrong today, and how often? Roughly how many per week or month?
- Which part hurts most? If we fixed only one thing, which one?
- What does the problem cost: time, money, lost customers, mistakes?

## Why now, value and appetite

- What changed that makes this worth doing now?
- What happens if we do nothing for six months?
- How much effort does it deserve: a two-week pilot, a one-month MVP, a long product?
- How will it make or save money, if at all?

## Constraints and existing systems

- Which systems must it work with or not replace? (HR, CRM, Jira, payments, identity)
- Could a system you already have do this with configuration?
- Any rules, contracts, data-privacy or approval limits?
- Fixed dates, budget or team size?

## Success and risk

- After one month, what would you check to call it a success?
- What must be true for this to work that nobody has checked yet?
- What is the cheapest way to test that before building? (form, pilot, manual run)
- What happens on a bad day? (peak hour, item sold out, person absent, system down)

## Mockup questions (per screen)

- Which pain does this screen remove, and for whom?
- What happens just before and just after this screen, and who does it?
- Which screen would you keep if you could ship only one?
- What does the person see when something goes wrong here?

## By kind of product (add to the above)

- **Marketplace or ordering**: who confirms an order, how fast, and what if they cannot?
  Payment in the app or on site? How do both sides learn about changes?
- **Internal tool**: how many people and items per month? Which tool do they live in
  today? Would a report, an automation or a template be enough?
- **Data or AI feature**: where does the data come from, how fresh, who corrects a wrong
  answer, and what is the cost of a wrong answer?
- **Change to an existing system**: what must not change? Who depends on the current
  behaviour? Use the as-is analysis first.

## Recording answers

An answer in the conversation: one row of the `## Decisions` table (question, answer, who
decided, date); in a feature, only when its rules and criteria do not show it. An answer to a Q record: `record.py q answer`, which writes the DEC. Use
`record.py dec new` only for a choice that changes a feature in review or later. An answer is
not a sign-off of the feature. Do not ask for personal or confidential details just to fill
a section.
