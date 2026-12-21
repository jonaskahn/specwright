"""Manual test cases for testers, written from an accepted feature (sw-proof).

One file per feature, `work/<group>/FEAT-NNN/tests/FEAT-NNN.proof.json`, is the source. The
project locks the hand-off format in `project.yaml` (`proof: {format: csv | json}`); with csv a
script renders `FEAT-NNN.proof.csv` beside it, one row per step and the case's own fields on its
first row, which TestRail, Zephyr Scale, Qase and Xray import.

    {"feature": "FEAT-004", "scope": "REF", "feature_hash": "<draft hash of the feature>",
     "cases": [{"id": "TC-004-01", "title": "Refuse a refund request on day 15",
                "traces": ["AC-004-2", "BR-001"], "priority": "high", "type": "boundary",
                "preconditions": ["Order ORD-1002 was delivered 15 days ago"],
                "steps": [{"action": "Open order ORD-1002 and choose Request refund",
                           "data": "ORD-1002", "expected": "..."}],
                "postconditions": ["No refund request is stored"]}],
     "not_covered": [{"ref": "NFR-REF-001", "reason": "needs a load tool, not a person"}]}

The fields follow ISO/IEC/IEEE 29119-3 (identifier, objective as the title, priority,
traceability, preconditions, inputs as step data, expected results, postconditions). `check`
holds the cases to the feature: every criterion and rule covered, a boundary case for every rule
with numbers, every NFR covered or set aside with a reason, short and observable wording.
"""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any

from kitlib import fsio, hashing, ids, markdown, paths, workspace

FOLDER = "tests"
SUFFIX = ".proof"
FORMATS = ("csv", "json")
TYPES = ("positive", "negative", "boundary", "ui", "state", "nfr")
PRIORITIES = ("high", "medium", "low")
TITLE_MAX = 80
STEP_MAX = 160
CSV_COLUMNS = (
    "Case ID",
    "Title",
    "Feature",
    "Traces",
    "Priority",
    "Type",
    "Preconditions",
    "Step",
    "Action",
    "Test Data",
    "Expected Result",
    "Postconditions",
)
# Words that say nothing a tester can see. An expected result names what appears, with values.
VAGUE = re.compile(
    r"\b(works?|working|correctly|properly|as expected|successfully|appropriate(?:ly)?|"
    r"fine|ok|etc\.?|and so on|should work|is handled)\b",
    re.I,
)
_CASE_ID = re.compile(r"^TC-(\d{3})-(\d{2,})$")
_RULE = re.compile(r"\b(BR-\d{3})\b")
_NFR = re.compile(r"\b(NFR-[A-Z]{2,5}-\d{3})\b")
_NUMBER = re.compile(r"\d")
_REASONED_NONE = re.compile(r"^none\b\s*[—–-]+\s*\S", re.I)


class ProofError(ValueError):
    """The cases cannot be read or written."""


# ---- where things are -------------------------------------------------------------------------


def source_path(base: Path, feat: str) -> Path:
    return paths.feature_dir(base, feat) / FOLDER / f"{feat}{SUFFIX}.json"


def render_path(base: Path, feat: str, fmt: str) -> Path:
    return paths.feature_dir(base, feat) / FOLDER / f"{feat}{SUFFIX}.{fmt}"


def format_of(base: Path) -> str | None:
    """The locked hand-off format, or None while the project has not chosen one."""
    value = (workspace.load(base / workspace.FLAT_MANIFEST).get("proof") or {}).get("format")
    return str(value) if value in FORMATS else None


def set_format(base: Path, fmt: str) -> str:
    if fmt not in FORMATS:
        raise ProofError(f"format must be one of {', '.join(FORMATS)}")
    from kitlib import miniyaml

    manifest = base / workspace.FLAT_MANIFEST
    data = workspace.load(manifest)
    data["proof"] = {**(data.get("proof") or {}), "format": fmt}
    fsio.atomic_write(manifest, miniyaml.dumps(data))
    return fmt


