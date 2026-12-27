#!/usr/bin/env python3
"""Finish a station in one command: graph, lint gate, stack and style checks, task prompts,
data export, git checkpoint, then the hand-off decision.

    finish.py --skill sw-craft --subject "FEAT-004 feature" [--cwd <project>] [--scope S]
              [--item FEAT-004]... [--until review] [--repaired] [--no-checkpoint]

Prints one JSON object. Read `handoff.mode` and act on it (handoff.md). When `lint.blocked` is
true and `repair` is set, fix the findings once and rerun with --repaired; a second blocked
lint turns the hand-off into a stop. Style findings are warnings.

Exit codes: 0 finished (read the JSON), 2 usage or a step could not run.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402

from kitlib import (  # noqa: E402
    activity,
    concerns,
    dataformat,
    live,
    paths,
    recap,
    recordops,
    taskdoc,
    workspace,
)

# One row per public skill. sw-craft runs the BA line, so it takes the union of every phase
# gate: the narrowest gate that still lets its automatic review pass. Its `analyze` flag runs
# the gap-table check for the items it was given, and its `status` flag saves the board.
CONF = {
    "sw-start": {"gate": "draft", "data": ["scopes"], "status": True, "style": []},
    "sw-craft": {
        "gate": "review",
        "data": ["sources", "registry", "quality"],
        "style": ["analysis/", "epics/", "features/"],
        "status": True,
        "analyze": True,
    },
    "sw-forge": {
        "gate": "review",
        # `registry` is owned by sw-craft; sw-forge may not write it (dataformat.KINDS).
        "data": ["tasks"],
        "style": ["plans/"],
        "plan": True,
    },
    "sw-ship": {"gate": "publish", "data": ["registry", "quality"], "style": []},
}
LINT_BLOCKED = {10, 20, 30}
BRIEFS_SHOWN = 10


def _run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args], cwd=cwd, capture_output=True, text=True, check=False
    )


def _tail(text: str, n: int = 8) -> list[str]:
    return [ln for ln in (text or "").strip().splitlines() if ln.strip()][-n:]


def _skill_scripts(skill: str) -> Path | None:
    """The calling skill's own scripts/ folder, in an install or a source checkout."""
    top = _here.parent.parent
    for cand in (top / "scripts", top / skill / "scripts"):
        if (cand.parent / "SKILL.md").is_file() and cand.parent.name == skill:
            return cand
    return None


