"""Dependencies inside a project and across the projects of a program (kitlib/deps.py)."""

import tempfile
import unittest
from pathlib import Path

from kitlib import chain, deps, waves, workspace
from tests.support import put, put_tasks


def feature_doc(scope: str, feat: str, **fm) -> str:
    lines = [f"id: {feat}", "type: feature", f"scope: {scope}", f"title: {feat} feature"]
    lines += [f"{k}: [{', '.join(v)}]" for k, v in fm.items()]
    return "---\n" + "\n".join(lines) + "\n---\n# Feature\n"


def tasks(feat: str, *states: str) -> str:
    n = feat.split("-")[1]
    blocks = "".join(
        f"\n### TASK-{n}-{i} — [backend] Step\nTraces to: AC-{n}-{i}\nDo:\n  1. Do it.\n"
        f"Done when: ok\nStatus: {s}\n"
        for i, s in enumerate(states, 1)
    )
    return f"---\nfeat: {feat}\ntype: tasks\n---\n# Tasks\n{blocks}"


def plan(feat: str, status: str, contract: str = "") -> str:
    section = f"\n## Contract\n\n{contract}\n" if contract else ""
    return (
        f"---\nfeat: {feat}\ntype: plan\nstatus: {status}\ntasks: all\n---\n\n"
        "## Context\n\nApproach: x\nRead first: None\nCommands: test `make test`\n"
        f"{section}\n## Feature DoD\n\n- ok\n\n## Open Dev questions\n\nNone\n"
    )


class CrossProjectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / ".specwright"
        workspace.init(self.root, "program", "API", "Backend")
        workspace.init(self.root, "program", "MOB", "Mobile")
        self.api = workspace.scope_dir(self.root, "API")
        self.mob = workspace.scope_dir(self.root, "MOB")
        put(self.api / "work/login/FEAT-001/FEAT-001.feature.md", feature_doc("API", "FEAT-001"))
        put(
            self.mob / "work/login/FEAT-001/FEAT-001.feature.md",
            feature_doc("MOB", "FEAT-001", needs_contract=["API:FEAT-001"]),
        )
        put(
            self.mob / "work/login/FEAT-002/FEAT-002.feature.md",
            feature_doc("MOB", "FEAT-002", depends_on=["API:FEAT-001", "FEAT-001"]),
        )

    def test_a_prefixed_id_is_never_read_as_this_projects_feature(self):
        # Before: `API:FEAT-001` read as MOB's own FEAT-001.
        self.assertEqual(waves.feature_deps(self.mob, "FEAT-002"), ["FEAT-001"])
        self.assertEqual(waves.feature_deps(self.mob, "FEAT-001"), [])
        found = deps.of_feature(self.root, "MOB", "FEAT-002")
        self.assertEqual(
            [(d.kind, d.key) for d in found],
            [
                ("depends_on", "API:FEAT-001"),
                ("depends_on", "MOB:FEAT-001"),
            ],
        )
        self.assertEqual([d.label("MOB") for d in found], ["API:FEAT-001", "FEAT-001"])

    def test_needs_contract_waits_only_for_a_ready_plan_with_a_contract(self):
        def waits():
            return deps.waits(self.root, "MOB", "FEAT-001")

        self.assertIn("contract of API:FEAT-001", waits()[0])
        put(
            self.api / "work/login/FEAT-001/plans/FEAT-001.plan.md",
            plan("FEAT-001", "draft", "POST /login"),
        )
        self.assertEqual(len(waits()), 1, "a draft plan may still change its contract")
        put(self.api / "work/login/FEAT-001/plans/FEAT-001.plan.md", plan("FEAT-001", "ready"))
        self.assertEqual(len(waits()), 1, "a ready plan with no Contract section is not a contract")
        put(
            self.api / "work/login/FEAT-001/plans/FEAT-001.plan.md",
            plan("FEAT-001", "ready", "POST /login {email, password} -> 200 {token}"),
        )
        self.assertEqual(waits(), [], "the API is not built yet, and mobile need not wait for it")
        self.assertIn("POST /login", deps.contract_text(self.root, "API", "FEAT-001"))

    def test_depends_on_another_project_waits_until_every_task_is_done(self):
        put_tasks(
            self.api / "work/login/FEAT-001/FEAT-001.tasks.md", tasks("FEAT-001", "done", "planned")
        )
        lines = deps.waits(self.root, "MOB", "FEAT-002", ("depends_on",))
        self.assertIn("waits for API:FEAT-001 to be done (Depends on)", lines)
        put_tasks(
            self.api / "work/login/FEAT-001/FEAT-001.tasks.md", tasks("FEAT-001", "done", "done")
        )
        lines = deps.waits(self.root, "MOB", "FEAT-002", ("depends_on",))
        self.assertNotIn("waits for API:FEAT-001 to be done (Depends on)", lines)
        self.assertIn("waits for FEAT-001 to be done (Depends on)", lines)

    def test_the_plan_gate_holds_a_feature_for_another_project(self):
        held = [line for line in chain.plan_gate(self.mob, "FEAT-001") if "contract" in line]
        self.assertEqual(len(held), 1)
        self.assertTrue(held[0].startswith("FEAT-001: waits for the contract of API:FEAT-001"))

    def test_lint_finds_an_unknown_project_a_missing_feature_and_a_cycle(self):
        put(
            self.api / "work/login/FEAT-002/FEAT-002.feature.md",
            feature_doc("API", "FEAT-002", depends_on=["WEB:FEAT-001", "MOB:FEAT-009"]),
        )
        put(
            self.api / "work/login/FEAT-001/FEAT-001.feature.md",
            feature_doc("API", "FEAT-001", needs_contract=["MOB:FEAT-001"]),
        )
        found = deps.problems(self.root, "API")
        self.assertIn(("FEAT-002", "depends_on WEB:FEAT-001: no project WEB here"), found)
        self.assertIn(("FEAT-002", "depends_on MOB:FEAT-009, which has no feature"), found)
        self.assertIn(("FEAT-001", "depends_on or needs_contract forms a cycle"), found)

    def test_a_plan_others_build_against_must_state_its_contract(self):
        from kitlib import task_validation

        put_tasks(self.api / "work/login/FEAT-001/FEAT-001.tasks.md", tasks("FEAT-001", "planned"))
        path = self.api / "work/login/FEAT-001/plans/FEAT-001.plan.md"
        put(path, plan("FEAT-001", "draft"))
        found = task_validation.plan_findings(self.api, "FEAT-001")
        self.assertTrue(any("MOB:FEAT-001 build against" in f for f in found), found)
        put(path, plan("FEAT-001", "draft", "POST /login -> 200 {token}"))
        found = task_validation.plan_findings(self.api, "FEAT-001")
        self.assertFalse(any("build against" in f for f in found), found)

    def test_needed_by_lists_the_features_of_other_projects(self):
        names = sorted((d.kind, d.key) for d in deps.needed_by(self.root, "API", "FEAT-001"))
        self.assertEqual(
            names, [("depends_on", "MOB:FEAT-002"), ("needs_contract", "MOB:FEAT-001")]
        )


if __name__ == "__main__":
    unittest.main()


