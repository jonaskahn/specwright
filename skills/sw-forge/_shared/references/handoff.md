# Hand-off between stations

How one station passes work within the requested role. Under `flow: auto` (the default) the
hand-off is not a question: when a station finishes cleanly, the agent loads and starts the next
skill in the same turn. The run stops at the role boundary, or where a person must decide or
supply something. `governance.md` holds the setting; this file is the procedure every skill
follows.

## Contents

- The rule
- The role boundary
- When the run stops
- Procedure at the end of every station
- Next step menu
- Hand back, do not work around
- Technical concerns
- Entering at any state
- The user stays in control
- What a hand-off never does
- Example run

## The rule

**Continue within the requested role; stop for a decision, missing input, blocker or role completion.**

A finished station is no reason to pause. Lint, DoR and the task check are the machine gates
between stations and run automatically. The human gates are decisions only a person can make.
Under `flow: auto`, each stop asks one batch of questions, never a bare "continue?"
(`flow: guided` asks its one confirm, `governance.md`).

| Just finished | No blocker → next, automatically | Human gate |
| --- | --- | --- |
| sw-start setup | sw-craft: Discover for a new idea, else the station the board names | The intake questions |
| sw-craft Discover | Shape | The owner agrees the Purpose card |
| sw-craft Shape | — | The owner accepts the split and its milestones (`accept-split`) |
| Split accepted | sw-craft features round: every reserved feature of the group, in parallel | — |
| A feature written | `submit-review` (under `flow: auto` the agent passes the token itself; `guided` asks first), then review | Review per `governance.md` (Independent review); then the owner accepts |
| A feature accepted | Its accept confirms its tasks (sw-craft `chain.md`). The `tasks` station only for tasks changed after the accept; the foundation, a skeleton, a plan or a build never holds it | The owner confirms only tasks changed after the accept |
| Tasks confirmed | The BA role ends: the menu (`Next step menu`) | The person picks: plan, craft more, or later |
| sw-forge wrote a plan | The menu: implement now, plan the next, craft the next, later | The person picks |
| An implementing session verified a feature | Ask "See it now?" (`forge.py preview`) | The person says yes or later |
| Any station, publish | Never automatic | sw-ship dry-run and a fresh yes to it |

`submit-review` moves a draft to review; it is not approval. The transition refuses on its own
while any business question of the feature is open, blocking or not, or the review lint fails,
so under `flow: auto` the agent may pass the token without asking. Approval is recorded only by `review.py accept`: from sw-craft on
the owner's answer to the table it just showed, or by the person in the console (`station.md`,
Authority).

## The role boundary

sw-craft ends when the tasks of the features to build are confirmed. It never loads sw-forge
by itself: the BA may be a different person from the Dev, and the Dev may write code in
another repository. The hand-off is then `done` with a question — "Plan now with sw-forge,
craft the next feature, or later?" — not a `continue` into sw-forge. Picking plan is the person's explicit
request for forge; sw-forge checks its prerequisites without another ceremonial confirmation.

## When the run stops

Stop, say why in one line, and ask (limits: `stop-and-ask.md`) when:

1. **A human decision is due**: split acceptance, feature acceptance or sign-off, a conflict
   between sources, a scope choice that changes boundaries, a reopened slice.
2. **An input is missing**: no source for a needed rule, an unanswered blocking question,
   an ambiguous write scope.
3. **A check stays red after one repair pass**: lint error, DoR gap, failing task check
   (station skills: `completion.md`, Repair). Never weaken a rule to keep moving.
4. **The state is unknown**: conflicting decisions, an incomplete transaction, an unknown
   station. Inspect; never guess.
5. **The next step is outside the local pipeline**: publication, a runtime install, rewinding
   published text. These keep their own explicit confirmations.
6. **The user asked to stop**: "only spec FEAT-004", "stop after review", "pause". Pass
   `--until <station>` to `handoff.py` and stop there.
7. **The pipeline is finished**: every requested item reached the end of
   its role (tasks confirmed for the BA, plan written for the Dev). Report the delivery; do not
   offer publication.

An unknown never authorizes a guessed answer. Save it as open (`stop-and-ask.md`); hold any
work depending on it and continue independent items. A non-blocking question changes no rule.

## Procedure at the end of every station

1. Finish the station's own work.
2. Run one command; it does maintenance, checks, notes "done" for the items under your agent
   name (`kernel.md`, People and agents), checkpoint and the hand-off decision:

   ```sh
   _shared/scripts/finish.py --skill <this skill> --subject "<what changed>" --cwd <project> [--item <key>]... [--until <station>]
   ```

   Pass `--item` when the user named items (only those move). Omit it
   for "continue" or a bare command (the whole scope, station by station). The decision alone,
   without maintenance: `_shared/scripts/handoff.py next --cwd <project> --done <skill>`.
