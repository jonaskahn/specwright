"""What a change to a shared part reaches: the table in `docs/architecture.md`.

The skeleton of an app builds the parts that many features use. A row says what else to check
when one of them changes. It names code only: how something looks stands in `DESIGN.md`.
"""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import repopaths, tables

HEADING = "What a change reaches"
COLUMNS = ("If you change", "Also check", "Not touched")
FILE = "docs/architecture.md"
EMPTY = "No shared part has a row yet."
INTRO = (
    "Look here before you change a part that two or more features use. Add, correct or remove "
    "its row in the same change."
)


def place() -> list[str]:
    """The section before there is anything to list."""
    return [f"## {HEADING}", "", INTRO, "", EMPTY, ""]


def section(text: str) -> str | None:
    """The body of the section; None when the file has none."""
    found = re.search(rf"^## {re.escape(HEADING)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return found.group(1) if found else None


def rows(text: str) -> list[list[str]]:
    """The rows of the map: part, what to check, what is not touched."""
    table = tables.parse(section(text) or "").table
    if table is None:
        return []
    return [(list(row) + ["", "", ""])[:3] for row in table.rows]


def read(folder: Path) -> str:
    path = folder / FILE
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def paths(cell: str) -> list[str]:
    """The paths one cell names."""
    return [item.text for item in repopaths.named(cell)]


# --------------------------------------------------------------------------- the check


def problems(repo: repopaths.Repo, folder: Path) -> list[str]:
    """What is wrong with the map of the app in `folder`: a cell without a word, a part that
    stands twice, a row without a path, a path that is not there."""
    out: list[str] = []
    seen: set[str] = set()
    for part, check, untouched in rows(read(folder)):
        named = paths(part)
        label = named[0] if named else part
        if not named:
            out.append(f"{label}: the first cell needs the path of the part, in code marks")
        for title, cell in zip(COLUMNS[1:], (check, untouched), strict=True):
            if cell.strip() in ("", "-", tables.EMPTY):
                out.append(f'{label}: "{title}" is empty; write what, or "nothing" with the reason')
        if label in seen:
            out.append(f"{label}: stands twice; keep one row")
        seen.add(label)
        for cell in (part, check, untouched):
            out += [
                f"{label}: names {p.text}, {p.why}" for p in repopaths.problems(repo, folder, cell)
            ]
    return list(dict.fromkeys(out))


_TESTS = re.compile(
    r"(?:^|/)(?:tests?|spec|e2e|__tests__)/|[._](?:test|spec)\.|_test\.|(?:^|/)test_"
)
_AREA = re.compile(r"(?:^|.*/)(?:features|modules)/[^/]+(?=/)", re.I)
_SCRIPT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", ".astro", ".dart")
_QUOTED = re.compile(r"""(?:\bfrom|\bimport|\bexport|\brequire\()\s*\(?\s*['"]([^'"]+)['"]""")
_PY = re.compile(r"^\s*(?:from\s+([.\w]+)\s+import\s+([\w, ]+)|import\s+([\w.]+))", re.M)
_GO = re.compile(r'^\s*(?:import\s+)?(?:[\w.]+\s+)?"([\w./-]+/[\w./-]+)"\s*$', re.M)
_JVM = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+)", re.M)


