#!/usr/bin/env python3
"""Regenerate the shipped drawing examples from their fixtures and the canonical theme.

Every type has one example page in ``skills/sw-craft/assets/<type>.html``, rendered from
``workshop/fixtures/draw/<type>.json`` (business-analysis types from
``workshop/fixtures/refund/diagrams``). ``--check`` reports drift without writing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "sw-craft"
ASSETS = SKILL / "assets"


SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

import render_diagram  # noqa: E402
from draw_types import LEGACY, TYPES  # noqa: E402


def fixture(kind: str) -> Path:
    if kind in LEGACY:
        return ROOT / "workshop/fixtures/refund/diagrams" / f"{kind}.json"
    return ROOT / "workshop/fixtures/draw" / f"{kind}.json"


def expected() -> dict[Path, str]:
    out: dict[Path, str] = {}
    for kind in TYPES:
        spec = json.loads(fixture(kind).read_text(encoding="utf-8"))
        page, source = render_diagram.render(spec)
        out[ASSETS / f"{kind}.html"] = page
        if kind in LEGACY:
            folder = ROOT / "workshop" / "fixtures" / "refund" / "diagrams"
            out[folder / f"{kind}.html"] = page
            if source is not None:
                out[folder / f"{kind}.mmd"] = source
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="rewrite stale examples")
    mode.add_argument("--check", action="store_true", help="exit 1 when an example is stale")
    args = parser.parse_args(argv)
    stale = []
    for path, content in expected().items():
        current = path.read_text(encoding="utf-8") if path.is_file() else None
        if current != content:
            stale.append(path)
            if args.write:
                path.write_text(content, encoding="utf-8")
    for path in stale:
        print(("wrote " if args.write else "stale ") + str(path.relative_to(ROOT)))
    return 1 if stale and args.check else 0


if __name__ == "__main__":
    sys.exit(main())