# ---- the feature: what the cases must cover -----------------------------------------------------


def basis(base: Path, feat: str) -> dict[str, Any]:
    """What a tester's cases must cover, read from the feature (the test basis)."""
    from kitlib import frontmatter

    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        raise ProofError(f"{feat} has no feature")
    text = feature_doc.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    secs = markdown.sections(parsed.body)
    acs = markdown.ac_blocks(secs.get("Acceptance criteria"))
    rules_text = _text(secs.get("Business rules"))
    rules = {}
    for line in rules_text.splitlines():
        found = _RULE.search(line)
        if found:
            rules[found.group(1)] = {
                "text": line.strip("- ").strip(),
                "numbers": bool(_NUMBER.search(line)),
            }
    nfrs = sorted(set(_NFR.findall(_text(secs.get("Non-functional")))))
    edges = [
        line.strip("- ").strip()
        for line in _text(secs.get("Edge cases and error behavior")).splitlines()
        if line.strip().startswith(("-", "*"))
    ]
    ui = _text(secs.get("UI/UX"))
    return {
        "feature": feat,
        "title": str((parsed.fm or {}).get("title") or ""),
        "feature_hash": hashing.draft_hash(text),
        "criteria": {k: {"title": v.title, "text": v.text.strip()} for k, v in acs.items()},
        "rules": rules,
        "nfrs": nfrs,
        "edge_cases": edges,
        "ui": "" if _REASONED_NONE.match(ui) else ui,
    }


def _text(section) -> str:
    return section.text if section is not None else ""


# ---- reading, checking, writing ---------------------------------------------------------------


def load(base: Path, feat: str) -> dict[str, Any] | None:
    path = source_path(base, feat)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ProofError(f"{path.name} is not valid JSON: {exc}") from None
    if not isinstance(data, dict):
        raise ProofError(f"{path.name} must hold one object")
    return data


def stale(base: Path, feat: str, data: dict[str, Any] | None = None) -> bool:
    """The feature changed after the cases were written."""
    data = data if data is not None else load(base, feat)
    if not data:
        return False
    feature_doc = paths.feature_doc(base, feat)
    current = (
        hashing.draft_hash(feature_doc.read_text(encoding="utf-8")) if feature_doc.is_file() else ""
    )
    return str(data.get("feature_hash") or "") != current


def findings(base: Path, feat: str) -> dict[str, Any]:
    """Everything that keeps the cases from going to a tester, and what they cover."""
    data = load(base, feat)
    if data is None:
        return {"feature": feat, "cases": 0, "findings": [f"{feat}: no cases yet"], "coverage": {}}
    need = basis(base, feat)
    out: list[str] = []
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        out.append(f"{feat}: cases is empty")
        cases = []
    if data.get("feature") != feat:
        out.append(f"{feat}: the file names feature {data.get('feature')!r}")
    if stale(base, feat, data):
        out.append(f"{feat}: the feature changed after these cases were written; update them")
    number = feat.split("-")[1]
    seen: set[str] = set()
    traced: dict[str, list[dict]] = {}
    for case in cases:
        out += _case_findings(case, number, seen, need)
        for ref in case.get("traces") or []:
            traced.setdefault(str(ref).split(":")[-1], []).append(case)
    set_aside = {
        str(x.get("ref")): str(x.get("reason") or "")
        for x in data.get("not_covered") or []
        if isinstance(x, dict)
    }
    for ref, reason in set_aside.items():
        if not reason.strip():
            out.append(f"{ref}: not_covered needs a reason")
    coverage = {}
    for ac in need["criteria"]:
        mine = traced.get(ac, [])
        coverage[ac] = len(mine)
        if not mine:
            out.append(f"{ac}: no case covers this criterion")
    for rule, info in need["rules"].items():
        mine = traced.get(rule, [])
        coverage[rule] = len(mine)
        if not mine and rule not in set_aside:
            out.append(f"{rule}: no case covers this rule")
        elif info["numbers"] and not any(c.get("type") == "boundary" for c in mine):
            out.append(f"{rule} has numbers: add a boundary case (each edge and just past it)")
    for nfr in need["nfrs"]:
        coverage[nfr] = len(traced.get(nfr, []))
        if nfr not in traced and nfr not in set_aside:
            out.append(f"{nfr}: cover it by hand, or list it in not_covered with a reason")
    if need["edge_cases"] and not any(c.get("type") == "negative" for c in cases):
        out.append(f"{feat}: the feature lists edge cases and errors; add negative cases")
    if need["ui"] and not any(c.get("type") == "ui" for c in cases):
        out.append(f"{feat}: the feature has UI states; add ui cases")
    covered = [k for k in need["criteria"] if coverage.get(k)]
    return {
        "feature": feat,
        "cases": len(cases),
        "findings": out,
        "coverage": coverage,
        "criteria": {"covered": len(covered), "total": len(need["criteria"])},
        "set_aside": sorted(set_aside),
        "stale": stale(base, feat, data),
    }


