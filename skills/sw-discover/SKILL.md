---
name: sw-discover
description: Discovers what the user really needs before anything is split or specified. Talks a raw idea or mockup through, one or two questions at a time with a recommended answer, covering purpose, people, today's workaround, the worst pain, value, constraints and the riskiest assumption; treats mockups as a hypothesis, offers directions (build, configure, test first, do less) and pushes back; ends with an owner-agreed Purpose card. Use when the user has a rough idea, a mockup, a few notes, or asks to explore, clarify or validate an idea. Do NOT use for slicing into features (use sw-shape) or writing acceptance criteria (use sw-spec).
---

# sw-discover

Understand before anything is written down as a feature. Most of the analysis effort belongs
here. The output is one idea brief with a Purpose card the owner agreed to, and Q/DEC records
for every choice made.

Rules: `_shared/references/kernel.md` (read once per session). Artifacts follow
`_shared/references/agent-style.md`.

## Writes

Q and DEC records while discussing (`_shared/scripts/record.py`, `--dry-run` first); the brief
`01-analysis/ideas/IDEA-<slug>.md` only after the user confirmed it. No FEAT IDs, no epics.

## Steps

Discuss first, write after the user confirms (`_shared/references/clarity-gate.md`). Until step 6
the only files written are question records.

1. Resolve scope. Read everything the user gave (message, files, mockups) and existing Q/DEC.
   Already-agreed brief (`scripts/discover.py check` shows `agreement: fresh`)? Finish now.
   Pick a slug for the idea (`IDEA-<slug>`); it names the discussion before any file exists.
2. Talk it through (`references/discover.md`): one or two questions per turn, each with options,
   what each changes and a recommended answer (`references/question-bank.md`). Save each with
   `record.py q new --affects IDEA-<slug>` and each answer with `record.py q answer` (it writes
   the DEC). "Not sure" or "whatever" is not an answer: explain what changes and ask again, or
   offer a cheap way to find out.
3. Mockups are a hypothesis: for each screen, ask which pain it removes.
4. Offer 2–3 directions (build / configure an existing system / test first / do less) with
   trade-offs and a recommendation; push back once where you see a risk. The user chooses.
5. When every question is answered, play the idea back in the chat: the Purpose card (purpose,
   direction, appetite, value), people, today, the pain, success, constraints, the riskiest
   assumption, out of scope, and each screen's pain. Ask: "Is this right? Shall I write it
   down?" Correct and play back again until the user says yes.
6. Only then write `01-analysis/ideas/IDEA-<slug>.md` from `assets/idea-brief.md`, exactly as
   confirmed: no `Unknown`, no placeholder, no unconfirmed default. `scripts/discover.py check
   IDEA-<slug>` must show no errors (it refuses an Unknown, a placeholder or an unanswered
   question); a `discuss` point (a recommendation the user did not give in their own words) is
   raised in the step 5 play-back, before writing.
7. `scripts/discover.py show IDEA-<slug>`: show the written brief with its hash. **Stop: the
   owner agrees it.** On yes: `scripts/discover.py agree IDEA-<slug> --hash <hash shown> --by
   human` (`agent` if you decided alone, `both` if you checked it and the person agreed; never
   `human` for a yes the person did not give).

## Stop when

The Purpose card needs the owner's agreement; a question needs the user; the owner
wants to stop at the brief.

## Finish

Run `_shared/scripts/finish.py --skill sw-discover --subject "<IDEA id> discovered" --cwd <project>`
(add `--until <station>` if the user set a limit). Act on `handoff.mode`: `continue` → print
`say`, load `../<next_skill>/SKILL.md` now (sw-shape); `repair` → fix lint once, rerun with
`--repaired`; `confirm` → ask once; `stop` → ask what `waiting` needs; `done` → report.

## Load only when

| Need | File |
| --- | --- |
| How to run the conversation, perspectives, mockups, depth | references/discover.md |
| Ready-made questions by area and kind of product | references/question-bank.md |
| Asking as you go, the gates, conflicts | _shared/references/clarity-gate.md |
| Mockups as assets | _shared/references/capabilities/assets.md |
| Q and DEC record shape | assets/q.md; assets/dec.md |
| A step above is unclear or a script errors | references/procedure.md; scripts/discover.py --help |
