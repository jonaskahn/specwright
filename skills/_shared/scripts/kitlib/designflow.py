"""Per-feature design state: does the feature wait for its pictures, and where are they.

Two front matter keys on a feature with UI (design-handoff.md):

    design_gate: accept | plan | none   what waits for a confirmed design (the user decides)
    design: pending | drawn | confirmed | redesign
    mockups: [ASSET-NNN, ...]          the pictures the last design result registered

The owner's answers to the design skill's own questions (its routing question, direction pick
and pilot confirmation) are kept in the feature's design/answers.md, one line each, and ride
every brief until the run ends (`answers`, `add_answer`, `close_answers`).

They live in front matter, so setting them never makes an accepted feature stale
(kitlib/hashing.py hashes the body only).

The project design set (`system` mode) belongs to no feature: `feat=None` names it. Its
state, answers and run files live in the set's `system/` folder (paths.design_set_dir).
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from kitlib import frontmatter, fsio, paths

GATES = ("accept", "plan", "none")
STATES = ("pending", "drawn", "confirmed", "redesign")
# A design subagent works on a feature in one of these states.
TO_DRAW = ("pending", "redesign")
FOLDER = "design"
ANSWERS = "answers.md"
ANSWERS_LOG = "answers-log.md"
HANDOFF = "handoff.md"
# The project design set's own run folder and state file (feat=None).
SYSTEM = "system"
SYSTEM_STATE = "state.json"
_ANSWER = re.compile(r"^- (\S+)( \[confirms\])?: (.*)$")


def _system_file(base: Path) -> Path:
    return paths.design_set_dir(base) / SYSTEM / SYSTEM_STATE


def _system_fm(base: Path) -> dict[str, Any]:
    path = _system_file(base)
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, json.JSONDecodeError):
        data = {}
    return data if isinstance(data, dict) else {}


def state(base: Path, feat: str | None) -> dict[str, Any]:
    """The design keys of one feature, or of the project design set (feat None); missing keys
    read as no gate and nothing asked."""
    if feat is None:
        fm = _system_fm(base)
        return {
            "gate": "none",
            "design": fm.get("design"),
            "mockups": list(fm.get("mockups") or []),
            "platforms": list(fm.get("platforms") or []),
        }
    doc = paths.feature_doc(base, feat)
    fm = frontmatter.parse(doc.read_text(encoding="utf-8")).fm if doc.is_file() else None
    fm = fm or {}
    return {
        "gate": fm.get("design_gate") or "none",
        "design": fm.get("design"),
        "mockups": list(fm.get("mockups") or []),
    }


def update(base: Path, feat: str | None, changes: dict[str, Any]) -> None:
    """Set design keys in the feature's front matter (the body is never touched), or in the
    project design set's state file (feat None; it has no gate)."""
    keys = ("design", "mockups") + (("platforms",) if feat is None else ("design_gate",))
    bad = {k for k in changes if k not in keys}
    if bad:
        raise ValueError(f"not a design key: {', '.join(sorted(bad))}")
    if changes.get("design_gate") not in (None, *GATES):
        raise ValueError(f"design_gate is one of {', '.join(GATES)}")
    if changes.get("design") not in (None, *STATES):
        raise ValueError(f"design is one of {', '.join(STATES)}")
    if feat is None:
        path = _system_file(base)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {**_system_fm(base), **changes}
        fsio.atomic_write(path, json.dumps(data, indent=2) + "\n")
        return
    doc = paths.feature_doc(base, feat)
    if not doc.is_file():
        raise ValueError(f"{feat} has no feature file")
    fsio.atomic_write(doc, frontmatter.update(doc.read_text(encoding="utf-8"), changes))


def set_waits(base: Path) -> str | None:
    """Why work that builds on the project design set must wait for it, or None.

    The set is ready once the owner confirmed it: its state says so, or a named skill's own
    DESIGN.md says `settings.status: confirmed` (a set the skill keeps across runs)."""
    if state(base, None)["design"] == "confirmed":
        return None
    found = paths.design_set_dir(base) / "DESIGN.md"
    if found.is_file():
        fm = frontmatter.parse(found.read_text(encoding="utf-8")).fm or {}
        settings = fm.get("settings") if isinstance(fm.get("settings"), dict) else {}
        if str((settings or {}).get("status") or "").startswith("confirmed"):
            return None
    shown = state(base, None)["design"] or "not drawn yet"
    rel = paths.DESIGN_SET
    return (
        f"the project design set ({rel}/) is not confirmed yet ({shown}); draw it with "
        "design_handoff.py brief --mode system, then confirm it (design-handoff.md)"
    )


# Skeleton kinds that draw a frame from the design set (kitlib/skeleton.py, UI_KINDS).
_UI_KINDS = ("web", "mobile", "desktop")


def build_waits(base: Path, feat: str, tooling: dict[str, Any] | None) -> str | None:
    """Dev side: why FEAT-000 or a UI skeleton cannot be planned yet, or None. FEAT-000 brings
    the confirmed project design set into the repository and turns its tokens into code; a UI
    skeleton builds its frame from it. Business features never read this (kernel.md, Gates)."""
    tooling = tooling or {}
    mode = tooling.get("design")
    if mode == "none" or not (mode or tooling.get("design_skill")):
        return None
    doc = paths.feature_doc(base, feat)
    fm = frontmatter.parse(doc.read_text(encoding="utf-8")).fm if doc.is_file() else None
    fm = fm or {}
    kind = fm.get("kind")
    if kind == "skeleton" and fm.get("app_kind") not in _UI_KINDS:
        return None
    if kind not in ("foundation", "skeleton"):
        return None
    return set_waits(base)


