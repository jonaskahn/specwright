#!/usr/bin/env python3
"""Hand a feature's design to the named design skill, then check what it brings back.

The lead never draws without the skill. It prints a brief, gives it whole to one design
subagent (which may start its own), or, when no subagent is available or allowed, runs the
named skill in its own conversation; then it checks the result file
(references/design-handoff.md).

    design_handoff.py brief --mode system|shell|screens|redesign|review [--feat FEAT-NNN]
                            [--notes TEXT] [--depth keep|screen|product]
                            [--platform web|mobile|desktop ...]
                                                       the brief, as JSON
    design_handoff.py brief --mode review --feat FEAT-NNN [--cr CR-NNN] [--url ADDRESS]
                                                       once every task is done: compare the
                                                       running screens with the mockups and
                                                       DESIGN.md; the second run is the re-check
    design_handoff.py result [--feat FEAT-NNN] [--cr CR-NNN] --file RESULT.json
                                                       check the result; register the pictures
                                                       as mockup assets; design: drawn
    design_handoff.py gate --feat FEAT-NNN --set accept|plan|none [--reason TEXT]
                                                       what waits for the design (owner decides)
    design_handoff.py confirm [--feat FEAT-NNN]        the owner confirmed the pictures
    design_handoff.py redesign [--feat FEAT-NNN] --notes TEXT [--depth keep|screen|product]
                                                       the owner asked for changes; the depth
                                                       is how far they go: keep the look, a
                                                       new look for these screens, or (no
                                                       --feat) for the whole product
    design_handoff.py answer [--feat FEAT-NNN] --text TEXT [--confirms]
                                                       the owner's answer to the skill's own
                                                       question; --confirms when it confirms
                                                       what the skill showed
    design_handoff.py review --feat FEAT-NNN [--cr CR-NNN]
                             [--decide D1=screen|design|both | D1=keep:<reason> | yes ...]
                             [--token D1 ...] [--fixed D1 --proof TEXT]
                             [--skip --reason TEXT | --again]
                                                       the review of the built screens: with no
                                                       option its state and next step; else the
                                                       owner's picks, in their words. `yes` takes
                                                       every verdict as it stands; a change of a
                                                       shared token needs its own --token
    design_handoff.py status                           the design set and every feature with
                                                       design keys

No --feat means the project design set (`design/`: DESIGN.md and the library), drawn in
`system` mode. It belongs to the BA line and needs no FEAT-000 and no locked stack: unlocked,
the brief takes the platform from --platform (kept for later briefs).

Writes: the feature's front matter (`design_gate`, `design`, `mockups`) or the design set's
`system/state.json`, the asset registry and inputs/assets/ (result), the feature's design/
folder or the set's system/ folder (redesign notes, owner answers). Never the feature body.
Exit codes: 0 done, 1 refused or the result has findings, 2 usage or unreadable workspace.
"""

from __future__ import annotations

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402

import batch  # noqa: E402
import parallel_guard  # noqa: E402
import store  # noqa: E402

from kitlib import (  # noqa: E402
    audience,
    changes,
    coderoots,
    design,
    designflow,
    designreview,
    frontmatter,
    increment,
    live,
    markdown,
    paths,
    progress,
    runapp,
    skeleton,
    stack,
    task_validation,
    workspace,  # noqa: E402
)

MODES = ("system", "shell", "screens", "redesign", "review")
PLATFORMS = ("web", "mobile", "desktop")
RESULT_STATES = ("done", "needs_input", "failed")
# How each mode reads in design-engine's own words; any other skill gets the goal in plain words.
ENGINE_MODES = {
    "system": "sketch (design only, no code)",
    "shell": "continue",
    "screens": "continue",
    "review": "review",
}
# How far a redesign goes, and design-engine's mode for it (design-handoff.md, Redesign depth).
DEPTHS = {"keep": "tune", "screen": "reshape · screen", "product": "reshape"}
NOTES = "redesign-notes.md"
_DEPTH = re.compile(r"^<!-- depth: (\w+) -->\n+")
RULES = (
    "Draw what the spec says. Add no feature, step or field it does not have; when it is "
    "silent, choose and list the choice under assumptions.",
    "Use the tokens and components in DESIGN.md. A new token or component goes under asks, "
    "unless the mode is system.",
    "No spec IDs, story numbers or source paths in design files.",
    "Pictures (PNG, or a static HTML preview) go in the allowed folders only.",
    "Put a question under questions rather than guess at something the owner must decide.",
    "You may start your own subagents. Finish with the result JSON and nothing else.",
)
# A named skill keeps its own library: it adds components and screens by its own rules, and
# only a token change outside `system` needs the owner (it reaches every screen).
SKILL_LIBRARY_RULE = (
    "Keep the library by {skill}'s own rules: reuse before create, and add the components and "
    "screen files this scope needs, listing each under library. "
)
TOKENS_RULE = "A change to a DESIGN.md token or setting goes under asks."
TOKENS_SAID_YES = (
    "The owner said yes to changing {tokens} in DESIGN.md: change them there and leave them out "
    "of asks. Every other token stays."
)
SET_TOKENS_RULE = (
    "This run draws the design set, so DESIGN.md's tokens and settings are its to change."
)
# The agents audience: screen files name what they serve, so a coding agent can trace them.
TRACE_RULE = (
    "No spec IDs or source paths in DESIGN.md or shared library files. Each screen file lists "
    "the stories and acceptance criteria it serves, by ID, in its own section."
)
# A named skill's checks are the checks: report them, never rerun them by other means.
SKILL_CHECKS_RULE = (
    "Run {skill}'s own gate and verify steps on what you drew; put their score line and open "
    "findings in checks. The lead trusts them and does not redo them."
)
# When `skill` names an installed skill: it draws, nobody draws by hand.
SKILL_RULE = (
    "Load the skill {skill} (Skill tool) and run it; every design file and picture comes from "
    "that run. Never write DESIGN.md, a library file or a preview by hand, and never fall back "
    "to drawing without the skill. If {skill} cannot be loaded, stop with status failed."
)
# Said to whoever runs the brief: a design subagent, or the lead itself when subagents are off.
SAY = (
    "You are the design subagent. Do the brief. You may start your own subagents. "
    "Write only inside `allowed`. Finish with the result JSON, and nothing else."
)
SAY_INLINE = (
    "No subagent is available or allowed: do the brief yourself in this conversation, under "
    "the same rules. Write only inside `allowed`, then write the result JSON and check it."
)
# The skill's own human turns (a routing question, a direction pick, a pilot confirmation) stay
# with the owner. A subagent cannot ask, so it stops and hands them up; the lead asks and passes
# the answers into the next brief.
TURNS = (
    "Ask nothing the intent block or the answers settle; take them as the owner's decisions "
    "(intent from the agreed spec, answers in the owner's words). When the skill reaches a turn "
    "that only the owner can settle (its routing question, direction pick or pilot "
    "confirmation), do not guess and do not lock: draw what the turn needs (draft DESIGN.md, "
    "option previews, the pilot), then finish with status needs_input, each question in "
    "questions with its options and the Recommended one, and the previews under pictures. The "
    "lead asks the owner and runs a new brief with the answers; resume at that turn."
)
# design-engine only: what its host file asks about this place, answered. A subagent looks
# unattended to it, and an unattended run locks nothing.
ENGINE_OWNER_RULE = (
    "This is not an unattended run. The owner is reached through the lead: a question ends the "
    "run with needs_input and comes back answered in the next brief. Storage is permanent. "
    "intent, notes and answers are the owner's own decisions, passed on by the lead: tag them "
    "[user]. An answer with confirms: true is the owner's yes to what the last run showed: lock "
    "it and set settings.status in DESIGN.md to `confirmed <the date of that answer>`. A new "
    "design or a new look with no such answer stays a draft and ends with the confirmation "
    "question."
)
ENGINE_PLACES_RULE = (
    "Write nothing outside allowed: no .design-engine/ folder in the project and nothing in "
    "the owner's home folder. The answer to both questions is no for this run. Captures, probe "
    "files and scan output go in a temp folder that you delete at the end."
)
ENGINE_TRACE = (
    " Without screen files (the core edition), that list goes in the handoff, under `Serves`."
)
# Said in the skill's own words, so it routes without a routing question.
REQUEST = {
    "system": "Design the design system for {title}: direction, DESIGN.md and the library.",
    "shell": "Design the app shell for {title}: navigation, header, empty screens {screens}.",
    "screens": 'Design the screens {screens} for the feature "{title}".',
    "redesign": 'Change the design of {target} for "{title}" as the owner\'s notes say.',
    "review": 'Review the design of {target} for "{title}" against DESIGN.md; no new screens.',
}
# A redesign that goes past the current look says so.
REQUEST_DEPTH = {
    "screen": 'Give {target} a new look for "{title}", as the owner\'s notes say. The other '
    "screens stay as they are.",
    "product": "Give the whole of {title} a new look, as the owner's notes say.",
}
SAVE = (
    "Design only: no application code. This brief is the owner's ask to save, so write every "
    "file this run makes or changes to disk inside `allowed`: DESIGN.md and the library "
    "(screen files, component files, previews), and the handoff (direction or change "
    "summary, Final Prompt, Build Notes) to {handoff}."
)
# design-engine makes only the outputs it is asked for, so the brief names them (`outputs`).
ENGINE_SAVE = (
    "Design only: no application code. This brief is the owner's ask to save, so write every "
    "file named under outputs to disk inside `allowed`, and the handoff ({parts}) to {handoff}."
)
ENGINE_REVIEW = (
    "Report only: write nothing but the result JSON. The score line and the open findings go "
    "in checks. Save nothing under Learn, and ask no next step."
)


