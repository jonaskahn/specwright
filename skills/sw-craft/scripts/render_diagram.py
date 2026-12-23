#!/usr/bin/env python3
"""Render validated offline HTML or standalone SVG.

Exit 0 written, 2 invalid, 3 use prose, 4 written but the drawing has faults a reader will see.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_source_shared = _here.parent.parent / "_shared" / "scripts"
_local_shared = _here.parent / "_shared" / "scripts"
_shared = _local_shared if _local_shared.is_dir() else _source_shared
if not (_shared / "kitlib").is_dir():
    sys.exit(
        f"error: shared library missing at {_shared}/kitlib; "
        "reinstall this skill from a zip that includes its _shared folder"
    )
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))
import draw_check
import draw_choice
import draw_engine
import draw_legacy
import draw_look
import draw_page
from draw_common import ParagraphRequired
from draw_page import standalone
from draw_types import LEGACY, MERMAID, STRUCTURED, TEMPLATES, TYPES, available

from kitlib import live, workspace  # noqa: E402
from kitlib.fsio import atomic_write

WIDE = 1500


def module(kind):
    if kind not in STRUCTURED:
        raise ValueError("unknown structured type")
    return importlib.import_module("draw_types." + kind.replace("-", "_"))


def validate(spec):
    if (
        not isinstance(spec, dict)
        or not isinstance(spec.get("type"), str)
        or spec["type"] not in TYPES
    ):
        raise ValueError("choose one of the supported visual types")
    kind = spec["type"]
    if kind not in available():
        raise ValueError(f"type {kind} is not in this build; available: {', '.join(available())}")
    if kind in TEMPLATES:
        raise ValueError(
            f"{kind} is a template type; copy assets/{kind}-template.html "
            "and edit, then check offline/borders"
        )
    if kind in LEGACY:
        return draw_legacy.validate(spec)
    return module(kind).validate(spec)


def render(spec):
    validate(spec)
    return draw_page.render(spec)


def review(spec):
    """(faults, notes) of the finished drawing: the best of the layouts that were tried."""
    validate(spec)
    canvas = draw_engine.build(spec)
    count = len(draw_check.crossings(canvas))
    notes = [f"lines cross in {count} place{'s' if count > 1 else ''}"] if count else []
    width = canvas.bounds[2] - canvas.bounds[0]
    if width > WIDE:
        notes.append(f"{round(width)} pixels wide, so the text gets small on a page")
    return draw_check.faults(canvas), notes


def layout(spec):
    validate(spec)
    return draw_engine.layout(spec)


def mermaid(spec):
    validate(spec)
    if spec["type"] not in MERMAID:
        return None
    return draw_page.mermaid(spec)


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "spec", type=Path, nargs="?", help="validated JSON, see the matching type reference"
    )
    parser.add_argument(
        "output",
        type=Path,
        nargs="?",
        help="separate .html or .svg output; supported Mermaid sidecar",
    )
    parser.add_argument(
        "--list-types", action="store_true", help="print the types this build supports and exit"
    )
    parser.add_argument(
        "--style",
        choices=list(draw_look.STYLES),
        help="draw in this style once; the saved choice lives in project.yaml (drawing_style.py)",
    )
    args = parser.parse_args(argv)
    if args.list_types:
        print("\n".join(available()))
        return 0
    if args.spec is None or args.output is None:
        parser.error("spec and output are required unless --list-types is given")
    try:
        if (
            args.output.suffix not in {".html", ".svg"}
            or args.output.resolve() == args.spec.resolve()
        ):
            raise ValueError("output must be a separate .html or .svg file")
        project = draw_choice.project_of(args.spec)
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        spec = draw_choice.resolve(spec, project, args.style)
        page, source = render(spec)
        faults, notes = review(spec)
        output = standalone(page) if args.output.suffix == ".svg" else page
        # Preflight all sidecars before writing any artifact.
        paths = [args.output] + ([args.output.with_suffix(".mmd")] if source is not None else [])
        if any(p.resolve() == args.spec.resolve() or p.is_dir() for p in paths):
            raise ValueError("output or companion collides with input/directory")
        atomic_write(args.output, output)
        if source is not None:
            atomic_write(paths[1], source)
        print(args.output)
        if project is not None and "style" not in spec:
            notes.append("no style chosen for this project yet: drawing_style.py recommend")
        for row in notes:
            print(f"note: {row}", file=sys.stderr)
        for row in faults:
            print(f"fault: {row}", file=sys.stderr)
        if faults:
            print(
                "No layout draws this cleanly. Shorten the text or split it into two drawings.",
                file=sys.stderr,
            )
            return 4
        return 0
    except ParagraphRequired as exc:
        print(str(exc), file=sys.stderr)
        return 3
    except workspace.WorkspaceError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
