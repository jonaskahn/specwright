# Technical concerns

A technical concern (`TC-NNN`, `records/concerns/`) is a cache, a slow query, a race, a data
migration, a security gap, a missing timeout, a dependency to upgrade: something about how the
software works, not what it does for the user. It can come up at any time. The kit records it,
a person decides it, and the smallest fitting piece of work carries it.

## Contents
- Who raises it
- The discussion
- Postponing to the plan
- Outcomes
- Technical tasks in a started feature
- Technical features
- The builder's limit
- Commands

## Who raises it

| When | Who | How |
|---|---|---|
| Stack lock, foundation | sw-start (sw-forge for a stack lock at planning) | `record.py concern new --raised-by sw-start --kind <k> --title …` |
| Discover, Shape, as-is | sw-craft | `--raised-by sw-craft`, `--touches FEAT-NNN` when a feature exists |
| Review lens finding | sw-craft | `--raised-by review`: a finding that needs a technical decision, not a feature edit |
| Building a task | sw-forge | `forge.py concern TASK-… --kind <k> --title … --evidence …` |
| The owner | anyone | `--raised-by owner` |

Kinds: cache, performance, concurrency, data-migration, security, resilience, observability,
dependency, debt, other. A concern is not a business question: "which refund rule applies" is a
Q; "the refund list takes 2 s" is a concern.

A concern is **discussed where it was raised**, by the role that raised it. One raised by
sw-start, sw-craft or a review lens is discussed in sw-craft. One the builder raised is
discussed in sw-forge with the Dev role. The other role sees it as information only: the BA
sees a builder's concern in the finish report and on the board, but it never stops, holds or
asks the BA anything. A concern holds only the **Dev plans of the features it touches**.

## The discussion

The raising role holds it with the person, one concern at a time, in five steps. Write what
is agreed into the record's Options section as you go.

1. **Evidence.** What shows it: a measurement, a log line, a failing test, a profile. None →
   the first piece of work is to measure; nothing is built on a guess.
2. **Options.** At least two real options plus "do nothing", each in one line. For a cache:
   HTTP caching headers, an in-process store, a shared store, a precomputed view.
3. **Trade-offs.** Per option: correctness (stale data, invalidation, ordering), data scope
   (shared, per tenant, per user: a leak risk), cost, run and repair effort, what breaks.
4. **Stack impact.** A new service, library or runtime reopens the stack lock
   (`stack.py`; sw-start at setup, sw-forge at planning); it needs the owner's fresh yes. Say so before the choice.
5. **Measurable acceptance.** The numbers that prove it worked: a percentile at a load, a
   hit ratio, a staleness limit, a recovery time. They become the tasks' Done when or the
   technical feature's criteria.

Before step 2, check the host's installed skills and agents. If one covers the concern's kind
(a database, a cache store, security review, performance), ask the person whether to load it
for the discussion. If none does, go on in silence. Load nothing without a yes.

The person's choice is a decision: `record.py dec new --title … --affects FEAT-NNN` (or the
concern's features), then `record.py concern decide`.

## Postponing to the plan

Business analysis often cannot judge a technical concern: nobody in the room knows yet what the
load is or which store fits. Then the person postpones it instead of guessing:

    _shared/scripts/record.py concern postpone TC-NNN --touches FEAT-NNN --why "<what is unknown>"

It stays open, names the features it waits for, and stops no business work: features, review
and tasks go on, and the BA is never asked about it again. It must come back in sw-forge
before those features are planned. `chain.py gate plans`, `tasks.py` and `forge.py plan` refuse
a feature while an open concern raised by a station touches it, postponed or not. The hand-off
marks its plan row "decide technical concern … before planning". The discussion then runs in
sw-forge, with the person and the five steps above; record the DEC and `concern decide`. `task` or `feature` hands back to
sw-craft to write them; `absorb`, `defer` or `reject` lets the plan go on.

Only a station's concern is postponed. One the builder raised on a task is discussed in
sw-forge while that task waits; it never holds the plan, and the BA sees it as information
only.

## Outcomes

Take the smallest that fits.

| Outcome | When | What follows |
|---|---|---|
| `absorb` | Fits the task being built; no criterion, stack item or file outside the plan changes | The builder fixes it in the task |
| `task` | Needs work of its own inside one feature not yet built | Technical tasks in that feature |
| `feature` | Spans features, needs its own criteria, or the feature is built | A technical feature |
| `defer` | Real, not now | Stays on the deferred list; decide again to pick it up |
| `reject` | Not worth doing | Closed with the reason |

`task`, `feature` and `reject` cite the DEC (`--dec DEC-NNN`); `defer` gives `--why`. A deferred
concern is decided again later; no feature ID is reserved for it until then.

## Technical tasks in a started feature

A feature whose building began changes only through a nested CR (`chain.md`, Changes),
with one exception: technical tasks for a decided concern join it in place.

- The task traces to the concern: `Traces to: TC-NNN` (plus any AC it supports). It needs no
  AC of its own. The task check refuses a trace to an open, rejected or feature concern.
- The feature is not edited: no criterion, rule or NFR changes. A change to any of them is a
  change request (`record.py change --of FEAT-NNN`), nested under the feature once it is
  touched.
- The feature's tasks change, so confirm them again (`chain.py confirm FEAT-NNN --tasks --by …`).
  sw-forge writes or redoes the plans that cover the new tasks. Done tasks keep their evidence.
- A built feature (`done`, `shipped`) takes no new task: the outcome is a feature.

## Technical features

A feature in group `technical`, reserved with the usual split accept
(`record.py accept-split --group technical --item 'Title|alias'`). Its feature:

- names the concern in front matter: `concern: TC-NNN`;
- states the measurable acceptance from the discussion as its criteria;
- lists the business features it serves in Context; a business feature that must wait for it
  names it in `depends_on` (only while that feature is untouched). The group `technical` is
  not an earlier group: it never holds the BA line. Only that explicit `depends_on` holds
  the feature: its tasks until the technical feature has tasks, its plan until it is done or settled
  (`chain.md`, Order).

It is planned, built and verified like any feature, by milestone. The concern closes once
the feature is `done` or `shipped`.

## The builder's limit

The builder may decide alone only `absorb`, inside a task in progress
(`forge.py concern … --absorbed "<what changed>"`). It is recorded closed, and the next finish
lists it once for the owner. Anything bigger is raised open: the builder carries on with the
task when it can, or blocks it on the concern (`--block`) and goes on with other tasks.
Unblock with `forge.py status TASK-… in-progress` once the concern is decided.

## Commands

    _shared/scripts/record.py concern new --title T --kind K --raised-by WHO \
        [--touches FEAT-NNN] [--evidence E]
    _shared/scripts/record.py concern decide TC-NNN --outcome task|feature|reject --dec DEC-NNN
    _shared/scripts/record.py concern decide TC-NNN --outcome defer --why W
    _shared/scripts/record.py concern decide TC-NNN --outcome absorb
    _shared/scripts/record.py concern postpone TC-NNN --touches FEAT-NNN --why W
    _shared/scripts/record.py concern close TC-NNN [--reason R]
    _shared/scripts/record.py concern list

`close` refuses until the work is done: every task tracing to the concern, or every feature
naming it. Finish (`finish.py`) lists open concerns, absorbed fixes not yet shown, and concerns
ready to close. An open concern never stops work that needs no answer, but a run that ends,
ends at its discussion.
