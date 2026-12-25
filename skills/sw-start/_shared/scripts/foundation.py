#!/usr/bin/env python3
"""Foundation feature for a new codebase: structure, format, lint, tests with coverage, one
`make check` gate, CI and an AI workflow file (AGENTS.md) for coding agents.

    foundation.py questions                      the questions, prefilled from the stack, in
                                                 batches of at most five (`batch`)
    foundation.py set --decline                  the owner declined; sw-start stops offering it
    foundation.py set --defer                    decide later: sw-forge asks before it plans
                                                 the first feature that writes code
    foundation.py set --defaults | [--layer L [--folder F] --build B --format F --lint X --test T]
                      [--coverage N] [--ci C] [--hooks H] [--ai-workflow W]
                      [--e2e yes|<tool>|none] [--e2e-command CMD]
                      [--dev CMD] [--dev-url URL]
                      [--design none|foundation|per-feature] [--design-skill NAME|self]
                      [--conventions docs|none] [--fact KEY=ANSWER]
                      [--main FRAMEWORK] [--rules-for LIB,LIB|none]
                      [--shape single|split] [--part FOLDER=own|part]
                      [--structure S] [--folders FILE|open|unchecked]
                      [--file PATH=keep|migrate|rewrite] [--used-by none|unknown|FILE=WHO]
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
                                                 foundation/notes.md (facts about the app and
                                                 the rules they change; stays in the kit),
                                                 foundation/docs/conventions/<language|framework>.md.
                                                 Never DESIGN.md: the project design set
                                                 (design/) is the BA line's. Several apps
                                                 (layers): the root AGENTS.md is a guide to them
                                                 with the shared docs/ (overview, architecture,
                                                 integration, ...), and every app folder
                                                 (--folder, plain or git submodule) gets its own
                                                 AGENTS.md, Makefile, docs/architecture.md,
                                                 docs/conventions/
    foundation.py design-new (--component NAME | --screen NAME [--image FILE]) [--dir PATH]
                                                 write the skeleton of one component or screen
                                                 file in the project design set (or PATH): its
                                                 sections, each a question to answer (`self`)
    foundation.py repo-check [--feat FEAT-NNN] [--dir PATH]
                                                 are the agent files done: AGENTS.md sends to
                                                 every conventions file, each of them has no
                                                 source or link, a Good and a Bad example per
                                                 rule and nothing UNKNOWN, and no file names
                                                 the specification tool; `warnings` lists what
                                                 AGENTS.md says twice, alone or with a
                                                 conventions file (exit code 0). --feat also
                                                 checks foundation/notes.md: every fact has an
                                                 answer, every rule in it a reason, every
                                                 conventions file a page for its version. --dir also
                                                 checks that each path the files name exists;
                                                 `planned` lists the folders that come with the
                                                 code. Both: the repository, with that feature's
                                                 notes; for a skeleton (--feat FEAT-001) no
                                                 folder of its app is only planned any more
    foundation.py cold-test --dir PATH [--change WORDS]
                                                 the brief for a new agent that knows only the
                                                 repository: its answers show what the files do
                                                 not say. --change: a real change in plain
                                                 words (default: the first business feature).
                                                 --answers FILE [--feat FEAT-NNN]: check them,
                                                 keep the result in foundation/notes.md; exit 1
                                                 when one is wrong or not judged yet
    foundation.py design-check [--feat FEAT-000 | --dir PATH]
                                                 is the design set complete, confirmed and isolated
                                                 (no UNKNOWN, CSS only in a component block,
                                                 no outside link): the project design set, or a
                                                 repository folder. --feat FEAT-000: the set
                                                 the foundation brings in is there and
                                                 confirmed (before its plan, Dev side)

The coding agent writes the conventions from the official pages for the chosen versions when it
implements the feature. An existing AGENTS.md is merged.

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
import os  # noqa: E402
import re  # noqa: E402

from kitlib import (  # noqa: E402
    adopt,
    appnotes,
    audience,
    coderoots,
    coldtest,
    convention,
    design,
    designflow,
    filetree,
    foundation,
    frontmatter,
    fsio,
    ids,
    layout,
    live,
    oldfiles,
    paths,
    program,
    research,
    runapp,
    schema,
    skeleton,
    stack,
    stacknames,
    structures,
    topics,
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
    return foundation.drop_empty_decisions(text)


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
            "cold-test",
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
        "--folder",
        help="with --layer: the folder of that app, relative to the repository (default: the "
        "layer name; `.` is the repository root); a git submodule is fine",
    )
    parser.add_argument(
        "--shape",
        choices=["single", "split"],
        help="single: one app at the repo root; split: separate apps in their own folders",
    )
    parser.add_argument(
        "--part",
        action="append",
        metavar="FOLDER=own|part",
        help="a folder the stack does not name: a project of its own, or part of an app; "
        "may be given more than once",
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
        "--design-skill",
        help="who draws the mockups: an installed design skill by name (e.g. design-engine), "
        "or `self` (references/design-handoff.md)",
    )
    parser.add_argument("--guidelines", help=argparse.SUPPRESS)
    parser.add_argument(
        "--conventions",
        choices=["docs", "none"],
        help="docs: one docs/conventions/<language|framework>.md per language and framework",
    )
    parser.add_argument(
        "--structure",
        choices=list(structures.CHOICES),
        help="the folders of the code (kitlib/structures.py); with several apps, needs --layer",
    )
    parser.add_argument(
        "--import-check",
        choices=["yes", "none"],
        help="yes: the linter refuses an import the structure does not allow (a new dependency)",
    )
    parser.add_argument("--main", help="the framework new code is written with")
    parser.add_argument(
        "--rules-for",
        help="the libraries that get their own conventions file beside the main framework, "
        "separated by commas, or none",
    )
    parser.add_argument(
        "--file",
        action="append",
        metavar="FILE=keep|migrate|rewrite",
        help="what happens to a file the repository already has (kitlib/oldfiles.py), or `yes` "
        "to take every pick; may be given more than once",
    )
    parser.add_argument(
        "--used-by",
        action="append",
        metavar="FILE=WHO",
        help="who uses a file that will change from outside the repository; or `none`, or "
        "`unknown`, which keeps the files as they are; may be given more than once",
    )
    parser.add_argument(
        "--topics",
        help="subjects that get rules of their own, separated by commas, or none: "
        + ", ".join(topics.TOPICS),
    )
    parser.add_argument(
        "--fact",
        action="append",
        metavar="KEY=ANSWER",
        help="something known about the app that changes its rules: "
        + ", ".join([*appnotes.KEYS, appnotes.AREAS])
        + "; may be given more than once",
    )
    parser.add_argument(
        "--folders",
        metavar="FILE|" + "|".join(research.STATES),
        help="what the documentation of a framework says about its folders, when specwright "
        "knows none (kitlib/research.py): a JSON file with the folders and pages; open, it "
        "leaves them to the app; unchecked, no official page could be read; with several apps, "
        "needs --layer",
    )
    parser.add_argument("--write", action="store_true", help="scan: keep the result")
    parser.add_argument(
        "--dir", help="design-check, design-new, repo-check, cold-test: a repository folder"
    )
    parser.add_argument("--change", help="cold-test: a real change to ask about, in plain words")
    parser.add_argument("--answers", help="cold-test: a JSON file with the new agent's answers")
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
            tree = filetree.look(_repo(root, scope), profile, saved)
            out = {"questions": foundation.questions(profile, ui, mockups, tree, saved)}
            if ui:
                # The design question depends on the stack. Asked before the stack had a UI
                # layer, it was never shown: `undecided` says it still has to be asked.
                out["design"] = {
                    "ui_layers": design.ui_layers(profile),
                    "mockups": len([1 for _, k, _ in design.visual_assets(base) if k != "figma"]),
                    "saved": saved.get("design"),
                    "undecided": "design" not in saved,
                    "skill": design.skill_of(saved),
                }
            shown = dict(saved if saved.get("layers") else _defaults(profile, tree))
            if "conventions" in saved:
                shown["conventions"] = saved["conventions"]
            out["agent_files"] = {
                "conventions": _convention_files(profile, shown),
                "note": "written when the feature is implemented; not a question, tell the owner",
            }
            facts = {k: v[0] for k, v in appnotes.known(profile, shown).items()}
            out["facts"] = {
                "known": facts,
                "ask": appnotes.questions(saved),
                **({"areas": named} if (named := appnotes.areas(saved)) else {}),
                "note": "ask one only when the brief does not answer it; save with --fact. When "
                "the brief names business areas, save them too: --fact areas=orders,billing",
            }
            reasons = audience.profile(base)["question_reasons"]
            if old := _existing(root, scope, profile, {**saved, **shown}, tree, ui):
                out["existing"] = {
                    "files": old,
                    "ask": oldfiles.question(old, saved, reasons),
                    "note": "show the table in a code block; no answer keeps every file",
                }
            if shown.get("ai_workflow", "AGENTS.md") != "none":
                known = {**shown, "facts": saved.get("facts")}
                unread = [
                    {**item, "existing": bool(tree["code"].get(item["layer"]))}
                    for item in research.needed(profile, known)
                ]
                if unread:
                    out["research"] = {
                        "read": unread,
                        "note": "read the official documentation of each one first "
                        "(references/foundation.md, Research the folders of a framework), save "
                        "what it says with set --folders, then ask for the structure. With "
                        "existing code the search only tells what each folder is for",
                    }
                out["structure"] = {
                    "ask": foundation.structure_questions(profile, known, tree["code"])
                    + topics.questions(profile, known),
                    "note": "ask after the facts are saved, the pick follows from them; show "
                    "each option with its tree in a code block",
                }
            if not reasons:
                parts = [(out, "questions"), (out["facts"], "ask")]
                parts += [(out[k], "ask") for k in ("structure", "existing") if k in out]
                for part, key in parts:
                    part[key] = [{k: v for k, v in q.items() if k != "why"} for q in part[key]]
            print(json.dumps(out, indent=2))
            return 0
        if a.command == "analyze":
            roots = _roots(root, scope)
            print(json.dumps(foundation.setup_report(roots, ui), indent=2))
            return 0
        if a.command == "scan":
            saved = (stack.load(_profile_path(root, scope)) or {}).get("tooling") or {}
            tree = filetree.look(_repo(root, scope), profile, saved)
            shown = saved if saved.get("layers") else _defaults(profile, tree)
            shown = {
                **shown,
                **{k: saved[k] for k in ("design", "conventions") if k in saved},
            }
            scans = _scans(root, scope, profile, shown, ui)
            out = {
                "mode": adopt.record(scans, "")["mode"],
                "folders": scans,
                "files": _existing(root, scope, profile, {**saved, **shown}, tree, ui),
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
            saved = (stack.load(_profile_path(root, scope)) or {}).get("tooling") or {}
            if design.external(saved):
                # A named skill owns the set and its layout: nothing is written by hand.
                skill = design.skill_of(saved)
                print(
                    json.dumps(
                        {
                            "refused": f"{skill} draws this project's design; design-new is "
                            "the self route",
                            "next": "design_handoff.py brief --mode system (or shell|screens "
                            f"--feat FEAT-NNN), then run {skill} on the brief "
                            "(references/design-handoff.md)",
                        },
                        indent=2,
                    )
                )
                return 1
            folder = Path(a.dir).resolve() if a.dir else paths.design_set_dir(base)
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
            if not (a.dir or a.feat):
                raise ValueError("repo-check needs --feat FEAT-NNN or --dir PATH")
            feat = (a.feat or "").split(":")[-1]
            notes_dir = paths.foundation_dir(base, feat or ids.FOUNDATION_FEAT)
            if not notes_dir.is_dir():  # a skeleton or a business feature: FEAT-000 has them
                notes_dir = paths.foundation_dir(base, ids.FOUNDATION_FEAT)
            folder = Path(a.dir).resolve() if a.dir else notes_dir
            spot = None if a.dir else program.place(root, scope)
            findings = foundation.layout_findings(folder, saved, profile, shared=not spot)
            planned = {}
            if a.dir and saved.get("ai_workflow", "none") != "none":
                named = foundation.path_findings(
                    folder, saved, profile, findings, skeleton.built_layers(base, feat)
                )
                findings += named["findings"]
                planned = {"planned": named["planned"]}
            # A file the owner keeps as it is has its own form.
            stays = [f for f, choice in oldfiles.answers(saved).items() if choice == "keep"]
            findings = [f for f in findings if not f.startswith(tuple(stays or ["\0"]))]
            rules = {}
            if spot and saved.get("ai_workflow", "none") != "none":
                # The parent folder's shared documents, beside the project's own reference set.
                findings += [
                    f"{program.MAP_DIR}/{f}"
                    for f in foundation.shared_doc_findings(folder / program.MAP_DIR)
                ]
            if a.feat and saved.get("ai_workflow", "none") != "none":
                notes = notes_dir / appnotes.FILE
                files = [
                    t
                    for k in foundation.sub_projects(saved) or [None]
                    for t in convention.targets(
                        profile, foundation.sub_tooling(saved, k) if k else saved
                    )
                ]
                findings += appnotes.findings(notes, files)
                findings += _unread(root, scope, profile, saved)
                rules = {
                    "rules": appnotes.counts(notes),
                    "show_rules": audience.profile(base)["rules_shown"],
                }
                if a.dir and notes.is_file():
                    apps = [
                        foundation.layer_folder(saved, k) for k in foundation.sub_projects(saved)
                    ]
                    rules["cold_test"] = coldtest.state(
                        notes.read_text(encoding="utf-8"), coldtest.digest(folder, apps)
                    )
            out = {
                "dir": str(folder),
                "findings": findings,
                "warnings": foundation.file_warnings(folder, saved, profile),
                **planned,
                **rules,
            }
            print(json.dumps(out, indent=2))
            return 1 if findings else 0
        if a.command == "cold-test":
            out = _cold_test(a, root, scope, base)
            print(json.dumps(out, indent=2, ensure_ascii=False))
            return 1 if out.get("wrong") or out.get("judge") else 0
        path = _profile_path(root, scope)
        data = stack.load(path) or stack.empty()
        if a.command == "set":
            if a.guidelines:
                raise ValueError(
                    "--guidelines is gone: AGENTS.md holds its own rules and links to no "
                    "outside page"
                )
            tooling = data.get("tooling") or {}
            tree = filetree.look(_repo(root, scope), profile, tooling)
            if not set(tooling) - {"deferred", "declined"}:
                # Only a decision flag so far, no answers: start from the stack's defaults.
                tooling = {**_defaults(profile, tree), **tooling}
            if a.defaults:
                tooling = _defaults(profile, tree)
            if a.shape:
                # Rebuild the per-app tools for the new shape; keep every other answer.
                rest = {k: v for k, v in tooling.items() if k not in ("layers", "shape", "folders")}
                tooling = {**_defaults(profile, {**tree, "shape": a.shape}), **rest}
            if a.defaults or a.shape or a.part:
                _settle_tree(tooling, tree, a.part or [], _repo(root, scope))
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
            if a.folder and not a.layer:
                raise ValueError("--folder needs --layer")
            if a.layer:
                if a.folder:
                    folder = a.folder.replace("\\", "/").strip().strip("/") or "."
                    if folder.startswith("..") or Path(folder).is_absolute():
                        raise ValueError("--folder is a folder inside the repository")
                    tooling.setdefault("folders", {})[a.layer] = folder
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
            if a.main or a.rules_for or a.structure or a.import_check or a.topics:
                layer = a.layer or next(iter(tooling.get("layers") or {}), "")
                if not a.layer and len(tooling.get("layers") or {}) > 1:
                    raise ValueError(
                        "--main, --rules-for, --topics, --structure and --import-check need "
                        "--layer with several apps"
                    )
                entry = tooling["layers"][layer]
                if a.topics:
                    entry["topics"] = topics.pick(a.topics)
                if a.structure:
                    entry["structure"] = a.structure
                if a.import_check:
                    own = foundation.sub_tooling(tooling, layer)
                    shape = foundation.structure_of(profile, own)
                    tool = structures.import_check(shape["language"], shape["framework"])
                    if a.import_check == "yes" and not tool:
                        raise ValueError(f"no import check is known for {entry.get('language')}")
                    entry["import_check"] = tool if a.import_check == "yes" else "none"
                if a.main:
                    values = ((profile or {}).get("layers") or {}).get(layer) or {}
                    found = convention.groups({}, values)
                    have = [n.lower() for n, _ in [*found["main"], *found["rivals"]]]
                    if a.main.lower() not in have:
                        raise ValueError(f"--main is one of: {', '.join(have) or 'none found'}")
                    entry["main"] = a.main.lower()
                if a.rules_for:
                    entry["rules_for"] = convention.pick(profile, entry, layer, a.rules_for)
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
            if a.file:
                old = _existing(root, scope, profile, tooling, tree, ui)
                tooling["existing"] = oldfiles.save(old, tooling, a.file)
                if (
                    oldfiles.answers(tooling).get(design.DESIGN_FILE) == "keep"
                    and (a.design or tooling.get("design", "none")) != "none"
                ):
                    raise ValueError(
                        "DESIGN.md=keep: the project design set would replace the file. To keep "
                        "it as it is, add --design none"
                    )
            if a.folders:
                found = None
                if a.folders not in research.STATES:
                    found = research.read(Path(a.folders).resolve())
                tooling["research"] = research.record(
                    profile, tooling, a.layer, "read" if found else a.folders, found
                )
                notes = paths.foundation_dir(base, ids.FOUNDATION_FEAT) / appnotes.FILE
                if notes.is_file():
                    text = notes.read_text(encoding="utf-8")
                    fsio.atomic_write(notes, appnotes.with_pages(text, research.pages(tooling)))
            if a.used_by:
                tooling["used_outside"] = oldfiles.set_outside(tooling, a.used_by)
            tooling.pop("guidelines", None)
            for item in a.fact or []:
                key, _, answer = item.partition("=")
                keys = [*appnotes.KEYS, appnotes.AREAS]
                if key not in keys or not answer.strip():
                    raise ValueError(f"--fact is KEY=ANSWER; keys: {', '.join(keys)}")
                tooling.setdefault("facts", {})[key] = " ".join(answer.split())
            if a.conventions:
                tooling["conventions"] = a.conventions
            if a.design:
                problem = design.mode_problem(a.design, profile, base)
                if problem:
                    raise ValueError(problem)
                tooling["design"] = a.design
            if a.design_skill:
                problem = design.skill_problem(a.design_skill)
                if problem:
                    raise ValueError(problem)
                tooling["design_skill"] = a.design_skill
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
        tree = filetree.look(_repo(root, scope), profile, tooling)
        if tree["open"]:
            raise ValueError(filetree.refusal(tree))
        if not tooling:
            tooling = _defaults(profile, tree)
            data["tooling"] = tooling
            stack.save(path, data)
        asked = convention.questions(profile, tooling)
        if asked:
            raise ValueError(
                "the stack names more than one framework or library: ask "
                + "; ".join(q["q"] for q in asked)
                + " (foundation.py questions), save the answer (set --main, --rules-for), then "
                "draft again"
            )
        assumed = _structures(tooling, profile, tree)
        unread = [i for i in research.needed(profile, tooling) if not tree["code"].get(i["layer"])]
        old = _existing(root, scope, profile, tooling, tree, ui)
        choices = oldfiles.settle(old, tooling)
        if problem := oldfiles.unsaved(old, choices):
            raise ValueError(problem)
        silent = [f["file"] for f in old if f["file"] not in oldfiles.answers(tooling)]
        if silent:
            tooling["existing"] = oldfiles.save(old, tooling, [f"{f}=keep" for f in silent])
        if assumed or silent:
            stack.save(path, {**data, "tooling": tooling})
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
        targets = convention.targets(profile, tooling)
        # Existing code: the feature adopts what the repository already has instead of replacing it.
        scans = _scans(root, scope, profile, tooling, ui)
        found = adopt.summary(scans) if any(s["mode"] == "adopt" for s in scans) else None
        held = oldfiles.held(old, tooling)
        if found:
            found["choices"] = choices
            found["outside"] = {
                f: who
                for f, who in (oldfiles.outside(tooling) or {}).items()
                if choices.get(f, "keep") != "keep"
            }
            found["users"] = oldfiles.users(old, choices)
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
        out = paths.foundation_dir(base, feat)
        written = _draft_files(
            root, scope, base, out, profile, tooling, name, targets, spot, tree["code"], choices
        )
        print(
            json.dumps(
                {
                    "feature": paths.feature_doc(base, feat).relative_to(base).as_posix(),
                    "files": [(out / w).relative_to(base).as_posix() for w in written],
                    **({"assumed": assumed} if assumed else {}),
                    **(
                        {"research": [f"{i['layer']}: {i['why']}" for i in unread]}
                        if unread
                        else {}
                    ),
                    **({"kept": silent} if silent else {}),
                    **(
                        {
                            "waits": held,
                            "ask": "who uses these files outside this repository? They stay "
                            "as they are until the owner answers (set --used-by), then draft "
                            "again",
                        }
                        if held
                        else {}
                    ),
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


def _structures(tooling, profile, tree) -> list[str]:
    """Save the suggested structure of each app without code whose owner gave no answer, so
    every file names the same one. Returns what was assumed, for the report."""
    out = []
    layers = tooling.get("layers") or {}
    for layer, entry in layers.items():
        if entry.get("structure") or tree["code"].get(layer):
            continue
        own = foundation.sub_tooling(tooling, layer) if len(layers) > 1 else tooling
        shape = foundation.structure_of(profile, own)
        if shape["language"] not in structures.HOMES:
            continue
        entry["structure"] = shape["pick"]
        if not (shape["pick"] == "framework" and structures.decides(shape["framework"])):
            out.append(f"{layer}: {structures.CHOICES[shape['pick']][0]} ({shape['why']})")
    return out


def _unread(root, scope, profile, tooling) -> list[str]:
    """Apps whose folders are a guess: specwright knows none for the framework, and nobody read
    its documentation. Code that exists has its folders already."""
    code = filetree.look(_repo(root, scope), profile, tooling)["code"]
    return [f"{appnotes.FILE}: {f}" for f in research.findings(profile, tooling)] + [
        f"{item['layer']}: nobody read the documentation of {item['shown']} about its folders; "
        "do it and save the result with foundation.py set --folders"
        for item in research.needed(profile, tooling)
        if not code.get(item["layer"])
    ]


def _existing(root, scope, profile, tooling, tree, ui) -> list[dict]:
    """The agent, rule and design files the repository has, each app folder's included
    (kitlib/oldfiles.py), with paths from the repository."""
    repo = _repo(root, scope)
    if repo is None:
        return []
    if not tooling.get("layers"):
        tooling = {**_defaults(profile, tree), **tooling}
    subs = foundation.sub_projects(tooling)
    homes = {foundation.layer_folder(tooling, layer): layer for layer in subs}
    if not subs:
        return oldfiles.look(repo, profile, tooling, ui)
    # The root holds no app of its own: only the guide and the team's documents.
    whole = {**tooling, "layers": {}} if "." not in homes else None
    out = oldfiles.look(repo, profile, whole, False) if whole else []
    for folder, layer in homes.items():
        own = foundation.sub_tooling(tooling, layer)
        drawn = ui and layer in schema.UI_TASK_LAYERS
        for item in oldfiles.look(repo / folder, profile, own, drawn):
            out.append({**item, "file": layout._at(folder, item["file"])})
    return out


def _draft_files(
    root, scope, base, out, profile, tooling, name, targets, spot, code, choices
) -> list[str]:
    """Write the reference files of the foundation under `out`; return their paths there.

    One app: Makefile, AGENTS.md, conventions and design at the top. Several apps (layers):
    the top is the guide to them plus the shared big-picture docs, and every app folder gets
    its own AGENTS.md, Makefile, architecture, conventions and design (kitlib/layout.py)."""
    agents = tooling.get("ai_workflow", "none") != "none"
    mode = tooling.get("design", "none")
    if mode != "none":
        problem = design.mode_problem(mode, profile, base)
        if problem:
            raise ValueError(problem)
    written: list[str] = []
    code_home = _repo(root, scope)

    def write(rel: str, text: str, keep: bool = False) -> None:
        # A file the agent already filled is kept when `keep`: drafting again never wipes it.
        if choices.get(rel) == "keep":
            return  # the repository's own file stays; nothing is drafted beside it
        if not (keep and (out / rel).is_file()):
            fsio.atomic_write(out / rel, text)
        written.append(rel)

    def conventions(at: str, items: list[dict]) -> None:
        for target in items:
            write(
                layout._at(at, f"{convention.DIR}/{target['slug']}.md"),
                convention.page(target),
                keep=True,
            )

    write("Makefile", foundation.makefile(tooling, name))
    if agents:
        write(appnotes.FILE, appnotes.skeleton(name, profile, tooling), keep=True)
        if pages := research.pages(tooling):
            at = out / appnotes.FILE
            fsio.atomic_write(at, appnotes.with_pages(at.read_text(encoding="utf-8"), pages))
        if carried := oldfiles.to_carry(code_home, choices) if code_home else []:
            at = out / appnotes.FILE
            notes = appnotes.with_old_rules(at.read_text(encoding="utf-8"), carried)
            fsio.atomic_write(at, notes)
    if spot and agents:
        # The one file of the parent folder: the guide to every project, no rules; and the
        # big-picture documents every project shares.
        write(program.MAP_FILE, program.map_md(root))
        for rel, text in program.shared_docs(root).items():
            write(f"{program.MAP_DIR}/{rel}", text, keep=True)
    subs = foundation.sub_projects(tooling)
    if not subs:
        kind = next(iter(tooling.get("layers") or code), "app")
        have = code.get(kind)
        if agents:
            if spot:
                rows = program.entries(root)
                spot = {
                    **spot,
                    **layout.relations(rows, name),
                    "scope_word": spot["folder"].split("/")[-1],
                }
            write("AGENTS.md", foundation.agents_md(tooling, name, profile, targets, spot, have))
        if agents or spot:
            write(
                layout.ARCHITECTURE_FILE,
                layout.architecture_md(
                    name,
                    kind,
                    _architecture(profile, tooling, have),
                    several=bool(spot),
                    shared=_shares(profile, tooling, have),
                ),
                keep=True,
            )
        conventions(".", targets)
        return written

    repo = workspace.code_repo_root(root)
    home = (spot or {}).get("folder") or ""
    ui = set(schema.UI_TASK_LAYERS)
    folders = {layer: foundation.layer_folder(tooling, layer) for layer in subs}
    root_layer = next((layer for layer in subs if folders[layer] == "."), None)

    def answers(layer: str) -> dict:
        """One app's own tooling; only an app that draws a user interface has a design."""
        own = foundation.sub_tooling(tooling, layer)
        return own if layer in ui else {**own, "design": "none"}

    def files(layer: str) -> list[dict]:
        return convention.targets(profile, answers(layer))

    def submodule(folder: str) -> bool:
        at = os.path.normpath(os.path.join(home, folder)).replace(os.sep, "/") if home else folder
        return folder != "." and layout.is_submodule(repo, at)

    entries = [
        layout.entry(
            layer.title(),
            folder,
            stacknames.stack_words(profile, answers(layer), tools=False),
            [layout._at(folder, f"{convention.DIR}/{t['slug']}.md") for t in files(layer)]
            if agents
            else [],
            mode != "none" and layer in ui,
            submodule=submodule(folder),
            needs=["Backend"] if layer in ui and "backend" in subs else [],
        )
        for layer, folder in folders.items()
    ]
    for layer, folder in folders.items():
        if folder == ".":
            continue
        sub = answers(layer)
        title = f"{name}: {layer}"
        if agents:
            here = {
                "folder": folder,
                "parent": "../" * len(folder.split("/")),
                "submodule": submodule(folder),
                "scope_word": folder.split("/")[-1],
                **layout.relations(entries, layer.title()),
            }
            write(
                f"{folder}/AGENTS.md",
                foundation.agents_md(sub, title, profile, files(layer), here, code.get(layer)),
            )
        write(f"{folder}/Makefile", foundation.makefile(sub, title))
        write(
            f"{folder}/{layout.ARCHITECTURE_FILE}",
            layout.architecture_md(
                title,
                layer,
                _architecture(profile, sub, code.get(layer)),
                shared=_shares(profile, sub, code.get(layer)),
            ),
            keep=True,
        )
        conventions(folder, files(layer))
    if agents:
        guide = layout.guide_md(name, entries, root_rules=bool(root_layer))
        if root_layer:
            # One app sits at the root itself: its own complete rules first, then the guide to
            # the other apps.
            sub = answers(root_layer)
            here = {**(spot or {}), **layout.relations(entries, root_layer.title())}
            own = foundation.agents_md(
                sub, name, profile, files(root_layer), here, code.get(root_layer)
            )
            guide = own + "\n" + guide
        write("AGENTS.md", guide)
    if root_layer:
        conventions(".", convention.targets(profile, foundation.sub_tooling(tooling, root_layer)))
    if not spot:
        for rel, text in layout_shared(name).items():
            write(rel, text, keep=True)
    return written