def _targets(name: str, text: str) -> list[tuple[str, bool]]:
    """What a source file imports, as the end of a path without its extension. True: the whole
    path from the folder of the app."""
    here = Path(name).parent
    out: list[tuple[str, bool]] = []
    if name.endswith(_SCRIPT):
        for spec in _QUOTED.findall(text):
            spec = re.sub(r"\.(?:tsx?|jsx?|mjs|dart|vue|svelte|astro)$", "", spec)
            if spec.startswith("."):
                out.append((_norm(here / spec), True))
            elif cut := re.match(r"(?:[@~$]\w*|package:\w+)/(.+)", spec):
                out.append((cut[1], False))
            elif name.endswith(".dart") and "/" in spec and ":" not in spec:
                out.append((_norm(here / spec), True))
    elif name.endswith(".py"):
        for source, names, plain in _PY.findall(text):
            module = source or plain
            dots = len(module) - len(module.lstrip("."))
            tail = module.lstrip(".").replace(".", "/")
            base = here
            for _ in range(dots - 1):
                base = base.parent
            start = _norm(base / tail) if dots else tail
            found = [start, *(f"{start}/{n.strip()}" for n in names.split(",") if n.strip())]
            out += [(item, bool(dots)) for item in found if item]
    elif name.endswith(".go"):
        out += [
            (spec.split("/", 1)[1] if "." not in spec.split("/")[0] else spec, False)
            for spec in _GO.findall(text)
        ]
    elif name.endswith((".java", ".kt")):
        out += [(spec.replace(".", "/"), False) for spec in _JVM.findall(text)]
    return out


def _norm(path: Path) -> str:
    out: list[str] = []
    for part in path.parts:
        if part == "..":
            out = out[:-1]
        elif part != ".":
            out.append(part)
    return "/".join(out)


def _parts(names: list[str]) -> dict[str, str]:
    """The path an import can end with -> the part: a file, or in Go the folder of a package."""
    out: dict[str, str] = {}
    for name in names:
        path = Path(name)
        if name.endswith(".go"):
            folder = path.parent.as_posix()
            out[folder] = f"{folder}/"
            continue
        stem = path.with_suffix("").as_posix()
        out[stem] = name
        if path.stem in ("index", "__init__"):
            out[path.parent.as_posix()] = name
    return out


def shared(repo: repopaths.Repo, folder: Path) -> list[tuple[str, list[str]]]:
    """The parts two or more features import, most used first: (part, the features). Read from
    the text of the imports, so a part that is only injected stays unseen."""
    start = repo.place(folder, ".")
    prefix = "" if start in (None, ".") else f"{start}/"
    names = sorted(
        n.removeprefix(prefix)
        for n in repo.files
        if n.startswith(prefix)
        and n.endswith((*_SCRIPT, ".py", ".go", ".java", ".kt"))
        and not _TESTS.search(n)
    )
    known = _parts(names)
    # The end of each path, so an import that starts at an alias or a package is found too.
    ends: dict[str, list[str]] = {}
    for stem in known:
        ends.setdefault(stem.rsplit("/", 1)[-1], []).append(stem)
    users: dict[str, set[str]] = {}
    for name in names:
        try:
            text = (repo.top / (prefix + name)).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        area = _area(name)
        for target, whole in _targets(name, text):
            for stem in ends.get(target.rsplit("/", 1)[-1], []):
                if stem == target or (not whole and _tail(stem, target)):
                    if _area(known[stem] if known[stem].endswith("/") else stem) != area:
                        users.setdefault(known[stem], set()).add(area)
                    break
    found = [(part, sorted(areas)) for part, areas in users.items() if len(areas) > 1]
    return sorted(found, key=lambda item: (-len(item[1]), item[0]))


def _tail(stem: str, target: str) -> bool:
    return stem.endswith(f"/{target}") or target.endswith(f"/{stem}")


def _area(name: str) -> str:
    """The feature a file belongs to, or the folder that holds it."""
    found = _AREA.match(name)
    return found.group(0) if found else Path(name).parent.as_posix()


def hints(repo: repopaths.Repo, folder: Path, most: int = 10) -> list[str]:
    """Shared parts without a row. A hint and no finding: the reader decides."""
    listed = [p for row in rows(read(folder)) for p in paths(row[0])]
    out = []
    for part, areas in shared(repo, folder):
        # A row for a folder covers its files; a row for a file covers only itself.
        if not any(repopaths.covers(name, part) for name in listed):
            who = "features" if all(_AREA.match(f"{a}/") for a in areas) else "folders"
            out.append(f"{part} is used by {len(areas)} {who} and has no row")
    return out[:most]