# The review of the built screens (kitlib/designreview.py): its own request, voice and rules.
REQUEST_BUILT = (
    'Compare the running screens {target} of "{title}" with their mockups and with DESIGN.md, '
    "and say which of them is right where they differ. Report only."
)
REQUEST_AGAIN = (
    'Look again at the running screens {target} of "{title}": is each difference under '
    "review.differences fixed now? Report only."
)
SAY_REVIEW = (
    "You are the design reviewer. You drew and built none of this. Do the brief. You may start "
    "your own subagents. Write only inside `allowed`. Finish with the result JSON, and nothing "
    "else."
)
REVIEW_SKILL_RULE = (
    "Load the skill {skill} (Skill tool) and run its review on the running screens; with no "
    "review of its own, use its checks. If {skill} cannot be loaded, stop with status failed."
)
REVIEW_RULES = (
    "Look at each running screen yourself, at review.run, in the widths and themes the design "
    "names. Never judge from the code or from the pictures alone. A screen you cannot see: stop "
    "with status failed, and say in checks what is missing.",
    "Nothing is right in advance: not the running screen, not the mockup, not DESIGN.md, also "
    "when it is confirmed. Judge a difference by what helps the person who uses the screen. "
    "What the agreed spec under intent decides is settled: the side that breaks it is wrong. "
    "Something all three share can be wrong too.",
    "Give every difference one verdict: screen (the built screen is wrong), design (the mockup "
    "or DESIGN.md is wrong), both, or fine (both hold up, with the reason).",
    "Give every difference a proof someone else can check: the element with its measured value, "
    "the place in a capture, or file and line. When you are not sure, say so in the proof.",
    "Name the smallest fix. A fix that changes a DESIGN.md token or setting, or a rule or "
    "component that other screens share, names it under token, and lists under affects every "
    "screen that uses it, in every feature.",
    "Leave out what stands under review.kept: the owner accepted it.",
    "Change nothing: no code, no design file. There is no turn for the owner in a review.",
)
REVIEW_AGAIN_RULE = (
    "Answer each entry of review.differences by its id, with fixed true or false and a new "
    "proof. Add a new difference only when the change itself caused it."
)
ENGINE_REVIEW_PLACES = (
    "Write nothing outside allowed: no .design-engine/ folder in the project and nothing in the "
    "owner's home folder. Keep a capture only where it proves a difference; probe files, scan "
    "output and every other capture go in a temp folder that you delete at the end."
)
REVIEW_SAVE = (
    "Report only: write nothing but the result JSON and the captures that prove a difference, "
    "in {captures}. The score line goes in checks, each finding is a difference. Save nothing "
    "under Learn, and ask no next step."
)

PROMPT_WHY = "the coding plan builds from it, so run the brief's prompt output"


class Refused(ValueError):
    """Understood, but not allowed now (exit 1)."""


def _feature_fm(base: Path, feat: str | None) -> dict:
    if feat is None:
        return {"title": _project_name(base)}
    doc = paths.feature_doc(base, feat)
    if not doc.is_file():
        raise Refused(f"{feat} has no feature file in this project")
    return frontmatter.parse(doc.read_text(encoding="utf-8")).fm or {}


def _project_name(base: Path) -> str:
    return str(workspace.load(base / workspace.FLAT_MANIFEST).get("name") or "the product")


def _screen_maps(base: Path) -> list[Path]:
    return sorted(base.glob(f"work/*/*/{skeleton.SCREEN_MAP}"))


def _kind(base: Path, feat: str | None) -> str:
    """The mode a drawing runs in: system for the project design set (no feature), shell for a
    feature with a screen map, screens otherwise."""
    if feat is None:
        return "system"
    if (paths.feature_dir(base, feat) / skeleton.SCREEN_MAP).is_file():
        return "shell"
    return "screens"


def _scope(base: Path, feat: str | None, kind: str) -> list[str]:
    """The screens to draw: the whole map for the shell, the feature's own rows otherwise."""
    if kind == "system" or feat is None:
        return []
    if kind == "shell":
        rows = skeleton.read_screen_map(paths.feature_dir(base, feat) / skeleton.SCREEN_MAP)
        return [r.get("Screen", "") for r in rows if r.get("Screen")]
    found = []
    for path in _screen_maps(base):
        for row in skeleton.read_screen_map(path):
            if feat in (row.get("Features") or "") and row.get("Screen"):
                found.append(row["Screen"])
    return found


