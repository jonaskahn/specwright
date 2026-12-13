#!/usr/bin/env python3
"""One-way workspace vocabulary migration. Dry-run by default; --write applies it.

Run with all writers stopped. Source evidence is immutable and is never rewritten.
Existing increment features require an explicit conversion to nested CRs first: guessing how
published IDs, dependencies and built task evidence map to a different entity is unsafe.
Hashes and approval evidence are never forged. If a link in approved content changes, normal
freshness checks require acceptance again. All destinations are checked before any write.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SKIP = {".git", "node_modules", "__pycache__", ".venv", ".codegraph"}
EVIDENCE = {"inputs", "sources", "snapshots"}
TEXT = {".md", ".yaml", ".yml", ".json", ".jsonl", ".tsv"}


def filename(name: str) -> str:
    return name.replace(".story.", ".feature.").replace("jira-story", "jira-feature")


def rewrite(text: str) -> str:
    """Rewrite structural vocabulary only, not a person's feature or source wording."""
    text = text.replace(".story.", ".feature.").replace("jira-story", "jira-feature")
    text = re.sub(
        r"(?m)^(\s*)(story|stories|story_hash|story_state)(\s*:)",
        lambda m: (
            m[1]
            + {
                "story": "feature",
                "stories": "features",
                "story_hash": "feature_hash",
                "story_state": "feature_state",
            }[m[2]]
            + m[3]
        ),
        text,
    )
    text = re.sub(
        r'"(story|stories|storyState|storyHash|storyPending)"\s*:',
        lambda m: (
            '"'
            + {
                "story": "feature",
                "stories": "features",
                "storyState": "featureState",
                "storyHash": "featureHash",
                "storyPending": "featurePending",
            }[m[1]]
            + '":'
        ),
        text,
    )
    text = re.sub(r"((?:round|layer|kind|stage)\s*:\s*)stories\b", r"\1features", text)
    fields = r"round|layer|kind|stage|step|outcome|level"
    text = re.sub(rf"(?m)^(\s*(?:{fields}):[ \t]*)story\b", r"\1feature", text)
    text = re.sub(r'("(?:round|layer|kind|stage)"\s*:\s*")stories"', r'\1features"', text)
    text = re.sub(rf'("(?:{fields})"\s*:\s*")story"', r'\1feature"', text)
    text = re.sub(r"(--round\s+|gate\s+)stories\b", r"\1features", text)
    text = re.sub(r"(--(?:layer|level|outcome)\s+)story\b", r"\1feature", text)
    # The registry stores the internal kind in a Markdown column, not a YAML key.
    text = re.sub(r"(?m)^(\|\s*(?:[A-Z]{2,5}:)?FEAT-\d+\s*\|\s*)story(\s*\|)", r"\1feature\2", text)
    return text


def scopes(root: Path) -> list[Path]:
    if not root.is_dir() or root.is_symlink():
        raise ValueError("workspace must be an existing non-symlink directory")
    out = [root] if (root / "project.yaml").is_file() else []
    projects = root / "projects"
    if projects.is_symlink():
        raise ValueError(f"refuse symlink directory: {projects}")
    if projects.is_dir():
        for manifest in sorted(projects.glob("*/project.yaml")):
            if manifest.parent.is_symlink():
                raise ValueError(f"refuse symlink directory: {manifest.parent}")
            out.append(manifest.parent)
    if not out:
        raise ValueError("no project.yaml found here or in projects/*")
    return out


def plan(root: Path) -> dict[Path, tuple[Path, bytes]]:
    """source -> (destination, new bytes), fully preflighted before the first mutation."""
    changes: dict[Path, tuple[Path, bytes]] = {}
    for base in scopes(root):
        pending = base / ".metadata/run/lifecycle-pending.json"
        if pending.exists():
            raise ValueError(
                f"{pending}: recover the pending lifecycle transition before migration"
            )
        for folder, dirs, files in os.walk(base, followlinks=False):
            here = Path(folder)
            dirs[:] = [
                d
                for d in dirs
                if d not in SKIP and d not in EVIDENCE and not (here == root and d == "projects")
            ]
            for d in dirs:
                if (here / d).is_symlink():
                    raise ValueError(f"refuse symlink directory: {here / d}")
            for name in sorted(files):
                src = here / name
                if src.suffix not in TEXT:
                    continue
                if src.is_symlink():
                    raise ValueError(f"refuse symlink: {src}")
                raw = src.read_bytes()
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise ValueError(f"not UTF-8: {src}") from exc
                if re.search(r"(?m)^increment_of\s*:", text):
                    raise ValueError(
                        f"{src}: increment_of needs an explicit conversion to a nested CR; "
                        "preserve its IDs and evidence before rerunning"
                    )
                dst = src.with_name(filename(name))
                new = rewrite(text).encode("utf-8")
                if dst != src and dst.exists():
                    raise ValueError(f"migration destination already exists: {dst}")
                if dst != src or new != raw:
                    changes[src] = (dst, new)
    destinations = [dst for dst, _ in changes.values()]
    if len(destinations) != len(set(destinations)):
        raise ValueError("multiple files map to the same migration destination")
    return changes


def run(root: Path, write: bool = False) -> dict[str, str]:
    if root.is_symlink():
        raise ValueError(f"refuse symlink workspace: {root}")
    root = root.resolve()
    embedded = root / ".specwright"
    if embedded.is_symlink():
        raise ValueError(f"refuse symlink workspace: {embedded}")
    if embedded.is_dir() and not (root / "project.yaml").is_file():
        root = embedded
    changes = plan(root)
    result = {
        str(src.relative_to(root)): str(dst.relative_to(root)) for src, (dst, _) in changes.items()
    }
    if not write:
        return result
    originals = {src: src.read_bytes() for src in changes}
    staged: list[Path] = []
    applied: list[tuple[Path, Path]] = []
    try:
        for src, (dst, data) in changes.items():
            if src.read_bytes() != originals[src]:
                raise ValueError(f"{src}: changed during migration; stop every writer first")
            if dst != src and dst.exists():
                raise ValueError(f"migration destination already exists: {dst}")
            temp = dst.with_name(dst.name + ".migrating")
            with temp.open("xb") as stream:
                staged.append(temp)
                stream.write(data)
            temp.chmod(src.stat().st_mode & 0o777)
            temp.replace(dst)
            applied.append((src, dst))
            if src != dst:
                src.unlink()
    except BaseException:
        for src, dst in reversed(applied):
            src.write_bytes(originals[src])
            if dst != src:
                dst.unlink(missing_ok=True)
        raise
    finally:
        for temp in staged:
            temp.unlink(missing_ok=True)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument(
        "--write", action="store_true", help="apply the preflighted one-way migration"
    )
    args = parser.parse_args(argv)
    try:
        changed = run(args.workspace, args.write)
    except (ValueError, OSError) as exc:
        print(f"migration refused: {exc}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "write": args.write,
                "files": changed,
                "note": "No approval hashes were reissued; check freshness before continuing.",
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
