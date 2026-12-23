"""End to end: one project and a program of several, driven only through the skills' scripts.

Every step a user's agent takes, from setup to a verified feature, through the command-line
scripts (no library shortcuts but the content an agent would write): a one-project workspace,
a program found from app folders with features that wait across projects, and a one-project
workspace that grows into a program. Refusals along the way are asserted as part of the flow.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.support import put_tasks
from tests.test_workflow import DRAFT  # the feature text the unit tests use

SKILLS = Path(__file__).resolve().parents[2] / "skills"
HERE = Path(".")  # replaced per test by a temporary folder

STEPS: list[str] = []


def run(script, *args, ok=(0,), cwd=None):
    """Run one installed script; fail loudly on an unexpected exit code."""
    path = SKILLS / script
    proc = subprocess.run(
        [sys.executable, str(path), *map(str, args)], capture_output=True, text=True, cwd=cwd
    )
    if proc.returncode not in ok:
        raise AssertionError(
            f"{script} {' '.join(map(str, args))} -> exit {proc.returncode}\n"
            f"{proc.stdout[-2500:]}{proc.stderr[-2500:]}"
        )
    return proc


def step(text):
    STEPS.append(text)


def js(proc):
    return json.loads(proc.stdout)


def brief(base: Path, slug: str, scope: str = "REF"):
    from tests.test_analysis_first import BRIEF

    path = base / "analysis/ideas" / f"IDEA-{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        BRIEF.replace("IDEA-preorder", f"IDEA-{slug}")
        .replace("type: idea\n", f"type: idea\nscope: {scope}\nstatus: accepted\naliases: []\n")
        .replace(" (Q-002)", "")
        .format(
            value="Shops pay a small monthly fee.",
            who="owner-stated",
            mockups="- Shop list → finding an open shop → Order and pick up",
        )
    )


def agree(root, slug, scope=None):
    extra = ["--scope", scope] if scope else []
    shown = run("sw-craft/scripts/discover.py", "show", f"IDEA-{slug}", "--cwd", root, *extra)
    digest = re.search(r"^hash ([0-9a-f]{12})", shown.stdout, re.M).group(1)
    run(
        "sw-craft/scripts/discover.py",
        "agree",
        f"IDEA-{slug}",
        "--hash",
        digest,
        "--by",
        "human",
        "--cwd",
        root,
        *extra,
    )


def feature_text(scope, feat, title, extra=""):
    n = feat.split("-")[1]
    text = (
        DRAFT.replace("FEAT-001", feat)
        .replace("AC-001-", f"AC-{n}-")
        .replace("proj:REF", f"proj:{scope}")
    )
    text = text.replace("scope: REF", f"scope: {scope}").replace(
        "status: in-review", "status: draft"
    )
    text = text.replace("jira_summary: Request a refund for a delivered order", f"title: {title}")
    # Tidy the unit-test text into a feature that passes the review lint, as a BA would.
    text = text.replace(f"jira_labels: [specwright, feat:{feat}, proj:{scope}]\n", "aliases: []\n")
    text = text.replace(
        "- BR-001: days 0-7 yield 100%; days 8-14 yield 50%; later days yield none.\n"
        "  Example: 1,200,000 VND at day 9 yields 600,000 VND.",
        "- Refund share: days 0-7 yield 100%; days 8-14 yield 50%; later days yield none.\n"
        "  Example: 1,200,000 VND at day 9 yields 600,000 VND.",
    )
    text = text.replace(
        "- NFR-REF-001: p95 response time is below 2 seconds at 200 concurrent users for "
        "15 minutes.",
        "None — no measurable limit applies.",
    )
    text = text.replace(
        "- Partial-item refunds — separate allocation rules.",
        "- Partial-item refunds — reason: separate allocation rules.",
    )
    text = text.replace("## Open questions\nNone\n", "## Open questions\nNone — all answered.\n")
    return text.replace("bo: [BO-001]\n", "bo: [BO-001]\n" + extra)


def objective(base, scope):
    """Shared state the lead prepares before any run (parallel-writers.md, rule 2)."""
    (base / "analysis/BO-001.md").write_text(
        f"---\nid: BO-001\ntype: bo\nscope: {scope}\nstatus: approved\n"
        "title: Traceable repayment\naliases: []\n---\n# BO-001\n"
    )


def write_feature(base, group, scope, feat, title, extra=""):
    path = base / "work" / group / feat / f"{feat}.feature.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(feature_text(scope, feat, title, extra))
    run("sw-craft/scripts/spec_hash.py", "--scope-root", base, "--stamp", feat)
    return path


def accept(base, scope, feat):
    run("sw-start/_shared/scripts/sw_lint.py", "--root", base, "--scope", scope, "--gate", "review")
    draft = next((base / "work").rglob(f"{feat}.feature.md"))
    run(
        "sw-craft/scripts/review.py",
        "accept",
        "--draft",
        draft,
        "--scope-id",
        f"{scope}:{feat}",
        "--manifest",
        base / "project.yaml",
        "--by",
        "human",
        "--skip-debate",
        "light e2e",
    )


def tasks(base, scope, feat, root, extra_scope=()):
    from kitlib import frontmatter, hashing

    draft = next((base / "work").rglob(f"{feat}.feature.md"))
    n = feat.split("-")[1]
    blocks = "".join(
        f"\n### TASK-{n}-{k} — [backend] Criterion {k}\nTraces to: AC-{n}-{k}\n"
        "Do:\n  1. Meet the criterion.\n"
        f"Done when: observable criterion verified\n"
        for k in (1, 2)
    )
    if TASKS_IN_FEATURE:
        # The tasks go in the feature's own Tasks section; tasks-stamp links them to it.
        draft.write_text(draft.read_text().rstrip("\n") + "\n\n## Tasks\n" + blocks)
        run("sw-start/_shared/scripts/chain.py", "tasks-stamp", feat, "--cwd", root, *extra_scope)
        text = draft.read_text()
        meta = dict(frontmatter.parse(text).fm["tasks_meta"], status="ready")
        draft.write_text(frontmatter.update(text, {"tasks_meta": meta}))
    else:
        path = draft.parent / f"{feat}.tasks.md"
        put_tasks(
            path,
            frontmatter.render(
                {
                    "feat": feat,
                    "status": "ready",
                    "spec_hash": hashing.draft_hash(draft.read_text()),
                },
                blocks,
            ),
        )
    run(
        "sw-start/_shared/scripts/chain.py",
        "confirm",
        feat,
        "--tasks",
        "--by",
        "human",
        "--cwd",
        root,
        *extra_scope,
    )


VERIFY = (
    "## Verify\n\nFormat: `make fmt-check`\nLint: `make lint`\nTest: `make test`\n"
    "Coverage: `make coverage` · floor 80%\nGate: `make check`\n\n"
)
CHECKS = ["--check", "format=0", "--check", "lint=0", "--check", "test=0"]
ALL_CHECKS = CHECKS + ["--check", "coverage=0", "--check", "gate=0"]


def plan(base, feat, code_prefix, contract=""):
    n = feat.split("-")[1]
    draft = next((base / "work").rglob(f"{feat}.feature.md"))
    sections = "".join(
        f"\n### TASK-{n}-{k} — [backend] Criterion {k}\n\n"
        f"Files: {code_prefix}criterion_{n}_{k}.py (changed)\nChange: meet criterion {k}.\n"
        f"Tests: criterion {k} input → verified · edge → ok · bad → refused\n"
        for k in (1, 2)
    )
    contract_section = f"## Contract\n\n{contract}\n\n" if contract else ""
    text = (
        f"---\nfeat: {feat}\ntype: plan\nstatus: draft\n"
        f"tasks: [TASK-{n}-1, TASK-{n}-2]\ncovers: all\n---\n\n"
        "## Context\n\nApproach: implement the criteria in the existing module.\n"
        "Read first: None — new module\nCommands: test `make test` · gate `make check`\n\n"
        f"{contract_section}## Feature DoD\n\n"
        "- Every criterion has a passing test; `make check` is green.\n\n"
        f"{VERIFY}## Open Dev questions\n\nNone\n{sections}"
    )
    path = draft.parent / "plans" / f"{feat}.plan.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def eligible(root, scope_args):
    data = js(
        run(
            "sw-forge/scripts/forge.py",
            "scope",
            "--all",
            "--foundation-later",
            "--cwd",
            root,
            *scope_args,
        )
    )
    return {i["feature"]: (i["eligible"], i["why_not"]) for i in data["items"]}


def status_of(path):
    m = re.search(r"^status:\s*(\S+)", path.read_text(), re.M)
    return m.group(1) if m else None


def shown(root, scope=None, **expect):
    """The console reads fresh data with nothing exported by hand; returns one feature row."""
    from kitlib import dataformat

    late = [f["message"] for f in dataformat.check(root) if f["status"] in ("stale", "missing")]
    assert not late, late
    rows = json.loads((dataformat.data_dir(root, scope) / "features.json").read_text())["rows"]
    if not expect:
        return None
    key = expect.pop("id")
    row = next(r for r in rows if r["id"] == key)
    for key, value in expect.items():
        assert row[key] == value, (row["id"], key, row[key], value)
    return row


# ============================================================================ one project
def single():
    repo = HERE / "single"
    shutil.rmtree(repo, ignore_errors=True)
    (repo / "src").mkdir(parents=True)
    for n in ("001", "002"):
        for k in (1, 2):
            (repo / f"src/criterion_{n}_{k}.py").write_text("x = 1\n")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    root = repo / ".specwright"
    run(
        "sw-start/scripts/workspace.py",
        "init",
        "--root",
        root,
        "--mode",
        "flat",
        "--scope",
        "REF",
        "--name",
        "Refunds",
    )
    run("sw-start/scripts/workspace.py", "governance", "set", "depth", "light", "--cwd", root)
    from kitlib import live

    assert live.sync(root, create=True) == []  # view.py serve does this when it starts
    step("init one project (flat), depth light; the console is open from here on")
    report = js(run("sw-start/scripts/start.py", "--cwd", repo))
    assert report["mode"] == "flat", report["mode"]
    step("start.py sees one project")

    brief(root, "refund")
    agree(root, "refund")
    run(
        "sw-start/_shared/scripts/record.py",
        "accept-split",
        "--by",
        "human",
        "--idea",
        "IDEA-refund",
        "--group",
        "refunds",
        "--item",
        "Request a refund",
        "--item",
        "Decide a refund",
        "--evidence-kind",
        "session",
        "--cwd",
        root,
    )
    shown(root)
    step("Purpose agreed, split accepted: FEAT-001, FEAT-002 in group refunds")

    objective(root, "REF")
    run("sw-start/_shared/scripts/batch.py", "start", "--round", "features", "--cwd", root)
    nxt = js(run("sw-start/_shared/scripts/batch.py", "next", "--max", "1", "--cwd", root))
    first = nxt["claimed"][0]["item"]
    write_feature(root, "refunds", "REF", "FEAT-001", "Request a refund")
    run("sw-start/_shared/scripts/batch.py", "settle", first, "--cwd", root)
    nxt = js(run("sw-start/_shared/scripts/batch.py", "next", "--cwd", root))
    write_feature(
        root,
        "refunds",
        "REF",
        "FEAT-002",
        "Decide a refund",
        "depends_on: [FEAT-001]\nneeds_contract: []\n",
    )
    run("sw-start/_shared/scripts/batch.py", "settle", nxt["claimed"][0]["item"], "--cwd", root)
    done = js(run("sw-start/_shared/scripts/batch.py", "finish", "--cwd", root))
    assert sorted(done["settled"]) == ["FEAT-001", "FEAT-002"], done
    shown(root, id="REF:FEAT-002", dependsOn=["REF:FEAT-001"])
    step("features written in a batch run, one at a time, both settled")

    for feat in ("FEAT-001", "FEAT-002"):
        accept(root, "REF", feat)
    shown(root, id="REF:FEAT-001", featureState="confirmed")
    step("both features accepted")
    for feat in ("FEAT-001", "FEAT-002"):
        tasks(root, "REF", feat, root)
    shown(root, id="REF:FEAT-001", tasksState="confirmed")
    step("tasks written and confirmed")

    el = eligible(root, [])
    assert el["FEAT-001"][0] is True, el
    assert el["FEAT-002"][0] is False and "FEAT-001 to be done" in el["FEAT-002"][1][0], el
    step(f"forge: FEAT-001 can be planned; FEAT-002 {el['FEAT-002'][1][0]}")

    p1 = plan(root, "FEAT-001", "src/")
    run("sw-forge/scripts/forge.py", "plan", "--feat", "FEAT-001", "--cwd", root)
    assert status_of(p1) == "ready", status_of(p1)
    run("sw-forge/scripts/task_prompts.py", "--feat", "FEAT-001", "--cwd", root)
    session = next(p1.parent.glob("prompts/SESSION-*.md")).read_text()
    assert "--check format=<exit>" in session and "session end FEAT-001/1" in session
    shown(root, id="REF:FEAT-001", planCount=1, plannedTasks=2)
    step("plan with Verify is ready; session prompt carries the checks and the end command")

    bad = run(
        "sw-forge/scripts/forge.py",
        "status",
        "TASK-001-1",
        "done",
        "--evidence",
        "ok",
        "--cwd",
        root,
        ok=(2,),
    )
    assert "not proven done" in bad.stderr
    for t in ("TASK-001-1", "TASK-001-2"):
        run("sw-forge/scripts/forge.py", "status", t, "in-progress", "--cwd", root)
        run(
            "sw-forge/scripts/forge.py",
            "status",
            t,
            "done",
            *CHECKS,
            "--evidence",
            "make test -> ok",
            "--cwd",
            root,
        )
    feature1 = next(root.rglob("FEAT-001.feature.md"))
    assert status_of(feature1) == "in-development", status_of(feature1)
    shown(root, id="REF:FEAT-001", doneTasks=2)
    step("done without checks refused; tasks done with checks; feature waits for verify")
    run(
        "sw-forge/scripts/forge.py",
        "verify",
        "--feat",
        "FEAT-001",
        *ALL_CHECKS,
        "--dod",
        "--evidence",
        "make check -> green",
        "--cwd",
        root,
    )
    assert status_of(feature1) == "done", status_of(feature1)
    shown(root, id="REF:FEAT-001", state="done")
    step("forge.py verify: FEAT-001 done")

    el = eligible(root, [])
    assert el["FEAT-002"][0] is True, el
    step("FEAT-002 is now eligible (its dependency is done)")

    run("sw-start/_shared/scripts/graph.py", "build", "--cwd", root)
    for kind in ("features", "tasks"):
        run(
            "sw-start/_shared/scripts/data.py",
            "export",
            kind,
            "--as",
            "sw-start" if kind == "features" else "sw-forge",
            "--cwd",
            root,
        )
    lint = run(
        "sw-start/_shared/scripts/sw_lint.py",
        "--root",
        root,
        "--gate",
        "draft",
        "--format",
        "json",
        ok=(0, 10),
    )
    l050 = [f for f in json.loads(lint.stdout).get("findings", []) if f.get("rule") == "L-050"]
    assert not l050, l050
    step("graph, data export and lint: no dependency finding")

    # sw-proof, called by name: manual cases for the accepted FEAT-001, handed off as CSV.
    cover = js(run("sw-proof/scripts/proof.py", "scope", "--feat", "FEAT-001", "--cwd", root))
    need = cover["items"][0]["cover"]
    assert sorted(need["criteria"]) == ["AC-001-1", "AC-001-2"], need
    cases = {
        "feature": "FEAT-001",
        "scope": "REF",
        "feature_hash": "",
        "cases": [
            {
                "id": f"TC-001-0{n}",
                "title": title,
                "traces": [ac],
                "priority": "high",
                "type": kind,
                "preconditions": [pre],
                "steps": [
                    {"action": "Open the order", "data": order, "expected": ""},
                    {"action": "Submit a refund request", "data": "", "expected": seen},
                ],
                "postconditions": [],
            }
            for n, (ac, kind, title, pre, order, seen) in enumerate(
                [
                    (
                        "AC-001-1",
                        "positive",
                        "Accept a refund request on day 5",
                        "ORD-1001 was delivered 5 days ago",
                        "ORD-1001",
                        'A request for 1,200,000 VND shows as "Pending approval"',
                    ),
                    (
                        "AC-001-2",
                        "negative",
                        "Refuse a refund request on day 15",
                        "ORD-1002 was delivered 15 days ago",
                        "ORD-1002",
                        "The 14-day refund window message is shown",
                    ),
                    (
                        "AC-001-1",
                        "ui",
                        "Show the loading state while submitting",
                        "ORD-1001 was delivered 5 days ago",
                        "ORD-1001",
                        "A spinner shows until the request is stored",
                    ),
                ],
                1,
            )
        ],
        "not_covered": [],
    }
    target = root / cover["items"][0]["file"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(cases))
    run("sw-proof/scripts/proof.py", "stamp", "--feat", "FEAT-001", "--cwd", root)
    report = js(run("sw-proof/scripts/proof.py", "check", "--feat", "FEAT-001", "--cwd", root))
    assert report["ok"], report
    run("sw-proof/scripts/proof.py", "format", "set", "csv", "--cwd", root)
    out = js(run("sw-proof/scripts/proof.py", "render", "--group", "refunds", "--cwd", root))
    assert out["written"] == [
        "work/refunds/FEAT-001/tests/FEAT-001.proof.csv",
        "work/refunds/refunds.proof.csv",
    ], out
    step("sw-proof: 3 cases cover both criteria, checked, handed off as CSV for the group")
    return root


# ============================================================================ program
def program():
    repo = HERE / "platform"
    shutil.rmtree(repo, ignore_errors=True)
    for app, marker in (("backend", "pom.xml"), ("mobile", "pubspec.yaml")):
        (repo / app / "src").mkdir(parents=True)
        (repo / app / marker).write_text("x\n")
        for n in ("001", "002"):
            for k in (1, 2):
                (repo / app / f"src/criterion_{n}_{k}.py").write_text("x = 1\n")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    report = js(run("sw-start/scripts/start.py", "--cwd", repo))
    apps = {a["scope"]: a["folder"] for a in report["surface"]["apps"]}
    assert apps == {"API": "backend", "MOB": "mobile"}, apps
    assert any("apps" in q for q in report["intake"]), "projects question missing"
    step(f"start.py finds the apps {apps} and asks one project or one per app")

    root = repo / ".specwright"
    for scope, folder in apps.items():
        run(
            "sw-start/scripts/workspace.py",
            "init",
            "--root",
            root,
            "--mode",
            "program",
            "--scope",
            scope,
            "--name",
            folder.title(),
            "--code",
            folder,
        )
        run(
            "sw-start/scripts/workspace.py",
            "governance",
            "set",
            "depth",
            "light",
            "--cwd",
            root,
            "--scope",
            scope,
        )
    api, mob = root / "projects/API", root / "projects/MOB"
    from kitlib import live

    assert live.sync(root, create=True) == []  # the console is open from here on
    step("program with projects API (backend/) and MOB (mobile/)")

    brief(api, "signin", "API")
    agree(root, "signin", "API")
    run(
        "sw-start/_shared/scripts/record.py",
        "accept-split",
        "--by",
        "human",
        "--idea",
        "IDEA-signin",
        "--group",
        "signin",
        "--item",
        "Sign in API",
        "--item",
        "Profile store",
        "--evidence-kind",
        "session",
        "--cwd",
        root,
        "--scope",
        "API",
    )
    run(
        "sw-start/_shared/scripts/record.py",
        "accept-split",
        "--by",
        "human",
        "--idea",
        "API:IDEA-signin",
        "--group",
        "signin",
        "--item",
        "Sign in screen",
        "--item",
        "Profile screen",
        "--evidence-kind",
        "session",
        "--cwd",
        root,
        "--scope",
        "MOB",
    )
    step("one idea (in API) split into features of both projects, same group name")

    objective(api, "API")
    objective(mob, "MOB")
    write_feature(api, "signin", "API", "FEAT-001", "Sign in API")
    write_feature(api, "signin", "API", "FEAT-002", "Profile store")
    write_feature(
        mob, "signin", "MOB", "FEAT-001", "Sign in screen", "needs_contract: [API:FEAT-001]\n"
    )
    write_feature(
        mob, "signin", "MOB", "FEAT-002", "Profile screen", "depends_on: [API:FEAT-002]\n"
    )
    for base, scope in ((api, "API"), (mob, "MOB")):
        for feat in ("FEAT-001", "FEAT-002"):
            accept(base, scope, feat)
        for feat in ("FEAT-001", "FEAT-002"):
            tasks(base, scope, feat, root, ("--scope", scope))
    shown(root, id="MOB:FEAT-001", tasksState="confirmed")
    step("features accepted and tasks confirmed in both projects")

    for scope in ("API", "MOB"):
        lint = run(
            "sw-start/_shared/scripts/sw_lint.py",
            "--root",
            root,
            "--scope",
            scope,
            "--gate",
            "draft",
            "--format",
            "json",
            ok=(0, 10),
        )
        l050 = [f for f in json.loads(lint.stdout).get("findings", []) if f.get("rule") == "L-050"]
        assert not l050, (scope, l050)
    step("lint L-050: the cross-project links are valid")

    el = eligible(root, ["--scope", "MOB"])
    assert el["FEAT-001"][0] is False and "contract of API:FEAT-001" in el["FEAT-001"][1][0], el
    assert el["FEAT-002"][0] is False and "API:FEAT-002 to be done" in el["FEAT-002"][1][0], el
    step("MOB waits: FEAT-001 for API's contract, FEAT-002 for API:FEAT-002 to be built")

    p = plan(api, "FEAT-001", "backend/src/")
    bad = run(
        "sw-forge/scripts/tasks.py", "--feat", "FEAT-001", "--cwd", root, "--scope", "API", ok=(1,)
    )
    assert "build against this feature's contract" in bad.stdout + bad.stderr, bad.stdout
    step("API plan without a Contract section is refused (MOB builds against it)")
    plan(
        api,
        "FEAT-001",
        "backend/src/",
        "POST /signin {email, password} -> 200 {token} · 401 {error}",
    )
    run("sw-forge/scripts/forge.py", "plan", "--feat", "FEAT-001", "--cwd", root, "--scope", "API")
    assert status_of(p) == "ready"
    el = eligible(root, ["--scope", "MOB"])
    assert el["FEAT-001"][0] is True, el
    shown(root, id="API:FEAT-001", planCount=1)
    step("API plan ready with its Contract: MOB:FEAT-001 can be planned now, API not built yet")

    mp = plan(mob, "FEAT-001", "mobile/src/")
    run("sw-forge/scripts/forge.py", "plan", "--feat", "FEAT-001", "--cwd", root, "--scope", "MOB")
    run("sw-forge/scripts/task_prompts.py", "--feat", "FEAT-001", "--cwd", root, "--scope", "MOB")
    prompt = next(mp.parent.glob("prompts/SESSION-*.md")).read_text()
    assert "Builds against the contract of API:FEAT-001" in prompt and "POST /signin" in prompt
    step("MOB prompt carries API's contract word for word; both projects planned in parallel")

    # API builds its sign-in first (one open plan per project), then its profile store.
    for t in ("TASK-001-1", "TASK-001-2"):
        run(
            "sw-forge/scripts/forge.py", "status", t, "in-progress", "--cwd", root, "--scope", "API"
        )
        run(
            "sw-forge/scripts/forge.py",
            "status",
            t,
            "done",
            *CHECKS,
            "--evidence",
            "ok",
            "--cwd",
            root,
            "--scope",
            "API",
        )
    run(
        "sw-forge/scripts/forge.py",
        "verify",
        "--feat",
        "FEAT-001",
        *ALL_CHECKS,
        "--dod",
        "--evidence",
        "green",
        "--cwd",
        root,
        "--scope",
        "API",
    )
    el_api = eligible(root, ["--scope", "API"])
    assert el_api["FEAT-002"][0] is True, el_api
    plan(api, "FEAT-002", "backend/src/")
    run("sw-forge/scripts/forge.py", "plan", "--feat", "FEAT-002", "--cwd", root, "--scope", "API")
    el = eligible(root, ["--scope", "MOB"])
    assert any("API:FEAT-002 to be done" in w for w in el["FEAT-002"][1]), el
    for t in ("TASK-002-1", "TASK-002-2"):
        run(
            "sw-forge/scripts/forge.py", "status", t, "in-progress", "--cwd", root, "--scope", "API"
        )
        run(
            "sw-forge/scripts/forge.py",
            "status",
            t,
            "done",
            *CHECKS,
            "--evidence",
            "ok",
            "--cwd",
            root,
            "--scope",
            "API",
        )
    run(
        "sw-forge/scripts/forge.py",
        "verify",
        "--feat",
        "FEAT-002",
        *ALL_CHECKS,
        "--dod",
        "--evidence",
        "green",
        "--cwd",
        root,
        "--scope",
        "API",
    )
    el = eligible(root, ["--scope", "MOB"])
    assert not any("API:" in w for w in el["FEAT-002"][1]), el
    step(
        "API builds and verifies both features; MOB:FEAT-002 no longer waits for API "
        f"(left: {el['FEAT-002'][1] or 'nothing'})"
    )

    run("sw-start/_shared/scripts/graph.py", "build", "--cwd", root)
    run("sw-start/_shared/scripts/data.py", "export", "features", "--as", "sw-start", "--cwd", root)
    rows = {
        r["id"]: r
        for r in json.loads((root / ".metadata/generated/data/features.json").read_text())["rows"]
    }
    assert set(rows) == {"API:FEAT-001", "API:FEAT-002", "MOB:FEAT-001", "MOB:FEAT-002"}, rows
    assert rows["MOB:FEAT-001"]["needsContract"] == ["API:FEAT-001"], rows["MOB:FEAT-001"]
    assert all(not r["waitsFor"] for r in rows.values()), rows
    step("program data export carries both projects and the waits")
    return el_api


def convert(root):
    run("sw-start/scripts/workspace.py", "program", "--cwd", root)
    run("sw-start/scripts/workspace.py", "program", "--apply", "--cwd", root)
    run(
        "sw-start/scripts/workspace.py",
        "init",
        "--root",
        root,
        "--mode",
        "program",
        "--scope",
        "WEB",
        "--name",
        "Web",
    )
    show = js(
        run(
            "sw-forge/scripts/forge.py",
            "show",
            "--feat",
            "FEAT-001",
            "--cwd",
            root,
            "--scope",
            "REF",
        )
    )
    assert show["feature"] == "done", show
    el = eligible(root, ["--scope", "REF"])
    assert el["FEAT-002"][0] is True, el
    run("sw-start/_shared/scripts/graph.py", "build", "--cwd", root)
    run("sw-start/_shared/scripts/data.py", "export", "features", "--as", "sw-start", "--cwd", root)
    run("sw-start/_shared/scripts/data.py", "check", "--cwd", root, ok=(0, 4))
    step("converted: REF keeps FEAT-001 done and FEAT-002 eligible; WEB added; graph and data fine")


TASKS_IN_FEATURE = False


class EndToEndTests(unittest.TestCase):
    def setUp(self):
        global HERE, TASKS_IN_FEATURE
        TASKS_IN_FEATURE = False
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        HERE = Path(temp.name)
        STEPS.clear()

    def test_one_project_from_setup_to_a_verified_feature_then_grows_into_a_program(self):
        root = single()
        convert(root)
        self.assertEqual(len(STEPS), 14)

    def test_one_project_with_each_features_tasks_in_the_feature_itself(self):
        global TASKS_IN_FEATURE
        TASKS_IN_FEATURE = True
        root = single()
        convert(root)
        self.assertEqual(len(STEPS), 14)

    def test_a_program_whose_features_wait_across_projects(self):
        program()
        self.assertEqual(len(STEPS), 11)


if __name__ == "__main__":
    unittest.main()
