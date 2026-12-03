"""The two work layouts: layered (epic → story → tasks → plan) and compact (feature → plan).

A project switches between them by script. The switch moves files and respells paths; it never
edits content, so every approval, confirmation and plan link reads the same afterwards.
"""

import importlib.util
import io
import json
import shutil
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from kitlib import (
    chain,
    frontmatter,
    graph,
    graph_query,
    hashing,
    layout,
    miniyaml,
    paths,
    recordops,
    schema,
    workspace,
    writelog,
)
from tests import test_forge_scope as _forge
from tests.support import put
from tests.test_workflow import WorkflowTestCase

SKILLS = Path(__file__).resolve().parents[2] / "skills"
EPIC = (
    "---\nid: EPIC-001\ntype: epic\nscope: REF\ntitle: Refunds\nstatus: draft\n---\n\n"
    "## Outcome\n\nCustomers get money back.\n"
)
LAYERED_TASKS = "tasks/FEAT-001/FEAT-001.tasks.md"
COMPACT_TASKS = "features/FEAT-001/FEAT-001.tasks.md"


def _load(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class LayoutTestCase(WorkflowTestCase):
    signoff = "optional"
    approvers = ()
    tasks = _forge.ForgeScopeTests.tasks
    accepted = _forge.ForgeScopeTests.accepted
    plan = _forge.ForgeScopeTests.plan

    def setUp(self):
        super().setUp()
        self.epic = put(self.base / "epics/EPIC-001/EPIC-001--refunds.md", EPIC)
        self.draft.write_text(frontmatter.update(self.draft.read_text(), {"epic": ["EPIC-001"]}))

    def whole_chain(self):
        """A confirmed epic, an accepted story, confirmed tasks, a linked plan and prompts."""
        chain.confirm_epic(self.base, "EPIC-001")
        self.accepted()
        stamp = chain.story_stamp(
            self.base, "FEAT-001", frontmatter.parse(self.draft.read_text()).fm
        )
        self.draft.write_text(frontmatter.update(self.draft.read_text(), stamp))
        self.tasks()
        chain.confirm_tasks(self.base, "FEAT-001")
        self.plan()
        plan = self.base / "plans/FEAT-001/FEAT-001.plan.md"
        plan.write_text(
            plan.read_text() + "\nTasks: [TASK-001-1](../../tasks/FEAT-001/FEAT-001.tasks.md); "
            "order in `tasks/FEAT-001/prompts/_order.md`.\n"
        )
        chain.stamp_plan(self.base, "FEAT-001")
        put(self.base / "tasks/FEAT-001/prompts/_order.md", "1. TASK-001-1\n")
        put(self.base / "tasks/FEAT-001/prompts/TASK-001-1.md", "# TASK-001-1\n")

    def states(self):
        row = chain.feature_state(self.base, "FEAT-001")
        return {layer: row[layer]["state"] for layer in ("story", "tasks", "plan")}

    def tree(self):
        skip = (".metadata/generated", ".metadata/run", ".metadata/write-log.md")
        return {
            p.relative_to(self.base).as_posix(): p.read_bytes()
            for p in sorted(self.base.rglob("*"))
            if p.is_file()
            and p.name not in (".gitkeep", paths.VIEW_NAME)
            and not p.relative_to(self.base).as_posix().startswith(skip)
        }

    def to(self, target, apply=True):
        return layout.switch(self.root, "REF", target, apply)


class SettingTests(LayoutTestCase):
    def test_a_new_project_is_layered_unless_asked(self):
        self.assertEqual(paths.work_layout(self.base), "layered")
        self.assertEqual(miniyaml.loads(self.manifest.read_text())["layout"], "layered")

    def test_a_manifest_written_before_layouts_reads_as_layered(self):
        data = miniyaml.loads(self.manifest.read_text())
        del data["layout"]
        self.manifest.write_text(miniyaml.dumps(data))
        paths.forget_work_layout(self.base)
        self.assertEqual(paths.work_layout(self.base), schema.DEFAULT_LAYOUT)
        self.assertFalse(layout.chosen(self.base))

    def test_an_unknown_layout_reads_as_layered(self):
        self.manifest.write_text(self.manifest.read_text().replace("layered", "sideways"))
        paths.forget_work_layout(self.base)
        self.assertEqual(paths.work_layout(self.base), "layered")

    def test_a_compact_project_starts_without_epics_and_tasks_folders(self):
        repo = Path(self.tmp.name) / "small"
        created = workspace.init(repo, "flat", "APP", "Small app", layout="compact")
        base = repo / ".specwright"
        self.assertEqual(paths.work_layout(base), "compact")
        self.assertFalse((base / "epics").exists() or (base / "tasks").exists())
        self.assertTrue((base / "features").is_dir() and (base / "plans").is_dir())
        self.assertNotIn("tasks/.gitkeep", created)
        self.assertEqual(workspace.upgrade(base, "APP")[-1][:6], "graph:")

    def test_init_refuses_an_unknown_layout(self):
        with self.assertRaisesRegex(workspace.WorkspaceError, "layout must be one of"):
            workspace.init(Path(self.tmp.name) / "x", "flat", "APP", "App", layout="flat")

    def test_a_tasks_file_is_found_in_either_home(self):
        self.tasks()
        self.manifest.write_text(self.manifest.read_text().replace("layered", "compact"))
        paths.forget_work_layout(self.base)
        # compact by the manifest, yet the file still lies where layered keeps it
        self.assertEqual(paths.tasks_file(self.base, "FEAT-001"), self.base / LAYERED_TASKS)
        self.assertEqual(paths.tasks_ids(self.base), {"FEAT-001"})
        self.assertEqual(
            paths.tasks_file(self.base, "FEAT-002"),
            self.base / "features/FEAT-002/FEAT-002.tasks.md",
        )
        found = layout.conflicts(self.base)
        self.assertEqual([(c["kind"], c["by"]) for c in found], [("unfinished", "script")])


class HashTests(LayoutTestCase):
    def test_both_spellings_of_a_path_hash_alike(self):
        one = "See [TASK-001-1](../../tasks/FEAT-001/FEAT-001.tasks.md), tasks/FEAT-001/prompts/.\n"
        two = paths.respell(one, "compact")
        self.assertIn("features/FEAT-001/FEAT-001.tasks.md", two)
        self.assertIn("plans/FEAT-001/prompts/", two)
        self.assertEqual(hashing.body_hash(one), hashing.body_hash(two))
        self.assertEqual(paths.respell(two, "layered"), one)

    def test_other_paths_are_left_alone(self):
        text = "mytasks/FEAT-001/prompts and tasks/FEAT-001/notes.md and tasks/README.md\n"
        self.assertEqual(paths.respell(text, "compact"), text)

    def test_a_respell_can_be_limited_to_the_features_that_moved(self):
        text = "tasks/FEAT-001/FEAT-001.tasks.md tasks/FEAT-002/FEAT-002.tasks.md"
        self.assertEqual(
            paths.respell(text, "compact", {"FEAT-001"}, set()),
            "features/FEAT-001/FEAT-001.tasks.md tasks/FEAT-002/FEAT-002.tasks.md",
        )


class SwitchTests(LayoutTestCase):
    def test_a_dry_run_lists_the_switch_and_changes_nothing(self):
        self.whole_chain()
        before = self.tree()
        report = self.to("compact", apply=False)
        self.assertFalse(report["applied"])
        self.assertEqual(self.tree(), before)
        self.assertIn(f"{LAYERED_TASKS} -> {COMPACT_TASKS}", report["moves"])
        self.assertIn("plans/FEAT-001/FEAT-001.plan.md", report["relinked"])
        self.assertEqual(report["conflicts"], [])

    def test_compact_moves_tasks_and_prompts_and_nothing_goes_stale(self):
        self.whole_chain()
        before = self.states()
        self.assertEqual(before, {"story": "confirmed", "tasks": "confirmed", "plan": "present"})
        report = self.to("compact")
        self.assertTrue(report["applied"])
        self.assertEqual(paths.work_layout(self.base), "compact")
        self.assertTrue((self.base / COMPACT_TASKS).is_file())
        self.assertTrue((self.base / "plans/FEAT-001/prompts/TASK-001-1.md").is_file())
        self.assertFalse((self.base / "tasks").exists(), "an emptied tasks/ folder is removed")
        self.assertTrue(self.epic.is_file(), "an epic stays, as an optional group")
        self.assertEqual(report["folders"]["kept"], ["epics"])
        plan = (self.base / "plans/FEAT-001/FEAT-001.plan.md").read_text()
        self.assertIn("](../../features/FEAT-001/FEAT-001.tasks.md)", plan)
        self.assertIn("`plans/FEAT-001/prompts/_order.md`", plan)
        self.assertEqual(self.states(), before)
        self.assertEqual(report["conflicts"], [])
        self.assertTrue(report["followups"])
        store = graph_query.Store(self.root, "REF")
        self.assertEqual(store.freshness(), "fresh", "the graph and the views were rebuilt")
        self.assertIn("TASK-001-1", (self.base / "features/index.md").read_text())

    def test_a_round_trip_restores_every_file(self):
        self.whole_chain()
        graph.build(self.root, "REF")  # as every finished station leaves the project
        before = self.tree()
        self.to("compact")
        self.assertNotEqual(self.tree(), before)
        report = self.to("layered")
        self.assertEqual(self.tree(), before)
        self.assertEqual(report["conflicts"], [])
        self.assertTrue((self.base / "tasks").is_dir() and (self.base / "epics").is_dir())

    def test_switching_to_the_current_layout_is_a_no_op(self):
        self.whole_chain()
        before = self.tree()
        report = self.to("layered")
        self.assertEqual(report["moves"], [])
        self.assertEqual(report["manifest"], "unchanged")
        self.assertEqual(self.tree(), before)
        self.assertEqual(writelog.read(self.base / paths.WRITE_LOG), [])

    def test_a_different_file_in_the_way_is_never_overwritten(self):
        self.whole_chain()
        mine = put(
            self.base / COMPACT_TASKS, "---\nfeat: FEAT-001\n---\nA second, different list.\n"
        )
        report = self.to("compact")
        self.assertEqual(mine.read_text().splitlines()[-1], "A second, different list.")
        self.assertTrue((self.base / LAYERED_TASKS).is_file(), "the blocked file stays put")
        self.assertEqual(len(report["skipped"]), 1)
        kinds = [(c["kind"], c["item"], c["by"]) for c in report["conflicts"]]
        self.assertEqual(kinds, [("duplicate", "FEAT-001", "agent")])
        plan = (self.base / "plans/FEAT-001/FEAT-001.plan.md").read_text()
        self.assertIn("../../tasks/FEAT-001/FEAT-001.tasks.md", plan, "its links are kept too")
        # The agent keeps one of the two files; the same command then finishes the switch.
        mine.unlink()
        again = self.to("compact")
        self.assertEqual(again["conflicts"], [])
        self.assertTrue((self.base / COMPACT_TASKS).is_file())
        self.assertFalse((self.base / "tasks").exists())

    def test_prompts_move_together_or_not_at_all(self):
        self.whole_chain()
        put(self.base / "plans/FEAT-001/prompts/_order.md", "1. Something else\n")
        report = self.to("compact")
        left = sorted(p.name for p in (self.base / "tasks/FEAT-001/prompts").iterdir())
        self.assertEqual(left, ["TASK-001-1.md", "_order.md"], "no prompt was split off")
        self.assertEqual(len(report["skipped"]), 2)
        self.assertTrue((self.base / COMPACT_TASKS).is_file(), "the tasks file still moved")
        found = [(c["kind"], c["item"], c["by"]) for c in report["conflicts"]]
        self.assertEqual(found, [("duplicate", "FEAT-001", "agent")])
        self.assertIn("derived", report["conflicts"][0]["fix"])
        plan = (self.base / "plans/FEAT-001/FEAT-001.plan.md").read_text()
        self.assertIn("`tasks/FEAT-001/prompts/_order.md`", plan)
        self.assertEqual(paths.prompts_dir(self.base, "FEAT-001").parent.name, "FEAT-001")

    def test_an_identical_copy_in_the_way_is_dropped(self):
        self.whole_chain()
        put(self.base / COMPACT_TASKS, (self.base / LAYERED_TASKS).read_text())
        report = self.to("compact")
        self.assertEqual(report["duplicates_dropped"], [LAYERED_TASKS])
        self.assertEqual(report["conflicts"], [])
        self.assertFalse((self.base / LAYERED_TASKS).exists())

    def test_frozen_sources_and_generated_files_are_never_respelled(self):
        self.whole_chain()
        line = "Old path: tasks/FEAT-001/FEAT-001.tasks.md\n"
        source = put(self.base / "sources/SRC-0001--notes.md", line)
        self.to("compact")
        self.assertEqual(source.read_text(), line)

    def test_a_failed_switch_is_undone(self):
        self.whole_chain()
        before = self.tree()
        real = layout.fsio.atomic_write

        def fail_on_manifest(path, text, *args, **kwargs):
            if Path(path).name == "project.yaml":
                raise OSError("disk full")
            return real(path, text, *args, **kwargs)

        with (
            patch("kitlib.layout.fsio.atomic_write", side_effect=fail_on_manifest),
            self.assertRaises(OSError),
        ):
            self.to("compact")
        self.assertEqual(self.tree(), before)
        self.assertEqual(paths.work_layout(self.base), "layered")
        self.assertFalse((self.base / "plans/FEAT-001/prompts").exists())
        last = writelog.read(self.base / paths.WRITE_LOG)[-1]
        self.assertEqual(last.fields[0], "error")

    def test_an_unfinished_lifecycle_transition_blocks_the_switch(self):
        self.whole_chain()
        put(self.base / paths.LIFECYCLE_PENDING, "{}\n")
        with self.assertRaisesRegex(layout.LayoutError, "unfinished"):
            self.to("compact")
        self.assertEqual(paths.work_layout(self.base), "layered")

    def test_a_logged_file_that_moved_is_not_drift(self):
        self.whole_chain()
        log = self.base / paths.WRITE_LOG
        with writelog.operation(log, "sw-craft", "write-tasks", "REF:FEAT-001") as op:
            op.wrote(self.base / LAYERED_TASKS)
        self.assertEqual(writelog.drift(log), [])
        self.to("compact")
        self.assertEqual(writelog.drift(log), [])
        self.assertIn(COMPACT_TASKS, writelog.logged_files(log))
        self.assertNotIn(LAYERED_TASKS, writelog.logged_files(log))

    def test_the_command_line_runs_the_same_switch(self):
        self.whole_chain()
        out = io.StringIO()
        with redirect_stdout(out):
            code = workspace.main(["layout", "set", "compact", "--apply", "--cwd", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out.getvalue())["applied"])
        out = io.StringIO()
        with redirect_stdout(out):
            workspace.main(["layout", "get", "--cwd", str(self.root)])
        self.assertEqual(json.loads(out.getvalue())["layout"], "compact")


class CompactRulesTests(LayoutTestCase):
    def setUp(self):
        super().setUp()
        self.to("compact")

    def compact_tasks(self):
        # written after the switch, so the file starts in its compact home
        self.assertEqual(paths.tasks_file(self.base, "FEAT-001"), self.base / COMPACT_TASKS)
        text = _forge.ForgeScopeTests.tasks(self).read_text()
        shutil.rmtree(self.base / "tasks")  # the shared helper writes the layered path
        return put(self.base / COMPACT_TASKS, text)

    def test_no_epic_layer_holds_a_feature_back(self):
        self.assertEqual(chain.epic_state(self.base, "EPIC-001")["state"], "unconfirmed")
        self.assertEqual(chain.gate(self.base, "stories"), [])
        self.assertEqual(chain.gate(self.base, "tasks"), [])
        self.assertTrue(chain.gate(self.base, "plans"), "the feature itself is not accepted yet")

    def test_a_feature_is_gated_alone(self):
        self.accepted()
        self.compact_tasks()
        chain.confirm_tasks(self.base, "FEAT-001")
        put(
            self.base / "features/FEAT-002/FEAT-002.story.md",
            "---\nid: FEAT-002\ntype: feature\nscope: REF\nstatus: draft\nepic: EPIC-001\n---\n"
            "## Goal\nNot written yet.\n",
        )
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])
        self.assertTrue(chain.plan_gate(self.base, "FEAT-002"))

    def test_the_same_sibling_holds_a_layered_feature_back(self):
        self.accepted()
        self.compact_tasks()
        chain.confirm_tasks(self.base, "FEAT-001")
        put(
            self.base / "features/FEAT-002/FEAT-002.story.md",
            "---\nid: FEAT-002\ntype: feature\nscope: REF\nstatus: draft\nepic: EPIC-001\n---\n"
            "## Goal\nNot written yet.\n",
        )
        self.to("layered")
        self.assertTrue(any("FEAT-002" in p for p in chain.plan_gate(self.base, "FEAT-001")))

    def test_an_edited_group_epic_does_not_make_a_feature_stale(self):
        self.accepted()
        stamp = chain.story_stamp(
            self.base, "FEAT-001", frontmatter.parse(self.draft.read_text()).fm
        )
        self.draft.write_text(frontmatter.update(self.draft.read_text(), stamp))
        self.epic.write_text(self.epic.read_text() + "\nChanged.\n")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["story"]["state"], "confirmed")
        self.to("layered")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["story"]["state"], "stale-epic")

    def test_a_split_names_no_epic(self):
        ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-12-03")
        who = recordops.decision_fields(ctx, "", "", "", "", "")
        plan = recordops.accept_split(ctx, ["Payout", "Cancel"], [], [], "", who)
        recordops.execute(ctx, plan, "accept-split", ", ".join(plan.made))
        self.assertEqual(plan.made, ["FEAT-002", "FEAT-003", "DEC-001"])
        record = next((self.base / "records").glob("DEC-001--*.md"))
        fm = frontmatter.parse(record.read_text()).fm
        self.assertEqual((fm["epics"], fm["features"]), ([], ["REF:FEAT-002", "REF:FEAT-003"]))

    def test_a_layered_split_still_names_an_epic(self):
        self.to("layered")
        ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-12-03")
        who = recordops.decision_fields(ctx, "", "", "", "", "")
        with self.assertRaisesRegex(recordops.RecordError, "name the epic"):
            recordops.accept_split(ctx, ["Payout"], [], [], "", who)

    def test_the_foundation_gets_no_epic(self):
        ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-12-03")
        who = recordops.decision_fields(ctx, "", "", "", "", "")
        plan = recordops.accept_split(ctx, [], [], [], "", who, foundation=True)
        self.assertEqual(plan.made, ["FEAT-000", "DEC-001"])

    def test_one_accept_confirms_the_story_and_its_fresh_tasks(self):
        workspace.set_governance(self.root, "REF", "depth", "light")
        self.compact_tasks()
        review = _load(SKILLS / "sw-craft/scripts/review.py", "sw_review_compact")
        args = ["accept", "--draft", str(self.draft), "--scope-id", "REF"]
        out = io.StringIO()
        with redirect_stdout(out):
            code = review.main([*args, "--manifest", str(self.manifest), "--by", "both"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["tasks"], "confirmed")
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual((row["story"]["state"], row["tasks"]["state"]), ("confirmed", "confirmed"))
        self.assertEqual(row["tasks"]["by"], "both")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])

    def test_stale_tasks_refuse_the_accept_before_anything_is_written(self):
        workspace.set_governance(self.root, "REF", "depth", "light")
        self.compact_tasks()
        text = self.draft.read_text()
        self.draft.write_text(text.replace("\n---\n", "\n---\n\nA changed purpose.\n", 1))
        before = self.draft.read_text()
        review = _load(SKILLS / "sw-craft/scripts/review.py", "sw_review_compact_stale")
        args = ["accept", "--draft", str(self.draft), "--scope-id", "REF"]
        err = io.StringIO()
        with redirect_stderr(err):
            code = review.main([*args, "--manifest", str(self.manifest)])
        self.assertEqual(code, 2)
        self.assertIn("tasks are stale against the story", err.getvalue())
        self.assertEqual(self.draft.read_text(), before)

    def test_a_story_without_tasks_is_accepted_and_says_so(self):
        workspace.set_governance(self.root, "REF", "depth", "light")
        review = _load(SKILLS / "sw-craft/scripts/review.py", "sw_review_compact_none")
        args = ["accept", "--draft", str(self.draft), "--scope-id", "REF"]
        out = io.StringIO()
        with redirect_stdout(out):
            code = review.main([*args, "--manifest", str(self.manifest)])
        self.assertEqual((code, json.loads(out.getvalue())["tasks"]), (0, "missing"))
        self.assertTrue(chain.plan_gate(self.base, "FEAT-001"), "no plan before its tasks")

    def test_forge_reads_the_tasks_beside_the_story_and_writes_prompts_beside_the_plan(self):
        self.accepted()
        path = self.compact_tasks()
        path.write_text(path.read_text().replace("Status: not-started", "Status: planned"))
        chain.confirm_tasks(self.base, "FEAT-001")
        self.plan(tasks=["TASK-001-1", "TASK-001-2"])
        chain.stamp_plan(self.base, "FEAT-001")
        prompts = _load(SKILLS / "sw-forge/scripts/task_prompts.py", "sw_task_prompts_compact")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])
        written, problems = prompts.build(self.base, "REF", "FEAT-001", False)
        self.assertEqual(problems, [])
        home = self.base / "plans/FEAT-001/prompts"
        self.assertTrue(written and all(p.parent == home for p in written))
        self.assertTrue((home / "_order.md").is_file())
        self.assertFalse((self.base / "tasks").exists(), "nothing recreates the layered folder")
        # ... and the same prompts follow the project back to the layered layout
        self.to("layered")
        self.assertTrue((self.base / "tasks/FEAT-001/prompts/_order.md").is_file())
        # layered asks for the one confirmation compact never needed: the epic
        self.assertIn("EPIC-001: epic is unconfirmed", chain.plan_gate(self.base, "FEAT-001")[0])
        chain.confirm_epic(self.base, "EPIC-001")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])

    def test_the_tasks_file_beside_its_story_is_not_linted_as_a_record(self):
        self.compact_tasks()
        lint = _load(SKILLS / "_shared/scripts/sw_lint.py", "sw_lint_compact")
        seen = [doc.path for doc in lint.discover(self.base)]
        self.assertIn("features/FEAT-001/FEAT-001.story.md", seen)
        self.assertNotIn(COMPACT_TASKS, seen)


