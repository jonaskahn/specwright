"""Per-feature design state: does the feature wait for its pictures, and where are they.

Two front matter keys on a feature with UI (references/design-handoff.md):

    design_gate: accept | plan | none   what waits for a confirmed design (the user decides)
    design: pending | drawn | confirmed | redesign
    mockups: [ASSET-NNN, ...]          the pictures the last design result registered

They live in front matter, so setting them never makes an accepted feature stale
(kitlib/hashing.py hashes the body only).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import frontmatter, fsio, paths

GATES = ("accept", "plan", "none")
STATES = ("pending", "drawn", "confirmed", "redesign")
# A design subagent works on a feature in one of these states.
TO_DRAW = ("pending", "redesign")
FOLDER = "design"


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
        "draw it with a design subagent and confirm it (references/design-handoff.md)"
    )


def to_draw(base: Path, feats: list[str]) -> list[str]:
    """Features a design subagent should work on now."""
    return [f for f in feats if state(base, f)["design"] in TO_DRAW]


def folder(base: Path, feat: str) -> Path:
    """Where a feature's own design files and pictures go before any code exists."""
    return paths.feature_dir(base, feat) / FOLDER
