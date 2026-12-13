"""sw-proof: manual test cases held to the accepted feature, handed off as CSV or JSON."""

import csv
import importlib.util
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import dataformat, live, proof
from tests import test_lifecycle
from tests.test_workflow import WorkflowTestCase

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "proof_cli", ROOT / "skills/sw-proof/scripts/proof.py"
)
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)


def step(action, data="", expected=""):
    return {"action": action, "data": data, "expected": expected}


def case(n, traces, kind, title, expected, priority="medium", steps=None):
    return {
        "id": f"TC-001-{n:02d}",
        "title": title,
        "traces": traces,
        "priority": priority,
        "type": kind,
        "preconditions": ["Order ORD-1001 for 1,200,000 VND was delivered 5 days ago"],
        "steps": steps
        or [step("Open order ORD-1001", "ORD-1001"), step("Submit a refund request", "", expected)],
        "postconditions": [],
    }


GOOD = [
    case(
        1,
        ["AC-001-1"],
        "positive",
        "Accept a refund request on day 5",
        'A request for 1,200,000 VND shows with status "Pending approval"',
        "high",
    ),
    case(
        2,
        ["AC-001-2"],
        "negative",
        "Refuse a refund request on day 15",
        'The message "The 14-day refund window for this order has ended." is shown',
        "high",
    ),
    case(
        3,
        ["BR-001"],
        "boundary",
        "Refund share on day 8 is 50%",
        "The refund amount shows 600,000 VND",
    ),
    case(
        4,
        ["AC-001-1"],
        "ui",
        "Show the empty state with no delivered order",
        "The empty state shows and no request button",
        "low",
    ),
]
SET_ASIDE = [{"ref": "NFR-REF-001", "reason": "p95 at 200 users needs a load tool"}]


