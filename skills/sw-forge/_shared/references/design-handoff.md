# Design handoff (the named design skill draws, the lead checks)

A UI app needs pictures before people can confirm what they will get. The lead agent writes a
**brief**, hands it to one **design subagent**, and checks the **result** when it comes back.
The subagent may start its own subagents for any step. The lead only cares about the result.

**When `tooling.design_skill` names a skill, that skill draws. Always.** Nobody writes
DESIGN.md, a library file, a component, a screen or a preview by hand, and no task of a feature
or of a change request draws them. `foundation.py design-new` refuses, and the result check
refuses a result that the skill did not make.

**No subagent available or allowed** (the tool is missing, or the owner's rules forbid
subagents): run the same brief yourself in the main conversation. Load the named skill (Skill
tool) and run its mode on the brief, write only inside `allowed`, write the result JSON, and
check it with `result`. The brief's `say_without_subagent` says this. This is not a reason to
draw without the skill: if the skill cannot be loaded, stop and tell the owner.

An app with no UI layer (API, CLI, worker, library) skips all of this.

## Design is BA work

UI/UX design is the BA's decision; building it is Dev's. This file owns that rule.

- **The project design set** lives at `design/` in the project folder (`.specwright/design/`):
  DESIGN.md and the library, one place for a named skill and for `self`. It belongs to no
  feature. sw-craft draws it.
- **Design never waits for the Dev line.** No design run, gate or accept reads FEAT-000, a
  skeleton, a plan or the stack lock. Before the stack is locked, the brief needs only the
  platform from the idea (`--platform web|mobile|desktop`, kept for later briefs); once it
  is locked, the brief takes the locked stack's UI targets.
- **FEAT-000 only brings the set in.** Its tasks copy DESIGN.md and the library into the
  repository, beside AGENTS.md, and turn the tokens into code. The UI skeletons (FEAT-001 ..)
  build the frame from it. Their **plans** wait for the confirmed set (`forge.py scope`;
  `foundation.py design-check --feat FEAT-000`); their features, reviews and accepts never
  do. So the kernel's Gates hold with no exception.

## Who draws

`foundation.py set --design-skill <name>|self` records who draws, in `tooling.design_skill`.

| Value | Who draws | Library |
| --- | --- | --- |
| a skill name, e.g. `design-engine` | that installed skill, run by the design subagent (or by the lead when no subagent can run) | `design/` holds DESIGN.md; the library sits beside it, where `settings.library` says (design-engine: `docs/designs/`) |
| `self` | the design subagent itself, with the model's own skill | `design/docs/design/`, written as [design-docs.md](design-docs.md) says |
| (unset) | nobody yet: ask | - |

**Finding a skill.** When a UI layer is found and `design_skill` is unset, look at your own
installed skills for one that designs UI (names or descriptions about design, mockups, screens,
UI direction). If one is found, offer it. If none is found, suggest design-engine
(github.com/jonaskahn/design-engine) once, and say that any design skill works, or that
specwright can draw on its own (`self`). The user picks. Never install a skill. `stack.py lock`
and `foundation.py questions` print the question while nobody is chosen.

**The user names one** ("use design-engine"): that is the pick. Save it at once with the name it
is installed under and do not ask again. A plugin install is called `<plugin>:<skill>`
(`design-engine:design-engine`); both names mean the same skill. Not installed: say so.

## design-engine's two editions

design-engine comes as **core** (uploads, the plugin, `npx`) and **full** (its installers). Both
work here. Nobody picks or saves an edition: the files a run leaves show which one drew.

| | Core | Full |
| --- | --- | --- |
| Design set | DESIGN.md alone; index rows show `—` as the file | DESIGN.md, and a file per foundation, component and screen in `docs/designs/` |
| A feature | mockups, the handoff with its Final Prompt, DESIGN.md's rows | the same, and its component and screen files |
| Trace IDs (agents audience) | in the handoff, under `Serves` | in each screen file |
| Emails, GNOME, KDE, Qt | not covered: tell the owner that these need the full edition | covered |

A set drawn by core and later run with full stays valid: the files come as screens are drawn.

## Where it runs

