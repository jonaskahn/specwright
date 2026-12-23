#!/usr/bin/env python3
"""Choose how a project's pictures look: advice, a preview, the saved choice, a redraw.

The choice is saved as `diagrams.style` in project.yaml and never locks anything: any style can be
set at any time, and one drawing can keep its own with "style" in its JSON.

  show        the choice in use and who made it
  recommend   the three styles that suit the project, with the reason, then all ten
  preview     one page with a drawing in every style (default: the first pictures of the project)
  set STYLE   save the choice; --redraw also redraws every picture
  clear       forget the choice
  redraw      draw every picture again in the saved style; feature text is not touched

Exit codes: 0 done, 2 usage or file error, 4 some pictures were kept as they were because the
style cannot draw them cleanly.
"""

from __future__ import annotations

import argparse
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
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import draw_choice  # noqa: E402
import draw_look  # noqa: E402
import draw_preview  # noqa: E402
import render_diagram  # noqa: E402
from draw_common import ParagraphRequired  # noqa: E402
from draw_page import standalone  # noqa: E402
from draw_types import available  # noqa: E402

from kitlib import live, workspace  # noqa: E402
from kitlib.fsio import atomic_write  # noqa: E402

PREVIEW = ".metadata/run/work/drawing-styles.html"
AUTO = "auto"


def project(given: Path | None) -> Path:
    if given is not None:
        if not (given / workspace.FLAT_MANIFEST).is_file():
            raise ValueError(f"{given} has no {workspace.FLAT_MANIFEST}")
        return given.resolve()
    root = workspace.find_root(Path.cwd())
    if root is None:
        raise ValueError("no project here; pass --scope-root")
    return workspace.scope_dir(root, workspace.resolve(root, cwd=Path.cwd()))


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _drawable(path: Path) -> bool:
    try:
        spec = _read(path)
    except (OSError, ValueError):
        return False
    return isinstance(spec, dict) and spec.get("type") in available()


def advice(base: Path) -> dict:
    """What `recommend` prints: the picks, the style an automatic run takes, the whole list."""
    picks = draw_choice.recommend(base)
    drawn = len(draw_choice.pictures(base))
    chosen = draw_choice.saved(base).get("style")
    return {
        "chosen": chosen,
        "picks": [{"style": p.style, "reason": p.reason, "score": p.score} for p in picks],
        "sure": picks[0].score >= draw_choice.STRONG,
        # Pictures drawn before anyone chose are in Field; an automatic run keeps them alike.
        "auto": chosen or (draw_look.DEFAULT if drawn else picks[0].style),
        "pictures": drawn,
        "styles": {s: {"look": look, "fits": fits} for s, (look, fits) in draw_choice.FITS.items()},
    }


def _show_advice(found: dict) -> None:
    for n, pick in enumerate(found["picks"], 1):
        print(f"{n}. {pick['style']}: {found['styles'][pick['style']]['look']}; {pick['reason']}")
    if not found["sure"]:
        print("The project's text points to no style clearly, so take this order lightly.")
    print("\nAll styles, each free to choose:")
    for style, row in found["styles"].items():
        print(f"- {style}: {row['look']}; for {row['fits']}")
    if found["chosen"]:
        print(f"\nIn use: {found['chosen']}")
    elif found["pictures"]:
        print(f"\nNobody has chosen yet; {found['pictures']} picture(s) are drawn in field.")
    print(f"An automatic run takes: {found['auto']}")


def preview(base: Path, specs: list[Path], output: Path | None) -> Path:
    chosen = specs or [p for p in draw_choice.pictures(base) if _drawable(p)][:2]
    if not chosen:
        raise ValueError("no picture to show yet; pass the JSON of one drawing")
    saved = draw_choice.saved(base)
    ink = saved.get("ink") or draw_choice.brand_colour(base)
    drawings: dict[str, list] = {}
    for style in draw_look.STYLES:
        for path in chosen:
            spec = {**_read(path), "style": style}
            if style == "ink" and ink:
                spec.setdefault("ink", ink)
            svg = standalone(render_diagram.render(spec)[0])
            drawings.setdefault(style, []).append((svg, not render_diagram.review(spec)[0]))
    target = output or base / PREVIEW
    target.parent.mkdir(parents=True, exist_ok=True)
    text = draw_preview.page(drawings, draw_choice.recommend(base), saved.get("style"))
    atomic_write(target, text)
    return target


