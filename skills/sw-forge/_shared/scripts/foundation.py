#!/usr/bin/env python3
"""Foundation feature for a new codebase: structure, format, lint, tests with coverage, one
`make check` gate, CI and an AI workflow file (AGENTS.md) for coding agents.

    foundation.py questions                      the questions, prefilled from the stack, in
                                                 batches of at most five (`batch`)
    foundation.py set --decline                  the owner declined; sw-start stops offering it
    foundation.py set --defer                    decide later: sw-forge asks before it plans
                                                 the first feature that writes code
    foundation.py set --defaults | [--layer L --build B --format F --lint X --test T]
                      [--coverage N] [--ci C] [--hooks H] [--ai-workflow W]
                      [--e2e yes|<tool>|none] [--e2e-command CMD]
                      [--dev CMD] [--dev-url URL]
                      [--design none|foundation|per-feature]
                      [--guidelines URL|none] [--conventions docs|none]
    foundation.py analyze                        what each code folder already has (names only)
    foundation.py scan [--write]                 existing code: read each code folder and say, per
                                                 concern (stack, AGENTS.md, DESIGN.md, conventions,
                                                 gate and checks), create / migrate / merge /
                                                 current, with the actions; --write keeps the
                                                 result in project.yaml (`foundation:`) and
                                                 stack.yaml, so `draft` writes an adoption feature
    foundation.py draft --feat FEAT-NNN [--bo BO-NNN]
                                                 fill the reserved feature; write reference files
                                                 beside it: foundation/{Makefile,AGENTS.md},
                                                 foundation/docs/conventions/<language|framework>.md
                                                 and <layer>/AGENTS.md for several layers; with
                                                 --design, DESIGN.md and docs/design/ with the
                                                 mockup images copied in
    foundation.py design-new (--component NAME | --screen NAME [--image FILE])
                             [--feat FEAT-NNN | --dir PATH]
                                                 write the skeleton of one component or screen
                                                 file: its sections, each a question to answer
    foundation.py repo-check [--feat FEAT-NNN | --dir PATH]
                                                 are the agent files done: AGENTS.md names its
                                                 guidelines source, every conventions file has
                                                 sources and nothing UNKNOWN, and no file names
                                                 the specification tool
    foundation.py design-check [--feat FEAT-NNN | --dir PATH]
                                                 is the design set complete, confirmed and isolated
                                                 (no UNKNOWN, CSS only in a component block,
                                                 no outside link)

AGENTS.md opens with working guidelines whose text is read from --guidelines (default: the
andrej-karpathy-skills CLAUDE.md) when the coding agent implements the feature, and the
conventions are written then from the current official guides. An existing AGENTS.md is merged.

Common: --cwd <project> [--scope S]. Tooling lives in stack.yaml `tooling` (outside the stack
lock hash). Exit codes: 0 ok, 2 usage or file error.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402

from kitlib import (  # noqa: E402
    adopt,
    coderoots,
    design,
    foundation,
    frontmatter,
    fsio,
    live,
    paths,
    program,
    runapp,
    stack,
    workspace,
)


def _profile_path(root, scope):
    return stack.path_for(root, scope)


def _splice(text: str, sections: dict[str, str]) -> str:
    """Replace each named top-level section body, keeping front matter and Identity."""
    for name, body in sections.items():
        pattern = re.compile(rf"(^## {re.escape(name)}\n)(.*?)(?=^## |\Z)", re.M | re.S)
        if not pattern.search(text):
            raise ValueError(f"feature has no '## {name}' section")
        replacement = "\n" + body.strip() + "\n\n"
        text = pattern.sub(lambda m, rep=replacement: m.group(1) + rep, text, count=1)
    return text


def _set_fm(text: str, key: str, value: str) -> str:
    head, sep, body = text.partition("\n---\n")
    if re.search(rf"^{key}:.*$", head, re.M):
        head = re.sub(rf"^{key}:.*$", f"{key}: {value}", head, count=1, flags=re.M)
    else:
        head += f"\n{key}: {value}"
    return head + sep + body


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "command",
        choices=[
            "questions",
            "set",
            "draft",
            "analyze",
            "scan",
            "design-check",
            "design-new",
            "repo-check",
        ],
    )
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    parser.add_argument("--defaults", action="store_true")
    parser.add_argument(
        "--decline", action="store_true", help="the owner declined; never offer again"
    )
    parser.add_argument(
        "--defer",
        action="store_true",
        help="decide later; sw-forge asks before planning the first coding feature",
    )
    parser.add_argument("--layer")
    parser.add_argument(
        "--shape",
        choices=["single", "split"],
        help="single: one app at the repo root; split: separate apps in their own folders",
    )
    for opt in ("build", "format", "lint", "test", "ci", "hooks", "ai-workflow"):
        parser.add_argument(f"--{opt}")
    parser.add_argument("--coverage", type=int)
    parser.add_argument(
        "--e2e",
        help="end-to-end tests: `yes` (the recommended tool), a tool name, or `none`",
    )
    parser.add_argument("--e2e-command", help="the command that runs the end-to-end tests")
    parser.add_argument("--dev", help="the command that starts the app in development")
    parser.add_argument("--dev-url", help="where to open the app once it runs (https or http)")
    parser.add_argument(
        "--design",
        choices=list(design.MODES),
        help="DESIGN.md + docs/design/: screens now from the mockups, later per feature, or none",
    )
    parser.add_argument(
        "--guidelines",
        help="address of the working guidelines AGENTS.md opens with, read when the feature is "
        "implemented; `none` drops them",
    )
    parser.add_argument(
        "--conventions",
        choices=["docs", "none"],
        help="docs: one docs/conventions/<language|framework>.md per language and framework",
    )
    parser.add_argument("--write", action="store_true", help="scan: keep the result")
    parser.add_argument("--dir", help="design-check, design-new, repo-check: a repository folder")
    parser.add_argument("--component", help="design-new: the component's name, e.g. button")
    parser.add_argument("--screen", help="design-new: the screen's name, e.g. checkout")
    parser.add_argument(
        "--image", help="design-new --screen: a file in docs/design/screens/images/ (reference)"
    )
    parser.add_argument("--feat")
    parser.add_argument("--bo")
    a = parser.parse_args(argv)
    try:
        cwd = Path(a.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, a.scope, a.feat, cwd, a.command != "questions")
        base = workspace.scope_dir(root, scope)
        profile = stack.effective(root, scope)
        ui = design.offered(profile)
        mockups = design.has_mockups(base)
        if a.command == "questions":
            saved = (stack.load(_profile_path(root, scope)) or {}).get("tooling") or {}
            out = {"questions": foundation.questions(profile, ui, mockups)}
            if ui:
                # The design question depends on the stack. Asked before the stack had a UI
                # layer, it was never shown: `undecided` says it still has to be asked.
                out["design"] = {
                    "ui_layers": design.ui_layers(profile),
                    "mockups": len([1 for _, k, _ in design.visual_assets(base) if k != "figma"]),
                    "saved": saved.get("design"),
                    "undecided": "design" not in saved,
                }
            shown = dict(saved if saved.get("layers") else foundation.default_tooling(profile))
            if "conventions" in saved:
                shown["conventions"] = saved["conventions"]
            out["agent_files"] = {
                "guidelines": foundation.guidelines_of(saved),
                "conventions": [
                    f"{foundation.CONVENTIONS_DIR}/{t['slug']}.md"
                    for t in foundation.convention_targets(profile, shown)
                ],
                "note": "written when the feature is implemented; not a question, tell the owner",
            }
            print(json.dumps(out, indent=2))
            return 0
        if a.command == "analyze":
            roots = _roots(root, scope)
            print(json.dumps(foundation.setup_report(roots, ui), indent=2))
            return 0
        if a.command == "scan":
            saved = (stack.load(_profile_path(root, scope)) or {}).get("tooling") or {}
            shown = saved if saved.get("layers") else foundation.default_tooling(profile)
            shown = {
                **shown,
                **{k: saved[k] for k in ("design", "guidelines", "conventions") if k in saved},
            }
            scans = _scans(root, scope, profile, shown, ui)
            out = {
                "mode": adopt.record(scans, "")["mode"],
                "folders": scans,
                "complete": all(s["complete"] for s in scans),
                "next": (
                    "nothing to adopt: the repository is current"
                    if all(s["complete"] for s in scans)
                    else "show the work list to the owner, settle the stack first, then ask the "
                    "foundation questions and draft: the feature adopts what exists"
                ),
            }
            if a.write:
                kept = adopt.record(scans, _today())
                out["project_file"] = workspace.set_foundation(root, scope, kept)
                data = stack.load(_profile_path(root, scope)) or stack.empty()
                data["tooling"] = {**(data.get("tooling") or {}), "adopt": kept["mode"]}
                stack.save(_profile_path(root, scope), data)
            print(json.dumps(out, indent=2))
            return 0
        if a.command == "design-check":
            return _design_check(a, base, stack.load(_profile_path(root, scope)) or {}, ui)
        if a.command == "design-new":
            if bool(a.component) == bool(a.screen):
                raise ValueError("design-new needs --component NAME or --screen NAME")
            if a.dir:
                folder = Path(a.dir).resolve()
            elif a.feat:
                folder = paths.foundation_dir(base, a.feat.split(":")[-1])
            else:
                raise ValueError("design-new needs --feat FEAT-NNN or --dir PATH")
            rel = design.new_doc(
                folder,
                "component" if a.component else "screen",
                a.component or a.screen,
                a.image,
            )
            print(json.dumps({"written": rel, "next": "fill it, add its row to the Map"}, indent=2))
            return 0
        if a.command == "repo-check":
            saved = (stack.load(_profile_path(root, scope)) or {}).get("tooling") or {}
            if a.dir:
                folder = Path(a.dir).resolve()
            elif a.feat:
                folder = paths.foundation_dir(base, a.feat.split(":")[-1])
            else:
                raise ValueError("repo-check needs --feat FEAT-NNN or --dir PATH")
            findings = foundation.repo_findings(
                folder, saved, foundation.convention_targets(profile, saved)
            )
            print(json.dumps({"dir": str(folder), "findings": findings}, indent=2))
            return 1 if findings else 0
        path = _profile_path(root, scope)
        data = stack.load(path) or stack.empty()
        if a.command == "set":
            tooling = data.get("tooling") or {}
            if not set(tooling) - {"deferred", "declined"}:
                # Only a decision flag so far, no answers: start from the stack's defaults.
                tooling = {**foundation.default_tooling(profile), **tooling}
            if a.defaults:
                tooling = foundation.default_tooling(profile)
            if a.shape:
                # Rebuild the per-app tools for the new shape; keep every other answer.
                rest = {k: v for k, v in tooling.items() if k not in ("layers", "shape")}
                tooling = {**foundation.default_tooling(profile, a.shape), **rest}
            if a.decline and a.defer:
                raise ValueError("--decline and --defer exclude each other")
            if a.decline:
                tooling = {"declined": True}
            elif a.defer:
                # Keep any answers already given; only the decision waits.
                tooling = {**(data.get("tooling") or {}), "deferred": True}
                tooling.pop("declined", None)
            else:
                # Any other answer is the decision being made: it is no longer deferred.
                tooling.pop("deferred", None)
            if a.layer:
                entry = tooling.setdefault("layers", {}).setdefault(a.layer, {})
                lang = foundation.language_of(profile, a.layer)
                if lang:
                    entry.setdefault("language", lang)
                for key in ("build", "format", "lint", "test"):
                    if getattr(a, key):
                        entry[key] = getattr(a, key)
                cat = foundation.CATALOG.get(entry.get("language", ""), {})
                if entry.get("build") and entry["build"] not in cat.get("cmd", {}):
                    raise ValueError(
                        f"build {entry['build']} not known for {entry.get('language')}"
                    )
            if a.coverage is not None:
                if not 0 < a.coverage <= 100:
                    raise ValueError("--coverage must be 1-100")
                tooling["coverage"] = a.coverage
            for key, attr in (("ci", "ci"), ("hooks", "hooks"), ("ai_workflow", "ai_workflow")):
                if getattr(a, attr):
                    tooling[key] = getattr(a, attr)
            if a.e2e or a.e2e_command:
                best = runapp.e2e_default(profile, tooling)
                choice = (a.e2e or "yes").strip().lower()
                if choice in ("none", "no"):
                    tooling["e2e"] = "none"
                else:
                    tool = best["tool"] if choice in ("yes", "default") else choice
                    command = a.e2e_command or (best["command"] if tool == best["tool"] else None)
                    tooling["e2e"] = {
                        "tool": tool,
                        "command": command,
                        **({"layer": best["layer"]} if best.get("layer") else {}),
                    }
            if a.dev or a.dev_url:
                if a.dev_url and not re.match(r"^https?://", a.dev_url):
                    raise ValueError("--dev-url is an http or https address")
                run = dict(tooling.get("run") or {})
                if a.dev:
                    run["dev"] = a.dev
                if a.dev_url:
                    run["url"] = a.dev_url
                run["by"] = "owner"
                tooling["run"] = run
            if a.guidelines:
                if a.guidelines != "none" and not a.guidelines.startswith("https://"):
                    raise ValueError("--guidelines is an https address or none")
                tooling["guidelines"] = a.guidelines
            if a.conventions:
                tooling["conventions"] = a.conventions
            if a.design:
                problem = design.mode_problem(a.design, profile, base)
                if problem:
                    raise ValueError(problem)
                tooling["design"] = a.design
            data["tooling"] = tooling
            stack.save(path, data)
            print(json.dumps({"saved": str(path.relative_to(root)), "tooling": tooling}, indent=2))
            return 0
        # draft
        if not a.feat:
            raise ValueError("draft needs --feat FEAT-NNN")
        feat = a.feat.split(":")[-1]
        feature_doc = paths.feature_doc(base, feat)
        tooling = data.get("tooling")
        if tooling and tooling.get("declined"):
            raise ValueError("the foundation was declined in this scope")
        if tooling and tooling.get("deferred"):
            # Drafting the feature is the decision being made.
            tooling.pop("deferred")
            data["tooling"] = tooling
            stack.save(path, data)
        if not tooling:
            tooling = foundation.default_tooling(profile)
            data["tooling"] = tooling
            stack.save(path, data)
        if design.undecided(profile, tooling):
            raise ValueError(
                f"the stack has a UI layer ({', '.join(design.ui_layers(profile))}) and the "
                "foundation has no design decision: ask the design question "
                "(foundation.py questions) and save it with "
                "foundation.py set --design foundation|per-feature|none, then draft again"
            )
        foundation.create_feature(base, scope, feat, _here)
        text = feature_doc.read_text(encoding="utf-8")
        fm = frontmatter.parse(text).fm or {}
        bo = a.bo or next(iter(fm.get("bo") or []), None)
        targets = foundation.convention_targets(profile, tooling)
        # Existing code: the feature adopts what the repository already has instead of replacing it.
        scans = _scans(root, scope, profile, tooling, ui)
        found = adopt.summary(scans) if any(s["mode"] == "adopt" for s in scans) else None
        if found:
            workspace.set_foundation(root, scope, adopt.record(scans, _today()))
        spot = program.place(root, scope)
        sections = foundation.feature_sections(
            tooling, bo, feat.split("-")[1], targets, existing=found, program=spot
        )
        text = _splice(text, sections)
        text = _set_fm(text, "kind", "foundation")
        if bo and not fm.get("bo"):
            text = _set_fm(text, "bo", f"[{bo}]")
        fsio.atomic_write(feature_doc, text)
        name = str(workspace.load(base / workspace.FLAT_MANIFEST).get("name") or scope)
        lines = {k: stack.layer_line(profile, k) for k in foundation.code_layers(profile)}
        out = paths.foundation_dir(base, feat)
        fsio.atomic_write(out / "Makefile", foundation.makefile(tooling, name))
        written = ["Makefile"]
        if tooling.get("ai_workflow", "none") != "none":
            fsio.atomic_write(
                out / "AGENTS.md",
                foundation.agents_md(
                    tooling,
                    name,
                    lines,
                    ((profile or {}).get("locked") or {}).get("hash"),
                    targets,
                    program=spot,
                ),
            )
            written.append("AGENTS.md")
            if spot:
                # The one file of the parent folder: the map of every project, no rules.
                fsio.atomic_write(out / program.MAP_FILE, program.map_md(root))
                written.append(program.MAP_FILE)
            if len(tooling.get("layers") or {}) > 1:
                for layer in tooling["layers"]:
                    fsio.atomic_write(
                        out / layer / "AGENTS.md",
                        foundation.layer_agents_md(tooling, layer, targets),
                    )
                    written.append(f"{layer}/AGENTS.md")
        for target in targets:
            rel = f"{foundation.CONVENTIONS_DIR}/{target['slug']}.md"
            # A file the agent already filled is kept: drafting again never wipes it.
            if not (out / rel).is_file():
                fsio.atomic_write(out / rel, foundation.convention_md(target))
            written.append(rel)
        mode = tooling.get("design", "none")
        if mode != "none":
            problem = design.mode_problem(mode, profile, base)
            if problem:
                raise ValueError(problem)
            written += design.write_skeleton(out, name, design.visual_assets(base), mode)
        print(
            json.dumps(
                {
                    "feature": paths.feature_doc(base, feat).relative_to(base).as_posix(),
                    "files": [(out / w).relative_to(base).as_posix() for w in written],
                },
                indent=2,
            )
        )
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, workspace.WorkspaceError, stack.StackError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def _roots(root, scope) -> list[Path]:
    """The code folders a project's foundation reads and lands in. One project with none falls
    back to the repository root; a program project never does: it needs its own folder
    (kitlib/program.py), or its rules would land on every project."""
    found = coderoots.all_roots(root, scope)
    if found:
        return found
    spot = program.place(root, scope)  # raises for a program project without a folder
    return [workspace.code_repo_root(root) / spot["folder"]] if spot else [root.parent]


def _scans(root, scope, profile, tooling, ui) -> list[dict]:
    """One adoption scan per code folder of the project (kitlib/program.py for a program)."""
    return [adopt.scan(code, profile, tooling, ui) for code in _roots(root, scope)]


def _today() -> str:
    import datetime

    return datetime.date.today().isoformat()


def _design_check(a, base, data, ui=False) -> int:
    """Exit 0 when the design set is complete and isolated, 1 with findings, 2 on usage."""
    saved = (data.get("tooling") or {}).get("design")
    if not a.dir and saved is None and ui:
        finding = (
            "no design decision is saved for a stack with a UI layer: "
            "foundation.py set --design foundation|per-feature|none"
        )
        print(json.dumps({"design": None, "findings": [finding]}, indent=2))
        return 1
    if not a.dir and saved == "none":
        print(json.dumps({"design": "none", "findings": []}, indent=2))
        return 0
    if a.dir:
        folder = Path(a.dir).resolve()
    elif a.feat:
        folder = paths.foundation_dir(base, a.feat.split(":")[-1])
    else:
        raise ValueError("design-check needs --feat FEAT-NNN or --dir PATH")
    mode = (data.get("tooling") or {}).get("design", "foundation")
    findings = design.check(folder, mode if mode in design.SCREEN_MODES else "foundation")
    print(json.dumps({"dir": str(folder), "findings": findings}, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