def _tooling(root: Path, scope: str) -> dict:
    return (stack.load(stack.path_for(root, scope)) or {}).get("tooling") or {}


def _skill(root: Path, scope: str) -> str | None:
    return design.skill_of(_tooling(root, scope))


# Feature sections a design reads, in the feature's order; any one may be absent.
INTENT_SECTIONS = (
    "Goal",
    "Context",
    "Business rules",
    "Edge cases and error behavior",
    "Non-functional",
    "UI/UX",
    "Out of scope",
    "Decisions",
)


def _targets(root: Path, scope: str, base: Path) -> list[dict]:
    """What the design is for. A locked stack: its UI layers with their frameworks. Otherwise
    only the platform (web, mobile, desktop): the one the owner named from the idea, else the
    one each proposed UI layer implies."""
    profile = stack.load(stack.path_for(root, scope)) or {}
    layers = profile.get("layers") or {}
    locked = profile.get("status") == "locked"
    out = []
    for layer in design.ui_layers(profile):
        info = layers.get(layer) or {}
        kind = skeleton.kind_of(layer, info)
        row = {"layer": layer, "platform": kind if kind in PLATFORMS else "web"}
        for key in ("framework", "language") if locked else ():
            if info.get(key):
                row[key] = info[key]
        out.append(row)
    named = designflow.state(base, None)["platforms"]
    if named and not locked:
        return [{"platform": p} for p in named]
    return out or [{"platform": p} for p in named]


def _platforms(root: Path, scope: str, base: Path, given: list[str] | None) -> None:
    """Keep the platform the owner named; refuse a brief that knows none (design-handoff.md,
    The brief: the platform alone is enough before the stack is locked)."""
    if given:
        bad = [p for p in given if p not in PLATFORMS]
        if bad:
            raise ValueError(f"--platform is one of {', '.join(PLATFORMS)}, not {bad[0]}")
        designflow.update(base, None, {"platforms": sorted(set(given))})
    if not _targets(root, scope, base):
        raise Refused(
            "the design needs its platform: the stack is not locked, so name it from the idea "
            "with --platform web|mobile|desktop (repeat it for several)"
        )


def _code_roots(root: Path, scope: str, base: Path) -> list[str]:
    """Where the app's code lives, relative to the project folder, for the skill to read."""
    try:
        found = coderoots.all_roots(root, scope)
    except Exception:  # noqa: BLE001 - a missing or odd manifest only means no roots
        return []
    out = []
    for folder in found:
        try:
            out.append(Path(os.path.relpath(folder, base)).as_posix())
        except ValueError:
            continue
    return out


def _intent(root: Path, scope: str, base: Path, feat: str | None, kind: str, scope_rows: list[str]):
    """What the agreed spec already decides, each with its source: the skill takes these as the
    owner's intent and does not ask them again (design-handoff.md, The brief)."""
    if feat is None:
        return {
            "source": "the agreed idea briefs and the screen maps (context)",
            "targets": _targets(root, scope, base),
            "screens": [],
            "criteria": [],
            "sections": {},
        }
    doc = paths.feature_doc(base, feat)
    body = frontmatter.parse(doc.read_text(encoding="utf-8")).body
    parts = markdown.sections(body)
    sections = {}
    for name in INTENT_SECTIONS:
        part = parts.get(name)
        text = part.text.strip() if part else ""
        if text and text.lower() not in ("none", "none."):
            sections[name] = text
    criteria = [
        {"id": c.id, "title": c.title, "text": " ".join(c.text.split())}
        for c in markdown.ac_blocks(parts.get("Acceptance criteria")).values()
    ]
    wanted = {_slug(s) for s in scope_rows}
    screens = []
    for path in _screen_maps(base):
        for row in skeleton.read_screen_map(path):
            name = row.get("Screen") or ""
            if name and _slug(name) in wanted:
                screens.append(
                    {
                        "screen": name,
                        "route": row.get("Route", ""),
                        "reached_from": row.get("Reached from", ""),
                        "signed_in": row.get("Signed in", ""),
                        "milestone": row.get("Milestone", ""),
                        "features": row.get("Features", ""),
                        "mockup": row.get("Mockup", ""),
                    }
                )
    return {
        "source": f"the agreed spec ({doc.relative_to(base).as_posix()})",
        "targets": _targets(root, scope, base),
        "screens": screens,
        "criteria": criteria,
        "sections": sections,
    }


def _design_set(base: Path, skill: str | None) -> dict | None:
    """The project design set: DESIGN.md and the library beside it, one place for a named
    skill (settings.library) and for `self` (docs/design/). None while nobody draws."""
    if not skill:
        return None
    folder = paths.design_set_dir(base)
    if skill == design.SELF:
        library = design.DOCS
    elif (folder / design.DESIGN_FILE).is_file():
        library = design.library_of(folder, skill)
    else:
        library = design.ENGINE_LIBRARY if design.is_engine(skill) else design.DOCS
    rel = folder.relative_to(base).as_posix()
    return {
        "root": rel,
        "design_md": f"{rel}/{design.DESIGN_FILE}",
        "library": f"{rel}/{library}",
        "folder": folder,
    }


def _result_path(feat: str | None, cr: str | None = None) -> str:
    return f"{paths.RUN}/work/design-{cr or feat or designflow.SYSTEM}.json"


def _captures(base: Path, feat: str) -> str:
    """Where the captures of a review of the built screens go, relative to the project."""
    return (designflow.folder(base, feat) / "review").relative_to(base).as_posix()


def _built(base: Path, feat: str | None, cr: str | None) -> bool:
    """The screens can be seen running: every task of the feature is done. A change request
    lands with its last task, so its review comes while that one is still open."""
    if feat is None:
        return False
    blocks = changes.task_blocks(base, feat, cr) if cr else progress.task_blocks(base, feat)
    states = [markdown.task_progress(b) for b in blocks.values()]
    if cr:
        return bool(states) and all(s in ("in-progress", "done") for s in states)
    return bool(states) and all(s == "done" for s in states)


def _recorded(base: Path, feat: str, cr: str | None) -> bool:
    """The review counts for `done`: the plan's DoD asks for it and the work is still open."""
    if not designreview.needed(base, feat, cr):
        return False
    if cr:
        return str(changes.state_of(base, feat, cr)["status"]) not in changes.CLOSED
    return not increment.built(base, feat)


def allowed_review(base: Path, feat: str, cr: str | None) -> list[str]:
    """A review of the built screens writes its report and the captures that prove it."""
    return [f"{_captures(base, feat)}/**", _result_path(feat, cr)]


