#!/usr/bin/env python3
"""Hand a feature's design to the named design skill, then check what it brings back.

The lead never draws without the skill. It prints a brief, gives it whole to one design
subagent (which may start its own), or, when no subagent is available or allowed, runs the
named skill in its own conversation; then it checks the result file
(references/design-handoff.md).

    design_handoff.py brief --mode system|shell|screens|redesign|review [--feat FEAT-NNN]
                            [--notes TEXT]             the brief, as JSON
    design_handoff.py result --feat FEAT-NNN --file RESULT.json
                                                       check the result; register the pictures
                                                       as mockup assets; design: drawn
    design_handoff.py gate --feat FEAT-NNN --set accept|plan|none [--reason TEXT]
                                                       what waits for the design (owner decides)
    design_handoff.py confirm --feat FEAT-NNN          the owner confirmed the pictures
    design_handoff.py redesign --feat FEAT-NNN --notes TEXT
                                                       the owner asked for changes
    design_handoff.py status                           every feature with design keys

Writes: the feature's front matter (`design_gate`, `design`, `mockups`), the asset registry and
inputs/assets/ (result), the feature's design/ folder (redesign notes). Never the feature body.
Exit codes: 0 done, 1 refused or the result has findings, 2 usage or unreadable workspace.
"""

from __future__ import annotations

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402

import batch  # noqa: E402
import parallel_guard  # noqa: E402
import store  # noqa: E402

from kitlib import (  # noqa: E402
    design,
    designflow,
    frontmatter,
    live,
    paths,
    skeleton,
    stack,
    workspace,  # noqa: E402
)

MODES = ("system", "shell", "screens", "redesign", "review")
RESULT_STATES = ("done", "needs_input", "failed")
# How each mode reads in design-engine's own words; any other skill gets the goal in plain words.
ENGINE_MODES = {
    "system": "sketch (design only, no code)",
    "shell": "continue",
    "screens": "continue",
    "redesign": "tune",
    "review": "review",
}
NOTES = "redesign-notes.md"
RULES = (
    "Draw what the spec says. Add no feature, step or field it does not have; when it is "
    "silent, choose and list the choice under assumptions.",
    "Use the tokens and components in DESIGN.md. A new token or component goes under asks, "
    "unless the mode is system.",
    "No spec IDs, story numbers or source paths in design files.",
    "Pictures (PNG, or a static HTML preview) go in the allowed folders only.",
    "Put a question under questions rather than guess at something the owner must decide.",
    "You may start your own subagents. Finish with the result JSON and nothing else.",
)
# When `skill` names an installed skill: it draws, nobody draws by hand.
SKILL_RULE = (
    "Load the skill {skill} (Skill tool) and run it; every design file and picture comes from "
    "that run. Never write DESIGN.md, a library file or a preview by hand, and never fall back "
    "to drawing without the skill. If {skill} cannot be loaded, stop with status failed."
)
# Said to whoever runs the brief: a design subagent, or the lead itself when subagents are off.
SAY = (
    "You are the design subagent. Do the brief. You may start your own subagents. "
    "Write only inside `allowed`. Finish with the result JSON, and nothing else."
)
SAY_INLINE = (
    "No subagent is available or allowed: do the brief yourself in this conversation, under "
    "the same rules. Write only inside `allowed`, then write the result JSON and check it."
)


class Refused(ValueError):
    """Understood, but not allowed now (exit 1)."""


def _feature_fm(base: Path, feat: str) -> dict:
    doc = paths.feature_doc(base, feat)
    if not doc.is_file():
        raise Refused(f"{feat} has no feature file in this project")
    return frontmatter.parse(doc.read_text(encoding="utf-8")).fm or {}


def _foundation(base: Path) -> str | None:
    """The foundation feature, the one with a foundation/ reference folder."""
    for folder in sorted(base.glob(f"work/*/*/{paths.FOUNDATION}")):
        if folder.is_dir():
            return folder.parent.name
    return None


def _screen_maps(base: Path) -> list[Path]:
    return sorted(base.glob(f"work/*/*/{skeleton.SCREEN_MAP}"))