def _changed(base: Path, prefixes: list[str]) -> list[Path]:
    """Uncommitted Markdown files of the station's folders (git), else none."""
    done = subprocess.run(
        ["git", "-C", str(base), "status", "--porcelain", "--untracked-files=all", "."],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        return []
    top = subprocess.run(
        ["git", "-C", str(base), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    out = []
    for line in done.stdout.splitlines():
        rel = line[3:].strip().strip('"')
        path = (Path(top) / rel).resolve()
        try:
            inner = path.relative_to(base.resolve()).as_posix()
        except ValueError:
            continue
        if (
            path.suffix == ".md"
            and path.is_file()
            and any(inner.startswith(p) for p in prefixes)
            and "/prompts/" not in inner
        ):
            out.append(path)
    return out


def _ready_keys(base: Path) -> set[str] | None:
    """Keys marked ready in the generated ready file, or None before the first build."""
    path = base / paths.READY_TSV
    if not path.is_file():
        return None
    rows = [ln.split("\t") for ln in path.read_text(encoding="utf-8").splitlines()]
    return {r[0] for r in rows if len(r) > 3 and not r[0].startswith("#") and r[3] == "yes"}


LATER = {
    "skill": None,
    "kind": "later",
    "label": "stop here and continue later",
    "args": [],
    "recommended": False,
    "why": "the files keep the state; say continue any time",
}


def _concerns(root: Path, scope: str, base: Path, skill: str) -> dict[str, list[str]]:
    """Technical concerns by what they need; absorbed fixes are reported once, then marked."""
    try:
        found = concerns.listing(base)
        unreported = [row["id"] for row in found["absorbed_unreported"]]
        if unreported:
            ctx = recordops.Ctx(root, scope, skill)
            recordops.execute(
                ctx, concerns.mark_reported(ctx, unreported), "concern-reported", scope
            )
    except (OSError, ValueError) as exc:
        return {"error": [str(exc)]}
    return {key: [concerns.line(r) for r in rows] for key, rows in found.items() if rows}


def _with_concerns(handoff: dict, found: dict[str, list[str]]) -> dict:
    """An open concern waits for a person: it never stops work that needs no answer, but a run
    that would end anyway ends at the discussion (concern.md)."""
    notes = []
    if found.get("absorbed_unreported"):
        notes.append("Fixed by the builder: " + "; ".join(found["absorbed_unreported"]) + ".")
    if found.get("ready_to_close"):
        notes.append(
            "Work done, close with record.py concern close: "
            + "; ".join(found["ready_to_close"])
            + "."
        )
    if notes:
        handoff = {**handoff, "say": " ".join([handoff.get("say", ""), *notes]).strip()}
    waiting = found.get("open") or []
    if waiting and handoff.get("mode") in ("done", "continue", "confirm"):
        handoff = {**handoff, "concerns_waiting": waiting}
    if waiting and handoff.get("mode") == "done":
        handoff = {
            **handoff,
            "mode": "stop",
            "reason": "technical concern(s) wait for a decision: " + "; ".join(waiting[:3]),
            "say": " ".join(
                [handoff.get("say", ""), f"Paused: {len(waiting)} technical concern(s) open."]
            ).strip(),
            "ask": "Discuss the open technical concerns now, or later?",
            "menu": [_handback("sw-craft", "discuss the technical concerns", waiting[:3]), LATER],
        }
    return handoff


def _handback(skill: str, label: str, why: list[str]) -> dict:
    """Send a problem back to the skill that owns it before the run goes on."""
    return {
        "skill": skill,
        "kind": "handback",
        "label": f"{label} ({skill})",
        "args": [],
        "recommended": True,
        "why": "; ".join(why),
    }


def _analysed(base: Path, items: list[str]) -> list[str]:
    """The items whose gap table decides the hand-off: any item with an as-is analysis, and any
    that is not a feature (a slug is only ever named for its analysis)."""
    folder = base / paths.ANALYSIS / "as-is"
    return [
        item
        for item in items
        if not re.fullmatch(r"(?:[A-Z]{2,5}:)?FEAT-\d{3,}", item)
        or (folder / f"{item.split(':')[-1]}.analysis.md").is_file()
    ]


def _not_started(base: Path, scope: str, items: list[str]) -> list[str]:
    """Items whose newest working/done note is not a "working" one: the work never noted its
    start, so the boards and other agents did not see it as started."""
    notes = activity.read(base, 2 * activity.KEEP)
    out = []
    for key in items:
        wanted = activity.item([key], scope)
        last = next(
            (
                n.get("mark")
                for n in notes
                if n.get("item") == wanted and n.get("mark") in ("working", "done")
            ),
            None,
        )
        if last != "working":
            out.append(key.split(":")[-1])
    return out


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", required=True, choices=sorted(CONF))
    parser.add_argument("--subject", required=True)
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    parser.add_argument("--item", action="append", default=[])
    parser.add_argument("--until", choices=["shape", "spec", "review", "tasks", "plan", "publish"])
    parser.add_argument("--repaired", action="store_true", help="the one repair pass is done")
    parser.add_argument("--no-checkpoint", action="store_true")
    a = parser.parse_args(argv)
    conf = CONF[a.skill]
    try:
        cwd = Path(a.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace; run sw-start")
        scope = workspace.resolve(root, a.scope, a.item[0] if a.item else None, cwd, False)
        base = workspace.scope_dir(root, scope)
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (ValueError, OSError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    sc = ["--scope", scope]
    s = str(_here)
    report: dict = {"skill": a.skill, "scope": scope, "steps": []}

    def step(name: str, done: subprocess.CompletedProcess, ok_codes=(0,)) -> bool:
        ok = done.returncode in ok_codes
        report["steps"].append(
            {
                "step": name,
                "ok": ok,
                "code": done.returncode,
                "out": _tail(done.stdout + done.stderr),
            }
        )
        return ok

    # Each feature, tasks file and plan carries a current `recap` block (kitlib/recap.py).
    try:
        stamped = recap.stamp_all(base)
        if stamped:
            report["recap"] = [p.relative_to(base).as_posix() for p in stamped]
        # The brief is the agent's part of the recap: list the ones to write or confirm.
        due = recap.briefs_due(base)
        if due:
            report["briefs_due"] = {
                "files": due[:BRIEFS_SHOWN],
                "more": max(0, len(due) - BRIEFS_SHOWN),
                "how": 'recap.py brief <file> --text "…" (what it is for, what it delivers; '
                "at most 240 characters), or --confirm when a stale brief still holds",
            }
    except (OSError, ValueError) as exc:
        report["recap"] = [f"not stamped: {exc}"]
    ready_before = _ready_keys(base)
    step("graph", _run([f"{s}/graph.py", "build", "--cwd", str(base), *sc], base))
    opened = sorted(_ready_keys(base) - ready_before) if ready_before is not None else []
    if opened:
        report["newly_ready"] = opened

    # Plan: stack check and agent prompts per feature with a tasks file.
    if conf.get("plan"):
        feats = [i.split(":")[-1] for i in a.item] or taskdoc.features(base)
        scripts = _skill_scripts(a.skill)
        report["stack"], report["prompts"] = {}, {}
        for feat in feats:
            done = _run([f"{s}/stack.py", "check", "--feat", feat, "--cwd", str(base), *sc], base)
            try:
                report["stack"][feat] = json.loads(done.stdout).get("findings", [])
            except ValueError:
                report["stack"][feat] = _tail(done.stderr) or ["stack check failed"]
            if scripts and (scripts / "task_prompts.py").is_file():
                done = _run(
                    [str(scripts / "task_prompts.py"), "--feat", feat, "--cwd", str(base), *sc],
                    base,
                )
                report["prompts"][feat] = (
                    _tail(done.stdout, 3) if done.returncode == 0 else _tail(done.stderr, 2)
                )
                report["prompts"][feat] += [
                    line for line in done.stderr.splitlines() if line.startswith("warning: rule ")
                ]
        if any(report["prompts"].values()):
            _run([f"{s}/graph.py", "build", "--cwd", str(base), *sc], base)

    if (_here / "sw_lint.py").is_file():
        lint = _run(
            [
                f"{s}/sw_lint.py",
                "--root",
                str(base),
                "--gate",
                conf["gate"],
                *sc,
                "--format",
                "text",
            ],
            base,
        )
    else:  # a skill that ships no lint: nothing to gate here
        lint = subprocess.CompletedProcess([], 0, "lint not shipped with this skill; skipped", "")
    blocked = lint.returncode in LINT_BLOCKED
    report["lint"] = {
        "gate": conf["gate"],
        "code": lint.returncode,
        "blocked": blocked,
        "out": _tail(lint.stdout, 12),
    }
    if lint.returncode not in (0, *LINT_BLOCKED):
        report["lint"]["error"] = _tail(lint.stderr, 4)

    if conf["style"]:
        files = _changed(base, conf["style"])
        if files:
            done = _run([f"{s}/style_check.py", *map(str, files), "--format", "json"], base)
            try:
                report["style"] = json.loads(done.stdout)["findings"]
            except (ValueError, KeyError):
                report["style"] = _tail(done.stderr)
        else:
            report["style"] = []

    shown = dataformat.wanted(root)  # a console reads the board and the data files, or none does
    if shown and conf.get("status") and (_here / "status.py").is_file():
        step("status", _run([f"{s}/status.py", "--cwd", str(base), *sc, "--save"], base))
    for kind in conf["data"] if shown else []:
        step(
            f"data {kind}",
            _run([f"{s}/data.py", "export", kind, "--as", a.skill, "--cwd", str(base), *sc], base),
        )

    # Who finished what, for the console and the next agent's first look (kitlib/activity.py).
    # Written before the checkpoint, so a team that commits the spec shares it. Status first and
    # last (kernel.md): an item finished here with no "working" note before it is named.
    worked_on = a.item or activity.in_hand(base)  # read before "done" closes them
    try:
        unstarted = _not_started(base, scope, a.item)
        if unstarted:
            report["status_first"] = {
                "items": unstarted,
                "how": "note the start as the first step next time: _shared/scripts/agents.py "
                f'working {" ".join(unstarted)} --skill {a.skill} --doing "<a few words>"',
            }
        activity.mark(base, scope, "done", a.item, a.skill, a.subject)
    except (OSError, ValueError) as exc:
        report["activity"] = f"not noted: {exc}"

    # Technical concerns (kitlib/concerns.py): read, and absorbed fixes marked, before the
    # checkpoint, so the mark is committed with the rest.
    found = _concerns(root, scope, base, a.skill)
    if found:
        report["concerns"] = found

    if not a.no_checkpoint:
        cp = _run(
            [
                f"{s}/checkpoint.py",
                "commit",
                "--skill",
                a.skill,
                "--subject",
                a.subject,
                "--station",
                *(part for item in worked_on for part in ("--item", item)),
                "--cwd",
                str(base),
                *sc,
            ],
            base,
        )
        report["checkpoint"] = _tail(cp.stdout + cp.stderr, 2)

    # sw-craft: the gap table for the named items, not the board, decides what comes next.
    # No item was given, so the phase gates alone decide; fall through to the text hand-off.
    # A feature written without an as-is analysis (a new one) has no table to check.
    analysed = _analysed(base, a.item) if conf.get("analyze") else []
    if analysed:
        scripts = _skill_scripts(a.skill)
        results = {}
        for item in analysed:
            done = _run([str(scripts / "analyze.py"), "check", item, "--cwd", str(base), *sc], base)
            try:
                results[item] = json.loads(done.stdout)
            except ValueError:
                results[item] = {"findings": _tail(done.stderr, 2) or ["check failed"], "ask": []}
        report["analysis"] = results
        findings = [f"{i}: {f}" for i, r in results.items() for f in r.get("findings", [])]
        asks = [{"item": i, **q} for i, r in results.items() for q in r.get("ask", [])]
        if findings and not a.repaired:
            handoff = {"mode": "repair", "reason": "; ".join(findings[:4])}
        elif findings:
            handoff = {
                "mode": "stop",
                "reason": "analysis still invalid: " + "; ".join(findings[:3]),
            }
        elif asks:
            handoff = {
                "mode": "stop",
                "reason": "confirm the displayed analysis rows; evidence is not owner acceptance",
                "waiting": asks,
            }
        else:
            handoff = {
                "mode": "continue",
                "next_skill": "sw-craft",
                "items": a.item,
                "reason": "; ".join(f"{i}: {r['recommend']}" for i, r in results.items()),
            }
        handoff["say"] = (
            f"→ sw-craft for {', '.join(a.item)}"
            if handoff["mode"] == "continue"
            else "Paused: " + handoff["reason"]
        )
        report["handoff"] = _with_concerns(handoff, found)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0

    cmd = [f"{s}/handoff.py", "next", "--cwd", str(base), *sc, "--done", a.skill]
    if len(a.item) == 1:
        cmd += ["--item", a.item[0]]
    if a.until:
        cmd += ["--until", a.until]
    done = _run(cmd, base)
    try:
        handoff = json.loads(done.stdout)
    except ValueError:
        handoff = {"mode": "stop", "reason": "hand-off failed: " + " ".join(_tail(done.stderr, 2))}
    if blocked and not a.repaired:
        report["repair"] = "fix the lint findings once, then rerun finish.py with --repaired"
        handoff = {**handoff, "mode": "repair", "say": "Repairing lint findings (one pass)."}
    elif blocked:
        owner = "sw-forge" if ".plan.md" in " ".join(report["lint"]["out"]) else "sw-craft"
        handoff = {
            **handoff,
            "mode": "stop",
            "reason": f"{conf['gate']} lint still blocked after one repair pass",
            "say": f"Paused: {conf['gate']} lint still blocked after one repair pass.",
            "ask": "Lint still blocks. Hand the findings back to fix them first, or stop here?",
            "menu": [_handback(owner, "fix the lint findings", report["lint"]["out"][:3]), LATER],
        }
    advisory = ("no stack profile", "stack profile is not locked")
    stack_findings = [
        f for v in (report.get("stack") or {}).values() for f in v if not f.startswith(advisory)
    ]
    if stack_findings and handoff.get("mode") == "done":
        handoff = {
            **handoff,
            "mode": "stop",
            "reason": "tasks break the stack profile: " + "; ".join(stack_findings[:3]),
            "say": "Paused: tasks break the stack profile.",
            "ask": "The tasks and the stack profile disagree. Which one changes?",
            "menu": [
                _handback("sw-craft", "fix the tasks to fit the stack", stack_findings[:3]),
                _handback("sw-start", "change the stack profile (stack.py)", stack_findings[:3]),
                LATER,
            ],
        }
    report["handoff"] = _with_concerns(handoff, found)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