def allowed(base: Path, feat: str | None, skill: str | None) -> list[str]:
    """The paths a design run may write: the feature's own design folder (the set's system/
    folder for the set itself) and result file, and DESIGN.md with the library, since the
    skill keeps its screens and previews there (design-engine: `settings.library`, default
    docs/designs/, or `previews/` beside a DESIGN.md that has no library)."""
    if feat is None:
        rel = designflow.folder(base, None).relative_to(base).as_posix()
        out = [f"{rel}/**", _result_path(None)]
    else:
        out = batch.allow_patterns(base, feat, "design")
    found = _design_set(base, skill)
    if found:
        extras = [found["design_md"], f"{found['library']}/**"]
        if design.is_engine(skill):
            extras.append(f"{found['root']}/previews/**")
        for extra in extras:
            if extra not in out:
                out.append(extra)
    return out


def _draft(found: dict | None) -> bool:
    """The skill's DESIGN.md exists but is not confirmed yet: a pilot waits for the owner."""
    if not found or not (found["folder"] / design.DESIGN_FILE).is_file():
        return False
    text = (found["folder"] / design.DESIGN_FILE).read_text(encoding="utf-8")
    settings = (frontmatter.parse(text).fm or {}).get("settings") or {}
    return isinstance(settings, dict) and str(settings.get("status") or "") == "draft"


def _set_problem(base: Path, skill: str, found: dict) -> str | None:
    """Why shell and screens cannot build on the project design set yet, or None. They wait
    for the set (BA work), never for FEAT-000."""
    if skill != design.SELF:
        # Screens build on the skill's own design system; a hand-made one is not a base.
        problems = [
            f
            for f in design.check_external(found["folder"], skill=skill)
            if "settings block" in f or "'## Map'" in f or "is missing" in f
        ]
        if problems:
            return f"the design set is not {skill}'s yet ({problems[0]})"
    elif not (found["folder"] / design.DESIGN_FILE).is_file():
        return f"{found['design_md']} is missing"
    return designflow.set_waits(base)


def _prepare_self(base: Path, root: Path, scope: str, found: dict) -> list[str]:
    """`self` starts the set from the DESIGN.md skeleton with the mockups copied in
    (design-docs.md, Fill it without guessing); a set already there is kept."""
    mode = _tooling(root, scope).get("design")
    screens = mode if mode in design.SCREEN_MODES else "per-feature"
    if screens == "foundation" and not design.has_mockups(base):
        screens = "per-feature"
    written = design.write_skeleton(
        found["folder"], _project_name(base), design.visual_assets(base), screens
    )
    return [f"{found['root']}/{w}" for w in written]


def _save_notes(folder: Path, notes: str, depth: str | None) -> None:
    """The owner's words for a redesign, with the depth on a comment line above them."""
    folder.mkdir(parents=True, exist_ok=True)
    head = f"<!-- depth: {depth} -->\n\n" if depth else ""
    (folder / NOTES).write_text(head + notes.strip() + "\n", encoding="utf-8")


def _saved_notes(folder: Path) -> tuple[str | None, str | None]:
    """(notes, depth) of the last redesign, or (None, None)."""
    path = folder / NOTES
    if not path.is_file():
        return None, None
    text = path.read_text(encoding="utf-8")
    found = _DEPTH.match(text)
    depth = found.group(1) if found and found.group(1) in DEPTHS else None
    return _DEPTH.sub("", text).strip() or None, depth


def _depth_problem(depth: str | None, feat: str | None) -> str | None:
    """Why this depth does not fit what is redesigned, or None."""
    if depth == "product" and feat:
        return (
            "a new look for the whole product changes the project design set: run redesign and "
            "brief without --feat, then bring each feature along"
        )
    if depth == "screen" and not feat:
        return "--depth screen names a feature's screens: add --feat FEAT-NNN"
    return None


def _ask_depth(feat: str | None) -> str:
    """What the lead does when a redesign for design-engine has no depth yet."""
    other = "screen (a new look for these screens only)" if feat else "product (a new look)"
    return (
        "settle how far the redesign goes and pass --depth: keep (the look stays, the named "
        f"things change) or {other}. Take it from the owner's words; when they name no depth, "
        "ask once, with the smallest one that fits their reason as Recommended"
    )


def _engine_outputs(mode: str, kind: str, found: dict, handoff: str) -> dict:
    """What design-engine makes in this run, and where. Naming it leaves its own output
    questions with nothing to ask, in either edition (design-handoff.md, The brief)."""
    if mode == "review":
        return {"want": ["report"]}
    out = {
        "want": ["mockup", "docs"] if kind == "system" else ["mockup", "prompt", "docs"],
        "mockup": (
            "one self-contained HTML page per screen "
            + ("of the pilot: " if kind == "system" else "in scope: ")
            + f"{found['library']}/previews/<screen>.html"
        ),
        "docs": (
            f"{found['design_md']} with its tokens, settings, and Components and Screens index rows"
            if kind == "system"
            else f"{found['design_md']}, with a Components and a Screens index row for all this "
            "run draws. Read it again just before you change it, and touch only this run's "
            "rows: another run may work on the same file"
        ),
        "library": (
            "full edition (extras/ is installed): yes, the full library, one file per "
            f"foundation, component and screen in {found['library']}/. Core edition: DESIGN.md "
            "alone is complete; put `—` in the file column and link to no library file"
        ),
        "settled": "this is the whole choice: ask no output question, first or last",
    }
    if kind != "system":
        out["prompt"] = (
            f"the Final Prompt, in {handoff}, under a heading that says `Final Prompt` in "
            "English: the coding plan builds from it"
        )
    return out


def _review_scope(base: Path, feat: str, cr: str | None) -> tuple[list[str], list[str]]:
    """(screens in scope, screens that must be seen). A shell is one frame around many empty
    slots, and a change request names its own screens: there one seen screen is enough."""
    kind = _kind(base, feat)
    homes = [feat]
    if cr:
        fm = frontmatter.parse(paths.cr_file(base, feat, cr).read_text(encoding="utf-8")).fm or {}
        homes = changes.affected(fm, feat)
    screens = list(dict.fromkeys(s for f in homes for s in _scope(base, f, _kind(base, f))))
    return screens, screens if kind == "screens" and not cr else []


def _mockups(base: Path, feat: str) -> list[dict]:
    files = task_validation.asset_files(base)
    return [
        {"asset": a, "path": f"{paths.ASSETS}/{files[a]}"}
        for a in designflow.state(base, feat)["mockups"]
        if files.get(a)
    ]


def _drawn(base: Path, found: dict, screens: list[str]) -> list[str]:
    """DESIGN.md, and what the library holds about these screens: their files and previews."""
    out = [found["design_md"]] if (found["folder"] / design.DESIGN_FILE).is_file() else []
    library = base / found["library"]
    for name in dict.fromkeys(map(_slug, screens)):
        for path in (library / f"screens/{name}.md", *sorted(library.glob(f"previews/{name}.*"))):
            if path.is_file():
                out.append(path.relative_to(base).as_posix())
    return out


