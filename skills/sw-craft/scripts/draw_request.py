#!/usr/bin/env python3
"""Where a picture the person asked for goes, and the move that saves it.

    draw_request.py target <ref> --scope-root <project>
    draw_request.py save <svg> --to feature|project|<path> --scope-root <project>
                    [--feat FEAT-NNN] [--embed --alt "<what it shows, AC ids>"]

A requested picture is rendered first into `.metadata/run/draw/` (git-ignored). `target` names
the feature behind a FEAT or AC reference (anything else is a project picture), its status, the
audience, what happens to the picture (`embed` in fusion, `ask` in agents), the folder it goes
to and how many pictures the feature already has. `save` moves the SVG and every file of the same
stem (its JSON, a Mermaid sidecar, an HTML companion) out of the working folder: to the
feature's `diagrams/`, to `analysis/diagrams/`, or to a path the person named inside the
repository. `--embed` then shows it in a draft or in-review feature (embed_diagram.py).

Exit codes: 0 done, 1 invalid input, 2 usage or file error, 3 refused (the feature is approved:
embedding changes its hash, so it goes through a change request; the picture stays saved).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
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

import embed_diagram  # noqa: E402

from kitlib import audience, frontmatter, live, paths, workspace  # noqa: E402

WORKING = f"{paths.RUN}/draw"
# At most two pictures per feature, each answering its own question (feature-procedure.md).
LIMIT = 2
_REF = re.compile(r"\b(?:FEAT-(\d{3,})|AC-(\d{3,})-\d+)\b")


def working_dir(base: Path) -> Path:
    return base / WORKING


def target(base: Path, ref: str) -> dict:
    """What a request for a picture of `ref` leads to."""
    profile = audience.profile(base)
    found = _REF.search(ref or "")
    out = {
        "audience": profile["audience"],
        "save": profile["drawing_save"],
        "working": WORKING + "/",
    }
    feat = f"FEAT-{found.group(1) or found.group(2)}" if found else None
    if not feat or not paths.group_of(base, feat):
        if found:
            raise ValueError(f"{feat} has no feature folder; reserve or write the feature first")
        return {**out, "kind": "project", "folder": paths.SHARED_DIAGRAMS + "/", "embed": False}
    doc = paths.feature_doc(base, feat)
    status = str(frontmatter.parse(doc.read_text(encoding="utf-8")).fm.get("status") or "")
    folder = paths.diagrams_dir(base, feat)
    pictures = sorted(p.name for p in folder.glob(f"{feat}.*.svg")) if folder.is_dir() else []
    return {
        **out,
        "kind": "feature",
        "feature": feat,
        "status": status,
        "folder": folder.relative_to(base).as_posix() + "/",
        "pictures": pictures,
        "limit": LIMIT,
        "embed": status in embed_diagram.EDITABLE,
    }


def _destination(base: Path, to: str, feat: str | None) -> Path:
    if to == "feature":
        if not feat or not paths.group_of(base, feat):
            raise ValueError("--to feature needs --feat FEAT-NNN of a feature that exists")
        return paths.diagrams_dir(base, feat)
    if to == "project":
        return base / paths.SHARED_DIAGRAMS
    repo = workspace.code_repo_root(base) or base
    return workspace.safe_join(repo, to)


def save(base: Path, svg: str, to: str, feat: str | None = None) -> list[Path]:
    """Move the picture and its companions out of the working folder; return the new paths."""
    source = working_dir(base) / Path(svg).name
    if source.suffix != ".svg" or not source.is_file():
        raise ValueError(f"{source.relative_to(base)} is not a rendered .svg in {WORKING}/")
    if to == "feature" and not source.name.startswith(f"{feat}."):
        raise ValueError(f"a picture of {feat} is named {feat}.<type>.svg")
    folder = _destination(base, to, feat)
    folder.mkdir(parents=True, exist_ok=True)
    moved = []
    for path in sorted(source.parent.glob(f"{source.stem}.*")):
        if path.is_file():
            moved.append(Path(shutil.move(str(path), str(folder / path.name))))
    return moved


@live.fresh_after
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    aim = sub.add_parser("target", help="where a picture of this reference goes")
    aim.add_argument("ref", help="FEAT-NNN, AC-NNN-N, or any words for a project picture")
    keep = sub.add_parser("save", help="move a rendered picture out of the working folder")
    keep.add_argument("svg", help=f"file name in {WORKING}/")
    keep.add_argument("--to", required=True, help="feature, project, or a path in the repository")
    keep.add_argument("--feat", help="the feature, with --to feature")
    keep.add_argument("--embed", action="store_true", help="show it in the feature")
    keep.add_argument("--alt", help="with --embed: one sentence, with the criteria it shows")
    for each in (aim, keep):
        each.add_argument("--scope-root", required=True, type=Path, help="resolved project folder")
    args = parser.parse_args(argv)
    base = args.scope_root
    try:
        if args.cmd == "target":
            print(json.dumps(target(base, args.ref), indent=2))
            return 0
        if args.embed and (args.to != "feature" or not args.alt):
            raise ValueError("--embed needs --to feature and --alt")
        moved = save(base, args.svg, args.to, args.feat)
        for path in moved:
            print(path.relative_to(base) if path.is_relative_to(base) else path)
        if args.embed:
            picture = next(p for p in moved if p.suffix == ".svg").relative_to(base).as_posix()
            print(embed_diagram.run(base, args.feat, picture, args.alt))
    except embed_diagram.Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except (ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
