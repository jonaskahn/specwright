"""Batch intake: preflight, token-budget plan, import, understanding, learned rules, map."""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from kitlib import material, workspace

ROOT = Path(__file__).resolve().parents[2]
CRAFT = ROOT / "skills" / "sw-craft" / "scripts"
SHARED = ROOT / "skills" / "_shared" / "scripts"
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
    "0000000c4944415478da63f8ffff3f0005fe02fea7d6a4d60000000049454e44ae426082"
)


class IntakeTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.base = self.tmp / "repo" / ".specwright"
        workspace.init(self.base, "flat", "REF", "Refunds")
        self.corpus = self.tmp / "corpus"
        self.write("README.md", "# Refund portal\n\nWhat each folder holds.\n")
        for i in (1, 2, 3):
            self.write(f"policies/refund-policy-{i}.md", f"# Policy {i}\n\n" + "Refunds. " * 40)
            self.write(f"meetings/minutes-0{i}.md", f"# Meeting {i}\n\n" + "We talked. " * 40)
        (self.corpus / "screens").mkdir()
        (self.corpus / "screens" / "form.png").write_bytes(PNG)
        self.write("old/brief.doc", "legacy")

    def write(self, rel, text):
        path = self.corpus / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def run_batch(self, n, choose, **extra):
        """Import batch n, fill its template with `choose(read_path)` → (category, topic)."""
        material.import_batch(self.base, n, CRAFT, SHARED)
        filled = material.template(self.base, n)
        for item in filled["files"]:
            item["category"], item["topic"] = choose(item["read"])
            item["summary"] = "s"
        filled.update(extra)
        return material.record(self.base, filled)


def by_folder(read):
    if "polic" in read:
        return "rules", "refunds"
    if "minutes" in read or "meeting" in read:
        return "meeting-notes", "refunds"
    if "readme" in read.lower():
        return "index", "refunds"
    return "mockup", "refunds"


class PreflightTests(IntakeTestCase):
    def test_routes_duplicates_and_holds(self):
        self.write("policies/copy.md", (self.corpus / "policies/refund-policy-1.md").read_text())
        out = material.preflight(self.base, [self.corpus])
        rows = {Path(r["label"]).name: r for r in out["rows"]}
        self.assertEqual(rows["form.png"]["route"], "asset")
        self.assertEqual(rows["refund-policy-1.md"]["route"], "source")
        self.assertEqual(rows["brief.doc"]["route"], "hold")
        self.assertIn("legacy Word", rows["brief.doc"]["why"])
        self.assertEqual(out["by_state"]["duplicate"], 1)
        self.assertFalse((self.base / material.PROFILE).exists(), "preflight writes nothing")


class PlanTests(IntakeTestCase):
    def test_maps_first_then_a_sample_then_the_rest_under_the_budget(self):
        out = material.plan(self.base, [self.corpus], budget=2_000)
        phases = [b["phase"] for b in out["added"]]
        self.assertEqual(phases[0], "map")
        self.assertIn("sample", phases)
        self.assertEqual(phases[-1], "bulk")
        batches = material.load_plan(self.base)["batches"]
        self.assertTrue(all(b["tokens"] <= 2_000 or b["large"] for b in batches))
        self.assertEqual(
            out["held"], [{"file": "corpus/old/brief.doc", "why": out["held"][0]["why"]}]
        )
        with self.assertRaises(material.MaterialError):
            material.plan(self.base, [self.corpus], budget=500)

    def test_a_later_plan_adds_only_new_and_changed_files(self):
        material.plan(self.base, [self.corpus], budget=2_000)
        for n in [b["n"] for b in material.load_plan(self.base)["batches"]]:
            self.run_batch(n, by_folder)
        self.write("policies/refund-policy-4.md", "# Policy 4\n\nNew. " * 20)
        changed = self.write("policies/refund-policy-1.md", "# Policy 1 changed\n\nNow 30 days.")
        future = time.time() + 5
        os.utime(changed, (future, future))
        out = material.plan(self.base, [self.corpus], budget=2_000)
        self.assertEqual(sum(b["files"] for b in out["added"]), 2)
        profile = material.load(self.base)
        versions = [f for f in profile["files"].values() if f.get("previous")]
        self.assertEqual(len(versions), 1)