class ProgramSetupTests(unittest.TestCase):
    """One folder with several apps becomes a program; a one-project workspace can grow."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)

    def apps_here(self):
        for folder, marker in (
            ("mobile", "pubspec.yaml"),
            ("frontend", "package.json"),
            ("backend", "pom.xml"),
        ):
            put(self.repo / folder / marker, "x\n")
        put(self.repo / "docs/README.md", "# docs\n")

    def test_app_folders_are_found_from_names_and_build_files_alone(self):
        from kitlib import coderoots

        self.apps_here()
        found = {a["folder"]: (a["scope"], a["kind"]) for a in coderoots.apps(self.repo)}
        self.assertEqual(
            found,
            {
                "backend": ("API", "service"),
                "frontend": ("WEB", "web"),
                "mobile": ("MOB", "mobile"),
            },
        )
        lone = self.repo / "lone"
        put(lone / "package.json", "{}\n")
        self.assertEqual(coderoots.apps(lone), [], "one app at the root is not a program")

    def test_intake_asks_one_project_or_one_per_app(self):
        from tests.test_analysis_first import SKILLS, _load

        start = _load(SKILLS / "sw-start/scripts/start.py", "start_apps")
        self.apps_here()
        seen = start.glance(self.repo)
        self.assertEqual(len(seen["apps"]), 3)
        question = next(q for q in start.intake_questions({}, seen) if "apps" in q)
        self.assertIn("MOB → mobile/", question["q"])
        self.assertEqual(question["default"], "one project for all, each app a code root")

    def test_a_one_project_workspace_becomes_a_program_without_new_ids(self):
        root = self.repo / ".specwright"
        workspace.init(root, "flat", "REF", "Refunds")
        put(root / "work/general/FEAT-001/FEAT-001.feature.md", feature_doc("REF", "FEAT-001"))
        plan = workspace.to_program(root)
        self.assertIn("move work -> projects/REF/work", plan)
        self.assertEqual(workspace.mode_of(root), "flat", "a dry run moves nothing")
        workspace.to_program(root, apply=True)
        self.assertEqual(workspace.mode_of(root), "program")
        base = workspace.scope_dir(root, "REF")
        self.assertTrue((base / "work/general/FEAT-001/FEAT-001.feature.md").is_file())
        workspace.init(root, "program", "MOB", "Mobile", code="mobile")
        self.assertEqual(workspace.list_scopes(root), ["REF", "MOB"])
        with self.assertRaises(workspace.WorkspaceError):
            workspace.to_program(root)

    def test_a_project_accepts_slices_of_an_idea_another_project_holds(self):
        from kitlib import purpose, recordops
        from tests.test_analysis_first import write_brief

        root = self.repo / ".specwright"
        workspace.init(root, "program", "API", "Backend")
        workspace.init(root, "program", "MOB", "Mobile")
        brief = write_brief(workspace.scope_dir(root, "API"))
        ctx = recordops.Ctx(root, "MOB", "sw-craft", today="2026-12-05")
        who = recordops.decision_fields(ctx, "", "", "", "session", "")

        def split():
            return recordops.accept_split(
                ctx, ["Order on the phone"], [], "pre-order", who, ideas=["API:IDEA-preorder"]
            )

        with self.assertRaisesRegex(recordops.RecordError, "agreement"):
            split()
        purpose.agree(
            workspace.scope_dir(root, "API"),
            "IDEA-preorder",
            purpose.purpose_hash(brief.read_text()),
        )
        plan = split()
        self.assertEqual(plan.made, ["FEAT-001", "DEC-001"])
        made = [p.relative_to(root).as_posix() for p in plan.creates]
        self.assertIn("projects/MOB/work/pre-order/FEAT-001/.gitkeep", made)
        with self.assertRaisesRegex(recordops.RecordError, "no project WEB"):
            recordops.accept_split(ctx, ["X"], [], "pre-order", who, ideas=["WEB:IDEA-preorder"])


class ProgramFoundationTests(unittest.TestCase):
    """In a program each project's agent files land in its own folder; the parent gets a map."""

    def setUp(self):
        import importlib.util

        from kitlib import recordops, stack

        spec = importlib.util.spec_from_file_location(
            "foundation_cli_program",
            Path(__file__).resolve().parents[2] / "skills/_shared/scripts/foundation.py",
        )
        self.cli_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.cli_module)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "platform"
        for folder, marker in (("backend", "pom.xml"), ("mobile", "pubspec.yaml")):
            put(self.repo / folder / marker, "x\n")
        self.root = self.repo / ".specwright"
        layers = {"API": ("backend", "java"), "MOB": ("mobile", "dart")}
        for scope, (folder, lang) in layers.items():
            workspace.init(self.root, "program", scope, folder.title(), code=folder)
            path = stack.path_for(self.root, scope)
            data = stack.load(path) or stack.empty()
            data["layers"] = {"backend" if lang == "java" else "mobile": {"language": lang}}
            stack.lock(data, stack.content_hash(data))
            stack.save(path, data)
            ctx = recordops.Ctx(self.root, scope, "sw-craft", today="2026-12-05")
            who = recordops.decision_fields(ctx, "", "", "", "session", "")
            plan = recordops.accept_split(ctx, [], [], "", who, foundation=True)
            recordops.execute(ctx, plan, "accept-split", ", ".join(plan.made))
            self.cli("set", "--coverage", "80", "--design", "none", scope=scope)

    def cli(self, *argv, scope):
        import io
        import json
        from contextlib import redirect_stderr, redirect_stdout

        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = self.cli_module.main([*argv, "--cwd", str(self.root), "--scope", scope])
        text = out.getvalue().strip()
        return code, (json.loads(text) if text.startswith("{") else text), err.getvalue()

    def test_each_project_gets_its_own_files_and_the_parent_a_map(self):
        code, out, err = self.cli("draft", "--feat", "FEAT-000", scope="MOB")
        self.assertEqual(code, 0, err)
        names = [
            Path(f).relative_to("work/foundation/FEAT-000/foundation").as_posix()
            for f in out["files"]
        ]
        self.assertIn("AGENTS.md", names)
        self.assertIn("program/AGENTS.md", names)
        self.assertIn("program/docs/overview.md", names)
        self.assertIn("program/docs/integration.md", names)
        self.assertIn("docs/architecture.md", names)
        ref = workspace.scope_dir(self.root, "MOB") / "work/foundation/FEAT-000/foundation"
        agents = (ref / "AGENTS.md").read_text()
        self.assertIn("Stay in this folder. `../AGENTS.md` names the other projects.", agents)
        self.assertIn("The scope is `mobile`.", agents)
        mapped = (ref / "program/AGENTS.md").read_text()
        self.assertIn("| `backend/` | UNKNOWN — what the backend does", mapped)
        self.assertIn("| `mobile/` | UNKNOWN — what the mobile app does", mapped)
        self.assertIn("`mobile/AGENTS.md`", mapped)
        self.assertNotRegex(mapped.lower(), r"specwright|feat-\d|\.specwright")
        feature_doc = (ref.parent / "FEAT-000.feature.md").read_text()
        self.assertIn("one app at `mobile/`", feature_doc)
        self.assertIn("Where: every file lands in `mobile/`", feature_doc)
        self.assertIn("The program map names this project", feature_doc)
        self.assertNotIn("at the repo root", feature_doc)

    def test_the_map_says_in_which_order_a_contract_changes(self):
        from kitlib import program

        put(
            workspace.scope_dir(self.root, "MOB") / "work/login/FEAT-001/FEAT-001.feature.md",
            feature_doc("MOB", "FEAT-001", needs_contract=["API:FEAT-001"]),
        )
        self.assertIn(
            "`docs/integration.md`, then `backend/`, then `mobile/`.", program.map_md(self.root)
        )

    def test_a_program_project_without_its_own_folder_is_refused(self):
        workspace.init(self.root, "program", "WEB", "Web")
        from kitlib import recordops

        ctx = recordops.Ctx(self.root, "WEB", "sw-craft", today="2026-12-05")
        who = recordops.decision_fields(ctx, "", "", "", "session", "")
        plan = recordops.accept_split(ctx, [], [], "", who, foundation=True)
        recordops.execute(ctx, plan, "accept-split", ", ".join(plan.made))
        self.cli("set", "--coverage", "80", "--design", "none", scope="WEB")
        code, _, err = self.cli("draft", "--feat", "FEAT-000", scope="WEB")
        self.assertEqual(code, 2)
        self.assertIn("project WEB has no code folder", err)
        self.assertIn("analyze.py roots --add", err)
