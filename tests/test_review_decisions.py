import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_review_packets import PAIRS, snapshot
from preview_review_decisions import INSTANCES, QUESTIONS, preview
from prepare_catalog_release import update_metadata


class DecisionPreviewTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        self.manifest = yaml.safe_load((ROOT / "review/example-review-manifest.yaml").read_bytes())
        self.export = json.loads((ROOT / "review/example-review-decisions.json").read_bytes())
        snapshot(ROOT, self.repo, self.manifest["source_sha"])
        self.git("init", "-q")
        self.pin()
        self.question, self.instance = self.export["decisions"]

    def git(self, *args, data=None):
        return subprocess.run(["git", *args], cwd=self.repo, input=data,
                              capture_output=True, check=True).stdout

    def pin(self):
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "Fixture evidence")
        sha = self.git("rev-parse", "HEAD").decode().strip()
        self.export["source_sha"] = self.manifest["source_sha"] = sha

    def preview(self):
        return preview(self.repo, yaml.safe_dump(self.manifest).encode(),
                       json.dumps(self.export).encode()).encode()

    def records(self, path, collection):
        rows = yaml.safe_load((self.repo / path).read_bytes())[collection]
        return {row["id"]: row for row in rows}

    def test_mixed_decisions_apply_exact_diff_only_after_preview(self):
        # One disposable fixture covers newly approved, previously approved,
        # withheld, rejected, deferred, excluded, and disputed records.
        path = self.repo / QUESTIONS
        text = path.read_text()
        path.write_text(text.replace("review_status: pending", "review_status: approved", 1))
        self.pin()
        self.question["decision"] = "reviewed"
        self.instance["decision"] = "rejected"
        self.export["decisions"].append({
            **self.instance, "record_id": "SQI-0001", "decision": "deferred",
        })
        self.export["decisions"].append({
            **self.instance, "record_id": "SQI-0002", "decision": "approved",
        })
        self.manifest["scope"]["include"].append({"id": "SQI-0002", "rationale": "Fixture approval"})
        self.export["scope_ids"] = sorted([*self.export["scope_ids"], "SQI-0002"])
        questions_before = self.records(QUESTIONS, "questions")
        instances_before = self.records(INSTANCES, "instances")
        pairs_before = yaml.safe_load((self.repo / PAIRS).read_bytes())
        patch = self.preview()
        self.assertEqual(patch, self.preview())
        self.assertEqual(self.git("status", "--porcelain"), b"")
        self.git("apply", "--check", "-", data=patch)
        self.git("apply", "-", data=patch)
        self.assertEqual(self.git("diff", "--name-only").decode().splitlines(),
                         [INSTANCES, QUESTIONS, PAIRS])
        audit = self.repo / "review/decisions/existing-catalog-inspection.md"
        self.assertIn('"recorded-overlap"', audit.read_text())
        self.assertIn('"manifest_sha256"', audit.read_text())
        self.assertIn('"no_decision_submitted": [\n    "SQ-0001"', audit.read_text())
        questions_before["SQ-0127"].update(
            review_status="reviewed",
            review_note="Human decision and rationale recorded in review/decisions/existing-catalog-inspection.md.",
        )
        instances_before["SQI-0132"]["review_status"] = "rejected"
        instances_before["SQI-0002"]["review_status"] = "approved"
        instances_before["SQI-0001"]["review_status"] = "deferred"
        update_metadata(self.repo / "catalog", "0.4.0", "approved-subset")
        self.assertEqual(questions_before["SQ-0001"]["review_status"], "approved")
        self.assertEqual(questions_before["SQ-0002"]["review_status"], "pending")
        self.assertEqual(questions_before, self.records(QUESTIONS, "questions"))
        self.assertEqual(instances_before, self.records(INSTANCES, "instances"))
        pairs = yaml.safe_load((self.repo / PAIRS).read_bytes())
        selected = next(row for row in pairs["assessments"] if row["human_decision"])
        human = selected.pop("human_decision")
        selected["human_decision"] = None
        self.assertEqual(human["relation"], "disputed")
        self.assertEqual(human["subject_id"], "SQ-0127")
        self.assertEqual(pairs_before, pairs)

    def test_deferral_persists_with_prior_status_in_the_audit(self):
        patch = self.preview()
        self.assertIn(b"+  review_status: reviewed", patch)
        self.assertIn(b"+  review_status: deferred", patch)
        self.assertIn(b'"status_before": "pending"', patch)

    def test_approval_does_not_propagate_to_child(self):
        self.question["decision"] = "approved"
        self.export["decisions"] = [self.question]
        patch = self.preview()
        self.assertIn(b"+  review_status: approved", patch)
        self.assertNotIn(b"diff --git a/catalog/instances.yaml", patch)

    def test_invalid_and_out_of_scope_decisions(self):
        cases = (
            ("reviewer", "Unassigned reviewer", "not assigned"),
            ("record_id", "SQ-0002", "out-of-scope"),
            ("evidence", "  ", "incomplete"),
            ("decision", "invalid", "invalid"),
            ("date", "2026-02-30", "invalid"),
            ("supersedes", "SQ-0128", "additionalProperties"),
            ("equivalence", self.question["equivalence"] * 2, "conflicting"),
        )
        for field, value, message in cases:
            with self.subTest(field=field):
                self.export["decisions"][0] = {**self.question, field: value}
                with self.assertRaisesRegex(ValueError, message):
                    self.preview()
        self.export["decisions"][0] = self.question
        self.export["scope_ids"].remove("SQ-0001")
        with self.assertRaisesRegex(ValueError, "scope differs"):
            self.preview()
        self.assertEqual(self.git("status", "--porcelain"), b"")

    def test_excluded_pair_cannot_be_adjudicated(self):
        self.manifest["scope"]["exclude"].append({"id": "SQ-0128", "rationale": "Excluded"})
        with self.assertRaisesRegex(ValueError, "excluded or absent"):
            self.preview()

    def test_withheld_evidence_cannot_support_a_decision(self):
        path = self.repo / "benchmarks/datasets.yaml"
        datasets = yaml.safe_load(path.read_bytes())
        datasets["datasets"][0]["distribution"] = "restricted"
        path.write_text(yaml.safe_dump(datasets))
        self.pin()
        self.export["decisions"].append({
            **self.instance, "record_id": "SQI-0001", "decision": "approved",
        })
        with self.assertRaisesRegex(ValueError, "Evidence is withheld"):
            self.preview()

    def test_stale_evidence(self):
        path = self.repo / QUESTIONS
        path.write_bytes(path.read_bytes() + b"\n")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "Change catalog")
        with self.assertRaisesRegex(ValueError, "stale.*supersession.*catalog/questions.yaml"):
            self.preview()

    def test_existing_approval_is_preserved_or_requires_manual_adjudication(self):
        path = self.repo / QUESTIONS
        path.write_text(path.read_text().replace("review_status: pending", "review_status: approved"))
        self.pin()
        with self.assertRaisesRegex(ValueError, "Prior approval"):
            self.preview()
        for status in ("pending", "deferred", "rejected"):
            self.question["decision"] = status
            with self.assertRaisesRegex(ValueError, "Prior approval"):
                self.preview()
        self.question["decision"] = "approved"
        self.assertNotIn(b"diff --git a/catalog/questions.yaml", self.preview())


if __name__ == "__main__":
    unittest.main()
