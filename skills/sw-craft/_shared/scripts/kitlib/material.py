"""Batch intake of material: learn the picture batch by batch, keep what was learned.

Everything is imported, in small batches sized by a token budget. Each batch is imported (by
script), then understood (by the agent, reading the snapshots and assets), and what was learned
is stored in one **material profile** so the next batch, and every future import, starts from
it:

    preflight   the whole corpus, cheap, no reading and no writing: type, size, duplicates,
                route (source or asset), converter, refusals, estimated tokens, and the
                profile's prediction (category, tags, topic) for each file
    plan        batches under the token budget, in learning order: maps first (READMEs,
                indexes, overviews), then a spread sample (one per folder and type, newest
                first), then the rest grouped by folder; a later plan adds only new or changed
                files (a changed file becomes the next version of its source)
    import      one batch: sources through to_md.py, mockups and images through store.py
    record      the agent's understanding of one batch (understanding JSON): category, tags,
                topic, quality and summary per file, plus topics, glossary, entities, source
                trust, conflict hints and gaps; rules are learned from it
    map         the rich map (analysis/material/MAP.md), rebuilt from the profile

Categories are the project's own. The base set is a start; a file that fits none gets a
**proposed** category, and a proposed new category or merge waits for the owner
(`category confirm|merge|rename`): files that need it are held until then.

Modes. `learning`: the agent reads every file of the batch. `filing`: the picture has
settled (little new per batch and the rules predict well), so rules file the confident files
and the agent reads only the misses. A batch with much that is new, or rules that keep being
corrected, switches back to learning.

The map is a picture of the material, never requirements: no fact here is a requirement, no
question is raised from it, and it never sets the groups or the split. Discover and the deep
extraction (candidates) start from it.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from kitlib import frontmatter, fsio, paths

PROFILE = ".metadata/material/profile.json"
PLAN = ".metadata/material/batches.json"
MAP = "analysis/material/MAP.md"
DEFAULT_BUDGET = 40_000  # tokens of material one understanding pass reads
MAX_BYTES = 50 * 1024 * 1024
CHARS_PER_TOKEN = 4

BASE_CATEGORIES: dict[str, str] = {
    "requirements": "what a product or feature must do: specs, PRDs, user features, briefs",
    "rules": "business rules, policies, regulations, contracts and terms that constrain it",
    "ticket": "tracker issues, bug reports, backlog items",
    "meeting-notes": "minutes, call notes, decisions taken in a meeting",
    "research": "user research, interviews, surveys, market or competitor analysis",
    "api-spec": "interfaces between systems: endpoints, messages, schemas",
    "data-spec": "data models, field lists, reports, exports, sample data",
    "process": "how work is done today: procedures, SOPs, flows, runbooks",
    "mockup": "screens, wireframes, prototypes, UI designs",
    "design": "visual or architecture design: diagrams, style guides, design systems",
    "reference": "background a reader may need, not a source of requirements",
    "index": "a map of other material: tables of contents, READMEs, link lists",
}
QUALITIES = ("usable", "partial", "index-only", "unreadable")
ENTITY_KINDS = ("actor", "system", "org", "id", "place", "other")

TEXT_EXT = {
    ".md",
    ".markdown",
    ".txt",
    ".csv",
    ".html",
    ".htm",
    ".eml",
    ".json",
    ".xml",
    ".yaml",
    ".yml",
    ".rst",
    ".adoc",
}
PANDOC_EXT = {".docx", ".odt", ".epub", ".rtf"}
MARKITDOWN_EXT = {".xlsx", ".pptx"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp"}
DESIGN_EXT = {".fig", ".sketch", ".xd"}
HOLD_EXT = {
    ".doc": "legacy Word: export it as .docx from a trusted app first",
    ".xls": "legacy Excel: export it as .xlsx from a trusted app first",
    ".ppt": "legacy PowerPoint: export it as .pptx from a trusted app first",
    ".tif": "TIFF: supply a PDF or single images with a known page count",
    ".tiff": "TIFF: supply a PDF or single images with a known page count",
    ".zip": "archive: unpack the files you want imported, then import them",
}
SKIP_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".specwright",
    ".idea",
    ".vscode",
    "coverage",
}
MAP_NAMES = re.compile(
    r"(^|[-_ .])(readme|index|toc|contents|overview|summary|home)([-_ .]|$)", re.I
)
NAME_TOKEN = re.compile(r"[a-z][a-z]{2,}")
STOP_TOKENS = {
    "the",
    "and",
    "for",
    "final",
    "copy",
    "draft",
    "new",
    "old",
    "version",
    "doc",
    "file",
    "export",
    "img",
    "image",
    "screenshot",
    "scan",
}
CONFIDENT = 0.85  # a prediction this sure is filed by rule in filing mode
TO_FILING_NOVELTY = 1.0  # new things per 1,000 tokens, two batches in a row
TO_LEARNING_NOVELTY = 3.0
TO_FILING_ACCURACY = 0.85
TO_LEARNING_ACCURACY = 0.7


class MaterialError(ValueError):
    """A request the material intake cannot carry out as given."""


# ------------------------------------------------------------------------------------ storage


def _today() -> str:
    return datetime.date.today().isoformat()


def empty_profile() -> dict[str, Any]:
    return {
        "version": 1,
        "mode": "learning",
        "categories": {
            name: {"meaning": meaning, "status": "base", "examples": []}
            for name, meaning in BASE_CATEGORIES.items()
        },
        "files": {},
        "rules": [],
        "topics": {},
        "glossary": {},
        "entities": {},
        "trust": [],
        "conflicts": [],
        "gaps": [],
        "pending": [],
        "history": [],
    }


def load(base: Path) -> dict[str, Any]:
    path = base / PROFILE
    if not path.is_file():
        return empty_profile()
    data = json.loads(path.read_text(encoding="utf-8"))
    for key, value in empty_profile().items():
        data.setdefault(key, value)
    return data


def save(base: Path, profile: dict[str, Any]) -> None:
    fsio.atomic_write(base / PROFILE, json.dumps(profile, indent=1, sort_keys=True) + "\n")


def load_plan(base: Path) -> dict[str, Any]:
    path = base / PLAN
    if not path.is_file():
        return {"budget": DEFAULT_BUDGET, "roots": [], "batches": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_plan(base: Path, plan: dict[str, Any]) -> None:
    fsio.atomic_write(base / PLAN, json.dumps(plan, indent=1, sort_keys=True) + "\n")


def active_categories(profile: dict[str, Any]) -> list[str]:
    return sorted(
        name
        for name, c in profile["categories"].items()
        if c.get("status") in ("base", "confirmed")
    )


# ---------------------------------------------------------------------------------- preflight


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _walk(paths_in: list[Path]) -> list[tuple[Path, Path]]:
    """(root, file) pairs: files given directly, and files under folders, hidden and
    dependency folders and symlinks left out."""
    out: list[tuple[Path, Path]] = []
    for given in paths_in:
        given = given.resolve()
        if given.is_file() and not given.is_symlink():
            out.append((given.parent, given))
            continue
        if not given.is_dir():
            raise MaterialError(f"not a file or folder: {given}")
        for item in sorted(given.rglob("*")):
            rel = item.relative_to(given)
            if any(part.startswith(".") or part in SKIP_DIRS for part in rel.parts):
                continue
            if item.is_file() and not item.is_symlink():
                out.append((given, item))
    return out


def _pdf_pages(path: Path) -> int | None:
    if not shutil.which("pdfinfo"):
        return None
    try:
        done = subprocess.run(
            ["pdfinfo", str(path)], capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.search(r"^Pages:\s+(\d+)", done.stdout, re.M)
    return int(found.group(1)) if found else None


def route_of(path: Path) -> dict[str, Any]:
    """How a file comes in: `source` (text is read), `asset` (kept and looked at) or `hold`."""
    ext = path.suffix.lower()
    size = path.stat().st_size
    if size > MAX_BYTES:
        return {"route": "hold", "why": "over 50 MiB: split it or export the part you need"}
    if size == 0:
        return {"route": "hold", "why": "empty file"}
    if ext in HOLD_EXT:
        return {"route": "hold", "why": HOLD_EXT[ext]}
    if ext in IMAGE_EXT:
        return {"route": "asset", "kind": "image", "converter": None, "tokens": 1_000}
    if ext in DESIGN_EXT:
        return {"route": "asset", "kind": "mockup", "converter": None, "tokens": 200}
    if ext == ".url" or ext == ".webloc":
        return {"route": "asset", "kind": "other", "converter": None, "tokens": 50}
    if ext in TEXT_EXT:
        return {"route": "source", "converter": "built-in", "tokens": size // CHARS_PER_TOKEN}
    if ext in PANDOC_EXT:
        return {"route": "source", "converter": "pandoc", "tokens": size // 12}
    if ext in MARKITDOWN_EXT:
        return {"route": "source", "converter": "markitdown", "tokens": size // 16}
    if ext == ".pdf":
        pages = _pdf_pages(path)
        tokens = pages * 500 if pages else size // 30
        return {"route": "source", "converter": "pdftotext", "tokens": tokens, "pages": pages}
    return {"route": "hold", "why": f"unknown type {ext or '(none)'}: tell me what it is"}


def _converter_ready(name: str | None) -> bool:
    if name in (None, "built-in"):
        return True
    return shutil.which(name) is not None


def known_hashes(base: Path, profile: dict[str, Any]) -> dict[str, str]:
    """sha256 → the ID it was imported as (profile, snapshots, asset registry)."""
    # A held file is not known: once its reason is gone (a converter installed), it is planned.
    out = {
        sha: f.get("id") or f.get("status", "known")
        for sha, f in profile["files"].items()
        if f.get("status") != "held"
    }
    sources = base / paths.SOURCES
    if sources.is_dir():
        for snap in sources.glob("SRC-*.md"):
            fm = frontmatter.parse(snap.read_text(encoding="utf-8")).fm or {}
            digest = str(fm.get("sha256") or "").removeprefix("sha256:")
            if digest:
                out.setdefault(digest, str(fm.get("id") or snap.name.split("--")[0]))
    registry = base / ".metadata/asset-registry.md"
    if registry.is_file():
        for line in registry.read_text(encoding="utf-8").splitlines():
            found = re.search(r"\|\s*(ASSET-\d+)\s*\|.*sha256:([0-9a-f]{64})", line)
            if found:
                out.setdefault(found.group(2), found.group(1))
    return out


def preflight(base: Path, inputs: list[Path]) -> dict[str, Any]:
    """Look at the whole corpus without reading or writing: one row per file and totals."""
    profile = load(base)
    known = known_hashes(base, profile)
    by_path = {f.get("path"): sha for sha, f in profile["files"].items()}
    rows: list[dict[str, Any]] = []
    seen: dict[str, str] = {}
    for root, path in _walk(inputs):
        rel = path.relative_to(root).as_posix()
        label = f"{root.name}/{rel}"
        sha = _sha(path)
        info = route_of(path)
        row: dict[str, Any] = {
            "path": str(path),
            "label": label,
            "sha": sha,
            "bytes": path.stat().st_size,
            "modified": datetime.date.fromtimestamp(path.stat().st_mtime).isoformat(),
            **info,
        }
        if sha in seen:
            row["state"] = "duplicate"
            row["same_as"] = seen[sha]
        elif sha in known:
            row["state"] = "known"
            row["id"] = known[sha]
        elif str(path) in by_path:
            row["state"] = "new-version"
            row["previous"] = profile["files"][by_path[str(path)]].get("id")
        else:
            row["state"] = "new"
        seen.setdefault(sha, label)
        if info["route"] != "hold":
            row["converter_ready"] = _converter_ready(info.get("converter"))
            if not row["converter_ready"]:
                row["why"] = f"{info['converter']} is not installed: install it, then plan again"
        row["predicted"] = predict(profile, label)
        rows.append(row)
    todo = [r for r in rows if r["state"] in ("new", "new-version")]
    return {
        "files": len(rows),
        "to_import": len(todo),
        "tokens": sum(int(r.get("tokens") or 0) for r in todo),
        "by_route": _count(todo, "route"),
        "by_state": _count(rows, "state"),
        "held": [
            {"file": r["label"], "why": r["why"]}
            for r in todo
            if r["route"] == "hold" or r.get("converter_ready") is False
        ],
        "missing_converters": sorted(
            {r["converter"] for r in todo if r.get("converter_ready") is False}
        ),
        "mode": profile["mode"],
        "rows": rows,
    }


def _count(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for row in rows:
        out[str(row.get(key))] = out.get(str(row.get(key)), 0) + 1
    return dict(sorted(out.items()))


# --------------------------------------------------------------------------------------- plan


def _phase(row: dict[str, Any], sampled: set[tuple[str, str]]) -> str:
    name = Path(row["label"]).name
    if (
        MAP_NAMES.search(Path(name).stem)
        or row["label"].count("/") <= 1
        and row["route"] == "source"
        and int(row.get("tokens") or 0) < 1_500
    ):
        return "map"
    key = (str(Path(row["label"]).parent), Path(name).suffix.lower())
    if key not in sampled:
        sampled.add(key)
        return "sample"
    return "bulk"


def plan(base: Path, inputs: list[Path], budget: int | None = None) -> dict[str, Any]:
    """Cut the files not yet imported into batches under the token budget and add them to the
    plan. Learning order: maps, then a spread sample (newest first), then the rest by folder."""
    current = load_plan(base)
    budget = int(budget or current.get("budget") or DEFAULT_BUDGET)
    if budget < 2_000:
        raise MaterialError("a batch budget below 2,000 tokens leaves no room to understand")
    found = preflight(base, inputs)
    planned = {sha for b in current["batches"] for sha in b["files"]}
    todo = [
        r
        for r in found["rows"]
        if r["state"] in ("new", "new-version")
        and r["route"] != "hold"
        and r.get("converter_ready") is not False
        and r["sha"] not in planned
    ]
    todo.sort(key=lambda r: r["modified"], reverse=True)
    sampled: set[tuple[str, str]] = set()
    phased = {"map": [], "sample": [], "bulk": []}
    for row in todo:
        phased[_phase(row, sampled)].append(row)
    phased["bulk"].sort(key=lambda r: (str(Path(r["label"]).parent), r["label"]))
    profile = load(base)
    number = max((b["n"] for b in current["batches"]), default=0)
    added = []
    for phase in ("map", "sample", "bulk"):
        batch: list[dict[str, Any]] = []
        tokens = 0
        for row in phased[phase]:
            cost = max(50, int(row.get("tokens") or 0))
            if batch and tokens + cost > budget:
                number += 1
                added.append(_batch(number, phase, batch, tokens, budget))
                batch, tokens = [], 0
            batch.append(row)
            tokens += cost
        if batch:
            number += 1
            added.append(_batch(number, phase, batch, tokens, budget))
    for row in todo:
        entry = profile["files"].setdefault(row["sha"], {})
        entry.update(
            {
                "path": row["path"],
                "label": row["label"],
                "route": row["route"],
                "kind": row.get("kind"),
                "tokens": int(row.get("tokens") or 0),
                "status": "planned",
                "previous": row.get("previous"),
                "predicted": row["predicted"],
            }
        )
    for row in found["rows"]:
        unready = row.get("converter_ready") is False
        if (row["route"] == "hold" or unready) and row["state"] in ("new", "new-version"):
            profile["files"].setdefault(
                row["sha"],
                {"path": row["path"], "label": row["label"], "status": "held", "why": row["why"]},
            )
    current["budget"] = budget
    current["roots"] = sorted({*current.get("roots", []), *(str(p.resolve()) for p in inputs)})
    current["batches"] += added
    save_plan(base, current)
    save(base, profile)
    return {
        "budget": budget,
        "added": [
            {"n": b["n"], "phase": b["phase"], "files": len(b["files"]), "tokens": b["tokens"]}
            for b in added
        ],
        "held": found["held"],
        "skipped": found["by_state"],
        "missing_converters": found["missing_converters"],
    }


def _batch(
    n: int, phase: str, rows: list[dict[str, Any]], tokens: int, budget: int
) -> dict[str, Any]:
    """One batch. `large`: one file over the budget, read by its recap and outline first."""
    return {
        "n": n,
        "phase": phase,
        "files": [r["sha"] for r in rows],
        "tokens": tokens,
        "status": "planned",
        "large": tokens > budget,
    }


def batch_of(base: Path, n: int | None) -> dict[str, Any]:
    batches = load_plan(base)["batches"]
    if n is None:
        open_ = [b for b in batches if b["status"] != "done"]
        if not open_:
            raise MaterialError("every planned batch is done; plan new material first")
        return open_[0]
    for b in batches:
        if b["n"] == n:
            return b
    raise MaterialError(f"no batch {n}")


def refresh_batches(base: Path, profile: dict[str, Any] | None = None) -> None:
    """Each batch's status, from its files: `planned` (a file not imported), `imported` (a
    file not understood), `understood` (a file waits for a category decision), `done`."""
    profile = profile or load(base)
    current = load_plan(base)
    for b in current["batches"]:
        states = [profile["files"].get(sha, {}) for sha in b["files"]]
        if any(f.get("status") == "planned" for f in states):
            b["status"] = "planned"
        elif any(f.get("status") == "imported" for f in states):
            b["status"] = "imported"
        elif any(
            f.get("status") == "held" and "waits for your confirmation" in str(f.get("why"))
            for f in states
        ):
            b["status"] = "understood"
        else:
            b["status"] = "done"
    save_plan(base, current)


# ------------------------------------------------------------------------------------- import


def import_batch(
    base: Path,
    n: int,
    craft_scripts: Path,
    shared_scripts: Path,
    scope: str | None = None,
    run=subprocess.run,
) -> dict[str, Any]:
    """Import one batch: sources through to_md.py (and secrets_scan.py), assets through
    store.py. Never reads a file's meaning; that is the agent's step (`record`)."""
    batch = batch_of(base, n)
    profile = load(base)
    done, held = [], []
    for sha in batch["files"]:
        entry = profile["files"][sha]
        if entry.get("status") not in ("planned",):
            continue
        path = Path(entry["path"])
        if not path.is_file():
            entry.update(status="held", why="the file is gone since the plan")
            held.append({"file": entry["label"], "why": entry["why"]})
            continue
        if entry["route"] == "asset":
            kind = _asset_kind(entry)
            argv = [
                sys.executable,
                str(shared_scripts / "store.py"),
                "--root",
                str(base),
                "--kind",
                kind,
                "--source",
                str(path),
                "--refs",
                "",
            ]
            result = run(argv, capture_output=True, text=True, timeout=120, check=False)
            found = re.match(r"(ASSET-\d+)\s+(\S+)", result.stdout.strip())
            if result.returncode not in (0, 4) or not found:
                entry.update(status="held", why="store.py refused it")
                held.append({"file": entry["label"], "why": entry["why"]})
                continue
            entry.update(
                status="imported",
                id=found.group(1),
                snapshot=f"{paths.ASSETS}/{found.group(2)}",
                quality="usable",
                kind=kind,
            )
            done.append(entry)
            continue
        argv = [
            sys.executable,
            str(craft_scripts / "to_md.py"),
            str(path),
            "--out",
            str(base / paths.SOURCES),
            "--title",
            Path(entry["label"]).stem,
        ]
        if scope:
            argv += ["--scope", scope]
        if entry.get("previous"):
            argv += ["--supersedes", str(entry["previous"])]
        result = run(argv, capture_output=True, text=True, timeout=600, check=False)
        try:
            data = json.loads(result.stdout or "{}")
        except ValueError:
            data = {}
        if result.returncode in (2, 3) or not data.get("id"):
            entry.update(status="held", why=f"to_md.py exit {result.returncode}")
            held.append({"file": entry["label"], "why": entry["why"]})
            continue
        snapshot = base / paths.SOURCES / str(data.get("file") or "")
        quality = (
            "index-only"
            if data.get("content_class") == "index-only"
            else "partial"
            if data.get("degraded")
            else "usable"
        )
        if entry.get("previous"):
            for old in profile["files"].values():
                if old.get("id") == entry["previous"]:
                    old["replaced_by"] = data["id"]
        entry.update(
            status="imported",
            id=data["id"],
            snapshot=f"{paths.SOURCES}/{data.get('file')}" if data.get("file") else None,
            quality=quality,
            warnings=data.get("warnings") or [],
        )
        if snapshot.is_file():
            entry["tokens"] = len(snapshot.read_text(encoding="utf-8")) // CHARS_PER_TOKEN
            scan = run(
                [sys.executable, str(craft_scripts / "secrets_scan.py"), str(snapshot)],
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            if scan.returncode == 1:
                entry.update(status="held", why="secrets found: redact a copy first")
                held.append({"file": entry["label"], "why": entry["why"]})
                continue
        done.append(entry)
    save(base, profile)
    refresh_batches(base, profile)
    return {
        "batch": batch["n"],
        "imported": [
            {
                "file": e["label"],
                "id": e.get("id"),
                "route": e["route"],
                "quality": e.get("quality"),
                "read": e.get("snapshot") or e.get("path"),
                "tokens": e.get("tokens"),
                "predicted": e.get("predicted"),
            }
            for e in done
        ],
        "held": held,
        "next": "read each file, then write the understanding JSON (intake.py template) and "
        "run intake.py record",
    }


def _asset_kind(entry: dict[str, Any]) -> str:
    predicted = (entry.get("predicted") or {}).get("category")
    if predicted == "mockup":
        return "mockup"
    if predicted == "design":
        return "diagram"
    return entry.get("kind") or "image"


# ------------------------------------------------------------------------------------- rules


def features_of(label: str) -> list[str]:
    """What a rule can match on: the folder, the extension, words of the file name."""
    path = Path(label)
    out = [f"dir:{path.parent.as_posix()}", f"ext:{path.suffix.lower() or '(none)'}"]
    words = {w for w in NAME_TOKEN.findall(path.stem.lower()) if w not in STOP_TOKENS}
    out += [f"name:{w}" for w in sorted(words)]
    return out


WEIGHT = {"dir": 3.0, "name": 2.0, "ext": 1.0}


def predict(profile: dict[str, Any], label: str) -> dict[str, Any]:
    """The rules' best guess for a file: category, topic and tags, each with a confidence."""
    feats = set(features_of(label))
    out: dict[str, Any] = {"category": None, "confidence": 0.0, "because": []}
    for target in ("category", "topic"):
        scores: dict[str, float] = {}
        support: dict[str, list[str]] = {}
        for rule in profile["rules"]:
            if rule["target"] != target or rule["match"] not in feats or rule["hits"] < 2:
                continue
            precision = (rule["hits"] + 1) / (rule["hits"] + rule["misses"] + 2)
            weight = WEIGHT[rule["match"].split(":", 1)[0]] * precision
            scores[rule["value"]] = scores.get(rule["value"], 0.0) + weight
            support.setdefault(rule["value"], []).append(rule["match"])
        if not scores:
            continue
        best = max(scores, key=scores.get)
        total = sum(scores.values())
        best_precision = max(
            (r["hits"] + 1) / (r["hits"] + r["misses"] + 2)
            for r in profile["rules"]
            if r["target"] == target and r["value"] == best and r["match"] in feats
        )
        confidence = round(best_precision * scores[best] / total, 2)
        if target == "category":
            out.update(category=best, confidence=confidence, because=support[best])
        else:
            out.update(topic=best, topic_confidence=confidence)
    tags = []
    for rule in profile["rules"]:
        sure = (rule["hits"] + 1) / (rule["hits"] + rule["misses"] + 2) >= 0.75
        if rule["target"] == "tag" and rule["match"] in feats and rule["hits"] >= 2 and sure:
            tags.append(rule["value"])
    out["tags"] = sorted(set(tags))
    return out