class ConflictAndAdviceTests(LayoutTestCase):
    def loose_story(self):
        self.draft.write_text(frontmatter.update(self.draft.read_text(), {"epic": None}))

    def test_layered_reports_a_feature_no_epic_groups(self):
        self.loose_story()
        found = layout.conflicts(self.base)
        self.assertEqual(
            [(c["kind"], c["item"], c["by"]) for c in found], [("no-epic", "FEAT-001", "agent")]
        )

    def test_compact_needs_no_epic(self):
        self.loose_story()
        report = self.to("compact")
        self.assertEqual(report["conflicts"], [])

    def test_a_dry_run_to_layered_names_what_the_agent_will_have_to_group(self):
        self.loose_story()
        self.to("compact")
        report = self.to("layered", apply=False)
        self.assertEqual([c["kind"] for c in report["conflicts"]], ["no-epic"])

    def test_the_chain_lists_features_no_epic_groups(self):
        self.loose_story()
        report = chain.status(self.base)
        self.assertEqual(report["layout"], "layered")
        self.assertEqual(list(report["features"]), ["FEAT-001"])
        self.assertEqual(report["epics"][0]["features"], {})

    def test_a_small_project_is_advised_compact_and_a_large_one_layered(self):
        found = layout.advice(self.root, "REF")
        self.assertEqual((found["current"], found["suggested"]), ("layered", "compact"))
        self.assertTrue(found["chosen"])
        put(
            self.base / "epics/EPIC-002/EPIC-002--payouts.md",
            EPIC.replace("EPIC-001", "EPIC-002"),
        )
        found = layout.advice(self.root, "REF")
        self.assertEqual(found["suggested"], "layered")
        self.assertIn("2 product epics", found["reasons"][0])

    def test_required_signoff_is_advised_layered(self):
        workspace.set_governance(self.root, "REF", "signoff", "required")
        self.assertEqual(layout.advice(self.root, "REF")["suggested"], "layered")

    def test_a_suggestion_is_made_from_the_size_of_the_idea_before_any_workspace(self):
        small = layout.suggest(outcomes=1, features=4, teams=1)
        self.assertEqual(small["suggested"], "compact")
        self.assertIn("second separate outcome", small["would_change_it"])
        for sizes in ({"outcomes": 2}, {"features": 13}, {"teams": 2}, {"signoff": "required"}):
            found = layout.suggest(**sizes)
            self.assertEqual(found["suggested"], "layered", sizes)
            self.assertEqual(len(found["reasons"]), 1)
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as empty, redirect_stdout(out):
            code = workspace.main(
                ["layout", "suggest", "--outcomes", "3", "--features", "9", "--cwd", empty]
            )
        self.assertEqual((code, json.loads(out.getvalue())["suggested"]), (0, "layered"))
        with self.assertRaisesRegex(layout.LayoutError, "negative"):
            layout.suggest(features=-1)

    def test_an_empty_project_gets_no_switch_advice(self):
        repo = Path(self.tmp.name) / "empty"
        workspace.init(repo, "flat", "APP", "App", layout="compact")
        found = layout.advice(repo / ".specwright", "APP")
        self.assertEqual((found["current"], found["suggested"]), ("compact", "compact"))