3. Act on `handoff.mode`:
   - `continue`: print `say` as one line (for example `→ sw-craft for REF:FEAT-001, REF:FEAT-002`),
     apply each entry in `transitions` with `../sw-start/scripts/transition.py <action> --item <key>`
     (preview, then `--confirm` with the token it printed), then read `../<next_skill>/SKILL.md`
     and run it for `items` at once. If that skill is not installed, name it and stop.
   - `repair`: the lint gate is blocked. Fix the findings once, rerun finish.py with `--repaired`.
   - `confirm` (`flow: guided`): print the short summary and `ask`; a plain yes continues.
   - `stop`: print the summary, then the `reason` and the questions for every entry in
     `waiting`, in one batch, with 2–3 ready replies.
   - A `done` or `stop` answer with a `menu` ends with its `ask` as one question, the menu
     entries as the options (the recommended one first, `later` last). See "Next step menu".
   - `changes`, with any mode: change requests that are not applied yet, each with its `next`
     step. Built work with an open change is not finished; name them in the summary.
   - `done`: report the delivery (feature, plan, tasks, agent prompts) and stop.
4. After the next skill finishes, repeat from step 1. The chain ends only at a stop or done.

A transition that refuses (blocking question, lint) turns that item into a stop with the
refusal as the reason; the rest of the batch goes on.

Order inside one run: finish runnable work within the authorized role and gather its
questions at the end. A generic resume never grants permission to start Dev planning.
After an answer, re-evaluate the board without crossing that boundary.

Write one short line per hand-off, not a report per station. The full summary (what was made,
open questions, checkpoint lines) comes once, at the stop or at done.

## Next step menu

When the chain ends, the answer offers what can come next:

| After | `ask` | Options (`kind`) |
| --- | --- | --- |
| sw-forge planned a feature | "FEAT-001 is planned. Implement now, or later?" | `implement` FEAT-001 now (its `prompt`), plan the next feature (`next`, sw-forge), craft the next feature (`next`, sw-craft), `later` |
| sw-craft left accepted features with confirmed tasks | "Plan now with sw-forge, craft the next feature, or later?" | plan (`next`, sw-forge), craft the next feature (`next`, sw-craft), `later` |
| A blocker an earlier skill owns | "A problem from an earlier step holds FEAT-002 back. Fix it first, or carry on?" | `handback` to that skill for the item, `answer` open questions, `later` |
| finish.py: lint still blocked, or tasks break the stack | the problem in one line | `handback` (sw-craft for features and tasks, sw-forge for plans and the stack), `later` |
| An implementing session verified a feature (`forge.py verify` prints `see_it`) | "FEAT-001 is built. Do you want to see it now?" | `see` it now (start the app in the dev environment, give the address and how to stop it), implement or plan the next feature, `later` |

The person's pick is their request, so it may cross into Dev: picking plan loads sw-forge.
`implement` opens the session prompt and works through it in this chat (or the person hands it
to another agent); the prompt's End command (`forge.py session end`) writes every task
back and verifies the feature after its last session, so the board follows. `handback` loads the named skill for that item, fixes
the problem there, then runs `handoff.py next` again. `see` starts the command `see_it` names in the background (never against production or
real data), waits until it listens, and gives the address; with no command known, it asks
once how the app starts and saves it (`foundation.py set --dev`). When a milestone's last
feature is done or settled, the question names the milestone: its whole outcome can be seen.
The question is an offer, never a gate; the next milestone goes on whatever the answer.
`later` stops; the files keep the state.

## Hand back, do not work around

A skill that finds a problem an earlier step owns stops that item and asks; it never patches
around it. Examples: sw-forge finds a criterion that cannot be built as worded, a rule with no
number, tasks that contradict the feature; an implementing session finds the plan wrong; sw-craft
finds the Purpose card or the split no longer fits. Ask one question with three options:

1. **Hand it back to <owner> to fix first** (recommended): sw-craft for discovery, the split, a
   feature or its tasks; sw-start for first setup (the stack profile); sw-forge for a plan or an open stack at planning.
2. **Carry on with the other items** and leave this one waiting (it shows on the board).
3. **Stop here.**

Record the problem where its owner will find it (an open question with `record.py q new
--affects <item>`, or the blocker the script printed), so the next run sees it.

## Technical concerns