def _learn(profile: dict[str, Any], label: str, target: str, value: str) -> None:
    feats = features_of(label)
    rules = profile["rules"]
    for feat in feats:
        matched = False
        for rule in rules:
            if rule["target"] != target or rule["match"] != feat:
                continue
            if target == "tag":
                if rule["value"] == value:
                    rule["hits"] += 1
                    matched = True
                continue
            if rule["value"] == value:
                rule["hits"] += 1
                matched = True
            else:
                rule["misses"] += 1
        if not matched:
            rules.append({"target": target, "match": feat, "value": value, "hits": 1, "misses": 0})


def _unlearn_tags(profile: dict[str, Any], label: str, kept: list[str]) -> None:
    """A tag rule whose feature matched but whose tag the file did not get takes a miss."""
    feats = set(features_of(label))
    for rule in profile["rules"]:
        if rule["target"] == "tag" and rule["match"] in feats and rule["value"] not in kept:
            rule["misses"] += 1


# ------------------------------------------------------------------------------------- record


def template(base: Path, n: int | None = None) -> dict[str, Any]:
    """The understanding JSON for one batch, prefilled with the rules' predictions. In filing
    mode the confident files are left out: rules file them when the batch is recorded."""
    profile = load(base)
    batch = batch_of(base, n)
    files = []
    for sha in batch["files"]:
        entry = profile["files"][sha]
        if entry.get("status") != "imported":
            continue
        guess = predict(profile, entry["label"])
        if profile["mode"] == "filing" and guess["confidence"] >= CONFIDENT and guess.get("topic"):
            continue
        files.append(
            {
                "id": entry.get("id"),
                "read": entry.get("snapshot") or entry.get("path"),
                "category": guess["category"] or "",
                "tags": guess["tags"],
                "topic": guess.get("topic") or "",
                "quality": entry.get("quality") or "usable",
                "summary": "",
                "terms": [],
                "entities": [],
            }
        )
    return {
        "batch": batch["n"],
        "mode": profile["mode"],
        "categories_in_use": active_categories(profile),
        "files": files,
        "categories": [],
        "topics": [],
        "glossary": [],
        "trust": [],
        "conflicts": [],
        "gaps": [],
        "claims": [],
    }


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:60]