def _change_words(base: Path, feat: str, cr: str) -> dict:
    parsed = frontmatter.parse(paths.cr_file(base, feat, cr).read_text(encoding="utf-8"))
    why = markdown.sections(parsed.body).get("Why")
    return {
        "id": cr,
        "title": (parsed.fm or {}).get("title"),
        "why": why.text.strip() if why else "",
        "file": paths.cr_file(base, feat, cr).relative_to(base).as_posix(),
        "note": "report only differences on the screens this change touches",
    }


def built_brief(root: Path, scope: str, base: Path, feat: str, cr: str | None, url: str | None):
    """The brief for the review of the built screens: what runs where, and no side is right in
    advance. The plan's DoD asks for it (kitlib/designreview.py); without that line it is a
    look on request that saves nothing."""
    skill = _skill(root, scope)
    counts = _recorded(base, feat, cr)
    screens, _ = _review_scope(base, feat, cr)
    round_, open_ = 1, []
    if counts:
        try:
            round_ = designreview.next_round(base, feat, cr)
        except ValueError as exc:
            raise Refused(str(exc)) from exc
        record = designreview.load(base, feat, cr)
        if round_ > 1 and record:
            screens = designreview.recheck_screens(record, screens)
            keys = ("id", "screen", "what", "fix", "decision", "proof")
            open_ = [{k: d.get(k) for k in keys} for d in designreview.to_fix(record)]
    run = runapp.of(root, scope)
    if url:
        run["url"] = url
    run["how"] = (
        "the lead starts the app in development and gives the address it prints (--url); never "
        "production, never real data"
    )
    engine = design.is_engine(skill)
    rules = list(REVIEW_RULES) + ([REVIEW_AGAIN_RULE] if round_ > 1 else [])
    if skill != design.SELF:
        rules.insert(0, REVIEW_SKILL_RULE.format(skill=skill))
    if engine:
        rules.append(ENGINE_REVIEW_PLACES)
    found = _design_set(base, skill)
    folder = designflow.folder(base, feat)
    context = ["project.yaml"]
    context += [p.relative_to(base).as_posix() for p in sorted(base.glob(f"{paths.IDEAS}/*.md"))]
    context += [p.relative_to(base).as_posix() for p in _screen_maps(base)]
    context.append(paths.feature_doc(base, feat).relative_to(base).as_posix())
    if (folder / designflow.HANDOFF).is_file():
        context.append((folder / designflow.HANDOFF).relative_to(base).as_posix())
    context += _drawn(base, found, screens)
    title = _feature_fm(base, feat).get("title") or feat
    listed = ", ".join(screens) or "of this feature"
    captures = _captures(base, feat)
    difference = {
        "screen": "<name>",
        "what": "<what differs, in one line>",
        "proof": "<element and measured value, capture and place, or file:line>",
        "verdict": "|".join(designreview.VERDICTS),
        "fix": "<the smallest change; not for fine>",
        "reason": "<fine only: why it may stay>",
        "token": "<only when the fix changes a shared part of DESIGN.md: its name>",
        "affects": ["<every screen that uses it>"],
    }
    answer = {"id": "D1", "fixed": "true|false", "proof": "<what the screen shows now>"}
    who = audience.profile(base)["audience"]
    return {
        "mode": "review",
        "skill": skill,
        "skill_mode": ENGINE_MODES["review"] if engine else None,
        "depth": None,
        "audience": who,
        "request": (REQUEST_AGAIN if round_ > 1 else REQUEST_BUILT).format(
            title=title, target=listed
        ),
        "feature": {
            "id": feat,
            "title": title,
            "file": paths.feature_doc(base, feat).relative_to(base).as_posix(),
            "kind": _kind(base, feat),
        },
        "change": _change_words(base, feat, cr) if cr else None,
        "context": context,
        "code_roots": _code_roots(root, scope, base),
        "scope": screens,
        "intent": _intent(root, scope, base, feat, _kind(base, feat), screens),
        "review": {
            "round": round_,
            "counts_for_done": counts,
            "run": run,
            "mockups": _mockups(base, feat),
            "verdicts": designreview.VERDICTS,
            "differences": open_,
            "kept": designreview.kept(base, feat),
        },
        "rules": rules,
        "save": REVIEW_SAVE.format(captures=captures),
        "outputs": {"want": ["report"]} if engine else None,
        "design_set": {k: found[k] for k in ("root", "design_md", "library")},
        "allowed": allowed_review(base, feat, cr),
        "result": {
            "path": _result_path(feat, cr),
            "paths_relative_to": "the project folder",
            "shape": {
                "status": "done|failed",
                "skill": skill,
                "mode": "review",
                "feature": feat,
                "round": round_,
                "reviewed": [{"screen": "<name>", "seen": "<address or device, size, theme>"}],
                "differences": ([answer] if open_ else []) + [difference],
                "files": ["<capture that proves a difference>"],
                "checks": "<the skill's score line, or why the screens could not be seen>",
            },
        },
        "say": SAY_REVIEW,
        "say_without_subagent": SAY_INLINE,
    }


