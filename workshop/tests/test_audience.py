"""The audience setting: fusion stays as it was, agents presents less for people, same gates."""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kitlib import audience, miniyaml, schema, workspace
from tests.support import put

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


debate = _load("audience_debate", "skills/sw-craft/scripts/debate.py")
lint = _load("audience_lint", "skills/_shared/scripts/sw_lint.py")
start = _load("audience_start", "skills/sw-start/scripts/start.py")

FEATURE = (ROOT / "workshop/fixtures/lint/illustration-draw.md").read_text()
IDEA = (
    "---\nid: IDEA-ward\ntype: idea\nscope: REF\ntitle: Ward rounds\naliases: []\n"
    "status: draft\n---\n## People\n\n- Ward nurse: checks every bed twice a shift\n"
)


def set_audience(base: Path, name: str) -> None:
    path = base / workspace.FLAT_MANIFEST
    data = miniyaml.loads(path.read_text()) if path.exists() else {"scope": "REF"}
    data.setdefault("governance", {})["audience"] = name
    path.write_text(miniyaml.dumps(data))


class ProfileTests(unittest.TestCase):
    def test_every_key_has_a_value_for_both_audiences(self):
        self.assertEqual(tuple(audience.PROFILES), schema.AUDIENCES)
        keys = {name: set(row) for name, row in audience.PROFILES.items()}
        self.assertEqual(keys["fusion"], keys["agents"])

    def test_fusion_is_the_default_and_turns_nothing_off(self):
        self.assertEqual(audience.DEFAULT, "fusion")
        self.assertEqual(audience.name_of({}), "fusion")
        self.assertEqual(audience.name_of({"governance": {"audience": "bogus"}}), "fusion")
        fusion = audience.profile_of("fusion")
        on = [k for k, v in fusion.items() if v is True]
        self.assertEqual(
            set(on),
            set(audience.REFUSALS)
            | {
                "illustration_warning",
                "boards",
                "file_history",
                "starter_files",
                "dor_file",
                "review_record_tracked",
                "question_reasons",
                "rules_shown",
                "cold_test_shown",
            },
        )
        self.assertEqual(
            {k for k, v in fusion.items() if v is False},
            {"design_trace", "every_rule", "test_proof"},
        )
        for key in audience.REFUSALS:
            self.assertFalse(audience.profile_of("agents")[key], key)

    def test_a_folder_without_a_manifest_reads_as_fusion(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(audience.of(Path(tmp)), "fusion")


class SettingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / ".specwright"

    def test_a_new_workspace_is_fusion(self):
        workspace.init(self.root, "flat", "REF", "Refunds")
        self.assertEqual(workspace.governance(self.root, "REF")["audience"], "fusion")
        self.assertEqual(audience.of(workspace.scope_dir(self.root, "REF")), "fusion")

    def test_init_and_set_choose_agents_and_back(self):
        workspace.init(self.root, "flat", "REF", "Refunds", governance={"audience": "agents"})
        base = workspace.scope_dir(self.root, "REF")
        self.assertEqual(audience.profile(base)["audience"], "agents")
        workspace.set_governance(self.root, "REF", "audience", "fusion")
        self.assertEqual(audience.of(base), "fusion")
        with self.assertRaises(workspace.WorkspaceError):
            workspace.set_governance(self.root, "REF", "audience", "humans")

    def test_the_cli_sets_the_audience(self):
        workspace.init(self.root, "flat", "REF", "Refunds")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = workspace.main(
                ["governance", "set", "audience", "agents", "--cwd", str(self.root)]
            )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["audience"], "agents")

    def test_init_flag(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = workspace.main(
                [
                    "init",
                    "--root",
                    str(self.root),
                    "--mode",
                    "flat",
                    "--scope",
                    "REF",
                    "--name",
                    "Refunds",
                    "--audience",
                    "agents",
                ]
            )
        self.assertEqual(code, 0)
        self.assertEqual(workspace.governance(self.root, "REF")["audience"], "agents")

    def test_a_change_keeps_a_key_this_kit_does_not_know(self):
        workspace.init(self.root, "flat", "REF", "Refunds")
        path = workspace.scope_dir(self.root, "REF") / workspace.FLAT_MANIFEST
        data = miniyaml.loads(path.read_text())
        data["governance"]["later_setting"] = "on"
        path.write_text(miniyaml.dumps(data))
        workspace.set_governance(self.root, "REF", "depth", "light")
        stored = miniyaml.loads(path.read_text())["governance"]
        self.assertEqual(stored["later_setting"], "on")
        self.assertEqual(stored["depth"], "light")
        self.assertNotIn("later_setting", workspace.governance(self.root, "REF"))


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        put(self.base / "analysis/ideas/IDEA-ward.md", IDEA)
        fresh = mock.patch.object(debate.purpose, "status", return_value="fresh")
        fresh.start()
        self.addCleanup(fresh.stop)

    def test_fusion_offers_personas_from_the_agreed_brief(self):
        persons = debate.people(self.base, {"idea": "IDEA-ward"})
        self.assertIn("persona:ward-nurse", persons)

    def test_agents_reviews_with_personas_too(self):
        set_audience(self.base, "agents")
        self.assertIn("persona:ward-nurse", debate.people(self.base, {"idea": "IDEA-ward"}))

    def test_agents_suggests_the_experience_lens_too(self):
        feature = FEATURE + "\nThe form shows an empty state on the mobile screen.\n"
        put(self.base / "work/general/FEAT-001/FEAT-001.feature.md", feature)
        set_audience(self.base, "agents")
        agents = [row["lens"] for row in debate.lenses(self.base, "FEAT-001")["suggested"]]
        self.assertIn("experience", agents)

    def test_agents_keeps_the_review_record_out_of_git(self):
        put(self.base / "work/general/FEAT-001/FEAT-001.feature.md", FEATURE)
        review = self.base / "work/general/FEAT-001/review"
        debate.start(self.base, "FEAT-001", "same-session")
        self.assertFalse((review / ".gitignore").exists())
        set_audience(self.base, "agents")
        (review / "FEAT-001.debate.md").unlink()
        debate.start(self.base, "FEAT-001", "same-session")
        self.assertTrue((review / "FEAT-001.debate.md").is_file())
        self.assertIn("*.debate.md", (review / ".gitignore").read_text())
        self.assertFalse(debate.keep_record_out_of_git(review))


class LintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name) / ".specwright"
        self.base.mkdir()

    def rules(self):
        document = lint.Doc.from_text("work/general/FEAT-001/FEAT-001.feature.md", FEATURE)
        ctx = lint.Context(self.base, docs=[document], gate="review")
        return {f.rule for f in lint.lint_document(document, ctx)}

    def test_the_illustration_warning_is_fusion_only(self):
        self.assertIn("L-064", self.rules())
        set_audience(self.base, "agents")
        self.assertNotIn("L-064", self.rules())