def record(base: Path, understanding: dict[str, Any]) -> dict[str, Any]:
    """Store the agent's understanding of one batch, learn rules, update the mode and the map.

    A file whose category is a proposed (not yet confirmed) one is held until the owner
    decides; everything else is stored at once."""
    profile = load(base)
    n = int(understanding.get("batch") or 0)
    refresh_batches(base, profile)
    batch = batch_of(base, n)
    if batch["status"] in ("planned", "done"):
        raise MaterialError(
            f"batch {n} is {batch['status']}: "
            + (
                "import it first"
                if batch["status"] == "planned"
                else "it was recorded already; change a category with "
                "`intake.py category merge|rename`"
            )
        )
    by_id = {f.get("id"): sha for sha, f in profile["files"].items() if f.get("id")}
    before = _sizes(profile)
    problems: list[str] = []
    proposals = []
    for item in understanding.get("categories") or []:
        name = _slug(item.get("name", ""))
        action = item.get("action", "new")
        if not name:
            problems.append("a proposed category has no name")
            continue
        if action == "merge":
            into = _slug(item.get("into", ""))
            if into not in profile["categories"] or name not in profile["categories"]:
                problems.append(f"merge {name} into {into}: both must exist")
                continue
            proposals.append(
                {
                    "action": "merge",
                    "name": name,
                    "into": into,
                    "why": item.get("why", ""),
                    "batch": n,
                }
            )
            continue
        if name in profile["categories"] and profile["categories"][name]["status"] != "proposed":
            continue
        if not str(item.get("meaning", "")).strip():
            problems.append(f"new category {name} needs a one-line meaning")
            continue
        profile["categories"][name] = {
            "meaning": item["meaning"].strip(),
            "status": "proposed",
            "examples": [],
            "proposed_in": n,
            "near": [_slug(x) for x in item.get("near") or []],
        }
        proposals.append(
            {
                "action": "new",
                "name": name,
                "meaning": item["meaning"].strip(),
                "near": item.get("near") or [],
                "batch": n,
            }
        )
    for topic in understanding.get("topics") or []:
        slug = _slug(topic.get("slug") or topic.get("title", ""))
        if not slug:
            continue
        entry = profile["topics"].setdefault(
            slug,
            {"title": topic.get("title") or slug, "summary": "", "files": [], "first_batch": n},
        )
        if topic.get("title"):
            entry["title"] = topic["title"]
        if topic.get("summary"):
            entry["summary"] = topic["summary"]
    predicted = correct = 0
    stored, held_for_owner = [], []
    listed = set()
    for item in understanding.get("files") or []:
        sha = by_id.get(item.get("id"))
        if sha is None or sha not in batch["files"]:
            problems.append(f"{item.get('id')}: not a file of batch {n}")
            continue
        listed.add(sha)
        entry = profile["files"][sha]
        category = _slug(item.get("category", ""))
        if category not in profile["categories"]:
            problems.append(f"{item.get('id')}: unknown category {category!r}; propose it")
            continue
        quality = item.get("quality") or entry.get("quality") or "usable"
        if quality not in QUALITIES:
            problems.append(f"{item.get('id')}: quality is one of {', '.join(QUALITIES)}")
            continue
        topic = _slug(item.get("topic", ""))
        if topic and topic not in profile["topics"]:
            profile["topics"][topic] = {
                "title": item["topic"],
                "summary": "",
                "files": [],
                "first_batch": n,
            }
        guess = entry.get("predicted") or {}
        if guess.get("category"):
            predicted += 1
            correct += guess["category"] == category
        entry.update(
            category=category,
            tags=sorted({_tag(t) for t in item.get("tags") or [] if _tag(t)}),
            topic=topic or None,
            quality=quality,
            summary=str(item.get("summary", "")).strip(),
            terms=sorted({str(t).strip() for t in item.get("terms") or [] if str(t).strip()}),
            by="agent",
            batch=n,
        )
        _entities(profile, entry, item.get("entities") or [])
        if profile["categories"][category]["status"] == "proposed":
            entry["status"] = "held"
            entry["why"] = f"category {category} waits for your confirmation"
            held_for_owner.append(entry["id"])
            continue
        _accept(profile, entry, topic)
        stored.append(entry["id"])
    filed_by_rule = []
    if profile["mode"] == "filing":
        for sha in batch["files"]:
            entry = profile["files"][sha]
            if sha in listed or entry.get("status") != "imported":
                continue
            guess = predict(profile, entry["label"])
            if guess["confidence"] >= CONFIDENT and guess.get("topic"):
                entry.update(
                    category=guess["category"],
                    tags=guess["tags"],
                    topic=guess["topic"],
                    by="rule",
                    batch=n,
                    quality=entry.get("quality") or "usable",
                )
                _accept(profile, entry, guess["topic"], learn=False)
                filed_by_rule.append(entry["id"])
    if problems:
        raise MaterialError("; ".join(problems))
    left = [
        profile["files"][sha].get("id") or profile["files"][sha]["label"]
        for sha in batch["files"]
        if profile["files"][sha].get("status") == "imported"
    ]
    _knowledge(profile, understanding, n)
    profile["pending"] += [p for p in proposals if p not in profile["pending"]]
    after = _sizes(profile)
    new = {k: after[k] - before[k] for k in after}
    tokens = sum(int(profile["files"][sha].get("tokens") or 0) for sha in batch["files"]) or 1
    novelty = round(sum(new.values()) * 1000 / tokens, 2)
    accuracy = round(correct / predicted, 2) if predicted else None
    profile["history"].append(
        {
            "batch": n,
            "date": _today(),
            "tokens": tokens,
            "files": len(batch["files"]),
            "new": new,
            "novelty": novelty,
            "predicted": predicted,
            "correct": correct,
            "accuracy": accuracy,
            "mode": profile["mode"],
            "filed_by_rule": len(filed_by_rule),
        }
    )
    switched = _mode(profile)
    save(base, profile)
    refresh_batches(base, profile)
    render_map(base)
    return {
        "batch": n,
        "stored": stored,
        "filed_by_rule": filed_by_rule,
        "not_understood_yet": left,
        "held_for_your_decision": held_for_owner,
        "decide": [p for p in profile["pending"]],
        "new": new,
        "novelty": novelty,
        "accuracy": accuracy,
        "mode": profile["mode"],
        "mode_changed": switched,
        "map": MAP,
    }