def choose(base: Path, style: str, ink: str | None, picked: str | None) -> dict:
    """Save the choice; Ink takes the colour given, else the project's own from DESIGN.md."""
    if style not in draw_look.STYLES:
        raise ValueError(f"style must be one of {', '.join(draw_look.STYLES)}")
    if ink is not None:
        if style != "ink":
            raise ValueError("--ink belongs to the style ink")
        problem = draw_choice.ink_problem(ink)
        if problem:
            raise ValueError(problem)
    settings = {"style": style, "picked": picked}
    if style == "ink":
        settings["ink"] = ink or draw_choice.brand_colour(base)
    workspace.set_diagrams(base, settings)
    return draw_choice.saved(base)


def redraw(base: Path, dry: bool = False) -> tuple[list[str], list[str]]:
    """(changed, kept with the reason). A picture that would lose quality stays as it is."""
    changed, kept = [], []
    for path in draw_choice.pictures(base):
        name = path.with_suffix(".svg").relative_to(base).as_posix()
        try:
            spec = draw_choice.resolve(_read(path), base)
            page, mermaid = render_diagram.render(spec)
            faults = render_diagram.review(spec)[0]
        except (ValueError, KeyError, TypeError, AttributeError, ParagraphRequired) as exc:
            kept.append(f"{name}: {exc}")
            continue
        if faults:
            kept.append(f"{name}: {faults[0]}")
            continue
        files = {path.with_suffix(".svg"): standalone(page)}
        if path.with_suffix(".html").is_file():
            files[path.with_suffix(".html")] = page
        if mermaid is not None and path.with_suffix(".mmd").is_file():
            files[path.with_suffix(".mmd")] = mermaid
        stale = {f: new for f, new in files.items() if f.read_text(encoding="utf-8") != new}
        if stale:
            changed.append(name)
        for file, new in {} if dry else stale.items():
            atomic_write(file, new)
    return changed, kept


def _report(changed: list[str], kept: list[str], dry: bool) -> int:
    print(f"{'would redraw' if dry else 'redrew'} {len(changed)} picture(s)")
    for name in changed:
        print(f"  {name}")
    for row in kept:
        print(f"kept as it was: {row}", file=sys.stderr)
    return 4 if kept else 0


def _describe(found: dict) -> str:
    if not found.get("style"):
        return "no style chosen; drawings use field"
    words = f"{found['style']}" + (f", ink {found['ink']}" if found.get("ink") else "")
    return words + (", picked by an automatic run" if found.get("picked") == AUTO else "")


@live.fresh_after
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--scope-root", type=Path, help="project folder; default: the one here")
    sub.add_parser("show", parents=[common])
    advise = sub.add_parser("recommend", parents=[common])
    advise.add_argument("--json", action="store_true")
    look = sub.add_parser("preview", parents=[common])
    look.add_argument("specs", nargs="*", type=Path, help="JSON of the drawings to show")
    look.add_argument("--output", type=Path, help=f"default: {PREVIEW} in the project")
    keep = sub.add_parser("set", parents=[common])
    keep.add_argument("style", choices=list(draw_look.STYLES))
    keep.add_argument("--ink", help="colour for the style ink, such as '#0b7a4b'")
    keep.add_argument("--auto", action="store_true", help="an automatic run picked it")
    keep.add_argument("--redraw", action="store_true", help="also redraw every picture")
    sub.add_parser("clear", parents=[common])
    again = sub.add_parser("redraw", parents=[common])
    again.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        base = project(args.scope_root)
        if args.command == "show":
            print(_describe(draw_choice.saved(base)))
        elif args.command == "recommend":
            found = advice(base)
            print(json.dumps(found, indent=1)) if args.json else _show_advice(found)
        elif args.command == "preview":
            print(preview(base, args.specs, args.output))
        elif args.command == "set":
            found = choose(base, args.style, args.ink, AUTO if args.auto else None)
            print(_describe(found))
            if args.redraw:
                return _report(*redraw(base), False)
            waiting = redraw(base, dry=True)[0]
            if waiting:
                print(f"next: drawing_style.py redraw ({len(waiting)} picture(s) differ)")
        elif args.command == "clear":
            workspace.set_diagrams(base, {})
            print(_describe({}))
        else:
            return _report(*redraw(base, args.dry_run), args.dry_run)
    except ParagraphRequired as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except (workspace.WorkspaceError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