def _architecture(profile, tooling, existing) -> list[str]:
    """The Structure section of one app's docs/architecture.md."""
    shape = foundation.structure_of(profile, tooling)
    chosen = shape["structure"]
    if existing:
        chosen = structures.closest(existing, shape["framework"], shape["language"])
    return structures.architecture(
        shape["language"], shape["framework"], chosen, shape["screens"], existing, shape["check"]
    )


def _shares(profile, tooling, existing) -> bool:
    """The app will have parts that several features use: one flat folder has none yet."""
    return bool(existing) or foundation.structure_of(profile, tooling)["structure"] != "flat"


def _convention_files(profile, tooling) -> list[str]:
    """The conventions files the foundation writes, each under its app's folder."""
    subs = foundation.sub_projects(tooling)
    if not subs:
        return [f"{convention.DIR}/{t['slug']}.md" for t in convention.targets(profile, tooling)]
    return [
        layout._at(foundation.layer_folder(tooling, layer), f"{convention.DIR}/{t['slug']}.md")
        for layer in subs
        for t in convention.targets(profile, foundation.sub_tooling(tooling, layer))
    ]


def layout_shared(name: str) -> dict[str, str]:
    """The shared big-picture documents of a repository with several apps."""
    return {rel: layout.shared_doc_md(rel, name) for rel, _, _ in layout.SHARED_DOCS}