def _tag(value: Any) -> str:
    text = str(value or "").strip()
    key, sep, rest = text.partition(":")
    text = f"{key.lower()}{sep}{rest}"
    return (
        text
        if re.match(r"^[a-z0-9][a-z0-9._-]{0,39}(:[A-Za-z0-9][A-Za-z0-9._/-]{0,59})?$", text)
        else ""
    )


def _accept(
    profile: dict[str, Any], entry: dict[str, Any], topic: str | None, learn: bool = True
) -> None:
    entry["status"] = "understood"
    entry.pop("why", None)
    category = profile["categories"][entry["category"]]
    if len(category["examples"]) < 3 and entry.get("id") not in category["examples"]:
        category["examples"].append(entry.get("id"))
    if topic:
        files = profile["topics"].setdefault(
            topic, {"title": topic, "summary": "", "files": [], "first_batch": entry["batch"]}
        )["files"]
        if entry.get("id") not in files:
            files.append(entry.get("id"))
    if learn:
        _learn(profile, entry["label"], "category", entry["category"])
        if topic:
            _learn(profile, entry["label"], "topic", topic)
        for tag in entry.get("tags") or []:
            _learn(profile, entry["label"], "tag", tag)
        _unlearn_tags(profile, entry["label"], entry.get("tags") or [])


