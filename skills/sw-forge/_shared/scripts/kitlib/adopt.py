"""Adopt an existing codebase: read what the repository already has and say what to do with it.

A new repository gets the foundation from nothing. An existing one already has rules, a design,
conventions and a stack of its own, and none of them may be replaced. `scan` reads each code
folder and answers, per concern, one of:

    create    nothing is there; the foundation feature writes it
    migrate   it is there in an older or different shape; bring it up to date, keep its content
    merge     rules live in another file (CLAUDE.md, CONTRIBUTING.md); carry them over
    current   nothing to do
    none      the concern does not apply (a design for a codebase with no user interface)

It reads file contents (the first lines of rule files, the design set through `design.check`),
never executes anything, and writes nothing. `record` turns a scan into the short block kept in
the project file, so later sessions know the project was adopted and what was found.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import agentfile, convention, design, foundation, stack

# Files other tools read for agent rules. AGENTS.md is the one the foundation keeps.
AGENT_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".cursorrules",
    ".windsurfrules",
    ".github/copilot-instructions.md",
    ".cursor/rules",
)
# Where a team usually already wrote its coding rules.
CONVENTION_DOCS = (
    "CONTRIBUTING.md",
    "STYLEGUIDE.md",
    "STYLE.md",
    "docs/CONTRIBUTING.md",
    "docs/contributing.md",
    "docs/style-guide.md",
    "docs/styleguide.md",
    "docs/coding-standards.md",
    "docs/coding-guidelines.md",
    "docs/conventions.md",
    "docs/architecture.md",
    "docs/ARCHITECTURE.md",
)
# Design sources that are not the DESIGN.md set but hold the same facts.
DESIGN_SOURCES = (
    "docs/design-system.md",
    "docs/design.md",
    "docs/styleguide",
    "design-tokens.json",
    "tokens.json",
    "tailwind.config.js",
    "tailwind.config.ts",
    "src/styles/tokens.css",
    "src/theme.ts",
    ".featurebook",
)
# Files that pin a tool version: the stack lock must agree with them.
PINS = (
    "rust-toolchain.toml",
    "rust-toolchain",
    ".nvmrc",
    ".node-version",
    ".python-version",
    ".tool-versions",
    "mise.toml",
    ".ruby-version",
    ".java-version",
    ".sdkmanrc",
    "global.json",
    "go.mod",
)
OLD_LOCK = "(locked sha256"
OLD_CREDIT = "Principles adapted from"
OLD_SOURCE = re.compile(r"^Source: https?://", re.M)


def _present(code: Path, names: tuple[str, ...]) -> list[str]:
    return [n for n in names if (code / n).exists()]


def _agents(code: Path, tooling: dict[str, Any], targets: list[dict[str, str]]) -> dict[str, Any]:
    found = _present(code, AGENT_FILES)
    if tooling.get("ai_workflow", "AGENTS.md") == "none":
        return {"state": "none", "files": found, "actions": []}
    if "AGENTS.md" not in found:
        if found:
            return {
                "state": "merge",
                "files": found,
                "actions": [
                    f"create AGENTS.md and carry over the rules of {', '.join(found)}; ask the "
                    "owner whether those files stay or only point to AGENTS.md"
                ],
            }
        return {"state": "create", "files": [], "actions": ["write AGENTS.md"]}
    text = (code / "AGENTS.md").read_text(encoding="utf-8", errors="replace")
    actions = []
    if agentfile.WAY_OF_WORK not in text:
        actions.append("bring it to the current sections, each rule in one place")
    else:
        said = agentfile.repeats(text)
        if "UNKNOWN" in text:
            actions.append("fill the places still UNKNOWN from the facts about the app")
        if said:
            actions.append(f"say each thing once ({len(said)} repeated phrases)")
    if OLD_CREDIT in text or OLD_SOURCE.search(text):
        actions.append("remove the line that names an outside source; the rules stay")
    if OLD_LOCK in text:
        actions.append("remove the lock hash from the Stack heading")
    if foundation.TOOL_WORDS.search(text):
        actions.append("remove the lines that name the specification tool or its folder")
    missing = [
        f"{convention.DIR}/{t['slug']}.md"
        for t in targets
        if f"{convention.DIR}/{t['slug']}.md" not in text
    ]
    if missing:
        actions.append("tell the agent to read " + ", ".join(missing))
    others = [f for f in found if f != "AGENTS.md"]
    if others:
        actions.append(
            f"check {', '.join(others)} for rules AGENTS.md lacks; a rule that disagrees goes "
            "to the owner"
        )
    return {"state": "migrate" if actions else "current", "files": found, "actions": actions}


def _design(code: Path, ui: bool, tooling: dict[str, Any]) -> dict[str, Any]:
    sources = _present(code, DESIGN_SOURCES)
    if not ui or tooling.get("design") == "none":
        return {"state": "none", "sources": sources, "actions": []}
    if not (code / design.DESIGN_FILE).is_file():
        actions = ["write DESIGN.md and docs/design/"]
        if sources:
            actions = [
                "write DESIGN.md and docs/design/ from the design the code already has: "
                + ", ".join(sources)
            ]
        return {"state": "create", "sources": sources, "actions": actions}
    if design.external(tooling):
        # A named design skill keeps its own format; it is never rewritten into the self one.
        skill = design.skill_of(tooling)
        library = code / design.library_of(code, skill)
        findings = design.check_external(code, skill=skill)
        folders = (library / "components", library / "screens")
    else:
        findings = design.check(code)
        folders = (code / design.COMPONENTS, code / design.SCREENS)
    components, screens = (len(list(f.glob("*.md"))) for f in folders)
    out = {
        "sources": sources,
        "components": components,
        "screens": screens,
        "findings": len(findings),
        "sample": findings[:5],
    }
    if not findings:
        return {"state": "current", "actions": [], **out}
    return {
        "state": "migrate",
        "actions": [
            f"bring DESIGN.md and its {components} component and {screens} screen file(s) to "
            f"the current format ({len(findings)} finding(s) from design-check); keep every "
            "token, component and screen"
        ],
        **out,
    }


def _conventions(code: Path, tooling: dict[str, Any], targets: list[dict[str, str]]) -> dict:
    other = _present(code, CONVENTION_DOCS)
    if not targets:
        return {"state": "none", "present": [], "missing": [], "other": other, "actions": []}
    present, missing, stale = [], [], []
    for target in targets:
        rel = f"{convention.DIR}/{target['slug']}.md"
        if (code / rel).is_file():
            present.append(rel)
        else:
            missing.append(rel)
    problems = [
        f
        for f in foundation.repo_findings(code, {**tooling, "ai_workflow": "none"}, targets)
        if not f.endswith("is missing")
    ]
    stale = sorted({p.split(":")[0] for p in problems if p.startswith(convention.DIR)})
    actions = []
    if missing:
        actions.append("write " + ", ".join(missing))
    if stale:
        actions.append("complete " + ", ".join(stale) + " (sources, sections still open)")
    if other and (missing or stale):
        actions.append(
            f"keep the rules already written in {', '.join(other)}; trusted guides fill "
            "the gaps, and the project's rule wins"
        )
    state = "current" if not actions else ("create" if not present else "migrate")
    return {
        "state": state,
        "present": present,
        "missing": missing,
        "other": other,
        "actions": actions,
    }


def _detected(code: Path) -> dict[str, dict[str, Any]]:
    """The layers the build and config files of a folder name."""
    found = stack.detect(code)
    return found.get("layers", found) if isinstance(found, dict) else {}


def _stack(code: Path, profile: dict[str, Any] | None) -> dict[str, Any]:
    detected = _detected(code)
    known = (profile or {}).get("layers") or {}
    locked = bool(((profile or {}).get("locked") or {}).get("hash"))
    differs = []
    for layer, found in detected.items():
        have = known.get(layer)
        if not have:
            differs.append(f"{layer}: in the code, not in the stack")
            continue
        for key in ("language", "framework", "version"):
            a, b = str(found.get(key) or ""), str(have.get(key) or "")
            if a and b and a.lower() != b.lower():
                differs.append(f"{layer}.{key}: code says {a}, the stack says {b}")
    actions = []
    if detected and not known:
        actions.append("record the stack the code uses: stack.py detect --write")
    elif differs:
        actions.append("settle the differences between the code and the stack, with the owner")
    if (detected or known) and not locked:
        actions.append("lock the stack: stack.py lock --confirm <hash>")
    state = "current" if not actions else ("create" if not known else "migrate")
    return {
        "state": state,
        "locked": locked,
        "detected": {
            k: {f: v for f, v in e.items() if f != "evidence"} for k, e in detected.items()
        },
        "pins": _present(code, PINS),
        "differs": differs,
        "actions": actions,
    }


def scan(
    code: Path, profile: dict[str, Any] | None, tooling: dict[str, Any] | None, ui: bool = False
) -> dict[str, Any]:
    """What one code folder already has, per concern, and what to do with each."""
    tooling = dict(tooling or {})
    recorded = profile
    if not ((profile or {}).get("layers")):
        # The stack is not recorded yet: judge the folder by what its own files say it is.
        profile = {**(profile or {}), "layers": _detected(code)}
        ui = ui or design.offered(profile)
    if not tooling.get("layers"):
        given = {k: v for k, v in tooling.items() if k not in ("layers", "shape")}
        tooling = {**foundation.default_tooling(profile), **given}
    targets = convention.targets(profile, tooling)
    setup = foundation.existing_setup(code)
    if not ui:
        setup.pop("design", None)
    parts = {
        "stack": _stack(code, recorded),
        "agents": _agents(code, tooling, targets),
        "design": _design(code, ui, tooling),
        "conventions": _conventions(code, tooling, targets),
    }
    tools = [c for c in ("gate", "format", "lint", "tests", "ci", "hooks") if not setup.get(c)]
    kept = sorted(
        n for c in ("gate", "format", "lint", "tests", "ci", "hooks") for n in setup.get(c) or []
    )
    parts["tooling"] = {
        "state": "current" if not tools else ("create" if not kept else "migrate"),
        "kept": kept,
        "missing": tools,
        "actions": ["add what is missing: " + ", ".join(tools) + "; keep " + ", ".join(kept)]
        if tools and kept
        else (["add " + ", ".join(tools)] if tools else []),
    }
    has_code = bool(parts["stack"]["detected"]) or bool(kept) or bool(parts["agents"]["files"])
    work = [f"{name}: {action}" for name, part in parts.items() for action in part["actions"]]
    return {
        "root": str(code),
        "mode": "adopt" if has_code else "new",
        **parts,
        "work": work,
        "complete": not work,
    }


def record(scans: list[dict[str, Any]], today: str) -> dict[str, Any]:
    """The short block kept in the project file: the mode, the day, one state per concern.

    With several code folders a concern takes the state that needs the most work.
    """
    rank = {"none": 0, "current": 1, "create": 2, "merge": 3, "migrate": 4}
    out: dict[str, Any] = {
        "mode": "adopt" if any(s["mode"] == "adopt" for s in scans) else "new",
        "scanned": today,
    }
    for concern in ("stack", "agents", "design", "conventions", "tooling"):
        states = [s[concern]["state"] for s in scans] or ["none"]
        out[concern] = max(states, key=lambda state: rank.get(state, 0))
    return out


def summary(scans: list[dict[str, Any]]) -> dict[str, Any]:
    """What the foundation feature needs to know, merged over the code folders."""

    def merged(concern: str, key: str) -> list[str]:
        seen: list[str] = []
        for s in scans:
            for item in s[concern].get(key) or []:
                if item not in seen:
                    seen.append(item)
        return seen

    rec = record(scans, "")
    return {
        "mode": rec["mode"],
        "states": {k: v for k, v in rec.items() if k not in ("mode", "scanned")},
        "agent_files": merged("agents", "files"),
        "agent_actions": merged("agents", "actions"),
        "design_actions": merged("design", "actions"),
        "design_sources": merged("design", "sources"),
        "convention_docs": merged("conventions", "other"),
        "convention_present": merged("conventions", "present"),
        "kept": merged("tooling", "kept"),
        "pins": merged("stack", "pins"),
    }