class LearningTests(IntakeTestCase):
    def setUp(self):
        super().setUp()
        material.plan(self.base, [self.corpus], budget=2_000)
        self.batches = [b["n"] for b in material.load_plan(self.base)["batches"]]

    def test_a_new_category_waits_for_the_owner(self):
        first = self.batches[0]
        material.import_batch(self.base, first, CRAFT, SHARED)
        filled = material.template(self.base, first)
        for item in filled["files"]:
            item.update(category="portal-guide", topic="refunds")
        filled["categories"] = [
            {"name": "portal-guide", "meaning": "how the portal is used", "near": ["index"]}
        ]
        out = material.record(self.base, filled)
        self.assertEqual(out["decide"][0]["name"], "portal-guide")
        self.assertTrue(out["held_for_your_decision"])
        self.assertEqual(material.batch_of(self.base, first)["status"], "understood")
        merged = material.decide(self.base, "merge", "portal-guide", into="index")
        self.assertEqual(merged["released"], out["held_for_your_decision"])
        self.assertEqual(merged["pending"], [])
        self.assertEqual(material.batch_of(self.base, first)["status"], "done")
        profile = material.load(self.base)
        self.assertNotIn("portal-guide", profile["categories"])
        self.assertIn("portal-guide", profile["categories"]["index"]["absorbed"])
        with self.assertRaisesRegex(material.MaterialError, "recorded already"):
            material.record(self.base, filled)

    def test_an_unknown_category_is_refused(self):
        material.import_batch(self.base, self.batches[0], CRAFT, SHARED)
        filled = material.template(self.base, self.batches[0])
        filled["files"][0]["category"] = "nonsense"
        with self.assertRaisesRegex(material.MaterialError, "unknown category"):
            material.record(self.base, filled)

    def test_rules_learn_and_filing_mode_files_the_confident_files(self):
        for n in self.batches:
            self.run_batch(n, by_folder)
        profile = material.load(self.base)
        guess = material.predict(profile, "corpus/policies/refund-policy-9.md")
        self.assertEqual(guess["category"], "rules")
        self.assertGreaterEqual(guess["confidence"], 0.5)
        # More of the same: predictions hold, little is new, so the kit starts filing.
        for i in range(4, 12):
            self.write(f"policies/refund-policy-{i}.md", f"# Policy {i}\n\n" + "Refunds. " * 40)
            self.write(f"meetings/minutes-{i:02}.md", f"# Meeting {i}\n\n" + "Talk. " * 40)
        material.plan(self.base, [self.corpus], budget=2_000)
        modes = []
        for b in material.load_plan(self.base)["batches"]:
            if b["status"] == "planned":
                modes.append(self.run_batch(b["n"], by_folder)["mode"])
        self.assertIn("filing", modes)
        self.write("policies/refund-policy-99.md", "# Policy 99\n\n" + "Refunds. " * 40)
        material.plan(self.base, [self.corpus], budget=2_000)
        last = material.load_plan(self.base)["batches"][-1]["n"]
        material.import_batch(self.base, last, CRAFT, SHARED)
        self.assertEqual(material.template(self.base, last)["files"], [], "rules file it")
        out = material.record(self.base, {"batch": last, "files": []})
        self.assertEqual(len(out["filed_by_rule"]), 1)

    def test_the_map_shows_the_picture(self):
        for n in self.batches:
            self.run_batch(
                n,
                by_folder,
                topics=[{"slug": "refunds", "title": "Refunds", "summary": "Money back"}],
                glossary=[{"term": "refund window", "meaning": "days to ask", "ambiguous": True}],
                conflicts=[
                    {
                        "topic": "refunds",
                        "claim": "14 or 30 days",
                        "a": "SRC-0002:L3",
                        "b": "SRC-0003:L3",
                    }
                ],
                gaps=[{"topic": "refunds", "missing": "no success measure"}],
            )
        text = (self.base / material.MAP).read_text()
        for heading in (
            "## Categories",
            "### Refunds (`refunds`)",
            "## Topic × category",
            "## Glossary",
            "## Conflict hints",
            "## Gaps",
            "## Learning",
            "## Batches",
            "## Held",
        ):
            self.assertIn(heading, text)
        self.assertIn("legacy Word", text)
        self.assertEqual(json.loads(json.dumps(material.status(self.base)))["next"], None)