def _entities(profile: dict[str, Any], entry: dict[str, Any], items: list[Any]) -> None:
    for item in items:
        if isinstance(item, str):
            item = {"name": item, "kind": "other"}
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        kind = item.get("kind") if item.get("kind") in ENTITY_KINDS else "other"
        known = profile["entities"].setdefault(name, {"kind": kind, "files": []})
        if entry.get("id") not in known["files"]:
            known["files"].append(entry.get("id"))


def _knowledge(profile: dict[str, Any], understanding: dict[str, Any], n: int) -> None:
    for item in understanding.get("glossary") or []:
        term = str(item.get("term", "")).strip()
        if not term:
            continue
        known = profile["glossary"].setdefault(
            term, {"meaning": "", "aliases": [], "ambiguous": False, "first_batch": n}
        )
        if item.get("meaning"):
            known["meaning"] = item["meaning"]
        known["aliases"] = sorted({*known["aliases"], *(item.get("aliases") or [])})
        known["ambiguous"] = bool(item.get("ambiguous", known["ambiguous"]))
    for item in understanding.get("trust") or []:
        source = str(item.get("source", "")).strip()
        if source:
            profile["trust"] = [t for t in profile["trust"] if t["source"] != source]
            profile["trust"].append(
                {
                    "source": source,
                    "rank": int(item.get("rank") or 3),
                    "why": item.get("why", ""),
                    "batch": n,
                }
            )
    for item in understanding.get("conflicts") or []:
        if item.get("a") and item.get("b"):
            profile["conflicts"].append(
                {
                    "topic": _slug(item.get("topic", "")),
                    "claim": item.get("claim", ""),
                    "a": item["a"],
                    "b": item["b"],
                    "batch": n,
                }
            )
    for item in understanding.get("gaps") or []:
        if item.get("missing"):
            profile["gaps"].append(
                {"topic": _slug(item.get("topic", "")), "missing": item["missing"], "batch": n}
            )


