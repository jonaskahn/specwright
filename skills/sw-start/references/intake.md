# Intake, read-back and suggested replies

## First run (no workspace)
`start.py` returns `intake`: short questions with options and a default, prefilled from what
it detected. Ask them in one message. Never ask what the scan or the message answered.

1. Starting point: idea / documents / register or Jira → routes to sw-discover, sw-ingest, or
   the existing-baseline flow. Skip it when the message already names the idea.
2. How far: spec / review / plan → pass as `--until spec|review|plan` to every `finish.py` call
   of this run. Default: review (accepted stories). Plan only on an explicit request.
2a. How heavy (`--depth`): light for a small tool, pilot or MVP (discover, clear stories, the
   owner's accept); full for a product, money, regulation or many teams (adds the debate and
   the foundation story). Recommend light unless the message points to full.
2b. Session size (`--session`): how much one coding-agent prompt may carry (small ≈ 4 files,
   medium ≈ 8, large ≈ 15). Recommend medium. Skip when the run stops at review.
2c. Name and scope: propose both from the message ("Coffee pre-order", `CPO`); the user may
   correct them. A scope is 2–5 capital letters (`CPO`, `HRON`); it prefixes every ID.
3. Stack: detected layers → lock as detected / edit first / no lock. No code → name it now /
   decide at plan time / no lock.

With an ask-user tool, use tappable options. Unanswered → ask again; write nothing until it is answered.

## Read-back
Before a run that writes more than one file, print one line:
`I will: discover the refund idea with you → slice it → spec the stories → stop at review for your accept.`
The user may correct it; otherwise continue without waiting.

## Questions at a stop
- Most important first. Each: options, consequence per option, default.
- End with 2–3 ready replies the user can send as-is, e.g.
  `yes, all` · `accept FEAT-001 only` · `Q1: B`.

## "help" / "what can you do"
Print `start.py --brief`. Then one line: the next step from `handoff.say`.