class ProofTests(WorkflowTestCase):
    approve = test_lifecycle.LifecycleTests.approve

    def setUp(self):
        super().setUp()
        self.approve()

    def write(self, cases, not_covered=SET_ASIDE):
        data = {
            "feature": "FEAT-001",
            "scope": "REF",
            "feature_hash": "",
            "cases": cases,
            "not_covered": not_covered,
        }
        proof.save(self.base, "FEAT-001", data)
        proof.stamp(self.base, "FEAT-001")

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main([*argv, "--cwd", str(self.root)])
        text = out.getvalue()
        return code, (json.loads(text) if text.strip() else None), err.getvalue()

    def test_the_basis_is_the_feature(self):
        need = proof.basis(self.base, "FEAT-001")
        self.assertEqual(sorted(need["criteria"]), ["AC-001-1", "AC-001-2"])
        self.assertTrue(need["rules"]["BR-001"]["numbers"])
        self.assertEqual(need["nfrs"], ["NFR-REF-001"])
        self.assertEqual(len(need["edge_cases"]), 1)
        self.assertIn("loading", need["ui"])

    def test_complete_cases_pass_and_cover_every_criterion(self):
        self.write(GOOD)
        report = proof.findings(self.base, "FEAT-001")
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["criteria"], {"covered": 2, "total": 2})

    def test_each_gap_is_named(self):
        cases = [dict(c) for c in GOOD]
        cases = [c for c in cases if c["traces"] != ["AC-001-2"]]  # AC-001-2 uncovered
        cases[1] = {**cases[1], "type": "positive"}  # BR-001 has numbers, no boundary case
        self.write(cases, not_covered=[])
        found = proof.findings(self.base, "FEAT-001")["findings"]
        self.assertIn("AC-001-2: no case covers this criterion", found)
        self.assertIn("BR-001 has numbers: add a boundary case (each edge and just past it)", found)
        self.assertIn(
            "NFR-REF-001: cover it by hand, or list it in not_covered with a reason", found
        )
        self.assertIn(
            "FEAT-001: the feature lists edge cases and errors; add negative cases", found
        )

    def test_wording_is_short_and_observable(self):
        bad = [
            case(
                1, ["AC-001-1"], "positive", "Verify that the refund works correctly.", "It works"
            ),
            case(
                1,
                ["AC-999-9"],
                "odd",
                "x" * 90,
                "ok",
                priority="urgent",
                steps=[step("Open the order; then submit it", "", "Shown")],
            ),
        ]
        self.write(bad + GOOD[1:])
        found = "\n".join(proof.findings(self.base, "FEAT-001")["findings"])
        for text in (
            "title ends with a full stop",
            "title says 'works'",
            "expected says 'works'",
            "id used twice",
            "title is 90 characters",
            "type must be one of",
            "priority must be one of",
            "traces AC-999-9, which the feature does not hold",
            "one action per step",
        ):
            self.assertIn(text, found)

    def test_a_changed_feature_makes_the_cases_stale(self):
        self.write(GOOD)
        self.assertFalse(proof.stale(self.base, "FEAT-001"))
        self.draft.write_text(self.draft.read_text().replace("5 days ago", "6 days ago"))
        self.assertTrue(proof.stale(self.base, "FEAT-001"))
        self.assertIn(
            "FEAT-001: the feature changed after these cases were written; update them",
            proof.findings(self.base, "FEAT-001")["findings"],
        )

    def test_render_needs_a_locked_format_and_writes_one_row_per_step(self):
        self.write(GOOD)
        code, _, err = self.run_cli("render", "--feat", "FEAT-001")
        self.assertEqual(code, 2)
        self.assertIn("format set csv|json", err)
        self.assertEqual(self.run_cli("format", "set", "csv")[1]["format"], "csv")
        self.assertIn("proof:\n  format: csv", (self.root / "project.yaml").read_text())
        code, out, _ = self.run_cli("render", "--feat", "FEAT-001")
        self.assertEqual(code, 0)
        path = self.base / out["written"][0]
        rows = list(csv.reader(path.read_text().splitlines()))
        self.assertEqual(rows[0], list(proof.CSV_COLUMNS))
        self.assertEqual(len(rows), 1 + sum(len(c["steps"]) for c in GOOD))
        self.assertEqual(rows[1][0], "TC-001-01")
        self.assertEqual(rows[2][0], "", "a case's own fields stay on its first row")
        self.assertEqual(rows[2][7:9], ["2", "Submit a refund request"])

    def test_render_refuses_cases_with_findings(self):
        self.write(GOOD[:1])
        self.run_cli("format", "set", "json")
        code, _, err = self.run_cli("render", "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertIn("proof.py check", err)

    def test_scope_covers_only_accepted_features_unless_asked(self):
        code, out, _ = self.run_cli("scope", "--feat", "FEAT-001")
        self.assertTrue(out["items"][0]["ready"])
        # Editing the feature after the accept makes the accept stale: not accepted any more.
        self.draft.write_text(self.draft.read_text().replace("5 days ago", "6 days ago"))
        code, out, _ = self.run_cli("scope", "--feat", "FEAT-001")
        self.assertEqual(out["items"][0]["why"], "the feature is not accepted")
        code, out, _ = self.run_cli("scope", "--feat", "FEAT-001", "--draft")
        self.assertTrue(out["items"][0]["ready"])

    def test_the_console_data_carries_cases_and_coverage(self):
        self.write(GOOD)
        self.assertEqual(live.refresh(self.root, "REF"), [])
        data = json.loads((dataformat.data_dir(self.root, "REF") / "proofs.json").read_text())
        self.assertEqual(len(data["rows"]), 4)
        self.assertEqual(data["rows"][0]["id"], "REF:TC-001-01")
        cover = data["coverage"][0]
        self.assertEqual((cover["cases"], cover["criteriaCovered"], cover["stale"]), (4, 2, False))
        self.assertEqual(cover["uncovered"], [], "a set-aside NFR is not a gap")