A technical issue is recorded as a concern (`record.py concern new`, or `forge.py concern` by
the builder; sw-craft `concern.md`). `finish.py` reports `concerns`: open ones, fixes the builder
absorbed (listed once; say them in the reply), and ones whose work is done (close them). An
open concern never stops work that needs no answer: the run goes on and carries it in
`concerns_waiting`. A concern is discussed where it was raised: a run that would end with open
concerns the BA stations raised (sw-start, sw-craft, a review lens) stops with `ask` and a
`menu`: discuss them in sw-craft now, or later. A concern the builder raised is information
for the BA only (reported, never an `ask`, never a stop); it is discussed in sw-forge. A
postponed concern stops nothing until the plan of a feature it touches: that plan row waits
("decide technical concern … before planning").

## Entering at any state

The board, not the conversation, says where work stands, so a run can start anywhere:

- **A skill invoked by name** (`/sw-craft FEAT-004`) checks its own prerequisites, does its
  work, then hands off by this procedure like any other station.
- **"continue", "go on", "next", "resume"** with no item: run `handoff.py next` (no `--done`)
  and start the skill it names for the whole scope. sw-start does this when it is loaded. Every
  BA station (`shape`, `spec`, `review`, `tasks`) stays runnable (`kernel.md`, Gates). When only plan rows
  remain, the answer is `stop` with a `menu` (The role boundary). Features being built are
  reported as such, not as "to plan".
- **A named item mid-pipeline** ("resume FEAT-004"): `handoff.py next --item FEAT-004`; an
  unfinished station resumes without repeating its entry.
- **A new chat**: same as "continue". Nothing from an earlier chat is needed; a remembered yes
  never counts as an approval.
- **Another agent stopped** (out of tokens, closed) and you open a new one: the brief names the
  quiet agent, its item and its last step (`kernel.md`, People and agents). Say so, and carry its item on
  only after the person says yes; the files hold where it stopped.
- **After a stop is answered**: record the answer (records, accept, split), then run
  `handoff.py next` again and keep going.

When the session is near its context or time limit, finish the current station, run its
checkpoint, and stop with "Say continue to pick up at <next skill>". The files carry the state.

## The user stays in control

- Any user message interrupts the chain. Answer it first, then resume from the board.
- At any state offer evidence, correction, scope change or leaving a decision unresolved when
  an answer is needed. Changed source evidence invalidates the related inferred conclusion,
  not unrelated approvals; show the change and ask before using a replacement decision.
- "pause", "stop here", "only <station>" end the chain at that point (`--until`).
- "one at a time" or "step mode" for this run: pass `--flow step`; to keep it, run
  `workspace.py governance set flow step` (or `guided` for one confirm per station).
- Siblings move only when the run covers the whole scope ("continue", a bare command). A named
  item moves alone.

## What a hand-off never does

- Approve, sign off or accept a split. Those come from the user's answer to what was shown.
- Publish, write to a tracker (Jira, GitHub, GitLab) or Confluence, or enter sw-ship. A stored tracker preference is no
  request.
- Install a runtime without the exact command confirmed this session.
- Skip lint, DoR or the task check, or retry past the one repair pass.
- Loop: when the same skill would run again on the same items with nothing changed, `handoff.py`
  answers `stop` with "no progress". Inspect and report instead of retrying.

## Example run

User: "spec the refunds group". The split is already accepted with three reserved features.

```text
→ sw-craft for REF:FEAT-001, REF:FEAT-002, REF:FEAT-003      (parallel, one worker each)
  2 open non-blocking questions saved (Q-004, Q-005); FEAT-002 waits on blocking Q-003
→ sw-craft for REF:FEAT-001, REF:FEAT-003                  (submitting drafts first; not approval)

| Feature  | Verdict | Hash         | Blocks |
| FEAT-001 | pass    | sha256:1a2b… |        |
| FEAT-003 | pass    | sha256:9f8e… |        |

Q1 [blocking] Which refund window applies to FEAT-002? Checked SRC-0001, SRC-0002.
   A) 14 days -> the policy source needs amendment.  B) 30 days -> refund tiers change.
   Default if unanswered: Q-003 stays open; FEAT-002 stays in spec.
Accept FEAT-001, FEAT-003 (hashes shown)? Answer yes for all listed, or name a subset.
```

User: "yes, and B". Record Q-003's answer and both hash-bound accepts. Continue the
remaining BA work:

```text
→ sw-craft for REF:FEAT-002     (applying the answer to Q-003)
→ sw-craft for REF:FEAT-002     (submit-review; not approval)
Finalize FEAT-002 (sha256:77c1…)?
```

Each accept confirms that feature's tasks too (sw-craft `chain.md`). After the last acceptance, sw-craft
reports the accepted features and their tasks and asks the menu's question: plan FEAT-001 with sw-forge, craft the next feature, or later. Only the
person's pick (or "forge") starts sw-forge. Publication remains a separate request and exact-plan confirmation.