def waits(base: Path, feat: str, stage: str) -> str | None:
    """Why `stage` (accept or plan) must wait for this feature's design, or None.

    BA design work only: the feature's own screens and the project design set they build on.
    Never FEAT-000, a skeleton or the stack lock (kernel.md, Gates)."""
    row = state(base, feat)
    if row["gate"] == "none" or (stage == "accept" and row["gate"] != "accept"):
        return None
    if row["design"] != "confirmed":
        shown = row["design"] or "not asked for yet"
        return (
            f"the design for {feat} is not confirmed yet ({shown}); "
            "have the named design skill draw it, then confirm it (design-handoff.md)"
        )
    return set_waits(base)


def to_draw(base: Path, feats: list[str]) -> list[str]:
    """Features a design subagent should work on now."""
    return [f for f in feats if state(base, f)["design"] in TO_DRAW]


def folder(base: Path, feat: str | None) -> Path:
    """Where a feature's own design files and pictures go before any code exists; for the
    project design set (feat None), its `system/` run folder."""
    if feat is None:
        return paths.design_set_dir(base) / SYSTEM
    return paths.feature_dir(base, feat) / FOLDER


def draws_ui(base: Path, feat: str) -> bool:
    """The feature has screens: design keys or a design folder, a screen map of its own, or a
    screen-map row that names it (design-handoff.md, Where it runs)."""
    from kitlib import skeleton

    if any(k in state(base, feat) and state(base, feat)[k] for k in ("design", "mockups")):
        return True
    here = paths.feature_dir(base, feat)
    if (here / FOLDER).is_dir():
        return True
    if (here / skeleton.SCREEN_MAP).is_file():
        return True
    for path in sorted(base.glob(f"work/*/*/{skeleton.SCREEN_MAP}")):
        for row in skeleton.read_screen_map(path):
            if feat in (row.get("Features") or ""):
                return True
    return False


def change_step(base: Path, feat: str, cr: str, skill: str | None) -> str | None:
    """The design step a change request on a UI feature needs before its tasks, or None.

    A named design skill draws the changed screens; the CR's tasks then build what was
    confirmed. Nobody writes the design as a task of the CR."""
    if not skill or not draws_ui(base, feat):
        return None
    if skill == "self":
        return (
            f"{cr} changes a feature with screens: draw the change first "
            f"(design_handoff.py gate --feat {feat} --set plan, then brief --mode redesign "
            f'--feat {feat} --notes "<the change>"), confirm it, then write the tasks'
        )
    return (
        f"{cr} changes a feature with screens and {skill} draws them: before the tasks, run "
        f"design_handoff.py gate --feat {feat} --set plan, design_handoff.py redesign --feat "
        f'{feat} --notes "<the change, in the owner\'s words>" --depth keep (screen when they '
        "want a new look for these screens), then brief --mode redesign "
        f"--feat {feat} through {skill}, check the result and confirm; the CR's tasks build "
        "the confirmed design and never draw it"
    )


def answers(base: Path, feat: str | None) -> list[dict[str, Any]]:
    """The owner's answers to the design skill's questions in this run, oldest first.

    `confirms` marks an answer that confirmed what the skill showed (its pilot or a redesign),
    so the result needs no second confirmation (design-handoff.md, One confirmation)."""
    path = folder(base, feat) / ANSWERS
    if not path.is_file():
        return []
    found = []
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _ANSWER.match(line.strip())
        if match:
            found.append(
                {"at": match.group(1), "confirms": bool(match.group(2)), "text": match.group(3)}
            )
    return found


def add_answer(base: Path, feat: str | None, text: str, confirms: bool = False) -> dict[str, Any]:
    """Keep one answer of the owner, in their words, for the next brief."""
    clean = " ".join(text.split())
    if not clean:
        raise ValueError("an answer needs the owner's words")
    path = folder(base, feat) / ANSWERS
    path.parent.mkdir(parents=True, exist_ok=True)
    head = "" if path.is_file() else "# Owner answers for this design run\n\n"
    at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    line = f"- {at}{' [confirms]' if confirms else ''}: {clean}\n"
    old = path.read_text(encoding="utf-8") if path.is_file() else ""
    fsio.atomic_write(path, old + head + line if not old else old + line)
    return {"at": at, "confirms": confirms, "text": clean}


def close_answers(base: Path, feat: str | None) -> None:
    """End a run: move its answers to answers-log.md, so the next run starts clean and the
    owner's words are kept."""
    path = folder(base, feat) / ANSWERS
    if not path.is_file():
        return
    log = folder(base, feat) / ANSWERS_LOG
    old = log.read_text(encoding="utf-8") if log.is_file() else "# Earlier design runs\n"
    body = path.read_text(encoding="utf-8").split("\n", 2)[-1].strip()
    fsio.atomic_write(log, old.rstrip("\n") + "\n\n" + body + "\n")
    path.unlink()
