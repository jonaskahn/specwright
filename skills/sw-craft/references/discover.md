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
- Write the brief as you go and show it when it changes shape. The user corrects a
  document faster than they answer abstract questions.
- Say "unknown" when something is unknown. Never invent a number, a date, a user group or a
  non-goal to fill a section. An empty section is `None — reason` or `Unknown — Q-NNN`.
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

## When Discover is done

Discover is done when you can fill the brief's **Purpose card** and the owner agrees:

- One-sentence purpose: actor, situation, result, and why it matters.
- The direction chosen (build / configure / test first / do less), with the reason.
- The appetite: light or full process, and the rough size of the first release.
- No open **blocking** question on the idea (`references/clarity-gate.md`).

Then move to Shape. `record.py accept-split` refuses to run while a blocking question on the
idea is still open.

## Depth

- `depth: light` (small tool, pilot, MVP): cover Purpose, People, Today, Pain, Success and the
  riskiest assumption. Usually 4–8 short exchanges.
- `depth: full` (product, money, regulated, many teams): cover every area, and consider an
  interview, observation or a workshop when the conversation cannot settle a conflict
  between roles.

## Synthesis mode (the user pasted a lot)

Map the material into the brief at once, separating facts (with source), proposals (someone's
idea of a solution) and unknowns. Then ask only about conflicts, gaps that block a decision,
and the riskiest assumption. When sources disagree, keep both and open a Q; the newer source
is not automatically right.
