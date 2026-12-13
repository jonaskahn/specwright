#!/usr/bin/env python3
"""Record version 1 of a feature that was live before the kit.

    merge.py v1 --feat FEAT-NNN --analysis <target> [--cwd <project>] [--scope S]

Sets `origin: as-is`, `version: 1` and `analysis:` on the feature; refuses an unconfirmed
analysis. Version 1 is already built, so a later change to it is a nested CR
(`record.py change --of FEAT-NNN`). This script records no approval.
Exit codes: 0 ok, 2 usage or file error.
"""

import argparse
import json
import re
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_source_shared = _here.parent.parent / "_shared" / "scripts"
_local_shared = _here.parent / "_shared" / "scripts"
_shared = _local_shared if _local_shared.is_dir() else _source_shared
if not (_shared / "kitlib").is_dir():
    sys.exit(f"error: shared library missing at {_shared}/kitlib; reinstall this skill")
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from kitlib import frontmatter, fsio, live, paths, workspace  # noqa: E402


def _feature(base: Path, feat: str) -> Path:
    return paths.feature_doc(base, feat)


def _load(path: Path):
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error or not parsed.fm:
        raise ValueError(f"{path.name}: front matter unreadable")
    return text, parsed


def _set_fm(text: str, key: str, value: str) -> str:
    """Set one scalar front-matter key in place (added before the closing ---)."""
    head, sep, body = text.partition("\n---\n")
    if re.search(rf"^{key}:.*$", head, re.M):
        head = re.sub(rf"^{key}:.*$", f"{key}: {value}", head, count=1, flags=re.M)
    else:
        head = head + f"\n{key}: {value}"
    return head + sep + body


def v1(root: Path, scope: str, base: Path, feat: str, target: str) -> dict:
    """Mark a feature as version 1 of an existing feature, from a confirmed analysis."""
    path = base / "analysis" / "as-is" / f"{target}.analysis.md"
    if not path.is_file():
        raise ValueError(f"no analysis {target}")
    afm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    if afm.get("status") != "confirmed":
        raise ValueError(f"analysis {target} is not confirmed; analyze.py confirm {target} first")
    spath = _feature(base, feat)
    text, sp = _load(spath)
    if int(sp.fm.get("version") or 1) > 1:
        raise ValueError(
            f"{feat} is already version {sp.fm.get('version')}; v1 records only a first version"
        )
    rel = path.relative_to(base).as_posix()
    for key, value in (("origin", "as-is"), ("version", "1"), ("analysis", rel)):
        text = _set_fm(text, key, value)
    fsio.atomic_write(spath, text)
    return {"feature": feat, "origin": "as-is", "version": 1, "analysis": rel}


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("command", choices=["v1"])
    parser.add_argument("--feat", required=True, help="the feature to mark")
    parser.add_argument("--analysis", required=True, help="the confirmed analysis target")
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, args.scope, args.feat, cwd, True)
        base = workspace.scope_dir(root, scope)
        feat = args.feat.split(":")[-1]
        print(json.dumps(v1(root, scope, base, feat, args.analysis)))
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