def _sizes(profile: dict[str, Any]) -> dict[str, int]:
    tags = {t for f in profile["files"].values() for t in f.get("tags") or []}
    return {
        "categories": len(profile["categories"]),
        "topics": len(profile["topics"]),
        "terms": len(profile["glossary"]),
        "entities": len(profile["entities"]),
        "tags": len(tags),
    }


def _mode(profile: dict[str, Any]) -> str | None:
    """Switch between learning and filing from the last batches; returns the new mode or None."""
    recent = profile["history"][-2:]
    if profile["mode"] == "learning" and len(recent) == 2:
        sure = sum(h["predicted"] for h in recent) >= 5 and all(
            (h["accuracy"] or 0) >= TO_FILING_ACCURACY for h in recent
        )
        if sure and all(h["novelty"] < TO_FILING_NOVELTY for h in recent):
            profile["mode"] = "filing"
            return "filing"
    if profile["mode"] == "filing" and recent:
        last = recent[-1]
        if last["novelty"] >= TO_LEARNING_NOVELTY or (
            last["accuracy"] is not None and last["accuracy"] < TO_LEARNING_ACCURACY
        ):
            profile["mode"] = "learning"
            return "learning"
    return None


# --------------------------------------------------------------------------------- categories


def decide(
    base: Path, action: str, name: str, into: str | None = None, meaning: str | None = None
) -> dict[str, Any]:
    """The owner's decision on a category: confirm or rename a proposed one, merge one into
    another, or add one up front. Held files move on with it."""
    profile = load(base)
    name = _slug(name)
    cats = profile["categories"]
    released: list[str] = []
    if action == "add":
        if not meaning:
            raise MaterialError("a new category needs --meaning")
        cats[name] = {"meaning": meaning, "status": "confirmed", "examples": []}
    elif action in ("confirm", "rename"):
        if cats.get(name, {}).get("status") != "proposed":
            raise MaterialError(f"{name} is not a proposed category")
        target = name
        if action == "rename":
            target = _slug(into or "")
            if not target or target in cats:
                raise MaterialError("rename needs a new name that is not taken (--into)")
            cats[target] = cats.pop(name)
            _refile(profile, name, target)
        cats[target]["status"] = "confirmed"
        if meaning:
            cats[target]["meaning"] = meaning
        released = _release(profile, target)
    elif action == "merge":
        target = _slug(into or "")
        if name not in cats or target not in cats or name == target:
            raise MaterialError("merge needs two different existing categories (--into)")
        if cats[target]["status"] == "proposed":
            cats[target]["status"] = "confirmed"
        _refile(profile, name, target)
        cats[target].setdefault("absorbed", []).append(name)
        del cats[name]
        released = _release(profile, target)
    elif action == "reject":
        if cats.get(name, {}).get("status") != "proposed":
            raise MaterialError(f"{name} is not a proposed category")
        del cats[name]
        for f in profile["files"].values():
            if f.get("category") == name:
                f.update(status="imported", category=None, why=None)
    else:
        raise MaterialError(f"unknown decision {action}")
    profile["pending"] = [
        p
        for p in profile["pending"]
        if p["name"] in cats
        and cats[p["name"]]["status"] == "proposed"
        or p["action"] == "merge"
        and p["name"] in cats
        and p["into"] in cats
    ]
    save(base, profile)
    refresh_batches(base, profile)
    render_map(base)
    return {
        "decision": action,
        "category": name,
        "released": released,
        "pending": profile["pending"],
    }


