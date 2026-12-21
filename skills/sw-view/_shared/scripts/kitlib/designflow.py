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
"""

from __future__ import annotations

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
_ANSWER = re.compile(r"^- (\S+)( \[confirms\])?: (.*)$")


def state(base: Path, feat: str) -> dict[str, Any]:
    """The design keys of one feature; missing keys read as no gate and nothing asked."""
    doc = paths.feature_doc(base, feat)
    fm = frontmatter.parse(doc.read_text(encoding="utf-8")).fm if doc.is_file() else None
    fm = fm or {}
    return {
        "gate": fm.get("design_gate") or "none",
        "design": fm.get("design"),
        "mockups": list(fm.get("mockups") or []),
    }


def update(base: Path, feat: str, changes: dict[str, Any]) -> None:
    """Set design keys in the feature's front matter; the body is never touched."""
    doc = paths.feature_doc(base, feat)
    if not doc.is_file():
        raise ValueError(f"{feat} has no feature file")
    bad = {k for k in changes if k not in ("design_gate", "design", "mockups")}
    if bad:
        raise ValueError(f"not a design key: {', '.join(sorted(bad))}")
    if changes.get("design_gate") not in (None, *GATES):
        raise ValueError(f"design_gate is one of {', '.join(GATES)}")
    if changes.get("design") not in (None, *STATES):
        raise ValueError(f"design is one of {', '.join(STATES)}")
    fsio.atomic_write(doc, frontmatter.update(doc.read_text(encoding="utf-8"), changes))


def waits(base: Path, feat: str, stage: str) -> str | None:
    """Why `stage` (accept or plan) must wait for this feature's design, or None."""
    row = state(base, feat)
    if row["design"] == "confirmed" or row["gate"] == "none":
        return None
    if stage == "accept" and row["gate"] != "accept":
        return None
    shown = row["design"] or "not asked for yet"
    return (
        f"the design for {feat} is not confirmed yet ({shown}); "
        "have the named design skill draw it, then confirm it (design-handoff.md)"
    )


def to_draw(base: Path, feats: list[str]) -> list[str]:
    """Features a design subagent should work on now."""
    return [f for f in feats if state(base, f)["design"] in TO_DRAW]


def folder(base: Path, feat: str) -> Path:
    """Where a feature's own design files and pictures go before any code exists."""
    return paths.feature_dir(base, feat) / FOLDER


def draws_ui(base: Path, feat: str) -> bool:
    """The feature has screens: design keys or a design folder, a foundation or screen map of
    its own, or a screen-map row that names it (design-handoff.md, Where it runs)."""
    from kitlib import skeleton

    if any(k in state(base, feat) and state(base, feat)[k] for k in ("design", "mockups")):
        return True
    here = paths.feature_dir(base, feat)
    if (here / FOLDER).is_dir() or (here / paths.FOUNDATION).is_dir():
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
        f'{feat} --notes "<the change, in the owner\'s words>", then brief --mode redesign '
        f"--feat {feat} through {skill}, check the result and confirm; the CR's tasks build "
        "the confirmed design and never draw it"
    )


def answers(base: Path, feat: str) -> list[dict[str, Any]]:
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


def add_answer(base: Path, feat: str, text: str, confirms: bool = False) -> dict[str, Any]:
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


def close_answers(base: Path, feat: str) -> None:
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