def _case_findings(case: Any, number: str, seen: set[str], need: dict) -> list[str]:
    if not isinstance(case, dict):
        return ["a case is not an object"]
    cid = str(case.get("id") or "")
    out: list[str] = []
    match = _CASE_ID.match(cid)
    if not match or match.group(1) != number:
        out.append(f"{cid or '(no id)'}: id must be TC-{number}-NN")
    if cid in seen:
        out.append(f"{cid}: id used twice")
    seen.add(cid)
    title = str(case.get("title") or "").strip()
    if not title:
        out.append(f"{cid}: title is empty")
    elif len(title) > TITLE_MAX:
        out.append(f"{cid}: title is {len(title)} characters; keep it under {TITLE_MAX}")
    elif title.endswith("."):
        out.append(f"{cid}: title ends with a full stop; it is a name, not a sentence")
    if VAGUE.search(title):
        out.append(f"{cid}: title says '{VAGUE.search(title).group(0)}'; name what is checked")
    if case.get("type") not in TYPES:
        out.append(f"{cid}: type must be one of {', '.join(TYPES)}")
    if case.get("priority") not in PRIORITIES:
        out.append(f"{cid}: priority must be one of {', '.join(PRIORITIES)}")
    traces = [str(t).split(":")[-1] for t in case.get("traces") or []]
    if not traces:
        out.append(f"{cid}: traces names no criterion or rule")
    known = set(need["criteria"]) | set(need["rules"]) | set(need["nfrs"])
    for ref in traces:
        if ref not in known:
            out.append(f"{cid}: traces {ref}, which the feature does not hold")
    steps = case.get("steps")
    if not isinstance(steps, list) or not steps:
        return [*out, f"{cid}: steps is empty"]
    for n, step in enumerate(steps, 1):
        if not isinstance(step, dict):
            out.append(f"{cid} step {n}: not an object")
            continue
        action = str(step.get("action") or "").strip()
        expected = str(step.get("expected") or "").strip()
        if not action:
            out.append(f"{cid} step {n}: action is empty")
        elif len(action) > STEP_MAX:
            out.append(f"{cid} step {n}: action is {len(action)} characters; split it")
        elif re.search(r";|\bthen\b", action, re.I):
            out.append(f"{cid} step {n}: one action per step; split at '; ' or 'then'")
        if n == len(steps) and not expected:
            out.append(f"{cid} step {n}: the last step needs an expected result")
        if expected and VAGUE.search(expected):
            word = VAGUE.search(expected).group(0)
            out.append(f"{cid} step {n}: expected says '{word}'; name what the tester sees")
    return out


def stamp(base: Path, feat: str) -> None:
    """Bind the cases to the feature text they were written from."""
    data = load(base, feat)
    if data is None:
        raise ProofError(f"{feat} has no cases to stamp")
    data["feature_hash"] = hashing.draft_hash(
        paths.feature_doc(base, feat).read_text(encoding="utf-8")
    )
    save(base, feat, data)