| Target | Mode | What it makes |
| --- | --- | --- |
| the project design set (no `--feat`) | `system` | DESIGN.md tokens and rules, the shared components |
| FEAT-001.. (UI skeleton) | `shell` | the app frame only: navigation, header, empty page slots, from `screen-map.md` |
| a business feature with UI | `screens` | the screens this feature adds or changes |
| any of the above, after the user asks for changes | `redesign` | the same scope again, with the user's notes |
| any of the above, on request | `review` | a check of what was drawn against DESIGN.md; no new screens |
| a feature or change request whose tasks are built | `review` | a comparison of the running screens with the mockups and DESIGN.md ([The review of the built screens](#the-review-of-the-built-screens)) |
| a change request on a feature with screens | `redesign` | the changed screens, with the change as the notes, before the CR's tasks |

`shell` never draws business screens. Those wait for the feature that owns them. `shell` and
`screens` are refused until the project design set is confirmed (with a named skill: the
skill's own DESIGN.md, with its `settings:` block). They never wait for FEAT-000.

**Redesign depth.** `redesign` and `brief --mode redesign` take `--depth`: how far the owner wants
to go. A small change and a new look are different work, so it is never guessed.

| `--depth` | The owner wants | design-engine runs |
| --- | --- | --- |
| `keep` | the same look, with the named things changed or fixed | `tune` |
| `screen` | a new look for this feature's screens; the others stay (needs `--feat`) | `reshape · screen` |
| `product` | a new look for the whole product (the design set, no `--feat`) | `reshape` |

Take it from the owner's words. "Make the total bigger" is `keep`; "a completely new look" is
`screen` or `product`. Words that name no depth ("redesign it", "make it better"): ask once, with
the smallest one that fits their reason as Recommended. For design-engine the brief is refused
until a depth is set. After a `product` redesign, `follow` in the result lists the features whose
screens still wear the old look: the owner says which of them follow, and when.

**A change request with screens.** `record.py change` and `chain.py draft --cr` print the design
step when the feature has screens: set the gate (`gate --set plan`), keep the change as the
owner's notes (`redesign --notes`, with its `--depth`), run `brief --mode redesign` through the
skill, check the `result`, `confirm`. The CR's tasks then build the confirmed design. Its plan waits for the
confirm (`chain.py gate plans --cr`).

## Does the feature wait for its design?

Decided per feature, from its context. Specwright suggests, the user decides, and the choice
is stored as `design_gate` in the feature's front matter
(`design_handoff.py gate --feat FEAT-NNN --set accept|plan|none --reason "..."`).

| `design_gate` | Meaning | Suggest when |
| --- | --- | --- |
| `accept` | the feature cannot be accepted until its screens and the project design set are confirmed | the screens are the point (a new flow, a form people will argue about) |
| `plan` | the feature can be accepted; the coding plan waits for the same | the rules are clear, only the look is open |
| `none` | no wait | no new screens, or a small change to an existing one |

`design` in front matter tracks the drawing: `pending` (asked for), `drawn` (result checked,
waits for the user), `confirmed`, `redesign` (the user asked for changes). These keys live in
front matter, so changing them never makes an accepted feature stale. The design set keeps the
same `design` state, its answers and its handoff in `design/system/`.

## The brief

`design_handoff.py brief --mode <mode> [--feat FEAT-NNN] [--notes "..."] [--depth <d>]
[--platform <p>]`
prints it as JSON. No `--feat` means the project design set; `result`, `answer`, `confirm` and
`redesign` take the same rule.
Pass it to the design subagent whole, with its `say`: "You are the design subagent. Do the
brief. You may start your own subagents. Write only inside `allowed`. Finish with the result
JSON, and nothing else." With no subagent, follow `say_without_subagent` yourself.

| Key | Holds |
| --- | --- |
| `mode` | one of the modes above |
| `skill` | the design skill to use, or `self` |
| `skill_mode` | the mode to run the skill in, when it has modes (see below) |
| `audience` | `fusion` or `agents` ([audience.md](audience.md)) |
| `request` | the ask in one plain line, in the skill's own terms, so it routes without a routing question |
| `feature` | id, title, and the feature file's path to read (null for `system`) |
| `prepared` | `self` and `system` only: the DESIGN.md skeleton and mockup copies just written |
| `context` | paths to read first: the project, the agreed idea briefs (People, Purpose), DESIGN.md, the screen map, the feature, its design folder |
| `code_roots` | where the app's code lives, for a skill that reads code (design-engine's detection) |
| `scope` | the screens to draw (names from the screen map or the feature), or the components |
| `intent` | what the agreed spec already decides, with its source: the UI `targets` (the locked stack's UI layers with their frameworks; before the lock, only the platform), the scoped `screens` with route, entry, sign-in and milestone, the feature's acceptance `criteria` (Given/When/Then), and its Goal, Context, rules, edge cases, NFRs, UI/UX, out of scope and Decisions |
| `notes`, `depth` | the user's words for a redesign, verbatim, and how far it goes (Redesign depth) |
| `answers` | the owner's answers to the skill's own questions in this run, in their words ([The skill's own turns](#the-skills-own-turns)) |
| `rules` | the hard rules below; with a named skill, first "load and run the skill, draw nothing by hand" |
| `save` | named skill only: design only, no code, and this brief is the owner's ask to write every file the run makes to disk, with the handoff in the feature's `design/handoff.md` |
| `outputs` | design-engine only: what it makes in this run and where (a mockup per screen, the Final Prompt, DESIGN.md; the full edition also its library files), so it asks no output question. A `review` wants a report only |
| `design_set` | where DESIGN.md and the library live (`design/`). A named skill treats that folder as the project root; design-engine looks for DESIGN.md only at the repository root, `docs/` and `design/` |
| `allowed` | the only paths the subagent may write: the feature's `design/` folder (the set's `design/system/` for `system`) and `design_set`'s DESIGN.md and library |
| `result` | where to write the result JSON, and its shape |

**Rules every brief carries.**

- Draw what the spec says. Do not add features, steps or fields the spec does not have. When
  the spec is silent, choose, and list the choice under `assumptions`.
- Use the tokens and components in DESIGN.md. A new token or component goes under `asks`,
  not straight into DESIGN.md, unless the mode is `system`. **With a named skill**, the skill
  keeps its library by its own rules: it reuses before it creates, adds the component and
  screen files the scope needs and lists them under `library`. Only a change to a DESIGN.md
  token or setting goes under `asks`, since it reaches every screen.
- No spec IDs, story numbers or source paths in design files. **Agents audience, named skill:**
  each screen file lists the features and criteria it serves by ID, in its own section (with no
  screen files, the handoff does); DESIGN.md and shared library files stay free of IDs.
- Pictures (PNG, or a static HTML preview) go in the library's screens or previews folder.
- Stop and put a question under `questions` rather than guess at something the user must decide.
- **Named skill:** run its own gate and verify steps and put the score line and open findings in
  `checks`. The lead trusts them: it never redoes the skill's checks another way.
- Ask nothing `intent` or `answers` settles: they are the owner's decisions. A turn only the
  owner can settle stops the run with `needs_input` (below).
- **design-engine:** this is not an unattended run, storage is permanent, and an answer marked
  `confirms` is the owner's yes, so it locks DESIGN.md as `confirmed <date>`. No probe files in
  the project, nothing in the owner's home folder.

**Why the brief says this much.** design-engine asks only what the request, the codebase and
the library leave open, and takes intent from the request with its source. `intent` is that
request, so the routing question shrinks to what the spec really leaves open (usually the
look and the market). It makes only the outputs it is asked for, and a design-only run on a
confirmed library writes nothing to disk unless asked; `outputs` and `save` are that ask, so the
previews, the Final Prompt and DESIGN.md are there for the check and for the coding plan.

**Skill modes.** For design-engine: `system` runs `sketch` (design only, no code), `shell` and
`screens` run `continue`, `redesign` runs the mode of its depth with the notes, `review` runs
`review`. For any other skill, name the goal in plain words and let the skill choose. For `self`, follow
[design-docs.md](design-docs.md) and draw each screen as a static HTML preview.

## The skill's own turns

A design skill keeps the owner in the loop with turns of its own: design-engine asks a routing
question, offers a direction pick and confirms a pilot before it locks anything. A subagent
cannot ask, so it never guesses and never locks. It draws what the turn needs (a draft
DESIGN.md, option previews, the pilot) and ends with `status: needs_input`, each question with
its options and the Recommended one, the previews under `pictures`.

The lead shows the owner the previews and asks the questions as they are. It keeps each answer
in the owner's words: `design_handoff.py answer --feat FEAT-NNN --text "..."`. The next `brief`
carries them under `answers`, and the skill resumes at that turn (design-engine: `continue`,
or `system` resumes a draft). Answers that only the owner's own message gives; a guess or a
default is not an answer.

**One confirmation.** When the owner confirms what the skill showed (its pilot, or a redesign),
keep that answer with `--confirms`. A `done` result that passes its check is then saved as
`design: confirmed`, with no second confirmation; the owner already said yes to those
pictures. A named skill's DESIGN.md must then say `confirmed` too; when it still says `draft`, the
check names the answer and its date, and the finding goes back to the skill. Without such an
answer, or when the result carries `asks`, it stays `drawn` and the owner confirms as before.
Either way the run's answers move to `design/answers-log.md`.

## The result

The subagent writes one JSON file at the path the brief names:

```json
{
  "status": "done",
  "skill": "design-engine",
  "mode": "screens",
  "feature": "FEAT-004",
  "files": ["work/shop/FEAT-004/design/checkout.md"],
  "pictures": [{"screen": "Checkout", "path": "work/shop/FEAT-004/design/checkout.png"}],
  "library": [{"path": "design/docs/designs/screens/checkout.md", "status": "designed"}],
  "handoff": "work/shop/FEAT-004/design/handoff.md",
  "asks": [{"kind": "token", "what": "colors.warning", "why": "late payment banner"}],
  "questions": ["Should a guest see saved cards?"],
  "assumptions": ["Coupon field is collapsed by default"],
  "checks": "gate 91/100, no open findings"
}
```

Paths are relative to the project folder. A feature's own pictures live in its `design/`
folder; the design system lives in the project design set (`design/`: DESIGN.md and the
library beside it). A `system` result names no feature. `status` is `done`, `needs_input`
(questions block the rest) or `failed` (say why in `checks`).

`skill` names the skill that made the files, and must match `tooling.design_skill` (with or
without its plugin).
`handoff` (named skill) is the skill's own handoff, saved inside `allowed`: for design-engine
the direction or change summary, the Final Prompt and the Build Notes. A feature drawn by
design-engine is refused without a `Final Prompt` section there. `library` lists the
library files the run wrote, each with the skill's status; empty in the core edition. `checks` is
the skill's own score.

`design_handoff.py result [--feat FEAT-NNN] --file <result.json>` checks it: `skill` matches,
every path inside `allowed`, every picture present, every scoped screen covered. With a named
skill it also runs `check_external` on the design set in every mode: DESIGN.md carries the
skill's `settings:` block (a set with none, or with specwright's own `## Map`, was written by
hand and is refused), is confirmed, and indexes every scoped screen. A set with no library file
passes for design-engine when DESIGN.md links to none. It registers each picture as a
`mockup` asset, sets `design: drawn` and `mockups: [ASSET-NNN, ...]` in the feature's front
matter, and prints the questions and asks. Then the lead shows the user the pictures and asks:
confirm, or redesign with notes.

- Confirm: `design_handoff.py confirm --feat FEAT-NNN`.
- Redesign: `design_handoff.py redesign --feat FEAT-NNN --notes "..."` keeps the user's words
  in the feature's `design/` folder; the next `brief --mode redesign` carries them.

A `review` result draws nothing: it needs no picture, registers none and changes no design
state. Before the build it is a look at the drawing: show the owner its `checks`. After the build
[The review of the built screens](#the-review-of-the-built-screens) says what happens.

## When to draw

- The project's `system` run when the first UI feature needs it, or at intake or the first
  draft when mockups exist, once the skill is chosen. No FEAT-000 and no locked stack needed.
- A feature's `screens` run as soon as its gate is set to `accept` or `plan`: `gate` prints the
  brief to run. Draw while the owner is in the conversation, since the skill's turns need them.
- A change request's `redesign` before its tasks (above).
- After the build nothing is drawn: the review of the built screens (below) only reports. The
  set keeps its own statuses (`designed`); what is built is read from the tasks.

## What the code builds from

The repository's copy of the set comes from FEAT-000's tasks. With a named skill, a feature's
screen tasks build from the skill's own record, not from the pictures alone: the feature's
`design/handoff.md` (its Final Prompt holds the content, states, motion, acceptance and Avoid
list), DESIGN.md's tokens and conventions, and, when the library has them, the screen file for
each screen and the component files it lists. A task copies the confirmed set files its screens
add into the repository; no task draws or changes them. The coding plan names them (sw-forge `plan-detail.md`, Design
docs).

## The review of the built screens

The owner who picked a design skill at the start gets one more line in the Feature DoD of each
feature with screens:

    - Design review: <skill> compares the running screens with the mockups and DESIGN.md; every difference is fixed, or kept with a reason

- **When the line is there.** The feature has screens, and `tooling.design_skill` names a skill.
  With `self`, with nobody chosen, or without screens there is no line and no question. A plan
  whose tasks change no screen says `Design review: None — <reason>`. A plan already past
  `draft` without the line keeps the older rule.
- **When it runs.** Once every task is done and before the feature is `done`, because a built
  feature changes only by a change request. `forge.py session end` and `verify` read the saved
  record; `--dod` alone does not close this line.

**Steps.** `design_handoff.py review --feat FEAT-NNN` shows the state and the next one at any time.

1. Start the app in development (`review.run` has the command and the address), never in
   production and never with real data. Run `brief --mode review --feat FEAT-NNN --url <address>`
   and give it whole to a subagent that built and drew none of it.
2. The skill looks at each running screen, the mockups and DESIGN.md. **Nothing is right in
   advance**, also not a confirmed design. What the agreed spec decides stands. Each
   difference gets a proof and one verdict:

   | Verdict | Means | Then |
   | --- | --- | --- |
   | `screen` | the built screen is wrong | the code changes |
   | `design` | the mockup or DESIGN.md is wrong | the design changes |
   | `both` | both are wrong | the design changes, then the code |
   | `fine` | both hold up | nothing changes; the reason is kept |

3. `result --feat FEAT-NNN --file <result.json>` checks it and saves the record (`design/review.json`).
   A screen that nobody saw running, or a difference without a proof, goes back to the skill.
4. **The owner picks.** Show every difference with its verdict, proof and capture, the `fine`
   ones too, and ask once for all. Save their answer: `review --decide yes` takes the verdicts as
   they stand, `--decide "D2=design:<what they want instead>"` overrules one,
   `--decide "D3=keep:<their reason>"` keeps one. The lead never picks for them, and never softens
   a verdict on the way.
5. **A shared part asks again.** A change of a DESIGN.md token, or of a rule or component that
   other screens share, reaches all of them, so `yes` does not cover it. Show the screens under `affects`, ask for that change alone,
   and save `--token D2`.
6. **The design first.** A picked `design` or `both` becomes a redesign with these notes: run
   `brief --mode redesign` through the skill, check the result, confirm. Copy the changed files of
   the set into the repository. Then change the code, and run the tests again.
7. **One re-check.** Run the review brief again: it holds only the changed screens and the open
   differences. There is no third round. What is still wrong goes to the owner: keep it with a
   reason, or fix it and save what the screen shows now (`review --fixed D1 --proof "..."`).

- **A change request** to a feature with screens gets the line in its own plan
  (`chain.py draft … --cr CR-NNN --layer plan` writes it; `None — <reason>` when no task
  changes a screen, and no line when every task names a layer without one). Its last task stays
  open until the review is closed, because the change lands with that task. Add `--cr CR-NNN` to
  each command; the record is `design/review-CR-NNN.json`, and what the owner kept before is not
  reported again.
- **The app cannot be started, or a screen cannot be seen:** the result is `failed` and nothing
  is saved. Settle what is missing. Only the owner may leave the review out, with a reason in
  their words: `review --skip --reason "..."`.
- **Nobody is there to answer** (an unattended run): run the review, save the record and stop.
  The feature stays `in-development` and says what it waits for; other work goes on. Never pick,
  keep or skip in the owner's place, unless they handed that choice over in this session.
- **A screen changes after the review was closed** (a task with a UI layer starts again): the
  screens are looked at once more. The owner may ask for that too (`review --again`).
- On request, `brief --mode review` also works without the line: it reports and saves nothing.

## Several features at once

Use `batch.py start --round design`: one design subagent per feature, each held to its own
paths, the same way the features round works ([parallel-writers.md](parallel-writers.md)).