def _cold_test(a, root, scope, base) -> dict:
    """The brief of the cold test (kitlib/coldtest.py)."""
    if not a.dir:
        raise ValueError("cold-test needs --dir PATH: the repository, never the spec folder")
    folder = Path(a.dir).resolve()
    saved = (stack.load(_profile_path(root, scope)) or {}).get("tooling") or {}
    apps = [foundation.layer_folder(saved, k) for k in foundation.sub_projects(saved)]
    if not coldtest.material(folder, apps):
        raise ValueError(f"{folder} has no AGENTS.md to test")
    change = coldtest.plain(a.change or "") or coldtest.example(base)
    if not change:
        raise ValueError("no business feature yet: name a real change with --change WORDS")
    asked = coldtest.questions(change, len(apps) > 1, coldtest.mapped(folder, apps)[0])
    if a.answers:
        answers = json.loads(Path(a.answers).read_text(encoding="utf-8"))
        result = coldtest.check(folder, apps, asked, answers)
        if result["judge"]:
            return {
                "judge": result["judge"],
                "next": 'compare each of these answers with the file, add "right": true or '
                'false to it ("why" when it is wrong), and run this again',
            }
        feat = (a.feat or ids.FOUNDATION_FEAT).split(":")[-1]
        path = paths.foundation_dir(base, ids.FOUNDATION_FEAT) / appnotes.FILE
        if not path.is_file():
            raise ValueError(f"{appnotes.FILE} is missing: run foundation.py draft")
        notes, files = path.read_text(encoding="utf-8"), coldtest.digest(folder, apps)
        number = coldtest.next_round(coldtest.saved(notes), feat, files)
        fsio.atomic_write(path, coldtest.keep(notes, result, feat, number, files))
        wrong = [r for r in result["answers"] if not r["right"]]
        every = audience.profile(base)["cold_test_shown"]
        return {
            "cold_test": f"{result['right']} of {result['of']} right",
            "round": number,
            "wrong": wrong,
            **({"show": result["answers"]} if every else {}),
            "next": "correct the file for each wrong answer, then test once more with a new agent"
            if wrong and number < coldtest.ROUNDS
            else "show the owner what stays unclear"
            if wrong
            else "done",
        }
    return {
        "brief": coldtest.brief(folder, asked),
        "next": "start one new agent with this brief and nothing else (foundation.md, Cold "
        "test); no agent to start: print the brief for the owner to paste into a new session, "
        "and report the test as not run",
    }


