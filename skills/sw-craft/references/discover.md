# Discover: from a raw idea to a clear purpose

Discover is a conversation, not a form. The user often brings a mockup and a few sentences.
Understand what they need, offer other ways to see it, and push back where it helps, before
anything is split into features or tasks.

Nothing here writes a FEAT ID. The output is one idea brief (`assets/idea-brief.md`) with a
purpose the owner agrees with and one row in its `## Decisions` table for every choice made. A Q
record is only for what stays open (`_shared/references/stop-and-ask.md`).

## How to run the conversation

- Ask only a turn's worth of questions, never a wall of them (limits:
  `_shared/references/stop-and-ask.md`). Each question gets 2–4
  options, a **recommended answer** and what each option changes. The user can reply
  "ok" to take your recommendation.
- First read what you have (the message, attached files, mockups, earlier Q/DEC records).
  Do not re-ask facts a source states, but ask once whether the source is still current.
  Still confirm any proposed solution, scope or priority with the owner.
- Adapt. The next question comes from the last answer, not from a fixed list.
- Write the brief as you go and show it when it changes shape. The user corrects a
  document faster than they answer abstract questions.
- Say "unknown" when something is unknown. Never invent a number, a date, a user group or a
  non-goal to fill a section. The brief needs Purpose card, People, Problem, Success, Out of
  scope and Proposed slices (and Mockup map when there are mockups). Today, Constraints,
  Options considered, Riskiest assumptions, Open questions and Decisions are written only
  when they have content: delete one that would say None. An unknown in a kept section is
  `Unknown — open question` (write the real Q ID only after `record.py q new` returns it).
- Write each answer the owner gives in the talk as one row of the brief's `## Decisions`
  table (question, answer, who decided, date). Save a Q record (`record.py q new --affects
  IDEA-<slug>`) only for a question left open or one that waits for someone not here; its
  answer with `q answer` writes the DEC (`_shared/references/stop-and-ask.md`).

## Talk in features and groups

There is one work model (`_shared/references/chain.md`): features, worked in groups. Cover one
purpose, with enough context that each feature can later stand alone: who uses it, what it
needs, what it must not touch. When the idea holds several separate outcomes, cover Purpose,
People and Success per outcome and note them: each is a likely group at Shape. Never shape the
groups or the split to match a source.


## The ground to cover (in roughly this order, skip what is already clear)

| Area | What you need to know | Typical question |
|---|---|---|
| Purpose | Why this exists, in one sentence | "If this works perfectly, what changes for whom?" |
| People | Who has the problem, who pays, who operates it | "Who uses it daily? Who decides to buy or adopt it?" |
| Today | How they cope now, and what that costs | "What do they do today instead: phone, Zalo, Excel, an existing tool?" |
| Pain | The worst part of today, how often, how costly | "Which part hurts most? How often does it happen?" |
| Why now | What changed, what happens if nothing is built | "What happens if we do nothing for six months?" |
| Value and appetite | What it is worth and how much effort it deserves | "Is this a two-week pilot or a three-month product?" |
| Constraints | Existing systems, rules, money, people, deadlines | "Which systems must it live with? (HR system, Jira, payment, ...)" |
| Success | How you would know it worked | "What would you check after a month to call it a success?" |
| Riskiest assumption | The belief that kills the idea if it is wrong | "What must be true for this to work that we have not checked?" |

`references/question-bank.md` has ready-made questions per area and per kind of product.

## Mockups and spec sections are a hypothesis, not the requirement

A mockup or a spec's section list shows one possible solution. Do not turn screens or sections
into features. Everything below applies to spec sections as well as screens.

1. For the screens that matter, ask which pain each removes and for whom. Screens that bear on
   no ranked pain can be grouped in one line as "not needed". The screen list never sets the
   slice order.
2. Rank the pains. A screen that removes no ranked pain is a candidate non-goal.
3. Look for what the mockup hides: the other side of the flow (the shop that receives the
   order, the warehouse that packs the parcel), money, errors, and what happens on a bad day.
4. After the split, keep the mockup as an asset (`_shared/references/capabilities/assets.md`),
   linked to the feature whose criteria it shows.

## Offer perspectives and push back

Before shaping, give the user **2–3 directions** with honest trade-offs, and recommend one:

- **Build**: a new product or feature.
- **Configure or integrate**: use a system they already have (often cheaper, less to own).
- **Test first**: a pilot with a form, a chat group or a manual process, to prove the
  riskiest assumption before any code.
- **Do less**: the smallest version that removes the worst pain.

Push back when you see a risk: an assumption nobody checked, a promise the operation cannot
keep (for example a "ready in 10 minutes" choice at peak hour), a volume too small to justify
the build, or a feature that serves the mockup rather than the user. Say it once, plainly,
with the reason, then let the owner decide. Their decision is a row in the brief's `## Decisions`.

## Pace: good and bad

Bad (a question dump):
> 1. Who are the users? 2. How do they pay? 3. How many shops? 4. What about refunds?
> 5. Which platforms? 6. How will you measure success?

Good (one question, options, a recommendation, and what it changes):
> How do customers order from these shops today?
> A) Message the shop on Zalo → we compete with a habit; keep the flow as short as a message
> B) Walk in and queue → the pain is waiting; pick-up time matters most
> C) Delivery apps → we compete on price and speed
> I'd guess B, with some A. Which is closest?

## When the owner keeps saying "not sure"

That is normal for a new idea. Do not fill the gap with your own answer and move on.
Mark your recommendation `analyst-recommended` in the brief, explain what happens if it is
wrong, and offer to learn it with a cheap test (the "test first" direction).
`discover.py check` lists every such line under `discuss`. Each one needs a real
conversation before the owner agrees to the Purpose card.

## Material: collect first, ask again at the end

Before the first question, list what you have read (one line per source), so the user sees
what the analysis rests on and can add what is missing. Before asking for the Purpose
agreement, ask once more: "Is there anything else that could change this: a person to ask, a
document, an existing system, a rule?" Import anything new as a source and re-check the brief.

## When Discover is done

Discover is done when you can fill the brief's **Purpose card** and the owner agrees:

- One-sentence purpose: actor, situation, result, and why it matters.
- The direction chosen (build / configure / test first / do less), with the reason.
- The appetite: the rough size of the first release. Light or full is `governance.depth`, set
  at intake; never ask it again.
- The value: how it makes or saves money (blocking at `depth: full`).
- No open **blocking** question on the idea (`references/clarity-gate.md`).

Check it with `scripts/discover.py check IDEA-<slug>`, then record the owner's yes with
`scripts/discover.py agree IDEA-<slug> --hash <shown> --by <who>`. Once the check passes, the
console also offers the owner the Purpose card to read and agree ("Agree the purpose" in
Decisions), bound to the same hash. Either way it is one agreement.
`record.py accept-split --idea` refuses without a fresh agreement, or while a blocking
question on the idea is open.

## Depth

- `depth: light` (a wrong feature is cheap to fix): cover Purpose, People, Today, Pain, Success
  and the riskiest assumption. Usually 4–8 short exchanges.
- `depth: full` (a wrong feature is costly for this idea, for a reason you can name from the
  idea itself): cover every area. Consider an interview, observation or a workshop when the
  conversation cannot settle a conflict between roles.

## Sources are material, not the analysis

Whatever the user brings (a spec, a mockup, Jira tickets, emails, meeting notes, code) is
evidence to read critically, not a structure to copy.

- **Extract, don't mirror.** Pull out facts (with their source), proposals (someone's idea of a
  solution), constraints and unknowns. Then build the brief from the analysis: the purpose,
  the people, the pain. A source's headings, order, screen list or ticket breakdown never
  becomes the feature split.
- **Question the source.** For each proposal ask what problem it solves and whether a simpler
  option solves it better. A detailed spec can still be wrong, incomplete or out of date.
- **Look for what is missing.** The other side of the flow, error and bad-day paths, money,
  data ownership, and the people the source does not mention.
- **Conflicts.** When sources disagree with each other, with the code or with the user, keep
  both claims in a Q and ask. The newer, longer or more senior source is not automatically
  right.
- **Then discuss.** Show your independent reading (what you think the real need is, and where
  it differs from the source). Let the user confirm or correct it. Only the user's
  confirmation, not the source, makes it true for the brief.

When the user pasted a lot, do this at once. Then ask about conflicts, gaps that block a
decision and the riskiest assumption. Still cover Today and existing systems: a long spec
rarely says what people use now or what could be configured instead.