def _kind(base: Path, feat: str) -> str:
    """The mode a feature's own drawing runs in: system, shell or screens."""
    if (paths.feature_dir(base, feat) / paths.FOUNDATION).is_dir():
        return "system"
    if (paths.feature_dir(base, feat) / skeleton.SCREEN_MAP).is_file():
        return "shell"
    return "screens"


def _scope(base: Path, feat: str, kind: str) -> list[str]:
    """The screens to draw: the whole map for the shell, the feature's own rows otherwise."""
    if kind == "system":
        return []
    if kind == "shell":
        rows = skeleton.read_screen_map(paths.feature_dir(base, feat) / skeleton.SCREEN_MAP)
        return [r.get("Screen", "") for r in rows if r.get("Screen")]
    found = []
    for path in _screen_maps(base):
        for row in skeleton.read_screen_map(path):
            if feat in (row.get("Features") or "") and row.get("Screen"):
                found.append(row["Screen"])
    return found


def _tooling(root: Path, scope: str) -> dict:
    return (stack.load(stack.path_for(root, scope)) or {}).get("tooling") or {}


def _skill(root: Path, scope: str) -> str | None:
    return design.skill_of(_tooling(root, scope))


def _design_set(base: Path, skill: str | None) -> dict | None:
    """Where a named skill's design set lives: the foundation folder holds DESIGN.md and the
    library beside it (settings.library). None with no foundation or for `self`."""
    lead = _foundation(base)
    if not lead or not skill or skill == design.SELF:
        return None
    folder = paths.feature_dir(base, lead) / paths.FOUNDATION
    library = (
        design.library_of(folder)
        if (folder / design.DESIGN_FILE).is_file()
        else (design.ENGINE_LIBRARY if skill == "design-engine" else design.DOCS)
    )
    rel = folder.relative_to(base).as_posix()
    return {
        "root": rel,
        "design_md": f"{rel}/{design.DESIGN_FILE}",
        "library": f"{rel}/{library}",
        "feature": lead,
        "folder": folder,
    }


def allowed(base: Path, feat: str, skill: str | None) -> list[str]:
    """The paths a design run may write: the feature's own design folder and result file, and,
    for a named skill, DESIGN.md and the skill's library, since the skill keeps its screens and
    previews there (design-engine: `settings.library`, default docs/designs/)."""
    out = batch.allow_patterns(base, feat, "design")
    found = _design_set(base, skill)
    if found:
        for extra in (found["design_md"], f"{found['library']}/**"):
            if extra not in out:
                out.append(extra)
    return out