class StartTests(unittest.TestCase):
    def test_the_audience_is_asked_right_after_the_idea(self):
        apps = [{"scope": "MOB", "folder": "mobile"}, {"scope": "WEB", "folder": "web"}]
        for surface in ({"empty": True}, {"apps": apps}):
            question = start.intake_questions({}, surface)[1]
            self.assertEqual(question["q"], "Who is the spec presented for?")
            self.assertEqual(question["sets"], "workspace.py init --audience fusion|agents")

    def test_an_empty_folder_gets_five_questions_and_no_stack_question(self):
        asked = [q["q"] for q in start.intake_questions({}, {"empty": True})]
        self.assertFalse([q for q in asked if "stack" in q.lower()])
        self.assertLessEqual(len(asked[1:]), 5)  # the message usually names the idea
        self.assertTrue(
            [q for q in start.intake_questions({"api": {"framework": "x"}}) if "stack" in q["q"]]
        )

    def test_the_session_size_is_a_read_back_default_not_a_question(self):
        asked = [q["q"] for q in start.intake_questions({}, {"empty": True})]
        shown = [q["q"] for q in start.INTAKE_DEFAULTS]
        self.assertTrue(any("one session" in q for q in shown))
        self.assertFalse(set(asked) & set(shown))

    def test_the_capability_card_drops_view_only_when_every_project_is_agents(self):
        data = {"kit_version": "x", "scopes_state": []}
        base = {"scope": "REF", "feats": {}, "work": {}}
        fusion = start.brief({**data, "scopes_state": [{**base, "audience": "fusion"}]})
        agents = start.brief({**data, "scopes_state": [{**base, "audience": "agents"}]})
        mixed = start.brief(
            {**data, "scopes_state": [{**base, "audience": "agents"}, {**base, "scope": "API"}]}
        )
        self.assertTrue(any(line.startswith("- view:") for line in fusion))
        self.assertFalse(any(line.startswith("- view:") for line in agents))
        self.assertTrue(any("diagrams on request" in line for line in agents))
        self.assertTrue(any(line.startswith("- view:") for line in mixed))