def brief(
    root: Path,
    scope: str,
    base: Path,
    mode: str,
    feat: str | None,
    notes: str | None,
    platforms: list[str] | None = None,
    depth: str | None = None,
):
    skill = _skill(root, scope)
    if not skill:
        raise Refused(
            "no design skill is chosen: foundation.py set --design-skill <name>|self "
            "(references/design-handoff.md, Who draws)"
        )
    if mode == "system" and feat:
        raise Refused("--mode system draws the project design set: it takes no --feat")
    if mode in ("shell", "screens") and not feat:
        raise Refused(f"--mode {mode} needs --feat FEAT-NNN")
    fm = _feature_fm(base, feat)
    kind = _kind(base, feat)
    if mode in ("system", "shell", "screens") and mode != kind:
        raise Refused(f"{feat} draws in {kind} mode, not {mode}")
    _platforms(root, scope, base, platforms)
    found = _design_set(base, skill)
    if kind != "system" and mode != "review":
        problem = _set_problem(base, skill, found)
        if problem:
            raise Refused(f"{problem}; run design_handoff.py brief --mode system first")
    prepared = (
        _prepare_self(base, root, scope, found) if skill == design.SELF and kind == "system" else []
    )
    engine = design.is_engine(skill)
    if mode == "redesign":
        saved, saved_depth = _saved_notes(designflow.folder(base, feat))
        if not notes:
            notes, depth = saved, depth or saved_depth
        if not notes:
            raise Refused("a redesign needs the owner's notes: --notes TEXT")
        problem = _depth_problem(depth, feat)
        if problem:
            raise Refused(problem)
        if engine and not depth:
            raise Refused(_ask_depth(feat))
    else:
        depth = None
    context = ["project.yaml"]
    # The agreed idea briefs hold the People and the Purpose: who the design is for.
    context += [p.relative_to(base).as_posix() for p in sorted(base.glob(f"{paths.IDEAS}/*.md"))]
    if (found["folder"] / design.DESIGN_FILE).is_file():
        context.append(found["design_md"])
    context += [p.relative_to(base).as_posix() for p in _screen_maps(base)]
    if feat:
        context.append(paths.feature_doc(base, feat).relative_to(base).as_posix())
    context += [
        p.relative_to(base).as_posix()
        for p in sorted(designflow.folder(base, feat).glob("*"))
        if p.is_file() and p.suffix != ".json"
    ]
    result = _result_path(feat)
    who = audience.profile(base)
    rules = list(RULES)
    if skill != design.SELF:
        rules[1] = SKILL_LIBRARY_RULE.format(skill=skill)
        rules[1] += SET_TOKENS_RULE if kind == "system" else TOKENS_RULE
        rules.insert(0, SKILL_RULE.format(skill=skill))
        rules.append(SKILL_CHECKS_RULE.format(skill=skill))
        if who["design_trace"]:
            rules[rules.index(RULES[2])] = TRACE_RULE + (ENGINE_TRACE if engine else "")
    if mode == "redesign" and feat and (named := designreview.tokens_approved(base, feat)):
        rules.append(TOKENS_SAID_YES.format(tokens=", ".join(named)))
    rules.append(TURNS)
    if engine:
        rules += [ENGINE_OWNER_RULE, ENGINE_PLACES_RULE]
    scope_rows = _scope(base, feat, kind)
    owner = (
        designflow.answers(base, feat)
        if designflow.state(base, feat)["design"]
        in (
            None,
            *designflow.TO_DRAW,
        )
        else []
    )
    skill_mode = None
    if engine:
        skill_mode = DEPTHS[depth] if mode == "redesign" else ENGINE_MODES[mode]
        # A run that stopped at the owner's turn picks up there (design-engine: Continue).
        if mode == "system" and (owner or _draft(found)):
            skill_mode = "continue (resume at the open turn)"
        elif mode == "redesign" and owner:
            skill_mode += " (resume at the open turn)"
    handoff = (designflow.folder(base, feat) / designflow.HANDOFF).relative_to(base).as_posix()
    listed = ", ".join(scope_rows) or "in scope"
    save = None
    if engine:
        parts = "Selected direction or Result report, "
        parts += "Build Notes" if kind == "system" else "Final Prompt, Build Notes"
        save = (
            ENGINE_REVIEW if mode == "review" else ENGINE_SAVE.format(parts=parts, handoff=handoff)
        )
    elif skill != design.SELF:
        save = SAVE.format(handoff=handoff)
    request = REQUEST_DEPTH.get(depth or "", REQUEST[mode]).format(
        title=fm.get("title") or feat,
        screens=listed,
        target=listed if kind != "system" else "the design system",
    )
    return {
        "mode": mode,
        "skill": skill,
        "skill_mode": skill_mode,
        "depth": depth,
        "audience": who["audience"],
        "request": request,
        "feature": None
        if feat is None
        else {
            "id": feat,
            "title": fm.get("title"),
            "file": paths.feature_doc(base, feat).relative_to(base).as_posix(),
            "kind": kind,
        },
        "prepared": prepared,
        "context": context,
        "code_roots": _code_roots(root, scope, base),
        "scope": scope_rows,
        "intent": _intent(root, scope, base, feat, kind, scope_rows),
        "notes": notes,
        "answers": owner,
        "rules": rules,
        "save": save,
        "outputs": _engine_outputs(mode, kind, found, handoff) if engine else None,
        "design_set": {
            "root": found["root"],
            "design_md": found["design_md"],
            "library": found["library"],
            "note": (
                "Treat root as the project root for the skill: DESIGN.md and the library "
                "live there, not at the repository root."
                if skill != design.SELF
                else "Write DESIGN.md and docs/design/ here, as design-docs.md says."
            ),
        },
        "allowed": allowed(base, feat, skill),
        "result": {
            "path": result,
            "paths_relative_to": "the project folder",
            "shape": {
                "status": "|".join(RESULT_STATES),
                "skill": skill,
                "mode": mode,
                "feature": feat,
                "files": ["<path>"],
                "pictures": [{"screen": "<name>", "path": "<path>"}],
                "library": [{"path": "<path>", "status": "<the skill's status for it>"}],
                "handoff": handoff,
                "asks": [{"kind": "token|component", "what": "<name>", "why": "<reason>"}],
                "questions": ["<question, its options, the Recommended one>"],
                "assumptions": ["<choice made where the spec is silent>"],
                "checks": "<the skill's score line and open findings, or why it failed>",
            },
        },
        "say": SAY,
        "say_without_subagent": SAY_INLINE,
    }