def save(base: Path, feat: str, data: dict[str, Any]) -> Path:
    path = source_path(base, feat)
    path.parent.mkdir(parents=True, exist_ok=True)
    fsio.atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return path


# ---- hand-off files ---------------------------------------------------------------------------


def csv_text(rows: list[tuple[str, dict[str, Any]]]) -> str:
    """One row per step; a case's own fields only on its first row (multi-row import)."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for feature, case in rows:
        steps = case.get("steps") or [{}]
        for n, step in enumerate(steps, 1):
            first = n == 1
            writer.writerow(
                [
                    case.get("id", "") if first else "",
                    case.get("title", "") if first else "",
                    feature if first else "",
                    ", ".join(case.get("traces") or []) if first else "",
                    case.get("priority", "") if first else "",
                    case.get("type", "") if first else "",
                    "\n".join(case.get("preconditions") or []) if first else "",
                    n,
                    step.get("action", ""),
                    step.get("data", ""),
                    step.get("expected", ""),
                    "\n".join(case.get("postconditions") or []) if first else "",
                ]
            )
    return buf.getvalue()


def render(base: Path, feats: list[str], combined: Path | None = None) -> list[Path]:
    """Write the hand-off files in the locked format; a combined file for several features."""
    fmt = format_of(base)
    if fmt is None:
        raise ProofError("choose the hand-off format first: proof.py format set csv|json")
    written: list[Path] = []
    rows: list[tuple[str, dict[str, Any]]] = []
    every: list[dict[str, Any]] = []
    for feat in feats:
        data = load(base, feat)
        if data is None:
            continue
        cases = data.get("cases") or []
        rows += [(feat, c) for c in cases]
        every.append(data)
        if fmt == "csv":
            path = render_path(base, feat, "csv")
            fsio.atomic_write(path, csv_text([(feat, c) for c in cases]))
            written.append(path)
    if combined is not None and every:
        if fmt == "csv":
            fsio.atomic_write(combined, csv_text(rows))
        else:
            fsio.atomic_write(combined, json.dumps({"features": every}, indent=2) + "\n")
        written.append(combined)
    return written


def features_with_cases(base: Path) -> list[str]:
    found = base.glob(f"{paths.WORK}/*/FEAT-*/{FOLDER}/FEAT-*{SUFFIX}.json")
    return sorted({p.name.split(".")[0] for p in found})


def rows_for_data(root: Path, scope: str) -> tuple[list[dict], list[dict]]:
    """(cases, coverage) rows of one project for the console data (dataformat `proofs`)."""
    base = workspace.scope_dir(root, scope)
    cases_out: list[dict] = []
    cover_out: list[dict] = []
    for feat in features_with_cases(base):
        try:
            data = load(base, feat) or {}
            report = findings(base, feat)
        except (ProofError, OSError, ValueError):
            continue
        rel = source_path(base, feat).relative_to(base).as_posix()
        for case in data.get("cases") or []:
            if not isinstance(case, dict):
                continue
            cases_out.append(
                {
                    "id": f"{scope}:{case.get('id', '')}",
                    "feature": f"{scope}:{feat}",
                    "scope": scope,
                    "title": str(case.get("title") or ""),
                    "type": str(case.get("type") or ""),
                    "priority": str(case.get("priority") or ""),
                    "traces": [
                        ids.qualify(scope, str(t)) if ":" not in str(t) else str(t)
                        for t in case.get("traces") or []
                    ],
                    "steps": len(case.get("steps") or []),
                    "path": rel,
                }
            )
        crit = report.get("criteria") or {"covered": 0, "total": 0}
        cover_out.append(
            {
                "feature": f"{scope}:{feat}",
                "scope": scope,
                "cases": report["cases"],
                "criteriaCovered": crit["covered"],
                "criteriaTotal": crit["total"],
                "uncovered": [
                    k
                    for k, n in (report.get("coverage") or {}).items()
                    if not n and k not in report.get("set_aside", [])
                ],
                "stale": bool(report.get("stale")),
                "findings": len(report["findings"]),
                "path": rel,
            }
        )
    return cases_out, cover_out