class StartReportTests(LayoutTestCase):
    def test_start_reports_the_layout_and_asks_for_it_on_a_first_run(self):
        start = _load(SKILLS / "sw-start/scripts/start.py", "sw_start_layout")
        state = start.report(self.root.parent)["scopes_state"][0]["work_layout"]
        self.assertEqual((state["layout"], state["suggested"]), ("layered", "compact"))
        self.assertIn("layout set", state["switch"])
        elsewhere = tempfile.TemporaryDirectory()
        self.addCleanup(elsewhere.cleanup)
        fresh = start.report(Path(elsewhere.name))
        asked = [q for q in fresh["intake"] if "broken down" in q["q"]]
        self.assertEqual(len(asked), 1)
        self.assertIs(fresh["intake"][0], asked[0], "the layout is asked before any material")
        self.assertIn("Never the structure of a source", asked[0]["basis"])
        self.assertIn("(suggested)", asked[0]["suggest"])
        self.assertIn("layout suggest", asked[0]["suggest"])
        self.assertEqual(sorted(asked[0]["then"]), ["compact", "layered"])
        self.assertIn(
            "never ask the user to name or confirm an epic", asked[0]["then"]["compact"][0]
        )
        far = next(q for q in fresh["intake"] if "How far" in q["q"])
        self.assertIn("accepted features (review)", far["by_layout"]["compact"]["options"])
        depth = next(q for q in fresh["intake"] if "How heavy" in q["q"])
        self.assertNotIn("money", " ".join(depth["options"]), "no fixed list of project kinds")
        self.assertIn("the idea itself", depth["recommend_from"])
        repo = next(q for q in fresh["intake"] if "history of the spec" in q["q"])
        self.assertTrue(repo["default"].startswith("with the code"))
        self.assertEqual(start.report(self.root.parent)["spec_repo"]["mode"], "shared")
        self.assertTrue(asked[0]["default"].startswith("compact"))
        self.assertEqual(len(asked[0]["options"]), len(schema.LAYOUTS))