def _slug(name: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")


def built_result(root: Path, scope: str, base: Path, feat: str, cr: str | None, data: dict):
    """Check a review of the built screens and save it as the feature's record."""
    skill = _skill(root, scope)
    findings: list[str] = []
    if data.get("status") not in ("done", "failed"):
        findings.append(f"status is {data.get('status')!r}, not done or failed")
    if data.get("feature") not in (None, feat):
        findings.append(f"the result is for {data.get('feature')}, not {feat}")
    if not design.same_skill(data.get("skill"), skill):
        findings.append(
            f"the result names skill {data.get('skill')!r}, but {skill} reviews this project; "
            "run the brief through it"
        )
    files = [str(f).strip("/") for f in data.get("files") or []]
    findings += _path_findings(base, files, allowed_review(base, feat, cr))
    out = {"feature": feat, "change": cr, "status": data.get("status"), "findings": findings}
    out["checks"] = data.get("checks")
    if not findings and data.get("status") == "failed":
        out["next"] = (
            "nothing is saved: the screens were not seen. Settle what checks says is missing "
            "(the start command, a device, a browser) and run the brief again. Only the owner "
            f"may leave the review out: design_handoff.py review {designreview.where(feat, cr)} "
            "--skip --reason '<their words>'"
        )
        return 0, out
    if not findings and _recorded(base, feat, cr):
        screens, cover = _review_scope(base, feat, cr)
        try:
            if designreview.next_round(base, feat, cr) > 1:
                screens = designreview.recheck_screens(designreview.load(base, feat, cr), screens)
                cover = screens
            found, record = designreview.take(base, feat, cr, data, screens, cover)
        except ValueError as exc:
            raise Refused(str(exc)) from exc
        out["findings"] = findings = found
        if record:
            out["differences"] = designreview.rows(record)
            out["next"] = designreview.waits(base, feat, cr) or [designreview.CLOSED]
            if any(d.get("decided") == designreview.REVIEW for d in out["differences"]):
                out["next"].insert(0, designreview.STAYS)
            return 0, out
    if findings:
        out["next"] = "send the findings back to the design subagent, or tell the owner"
        return 1, out
    out["differences"] = [d for d in data.get("differences") or [] if isinstance(d, dict)]
    out["next"] = (
        "show the owner the differences; this look saves nothing. A built feature changes only "
        "by a change request (record.py change)"
        if increment.built(base, feat)
        else "show the owner the differences; a wrong screen is a fix in its task, a wrong design "
        "is a redesign the owner asks for"
    )
    return 0, out


def owner_review(base: Path, feat: str, cr: str | None, a: argparse.Namespace) -> dict:
    """Keep what the owner picked, hand a wrong design to the skill, and say what comes next."""
    writes = a.decide or a.token or a.fixed or a.skip or a.again
    if writes and not _recorded(base, feat, cr):
        done = increment.built(base, feat) and not cr
        raise Refused(
            f"{feat} is built; a change is a change request (record.py change --of {feat})"
            if done
            else f"the plan of {cr or feat} asks for no design review in its Feature DoD"
        )
    if a.skip:
        designreview.skip(base, feat, cr, a.reason or "")
    elif a.again and not designreview.reopen(base, feat, designreview.OWNER, cr):
        raise Refused((designreview.waits(base, feat, cr) or ["there is no review yet"])[0])
    record = designreview.load(base, feat, cr)
    if a.decide or a.token or a.fixed:
        if record is None or record.get("skip"):
            raise Refused(designreview.waits(base, feat, cr)[0] if not record else "skipped")
        designreview.decide(base, record, a.decide or [])
        designreview.approve_tokens(base, record, a.token or [])
        if a.fixed:
            designreview.prove(record, a.fixed, a.proof or "")
        notes = designreview.redesign_notes(record)
        designreview.save(base, feat, cr, record)
        if notes:
            # The design goes first, and through the skill: nobody draws it by hand.
            _save_notes(designflow.folder(base, feat), notes, "keep")
            designflow.close_answers(base, feat)
            designflow.update(base, feat, {"design": "redesign"})
    asked = designreview.needed(base, feat, cr)
    waits = designreview.waits(base, feat, cr) if asked else []
    return {
        "feature": feat,
        "change": cr,
        "required": asked,
        "round": (record or {}).get("round"),
        "differences": designreview.rows(record),
        "skipped": (record or {}).get("skip"),
        "next": waits or ([designreview.CLOSED] if asked else []),
    }


def _path_findings(base: Path, written: list[str], allowed_paths: list[str]) -> list[str]:
    out = []
    for rel in written:
        clean = rel.strip("/")
        if ".." in clean.split("/") or not any(
            parallel_guard._matches(clean, a) for a in allowed_paths
        ):
            out.append(f"{rel} is outside the allowed paths")
        elif not (base / clean).is_file():
            out.append(f"{rel} does not exist")
    return out


def result(
    root: Path, scope: str, base: Path, feat: str | None, file: Path, cr: str | None = None
) -> tuple[int, dict]:
    _feature_fm(base, feat)
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read the result: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("the result is not a JSON object")
    if feat and data.get("mode") == "review" and _built(base, feat, cr):
        return built_result(root, scope, base, feat, cr, data)
    findings: list[str] = []
    status = data.get("status")
    if status not in RESULT_STATES:
        findings.append(f"status is {status!r}, not one of {', '.join(RESULT_STATES)}")
    if data.get("feature") not in (None, feat):
        findings.append(
            f"the result is for {data.get('feature')}, not {feat or 'the project design set'}"
        )
    tooling = _tooling(root, scope)
    skill = design.skill_of(tooling)
    if not skill:
        findings.append("no design skill is chosen: foundation.py set --design-skill <name>|self")
    elif not design.same_skill(data.get("skill"), skill):
        findings.append(
            f"the result names skill {data.get('skill')!r}, but {skill} must draw this project; "
            "run the brief through it"
        )
    allowed_paths = allowed(base, feat, skill)
    pictures = [p for p in data.get("pictures") or [] if isinstance(p, dict)]
    written = [str(f) for f in data.get("files") or []] + [str(p.get("path")) for p in pictures]
    findings += _path_findings(base, written, allowed_paths)
    kind = _kind(base, feat)
    review = data.get("mode") == "review"
    if status == "done":
        drawn = {_slug(str(p.get("screen") or "")) for p in pictures}
        for screen in [] if review else _scope(base, feat, kind):
            if _slug(screen) not in drawn:
                findings.append(f"no picture for the screen {screen}")
        found = _design_set(base, skill)
        if design.external(tooling) and found:
            # Every mode: the skill's set stays sound, and the screens asked for are indexed.
            screens = None if kind == "system" else _scope(base, feat, kind)
            trace = audience.profile(base)["design_trace"]
            checked = design.check_external(found["folder"], screens, skill, trace)
            yes = [a for a in designflow.answers(base, feat) if a["confirms"]]
            for n, finding in enumerate(checked):
                if yes and "settings.status is" in finding:
                    checked[n] = finding + (
                        f": the owner said yes on {yes[-1]['at'][:10]} "
                        f'("{yes[-1]["text"]}"), so set it to confirmed {yes[-1]["at"][:10]}'
                    )
            findings += checked
        elif kind == "system" and found:
            mode = tooling.get("design", "foundation")
            findings += design.check(
                found["folder"], mode if mode in design.SCREEN_MODES else "foundation"
            )
    handoff = str(data.get("handoff") or "").strip("/")
    # A feature's coding plan builds from design-engine's Final Prompt, so it cannot be missing.
    builds = status == "done" and not review and feat is not None and design.is_engine(skill)
    if handoff:
        if ".." in handoff.split("/") or not any(
            parallel_guard._matches(handoff, a) for a in allowed_paths
        ):
            findings.append(f"{handoff} is outside the allowed paths")
        elif not (base / handoff).is_file():
            findings.append(f"{handoff} does not exist")
        elif builds and not re.search(
            r"^#+ .*Final Prompt", (base / handoff).read_text(encoding="utf-8"), re.M | re.I
        ):
            findings.append(f"{handoff} has no `Final Prompt` section; {PROMPT_WHY}")
    elif builds:
        findings.append(f"no handoff with the Final Prompt; {PROMPT_WHY}")
    out = {
        "feature": feat,
        "status": status,
        "findings": findings,
        "questions": list(data.get("questions") or []),
        "asks": list(data.get("asks") or []),
        "assumptions": list(data.get("assumptions") or []),
        "library": list(data.get("library") or []),
        "checks": data.get("checks"),
        "handoff": handoff or None,
    }
    if findings:
        out["next"] = "send the findings back to the design subagent, or tell the owner"
        return 1, out
    if status != "done":
        if status == "needs_input":
            # The skill's own turn: show what it drew for the question, ask, pass the answer on.
            out["previews"] = [p.get("path") for p in pictures]
            out["next"] = (
                "show the owner the previews and ask the questions; keep each answer with "
                "design_handoff.py answer (--confirms when it confirms what was shown), then "
                "run a new brief, which resumes at that turn"
            )
        else:
            out["next"] = "tell the owner the design failed, with the checks"
        return 0, out
    if review:
        # A review of the drawing, before the build; it draws nothing and confirms nothing.
        out["next"] = (
            "show the owner the score line and the open findings; a finding they want changed "
            "is a redesign. This was a look at the drawing, not at the built screens"
        )
        return 0, out
    assets = [
        store.store(base, "mockup", str(base / str(p["path"]).strip("/")), refs=feat or "")[0]
        for p in pictures
    ]
    confirmed = [a for a in designflow.answers(base, feat) if a["confirms"]]
    state = "confirmed" if confirmed and not out["asks"] else "drawn"
    designflow.update(base, feat, {"design": state, "mockups": assets})
    designflow.close_answers(base, feat)
    out["mockups"] = assets
    out["design"] = state
    if state == "confirmed":
        # One confirmation: the owner already confirmed this inside the skill's own turn.
        out["confirmed_by_owner"] = confirmed[-1]["text"]
        out["next"] = (
            "tell the owner the design is saved as they confirmed it; the work it held goes on"
        )
    else:
        out["next"] = (
            "show the owner the pictures; confirm with design_handoff.py confirm, or ask for "
            "changes with design_handoff.py redesign --notes"
        )
    redrawn = feat is None and data.get("mode") == "redesign"
    if redrawn and _saved_notes(designflow.folder(base, None))[1] == "product":
        # The whole product got a new look: the screens drawn before still wear the old one.
        out["follow"] = [
            r["feature"]
            for r in _status(base)
            if r["feature"] and r["design"] in ("drawn", "confirmed")
        ]
        if out["follow"]:
            out["next"] += (
                "; once the set is confirmed, ask which features under follow take the new look "
                "now (each: redesign --depth keep, with that as the notes)"
            )
    return 0, out


def _status(base: Path) -> list[dict]:
    rows = []
    row = designflow.state(base, None)
    if row["design"] or row["platforms"]:
        rows.append({"feature": None, "set": paths.DESIGN_SET, **row})
    for doc in sorted(base.glob("work/*/*/*.feature.md")):
        feat = doc.name.split(".")[0]
        fm = frontmatter.parse(doc.read_text(encoding="utf-8")).fm or {}
        if "design" in fm or "design_gate" in fm:
            rows.append({"feature": feat, **designflow.state(base, feat)})
    return rows


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "command",
        choices=["brief", "result", "gate", "confirm", "redesign", "answer", "review", "status"],
    )
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    parser.add_argument("--feat")
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--notes")
    parser.add_argument("--depth", choices=list(DEPTHS))
    parser.add_argument("--file")
    parser.add_argument("--set", dest="gate", choices=designflow.GATES)
    parser.add_argument("--reason")
    parser.add_argument("--text")
    parser.add_argument("--confirms", action="store_true")
    parser.add_argument("--platform", action="append", choices=PLATFORMS)
    parser.add_argument("--cr", help="review: the change request whose screens are built")
    parser.add_argument("--decide", action="append", metavar="D1=SIDE")
    parser.add_argument("--token", action="append", metavar="D1")
    parser.add_argument("--fixed", metavar="D1")
    parser.add_argument("--proof")
    parser.add_argument("--skip", action="store_true")
    parser.add_argument("--again", action="store_true")
    parser.add_argument("--url", help="brief --mode review: where the app runs now")
    a = parser.parse_args(argv)
    try:
        cwd = Path(a.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, a.scope, a.feat, cwd, a.command != "status")
        base = workspace.scope_dir(root, scope)
        feat = a.feat.split(":")[-1] if a.feat else None
        cr = a.cr.split(":")[-1] if a.cr else None
        if cr:
            feat, _ = changes.locate(base, cr, feat)
        if a.command == "status":
            print(json.dumps({"features": _status(base)}, indent=2))
            return 0
        if a.command == "brief":
            if not a.mode:
                raise ValueError("brief needs --mode")
            if cr and a.mode != "review":
                raise ValueError("--cr goes with --mode review")
            if a.mode == "review" and _skill(root, scope) and _built(base, feat, cr):
                out = built_brief(root, scope, base, feat, cr, a.url)
                print(json.dumps(out, indent=2))
                return 0
            if cr:
                raise Refused(f"{cr}: its tasks are not built yet; the review looks at the result")
            out = brief(root, scope, base, a.mode, feat, a.notes, a.platform, a.depth)
            print(json.dumps(out, indent=2))
            return 0
        if a.command == "gate" and not feat:
            raise ValueError("gate needs --feat FEAT-NNN: the design set has no gate")
        _feature_fm(base, feat)
        if a.command == "review":
            if not feat:
                raise ValueError("review needs --feat FEAT-NNN: it is about built screens")
            print(json.dumps(owner_review(base, feat, cr, a), indent=2))
            return 0
        if a.command == "result":
            if not a.file:
                raise ValueError("result needs --file RESULT.json")
            code, out = result(root, scope, base, feat, Path(a.file).resolve(), cr)
            print(json.dumps(out, indent=2))
            return code
        if a.command == "gate":
            if not a.gate:
                raise ValueError("gate needs --set accept|plan|none")
            keys = {"design_gate": a.gate}
            if a.gate != "none" and not designflow.state(base, feat)["design"]:
                keys["design"] = "pending"
            designflow.update(base, feat, keys)
            row = {"feature": feat, **designflow.state(base, feat), "reason": a.reason}
            if a.gate != "none" and row["design"] in designflow.TO_DRAW:
                # Draw now, while the owner is here: the skill's questions reach them in time.
                step = f"design_handoff.py brief --mode {_kind(base, feat)} --feat {feat}"
                if designflow.set_waits(base):
                    step = f"design_handoff.py brief --mode system first, then {step}"
                row["next"] = step
            print(json.dumps(row))
            return 0
        if a.command == "confirm":
            if designflow.state(base, feat)["design"] != "drawn":
                who = feat or "the design set"
                raise Refused(f"{who} has no drawn design to confirm; check a result first")
            designflow.update(base, feat, {"design": "confirmed"})
            print(json.dumps({"feature": feat, **designflow.state(base, feat)}))
            return 0
        if a.command == "answer":
            if not a.text:
                raise ValueError("answer needs --text, the owner's words")
            row = designflow.add_answer(base, feat, a.text, a.confirms)
            print(
                json.dumps(
                    {"feature": feat, "answer": row, "answers": len(designflow.answers(base, feat))}
                )
            )
            return 0
        # redesign
        if not a.notes:
            raise ValueError("redesign needs --notes TEXT, the owner's words")
        problem = _depth_problem(a.depth, feat)
        if problem:
            raise Refused(problem)
        _save_notes(designflow.folder(base, feat), a.notes, a.depth)
        designflow.close_answers(base, feat)
        designflow.update(base, feat, {"design": "redesign"})
        row = {"feature": feat, **designflow.state(base, feat), "depth": a.depth}
        if design.is_engine(_skill(root, scope)) and not a.depth:
            row["next"] = _ask_depth(feat)
        print(json.dumps(row))
        return 0
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, workspace.WorkspaceError, stack.StackError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
