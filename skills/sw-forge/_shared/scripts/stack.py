#!/usr/bin/env python3
"""Detect, review, lock and enforce a project's technology stack (`stack.yaml`).

    stack.py detect [--write] [--reason TEXT]     propose layers from build files, with evidence
    stack.py show                                 the effective profile (program + project)
    stack.py set <layer>.<field> <value> [--reason TEXT]
    stack.py lib allowed|forbidden|needs_approval <name> [--reason TEXT]
    stack.py convention <text> [--reason TEXT]
    stack.py lock [--confirm sha256:<12>]         preview the hash; lock with that exact hash
    stack.py check --feat FEAT-NNN                tasks against the locked stack
    stack.py advise questions                     plain questions about the app (no tech words)
    stack.py advise answer users="our customers" devices="web, phone" ...
    stack.py advise options --file options.json   2-3 researched stacks with tradeoffs
    stack.py advise show | choose <id> | defer     review, pick one (proposed), or decide later

Common: --cwd <project> [--scope SCOPE] [--program] [--format json]. A locked profile changes
only with --reason, which unlocks it and logs the change; lock again afterwards.
Exit codes: 0 ok, 1 check findings, 2 usage, lock or file error, 3 scope ambiguous.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402

from kitlib import (  # noqa: E402
    design,
    live,
    markdown,
    plan_doc,
    stack,
    stack_advisor,
    taskdoc,
    workspace,
)


def _out(data, fmt):
    if fmt == "json":
        print(json.dumps(data, indent=2, sort_keys=True))
    else:
        print(json.dumps(data, indent=2, sort_keys=True) if not isinstance(data, str) else data)


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "command",
        choices=["detect", "show", "set", "lib", "convention", "lock", "check", "advise"],
    )
    parser.add_argument("args", nargs="*")
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    parser.add_argument("--program", action="store_true", help="edit the program-level profile")
    parser.add_argument("--code", help="folder to scan; default: the project's code folder")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--reason")
    parser.add_argument("--confirm")
    parser.add_argument("--feat")
    parser.add_argument("--file", help="advise options: a JSON list of 2-3 options")
    parser.add_argument("--format", choices=["text", "json"], default="json")
    a = parser.parse_args(argv)
    try:
        cwd = Path(a.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise stack.StackError("no workspace; run sw-start first")
        scope = (
            None
            if a.program
            else workspace.resolve(
                root,
                a.scope,
                a.feat,
                cwd,
                a.command not in ("show", "check", "detect", "advise") or a.write,
            )
        )
        target = stack.path_for(root, scope)
        data = stack.load(target) or stack.empty()

        if a.command == "detect":
            code = (
                Path(a.code).resolve()
                if a.code
                else (workspace.code_root(root, scope) if scope else None) or cwd
            )
            found = stack.detect(code)
            result = {"code": str(code), "proposed": found, "written": False}
            if a.write:
                stack.apply_detected(data, found, a.reason)
                stack.save(target, data)
                result["written"] = str(target)
            _out(result, a.format)
            return 0
        if a.command == "show":
            _out(
                stack.effective(root, scope)
                or {"status": "missing", "hint": "run stack.py detect --write"},
                a.format,
            )
            return 0
        if a.command == "advise":
            action = a.args[0] if a.args else "show"
            if action == "questions":
                _out(
                    {
                        "questions": stack_advisor.QUESTIONS,
                        "required": list(stack_advisor.REQUIRED_ANSWERS),
                    },
                    a.format,
                )
                return 0
            if action == "show":
                advisor = stack_advisor.section(data)
                _out(
                    {
                        "decision": stack_advisor.decision(data),
                        **advisor,
                        "missing_answers": stack_advisor.missing_answers(data),
                    },
                    a.format,
                )
                return 0
            if action == "answer":
                pairs = dict(arg.split("=", 1) for arg in a.args[1:] if "=" in arg)
                if not pairs:
                    raise stack.StackError('usage: advise answer users="..." devices="..."')
                stack_advisor.record_answers(data, pairs)
            elif action == "options":
                if not a.file:
                    raise stack.StackError("advise options needs --file options.json")
                options = json.loads(Path(a.file).read_text(encoding="utf-8"))
                stack_advisor.record_options(data, options if isinstance(options, list) else [])
            elif action == "choose":
                if len(a.args) != 2:
                    raise stack.StackError("usage: advise choose <option id>")
                stack_advisor.choose(data, a.args[1])
            elif action == "defer":
                stack_advisor.defer(data)
            else:
                raise stack.StackError(
                    "advise: questions | answer | options | show | choose | defer"
                )
            stack.save(target, data)
            _out(
                {
                    "saved": str(target),
                    "decision": stack_advisor.decision(data),
                    "missing_answers": stack_advisor.missing_answers(data),
                },
                a.format,
            )
            return 0
        if a.command == "set":
            if len(a.args) != 2:
                raise stack.StackError("usage: set <layer>.<field> <value>")
            stack.set_value(data, a.args[0], a.args[1], a.reason)
        elif a.command == "lib":
            if len(a.args) != 2 or a.args[0] not in ("allowed", "forbidden", "needs_approval"):
                raise stack.StackError("usage: lib allowed|forbidden|needs_approval <name>")
            stack.set_library(data, a.args[0], a.args[1], a.reason)
        elif a.command == "convention":
            if not a.args:
                raise stack.StackError("usage: convention <text>")
            stack.add_convention(data, " ".join(a.args), a.reason)
        elif a.command == "lock":
            result = stack.lock(data, a.confirm)
            if result["applied"]:
                stack.save(target, data)
                profile = stack.effective(root, scope)
                if design.undecided(profile, data.get("tooling")):
                    # The foundation questions were asked before the stack had a UI layer.
                    result["foundation"] = (
                        f"the locked stack has a UI layer ({', '.join(design.ui_layers(profile))}) "
                        "and the foundation has no design decision: run foundation.py questions "
                        "again, ask its last question, save --design foundation|per-feature|none, "
                        "then foundation.py draft again"
                    )
                if ask := design.drawer_question(profile, data.get("tooling")):
                    result["design_skill"] = [ask]
            else:
                result["next"] = f"after the user's yes: stack.py lock --confirm {result['hash']}"
            _out(result, a.format)
            return 0
        elif a.command == "check":
            if not a.feat:
                raise stack.StackError("check needs --feat FEAT-NNN")
            feat = a.feat.split(":")[-1]
            tasks_text = taskdoc.text(workspace.scope_dir(root, scope), feat)
            if tasks_text is None:
                raise stack.StackError(f"{feat} has no tasks yet")
            blocks = markdown.task_blocks(tasks_text)
            plan = plan_doc.load(workspace.scope_dir(root, scope), feat)
            plan_text = {t: tp.text for t, tp in (plan.tasks if plan else {}).items()}
            findings = stack.check_tasks(
                stack.effective(root, scope), blocks, markdown.task_layer, plan_text
            )
            _out({"feat": feat, "findings": findings, "pass": not findings}, a.format)
            return 1 if findings else 0
        stack.save(target, data)
        _out(
            {"saved": str(target), "status": data["status"], "hash": stack.content_hash(data)},
            a.format,
        )
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 3
    except (
        stack.StackError,
        stack_advisor.AdvisorError,
        OSError,
        ValueError,
        workspace.WorkspaceError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