def brief(root: Path, scope: str, base: Path, mode: str, feat: str | None, notes: str | None):
    skill = _skill(root, scope)
    if not skill:
        raise Refused(
            "no design skill is chosen: foundation.py set --design-skill <name>|self "
            "(references/design-handoff.md, Who draws)"
        )
    feat = feat or (_foundation(base) if mode == "system" else None)
    if not feat:
        raise Refused(f"--mode {mode} needs --feat FEAT-NNN")
    fm = _feature_fm(base, feat)
    kind = _kind(base, feat)
    if mode in ("system", "shell", "screens") and mode != kind:
        raise Refused(f"{feat} draws in {kind} mode, not {mode}")
    found = _design_set(base, skill)
    if found and kind != "system" and mode != "review":
        # Screens build on the skill's own design system; a hand-made one is not a base.
        problems = [
            f
            for f in design.check_external(found["folder"], skill=skill)
            if "settings block" in f or "'## Map'" in f or "is missing" in f
        ]
        if problems:
            raise Refused(
                f"the design system is not {skill}'s yet ({problems[0]}); run "
                f"design_handoff.py brief --mode system --feat {found['feature']} first"
            )
    if mode == "redesign" and not notes:
        saved = designflow.folder(base, feat) / NOTES
        notes = saved.read_text(encoding="utf-8").strip() if saved.is_file() else None
        if not notes:
            raise Refused("a redesign needs the owner's notes: --notes TEXT")
    context = ["project.yaml"]
    lead = _foundation(base)
    if lead:
        ref = paths.feature_dir(base, lead) / paths.FOUNDATION / design.DESIGN_FILE
        if ref.is_file():
            context.append(ref.relative_to(base).as_posix())
    context += [p.relative_to(base).as_posix() for p in _screen_maps(base)]
    context.append(paths.feature_doc(base, feat).relative_to(base).as_posix())
    context += [
        p.relative_to(base).as_posix()
        for p in sorted(designflow.folder(base, feat).glob("*"))
        if p.is_file()
    ]
    result = f"{paths.RUN}/work/design-{feat}.json"
    rules = list(RULES)
    if skill != design.SELF:
        rules.insert(0, SKILL_RULE.format(skill=skill))
    return {
        "mode": mode,
        "skill": skill,
        "skill_mode": ENGINE_MODES[mode] if skill == "design-engine" else None,
        "feature": {
            "id": feat,
            "title": fm.get("title"),
            "file": paths.feature_doc(base, feat).relative_to(base).as_posix(),
            "kind": kind,
        },
        "context": context,
        "scope": _scope(base, feat, kind),
        "notes": notes,
        "rules": rules,
        "design_set": (
            None
            if not found
            else {
                "root": found["root"],
                "design_md": found["design_md"],
                "library": found["library"],
                "note": (
                    "Treat root as the project root for the skill: DESIGN.md and the library "
                    "live there, not at the repository root."
                ),
            }
        ),
        "allowed": allowed(base, feat, skill),
        "result": {
            "path": result,
            "paths_relative_to": "the project folder",
            "shape": {
                "status": "|".join(RESULT_STATES),
                "skill": skill,
                "mode": mode,
                "feature": feat,
                "files": ["<path>"],
                "pictures": [{"screen": "<name>", "path": "<path>"}],
                "asks": [{"kind": "token|component", "what": "<name>", "why": "<reason>"}],
                "questions": ["<question>"],
                "assumptions": ["<choice made where the spec is silent>"],
                "checks": "<what was checked, or why it failed>",
            },
        },
        "say": SAY,
        "say_without_subagent": SAY_INLINE,
    }


