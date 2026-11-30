# Discover: from a raw idea to a clear purpose

Discover is a conversation, not a form. The user often brings a mockup and a few sentences.
Your job is to understand what they really need, offer other ways to see it, and push back
where it helps, before anything is split into epics, stories or tasks.

Nothing here writes a FEAT ID. The output is one idea brief (`assets/idea-brief.md`) with a
purpose the owner agrees with, and Q/DEC records for every choice that was made.

## How to run the conversation

- Ask **one or two questions per turn**, never a wall of them. Each question gets 2–4
  options, a **recommended answer** and what each option changes. The user can reply
  "ok" to take your recommendation.
- Read what you already have first (the message, attached files, mockups, earlier Q/DEC
  records). Never ask what a source already answers.
- Adapt. The next question comes from the last answer, not from a fixed list.
- Play back what you understood in the chat as it grows (a short summary, not a file). The
  user corrects a summary faster than they answer abstract questions.
- Never invent a number, a date, a user group or a non-goal. What is unknown stays a question
  in the conversation until the user answers; it is never written down as Unknown.
- Save every real choice as a Q record (`record.py q new --affects IDEA-<slug>`), and its
  answer with `q answer`. A choice that shapes the product becomes a DEC.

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

Use `references/question-bank.md` for ready-made questions per area and per kind of product.

## Mockups are a hypothesis, not the requirement

A mockup shows one possible solution. Do not turn screens into features.

1. For each screen, ask which pain it removes and for whom. Write that next to the screen.
2. Rank the pains. A screen that removes no ranked pain is a candidate non-goal.
3. Look for what the mockup hides: the other side of the flow (the shop that receives the
   order, the IT team that ships the laptop), money, errors, and what happens on a bad day.
4. Keep the mockup as an asset (`_shared/references/capabilities/assets.md`), linked to the
   story whose criteria it shows, after the split.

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
with the reason, then let the owner decide. Their decision becomes a DEC record.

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
Offer your recommendation, explain what happens if it is wrong, and offer to learn it with a
cheap test (the "test first" direction). Only once the owner accepts it is it written, as
`analyst-recommended, accepted by the owner`.
`discover.py check` lists every such line under `discuss`; each one needs a real
conversation before the owner agrees to the Purpose card.

## When Discover is done

Discover is done when you can fill the brief's **Purpose card** and the owner agrees:

- One-sentence purpose: actor, situation, result, and why it matters.
- The direction chosen (build / configure / test first / do less), with the reason.
- The appetite: light or full process, and the rough size of the first release.
- The value: how it makes or saves money.
- Every question on the idea answered (`_shared/references/clarity-gate.md`).

Check it with `scripts/discover.py check`, then record the owner's yes with
`scripts/discover.py agree --hash <shown>`. `record.py accept-split --idea` refuses without a
fresh agreement, or while any question on the idea is unanswered.

## Depth

- `depth: light` (small tool, pilot, MVP): the same ground, briefly. Usually 4–8 short
  exchanges; every question still gets the user's answer.
- `depth: full` (product, money, regulated, many teams): cover every area, and consider an
  interview, observation or a workshop when the conversation cannot settle a conflict
  between roles.

## Synthesis mode (the user pasted a lot)

Map the material in a chat play-back at once, separating facts (with source), proposals (someone's
idea of a solution) and unknowns. Then ask only about conflicts, gaps that block a decision,
and the riskiest assumption. When sources disagree, keep both and open a Q; the newer source
is not automatically right.