def _repo(root, scope) -> Path | None:
    """The folder whose files the foundation writes: the repository, or in a program the
    project's own folder (None until it has one)."""
    try:
        spot = program.place(root, scope)
    except program.NoCodeFolder:
        return None
    repo = workspace.code_repo_root(root) or root.parent
    return repo / spot["folder"] if spot else repo


def _defaults(profile, tree) -> dict:
    """The stack's default answers for the structure `tree` (kitlib/filetree.py) found."""
    tooling = foundation.default_tooling(profile, tree["shape"])
    if tree["shape"] == "split" and tree["folders"]:
        tooling["folders"] = {k: v for k, v in tree["folders"].items() if k in tooling["layers"]}
    return tooling


def _settle_tree(tooling, tree, parts, repo) -> None:
    """Keep the owner's answer about the structure with the folders it was given for, so it is
    asked again only when a new one appears."""
    kept = filetree.parts_of(tooling)
    for item in parts:
        folder, _, what = item.partition("=")
        folder = folder.replace("\\", "/").strip().strip("/")
        if what not in ("own", "part") or folder not in tree["seen"]:
            raise ValueError(
                "--part is FOLDER=own or FOLDER=part, for a folder with a package file: "
                + (", ".join(tree["seen"]) or "none found")
            )
        kept[folder] = what
        if what == "part":
            continue
        found = stack.detect(repo / folder)
        values = next((found[k] for k in foundation.code_layers({"layers": found})), None)
        if values is None:
            raise ValueError(f"no language of the kit is found in {folder}/")
        layer = re.sub(r"[^A-Za-z0-9]+", "-", folder.split("/")[-1]).strip("-")
        one = foundation.default_tooling({"layers": {"backend": values}})["layers"]["backend"]
        for name in tooling["layers"]:
            home = tree["folders"].get(name, "." if len(tooling["layers"]) == 1 else name)
            tooling.setdefault("folders", {}).setdefault(name, home)
        tooling["layers"][layer] = {**one, "framework": values.get("framework") or ""}
        tooling["folders"][layer] = folder
        tooling["shape"] = "split"
    tooling["tree"] = {"seen": tree["seen"], "parts": [f"{k}={v}" for k, v in kept.items()]}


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
    """Exit 0 when the design set is complete and isolated, 1 with findings, 2 on usage.

    No --dir: the project design set (paths.design_set_dir), one for every app. --feat
    FEAT-000 adds that it is confirmed: the foundation's plan brings it into the repository."""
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
    folder = Path(a.dir).resolve() if a.dir else paths.design_set_dir(base)
    tooling = data.get("tooling") or {}
    mode = tooling.get("design", "foundation")
    mode = mode if mode in design.SCREEN_MODES else "foundation"
    # A named design skill keeps its own library format: check only what specwright needs.
    if design.external(tooling):
        findings = design.check_external(folder, skill=design.skill_of(tooling))
    else:
        findings = design.check(folder, mode)
    if a.feat and not a.dir:
        wait = designflow.set_waits(base)
        if wait:
            findings.append(wait)
    out = {"dir": str(folder), "findings": findings}
    if design.external(tooling):
        out["skill"] = design.skill_of(tooling)
    print(json.dumps(out, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