def _refile(profile: dict[str, Any], old: str, new: str) -> None:
    for f in profile["files"].values():
        if f.get("category") == old:
            f["category"] = new
    for rule in profile["rules"]:
        if rule["target"] == "category" and rule["value"] == old:
            rule["value"] = new


def _release(profile: dict[str, Any], category: str) -> list[str]:
    out = []
    for f in profile["files"].values():
        if f.get("status") == "held" and f.get("category") == category:
            _accept(profile, f, f.get("topic"))
            out.append(f.get("id"))
    return out


# ---------------------------------------------------------------------------------------- map


def _cell(value: Any) -> str:
    return str(value if value not in (None, "") else "").replace("|", "\\|").replace("\n", " ")


def _table(head: list[str], rows: list[list[Any]]) -> list[str]:
    if not rows:
        return ["None yet.", ""]
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    out += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return out + [""]


def render_map(base: Path) -> Path:
    """Write the rich map of the material from the profile; never edited by hand."""
    profile = load(base)
    plan_data = load_plan(base)
    files = profile["files"]
    understood = [f for f in files.values() if f.get("status") == "understood"]
    ids = {f.get("id"): f for f in files.values() if f.get("id")}
    batches = plan_data["batches"]
    last = profile["history"][-1] if profile["history"] else {}
    lines = [
        "# Material map",
        "",
        "Generated by `intake.py` from `.metadata/material/profile.json`; never edit it. A "
        "picture of the material, not requirements: Discover and the extraction start here.",
        "",
        f"Mode: **{profile['mode']}** · batches {sum(b['status'] == 'done' for b in batches)}/"
        f"{len(batches)} done · files {len(understood)}/{len(files)} understood · last "
        f"novelty {last.get('novelty', '—')} per 1k tokens · rule accuracy "
        f"{last.get('accuracy') if last.get('accuracy') is not None else '—'}",
        "",
    ]
    if profile["pending"]:
        lines += ["## Waiting for you", ""]
        lines += _table(
            ["Decision", "Category", "Meaning or target", "Near", "Batch"],
            [
                [
                    "new category" if p["action"] == "new" else "merge",
                    p["name"],
                    p.get("meaning") or f"into {p.get('into')}",
                    ", ".join(p.get("near") or []),
                    p["batch"],
                ]
                for p in profile["pending"]
            ],
        )
    lines += ["## Categories", ""]
    lines += _table(
        ["Category", "Meaning", "Files", "Status", "Examples", "Strongest rules"],
        [
            [
                name,
                c["meaning"],
                sum(1 for f in understood if f.get("category") == name),
                c["status"]
                + (f" (absorbed {', '.join(c['absorbed'])})" if c.get("absorbed") else ""),
                ", ".join(str(e) for e in c.get("examples") or []),
                ", ".join(
                    r["match"]
                    for r in sorted(
                        (
                            r
                            for r in profile["rules"]
                            if r["target"] == "category" and r["value"] == name and r["hits"] >= 2
                        ),
                        key=lambda r: -r["hits"],
                    )[:3]
                ),
            ]
            for name, c in sorted(profile["categories"].items())
            if c["status"] != "base" or any(f.get("category") == name for f in understood)
        ],
    )
    lines += ["## Topics", ""]
    cats = sorted({f.get("category") for f in understood if f.get("category")})
    for slug, topic in sorted(profile["topics"].items(), key=lambda t: -len(t[1]["files"])):
        lines += [f"### {topic['title']} (`{slug}`)", ""]
        if topic.get("summary"):
            lines += [topic["summary"], ""]
        members = [ids[i] for i in topic["files"] if i in ids]
        lines += _table(
            ["File", "Category", "Quality", "Tags", "Summary"],
            [
                [
                    f"{m.get('id')} — {m['label']}"
                    + (f" (replaced by {m['replaced_by']})" if m.get("replaced_by") else "")
                    + (f" (new version of {m['previous']})" if m.get("previous") else ""),
                    m.get("category"),
                    m.get("quality"),
                    ", ".join(m.get("tags") or []),
                    m.get("summary"),
                ]
                for m in members
            ],
        )
        terms = sorted({t for m in members for t in m.get("terms") or []})
        named = sorted(
            n for n, e in profile["entities"].items() if set(e["files"]) & set(topic["files"])
        )
        conflicts = [c for c in profile["conflicts"] if c["topic"] == slug]
        gaps = [g["missing"] for g in profile["gaps"] if g["topic"] == slug]
        if terms:
            lines += [f"Terms: {', '.join(terms)}", ""]
        if named:
            lines += [f"Named: {', '.join(named)}", ""]
        if conflicts:
            lines += [f"Conflict hints: {len(conflicts)} (below)", ""]
        if gaps:
            lines += ["Gaps: " + "; ".join(gaps), ""]
    lines += ["## Topic × category", ""]
    lines += _table(
        ["Topic", *cats],
        [
            [
                t["title"],
                *(
                    sum(1 for i in t["files"] if ids.get(i, {}).get("category") == c) or ""
                    for c in cats
                ),
            ]
            for t in profile["topics"].values()
        ],
    )
    tag_rows: dict[str, set[str]] = {}
    for f in understood:
        for tag in f.get("tags") or []:
            key, _, value = tag.partition(":")
            tag_rows.setdefault(key if value else "(word)", set()).add(value or key)
    lines += ["## Tags", ""]
    lines += _table(
        ["Key", "Values"], [[k, ", ".join(sorted(v))] for k, v in sorted(tag_rows.items())]
    )
    lines += ["## Glossary", ""]
    lines += _table(
        ["Term", "Meaning", "Aliases", "Ambiguous"],
        [
            [t, g["meaning"], ", ".join(g["aliases"]), "yes" if g["ambiguous"] else ""]
            for t, g in sorted(profile["glossary"].items())
        ],
    )
    lines += ["## Named things", ""]
    lines += _table(
        ["Name", "Kind", "Files"],
        [
            [n, e["kind"], ", ".join(str(x) for x in e["files"][:6])]
            for n, e in sorted(profile["entities"].items(), key=lambda x: (x[1]["kind"], x[0]))
        ],
    )
    lines += ["## Source trust", ""]
    lines += _table(
        ["Source", "Rank (1 = most trusted)", "Why"],
        [
            [t["source"], t["rank"], t["why"]]
            for t in sorted(profile["trust"], key=lambda t: t["rank"])
        ],
    )
    lines += [
        "## Conflict hints",
        "",
        "Not questions yet: Discover raises a question only for a real disagreement.",
        "",
    ]
    lines += _table(
        ["Topic", "Claim", "One side", "Other side", "Batch"],
        [[c["topic"], c["claim"], c["a"], c["b"], c["batch"]] for c in profile["conflicts"]],
    )
    lines += ["## Gaps", ""]
    lines += _table(
        ["Topic", "Missing", "Batch"],
        [[g["topic"], g["missing"], g["batch"]] for g in profile["gaps"]],
    )
    lines += ["## Learning", ""]
    lines += _table(
        [
            "Batch",
            "Date",
            "Files",
            "Tokens",
            "New (cat/topic/term/named/tag)",
            "Novelty",
            "Rule accuracy",
            "Filed by rule",
            "Mode",
        ],
        [
            [
                h["batch"],
                h["date"],
                h["files"],
                h["tokens"],
                "/".join(
                    str(h["new"][k]) for k in ("categories", "topics", "terms", "entities", "tags")
                ),
                h["novelty"],
                h["accuracy"] if h["accuracy"] is not None else "—",
                h.get("filed_by_rule", 0),
                h["mode"],
            ]
            for h in profile["history"]
        ],
    )
    lines += ["## Batches", ""]
    lines += _table(
        ["Batch", "Phase", "Files", "Tokens", "Status"],
        [[b["n"], b["phase"], len(b["files"]), b["tokens"], b["status"]] for b in batches],
    )
    held = [f for f in files.values() if f.get("status") == "held"]
    lines += ["## Held", ""]
    lines += _table(["File", "Why"], [[f.get("id") or f["label"], f.get("why")] for f in held])
    target = base / MAP
    fsio.atomic_write(target, "\n".join(lines).rstrip() + "\n")
    return target


def status(base: Path) -> dict[str, Any]:
    profile = load(base)
    if (base / PLAN).is_file():
        refresh_batches(base, profile)
    plan_data = load_plan(base)
    counts = _count(list(profile["files"].values()), "status")
    nxt = next((b for b in plan_data["batches"] if b["status"] != "done"), None)
    return {
        "mode": profile["mode"],
        "budget": plan_data.get("budget"),
        "files": counts,
        "batches": {
            "total": len(plan_data["batches"]),
            "done": sum(b["status"] == "done" for b in plan_data["batches"]),
        },
        "next": None
        if nxt is None
        else {
            "batch": nxt["n"],
            "phase": nxt["phase"],
            "status": nxt["status"],
            "do": {
                "planned": f"intake.py import --batch {nxt['n']}",
                "imported": f"read the files, intake.py template --batch {nxt['n']}, then record",
                "understood": "decide the waiting categories (intake.py category ...)",
            }.get(nxt["status"], ""),
        },
        "pending": profile["pending"],
        "categories": active_categories(profile),
        "map": MAP if (Path(base) / MAP).is_file() else None,
    }