card_gen = _load("audience_card", "skills/sw-craft/scripts/card_gen.py")
status_cli = _load("audience_status", "skills/_shared/scripts/status.py")
view_cli = _load("audience_view", "skills/sw-view/scripts/view.py")
recap_cli = _load("audience_recap", "skills/_shared/scripts/recap.py")


class AgentsMakesLessTests(unittest.TestCase):
    """What agents stops making, and what it refuses with a reason (audience.md)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / ".specwright"
        workspace.init(self.root, "flat", "REF", "Refunds", governance={"audience": "agents"})
        self.base = workspace.scope_dir(self.root, "REF")
        self.feature = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        put(self.feature, FEATURE)

    def quiet(self, fn, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fn(argv)
        return code, out.getvalue() + err.getvalue()

    def test_refusal_names_the_reason_only_in_agents(self):
        self.assertIn("no console", audience.refusal(self.base, "console"))
        workspace.set_governance(self.root, "REF", "audience", "fusion")
        self.assertIsNone(audience.refusal(self.base, "console"))
        self.assertEqual(audience.near(self.feature), self.base)

    def test_no_feature_card(self):
        code, out = self.quiet(card_gen.main, [str(self.feature)])
        self.assertEqual(code, 0)
        self.assertIn("skipped", out)
        self.assertFalse(self.feature.with_name("FEAT-001.card.md").exists())

    def test_no_task_recap_and_no_plan_brief(self):
        code, out = self.quiet(recap_cli.main, ["task", "TASK-001-1", "--cwd", str(self.base)])
        self.assertNotEqual(code, 0)
        self.assertIn("no task recap", out)
        plan = self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md"
        put(plan, "---\nfeat: FEAT-001\ntype: plan\n---\n# Plan\n")
        code, out = self.quiet(
            recap_cli.main, ["brief", str(plan), "--text", "Builds it.", "--cwd", str(self.base)]
        )
        self.assertNotEqual(code, 0)
        self.assertIn("features only", out)
        from kitlib import recap

        self.assertTrue(
            all(row["file"].endswith(".feature.md") for row in recap.briefs_due(self.base))
        )

    def test_no_status_page(self):
        self.feature.unlink()  # the lint fixture is no board feature; the page is the point
        code, _ = self.quiet(status_cli.main, ["--save", "--cwd", str(self.base)])
        self.assertEqual(code, 0)
        self.assertFalse((self.base / ".metadata/generated/status.md").exists())

    def test_no_console_and_no_publishing(self):
        from types import SimpleNamespace

        from kitlib import publish

        with self.assertRaisesRegex(ValueError, "no console"):
            view_cli._root(SimpleNamespace(cwd=str(self.base)))
        ctx = SimpleNamespace(base=self.base, draft=self.feature, scope_id="REF:FEAT-001")
        self.assertIn("publishes nothing", publish.preconditions(ctx)[0])


graph_cli = _load("audience_graph", "skills/_shared/scripts/graph.py")
history_cli = _load("audience_history", "skills/_shared/scripts/history.py")
data_cli = _load("audience_data", "skills/_shared/scripts/data.py")
PAGES = ("INDEX.md", "graph/KNOWLEDGE-MAP.md", "graph/edges-in.tsv")


class FewerFilesTests(unittest.TestCase):
    """`agents` keeps only the files something reads; a switch back brings the pages again."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / ".specwright"
        workspace.init(self.root, "flat", "REF", "Refunds")
        put(self.root / "work/general/FEAT-001/FEAT-001.feature.md", FEATURE)

    def run_cli(self, cli, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = cli.main([*argv, "--cwd", str(self.root)])
        return code, out.getvalue()

    def boards(self):
        return [p for p in self.root.rglob("INDEX.md") if ".metadata" not in p.parts]

    def data(self):
        return list((self.root / ".metadata/generated").glob("data/*"))

    def answers(self):
        asked = (("map",), ("neighbors", "FEAT-001"), ("show", "FEAT-001"), ("up", "AC-001-1"))
        return [self.run_cli(graph_cli, *argv) for argv in asked]

    def test_a_switch_takes_the_pages_away_and_brings_them_back(self):
        generated = self.root / ".metadata/generated"
        self.run_cli(graph_cli, "build")
        before = self.answers()
        self.assertTrue(self.boards() and self.data())
        mine = self.root / "inputs/assets/INDEX.md"
        workspace.set_governance(self.root, "REF", "audience", "agents")
        mine.write_text("# My own index\n")
        self.run_cli(graph_cli, "build")
        self.assertEqual(self.boards(), [mine])  # a file the person wrote is not a board
        self.assertEqual(self.data(), [])
        self.assertFalse([name for name in PAGES if (generated / name).exists()])
        self.assertEqual(self.answers(), before)  # the commands answer the same without them
        self.assertEqual(self.run_cli(graph_cli, "check")[1], "graph clean\n")
        mine.unlink()
        workspace.set_governance(self.root, "REF", "audience", "fusion")
        self.run_cli(graph_cli, "build")
        self.assertTrue(self.boards() and self.data())
        self.assertTrue(all((generated / name).is_file() for name in PAGES))

    def test_a_new_agents_workspace_starts_with_no_empty_folder_and_one_guide(self):
        root = Path(self.tmp.name).resolve() / "new/.specwright"
        workspace.init(root, "flat", "REF", "Refunds", governance={"audience": "agents"})
        self.assertEqual(list(root.rglob(".gitkeep")), [])
        manifest = workspace.load(root / "project.yaml")
        self.assertNotIn("tracker", manifest, "agents publishes nothing")
        self.assertFalse((root / ".metadata/READ-FIRST.md").exists())
        guide = (root / "GUIDE.md").read_text()
        self.assertIn("SESSION-n.md", guide)
        self.assertNotIn("INDEX.md", guide)
        self.assertIsNone(workspace.doc_index_plan(root))

    def test_a_switch_changes_the_guides_and_keeps_an_edited_one(self):
        first, guide = self.root / ".metadata/READ-FIRST.md", self.root / "GUIDE.md"
        before = first.read_text(), guide.read_text()
        workspace.set_governance(self.root, "REF", "audience", "agents")
        self.assertFalse(first.exists())
        self.assertNotIn("INDEX.md", guide.read_text())
        workspace.set_governance(self.root, "REF", "audience", "fusion")
        self.assertEqual((first.read_text(), guide.read_text()), before)
        first.write_text("Our own order\n")
        workspace.set_governance(self.root, "REF", "audience", "agents")
        self.assertEqual(first.read_text(), "Our own order\n")

    def test_the_readiness_check_refuses_the_same_and_leaves_no_file(self):
        from kitlib import review

        path = self.root / "work/general/FEAT-001/FEAT-001.feature.md"
        bad = "## Goal\n\nA <goal>.\n"
        workspace.set_governance(self.root, "REF", "audience", "agents")
        with self.assertRaisesRegex(review.ApprovalError, "placeholder"):
            review._write_dor(path, bad)
        self.assertFalse((path.parent / "review").exists())
        workspace.set_governance(self.root, "REF", "audience", "fusion")
        with self.assertRaisesRegex(review.ApprovalError, "placeholder"):
            review._write_dor(path, bad)
        self.assertTrue((path.parent / "review/dor.md").is_file())

    def change(self, text):
        """One change by a script, noted the way every script notes it."""
        from kitlib import history

        before = history.snapshot(self.root)
        put(self.root / "records/questions/Q-001.md", f"---\nid: Q-001\n---\n{text}\n")
        history.settle(self.root, before, "record", "asked")
        return sorted(p.name for p in self.root.rglob("*.history.jsonl"))

    def test_git_keeps_the_history_alone_only_while_it_records_the_spec(self):
        from kitlib import checkpoint

        workspace.set_governance(self.root, "REF", "audience", "agents")
        self.assertEqual(self.change("one"), [])
        self.assertFalse((self.root / ".gitattributes").exists())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(history_cli.main(["show", "Q-001", "--cwd", str(self.root)]), 0)
        self.assertRegex(out.getvalue(), r"git log --follow -p -- .*Q-001\.md")
        checkpoint.set_mode(self.root, "REF", "off")  # nothing commits: the log is all there is
        self.assertIn("Q-001.history.jsonl", self.change("two"))
        checkpoint.set_mode(self.root, "REF", "commit")
        log = self.root / "records/questions/Q-001.history.jsonl"
        kept = log.read_text()
        self.change("three")
        self.assertEqual(log.read_text(), kept)
        workspace.set_governance(self.root, "REF", "audience", "fusion")
        self.change("four")
        self.assertGreater(len(log.read_text()), len(kept))

    def test_a_spec_git_ignores_keeps_its_logs(self):
        from kitlib import history

        workspace.set_governance(self.root, "REF", "audience", "agents")
        self.assertFalse(history.kept(self.root, self.root))
        put(self.root.parent / ".gitignore", ".specwright/\n")
        self.assertTrue(history.kept(self.root, self.root))

    def test_no_script_writes_console_data(self):
        workspace.set_governance(self.root, "REF", "audience", "agents")
        code, out = self.run_cli(data_cli, "export", "features", "--as", "sw-start")
        self.assertEqual((code, self.data()), (0, []))
        self.assertIn("no console", out)
        self.assertEqual(self.run_cli(data_cli, "check"), (0, "data clean\n"))

    def test_a_program_keeps_the_data_while_one_project_is_fusion(self):
        root = Path(self.tmp.name).resolve() / "two/.specwright"
        for scope, name in (("API", "fusion"), ("WEB", "agents")):
            workspace.init(root, "program", scope, scope, governance={"audience": name})
        with contextlib.redirect_stdout(io.StringIO()):
            graph_cli.main(["build", "--cwd", str(root)])
        self.assertTrue((root / "projects/API/INDEX.md").is_file())
        self.assertFalse((root / "projects/WEB/INDEX.md").exists())
        self.assertTrue((root / "projects/WEB/.metadata/generated/data/graph.json").is_file())
        self.assertTrue((root / ".metadata/generated/INDEX.md").is_file())


prompts = _load("audience_prompts", "skills/sw-forge/scripts/task_prompts.py")
RULES = """## Acceptance criteria

### AC-001-1 — Full refund

- **Given** an order
- **When** it is returned
- **Then** BR-001 gives the share

### AC-001-2 — Refuse

- **Given** a late order
- **When** it is returned
- **Then** BR-002 refuses it

## Business rules

- BR-001: days 0-7 yield 100%.
  Example: 1,200,000 VND at day 9 yields 600,000 VND.
- BR-002: later days yield none.
- BR-003: one open request per order.
- ~~BR-004~~ withdrawn.
- Rounding is half up to 1 VND.

### Channels

| Channel | Refund to |
|---|---|
| card | the card |

## Non-functional

- NFR-REF-001: p95 below 2 seconds.
"""


class SessionRulesTests(unittest.TestCase):
    """A rule never leaves the prompt of an agent unseen (task_prompts.py)."""

    def test_agents_get_each_rule_whole_and_the_rules_nothing_names(self):
        unnamed = prompts._unnamed(RULES, ["AC-001-1", "AC-001-2"])
        self.assertEqual(
            [item.split()[1] for item in unnamed],
            ["BR-003:", "Rounding", "Channels", "NFR-REF-001:"],
        )
        criteria = "- **Then** BR-001 gives the share"
        text = "\n".join(prompts._rules(RULES, ["AC-001-1"], criteria, unnamed))
        for said in (
            "BR-001",
            "at day 9 yields 600,000",
            "BR-003",
            "half up",
            "| card | the card |",
        ):
            self.assertIn(said, text)
        self.assertNotIn("BR-002", text)  # the session that builds AC-001-2 carries it
        self.assertNotIn("BR-004", text)

    def test_fusion_copies_the_lines_that_name_an_id_as_before(self):
        text = prompts._rules(RULES, ["AC-001-1"], "BR-001 gives the share")
        self.assertEqual(text, ["- BR-001: days 0-7 yield 100%."])


if __name__ == "__main__":
    unittest.main()