def _slug(name: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")


def result(root: Path, scope: str, base: Path, feat: str, file: Path) -> tuple[int, dict]:
    _feature_fm(base, feat)
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read the result: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("the result is not a JSON object")
    findings: list[str] = []
    status = data.get("status")
    if status not in RESULT_STATES:
        findings.append(f"status is {status!r}, not one of {', '.join(RESULT_STATES)}")
    if data.get("feature") not in (None, feat):
        findings.append(f"the result is for {data.get('feature')}, not {feat}")
    tooling = _tooling(root, scope)
    skill = design.skill_of(tooling)
    if not skill:
        findings.append("no design skill is chosen: foundation.py set --design-skill <name>|self")
    elif data.get("skill") != skill:
        findings.append(
            f"the result names skill {data.get('skill')!r}, but {skill} must draw this project; "
            "run the brief through it"
        )
    allowed_paths = allowed(base, feat, skill)
    pictures = [p for p in data.get("pictures") or [] if isinstance(p, dict)]
    written = [str(f) for f in data.get("files") or []] + [str(p.get("path")) for p in pictures]
    for rel in written:
        clean = rel.strip("/")
        if ".." in clean.split("/") or not any(
            parallel_guard._matches(clean, a) for a in allowed_paths
        ):
            findings.append(f"{rel} is outside the allowed paths")
        elif not (base / clean).is_file():
            findings.append(f"{rel} does not exist")
    kind = _kind(base, feat)
    if status == "done":
        drawn = {_slug(str(p.get("screen") or "")) for p in pictures}
        for screen in _scope(base, feat, kind):
            if _slug(screen) not in drawn:
                findings.append(f"no picture for the screen {screen}")
        found = _design_set(base, skill)
        if design.external(tooling) and found:
            # Every mode: the skill's set stays sound, and the screens asked for are indexed.
            screens = None if kind == "system" else _scope(base, feat, kind)
            findings += design.check_external(found["folder"], screens, skill)
        elif kind == "system" and not design.external(tooling):
            folder = paths.feature_dir(base, feat) / paths.FOUNDATION
            mode = tooling.get("design", "foundation")
            findings += design.check(folder, mode if mode in design.SCREEN_MODES else "foundation")
    out = {
        "feature": feat,
        "status": status,
        "findings": findings,
        "questions": list(data.get("questions") or []),
        "asks": list(data.get("asks") or []),
        "assumptions": list(data.get("assumptions") or []),
    }
    if findings:
        out["next"] = "send the findings back to the design subagent, or tell the owner"
        return 1, out
    if status != "done":
        out["next"] = (
            "ask the owner the questions, then a new brief"
            if status == "needs_input"
            else "tell the owner the design failed, with the checks"
        )
        return 0, out
    assets = [
        store.store(base, "mockup", str(base / str(p["path"]).strip("/")), refs=feat)[0]
        for p in pictures
    ]
    designflow.update(base, feat, {"design": "drawn", "mockups": assets})
    out["mockups"] = assets
    out["next"] = (
        "show the owner the pictures; confirm with design_handoff.py confirm, or ask for "
        "changes with design_handoff.py redesign --notes"
    )
    return 0, out


def _status(base: Path) -> list[dict]:
    rows = []
    for doc in sorted(base.glob("work/*/*/*.feature.md")):
        feat = doc.name.split(".")[0]
        fm = frontmatter.parse(doc.read_text(encoding="utf-8")).fm or {}
        if "design" in fm or "design_gate" in fm:
            rows.append({"feature": feat, **designflow.state(base, feat)})
    return rows


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "command", choices=["brief", "result", "gate", "confirm", "redesign", "status"]
    )
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    parser.add_argument("--feat")
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--notes")
    parser.add_argument("--file")
    parser.add_argument("--set", dest="gate", choices=designflow.GATES)
    parser.add_argument("--reason")
    a = parser.parse_args(argv)
    try:
        cwd = Path(a.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, a.scope, a.feat, cwd, a.command != "status")
        base = workspace.scope_dir(root, scope)
        feat = a.feat.split(":")[-1] if a.feat else None
        if a.command == "status":
            print(json.dumps({"features": _status(base)}, indent=2))
            return 0
        if a.command == "brief":
            if not a.mode:
                raise ValueError("brief needs --mode")
            print(json.dumps(brief(root, scope, base, a.mode, feat, a.notes), indent=2))
            return 0
        if not feat:
            raise ValueError(f"{a.command} needs --feat FEAT-NNN")
        _feature_fm(base, feat)
        if a.command == "result":
            if not a.file:
                raise ValueError("result needs --file RESULT.json")
            code, out = result(root, scope, base, feat, Path(a.file).resolve())
            print(json.dumps(out, indent=2))
            return code
        if a.command == "gate":
            if not a.gate:
                raise ValueError("gate needs --set accept|plan|none")
            changes = {"design_gate": a.gate}
            if a.gate != "none" and not designflow.state(base, feat)["design"]:
                changes["design"] = "pending"
            designflow.update(base, feat, changes)
            print(json.dumps({"feature": feat, **designflow.state(base, feat), "reason": a.reason}))
            return 0
        if a.command == "confirm":
            if designflow.state(base, feat)["design"] != "drawn":
                raise Refused(f"{feat} has no drawn design to confirm; check a result first")
            designflow.update(base, feat, {"design": "confirmed"})
            print(json.dumps({"feature": feat, **designflow.state(base, feat)}))
            return 0
        # redesign
        if not a.notes:
            raise ValueError("redesign needs --notes TEXT, the owner's words")
        folder = designflow.folder(base, feat)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / NOTES).write_text(a.notes.strip() + "\n", encoding="utf-8")
        designflow.update(base, feat, {"design": "redesign"})
        print(json.dumps({"feature": feat, **designflow.state(base, feat)}))
        return 0
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, workspace.WorkspaceError, stack.StackError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
