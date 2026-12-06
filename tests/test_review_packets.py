from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from generate_review_packets import build_review, filter_queue, json_text, load_yaml, markdown, snapshot


class ReviewPacketsTest(unittest.TestCase):
    def setUp(self):
        self.manifest = load_yaml(ROOT / "review/example-review-manifest.yaml")
        self.manifest["source_sha"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()

    def make_repo(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        repo = Path(directory.name)
        snapshot(ROOT, repo, self.manifest["source_sha"])
        self.git(repo, "init", "-q")
        self.manifest["source_sha"] = self.commit(repo)
        return repo

    @staticmethod
    def git(repo, *args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    def commit(self, repo):
        self.git(repo, "add", "-A")
        self.git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "Fixture snapshot")
        return self.git(repo, "rev-parse", "HEAD")

    def test_existing_queue_filters_and_packet_provenance(self):
        review = build_review(ROOT, self.manifest)
        queue = {row["id"]: row for row in review["queue"]}
        self.assertEqual(set(queue), {"SQ-0001", "SQI-0001", "SQ-0127", "SQI-0132"})
        packets = review["packets"]
        executed = packets["SQI-0001"]["catalog_records"]["instances"][0]["execution"]
        self.assertEqual(executed["status"], "verified-pass")
        self.assertIn(self.manifest["source_sha"], executed["runner_source"])
        self.assertNotIn("refs/heads", executed["runner_source"])
        planned = packets["SQ-0127"]["catalog_records"]
        self.assertEqual(planned["instances"][0]["execution"], {"status": "planned"})
        self.assertTrue(any(row["question"]["id"] == "SQ-0128" for row in planned["related_questions"]))
        self.assertNotIn("SQ-0002", packets)
        filtered = filter_queue(review, SimpleNamespace(
            kind="SQI", objective="forecasting", domain="productivity", review_status="pending"
        ))
        self.assertEqual(list(filtered["packets"]), ["SQI-0132"])
        self.assertIn("| SQI-0132 | forecasting | productivity | pending | planned |", markdown(filtered))

    def test_deterministic_and_prior_decision_is_metadata(self):
        self.manifest["prior_decisions"].append({
            "id": "SQ-0001", "reviewer": "Earlier reviewer", "decision": "deferred", "rationale": "Await review",
        })
        first = build_review(ROOT, self.manifest)
        reordered = deepcopy(self.manifest)
        reordered["scope"]["include"].reverse()
        self.assertEqual(json_text(first), json_text(build_review(ROOT, reordered)))
        packet = first["packets"]["SQ-0001"]
        self.assertEqual(packet["prior_decision"]["decision"], "deferred")
        self.assertEqual(packet["catalog_records"]["question"]["review_status"], "pending")

    def test_invalid_scope_and_source(self):
        baseline = self.manifest
        cases = (
            ("scope", {"include": [], "exclude": []}, "invalid manifest"),
            ("scope", {"include": [{"id": "SQ-9999", "rationale": "unknown"}], "exclude": []}, "Unknown scope"),
            ("scope", {"include": baseline["scope"]["include"] * 2, "exclude": []}, "Duplicate ID"),
            ("scope", {"include": baseline["scope"]["include"],
                       "exclude": baseline["scope"]["include"]}, "both included and excluded"),
            ("catalog_version", "old", "does not match"),
            ("source_sha", "main", "invalid manifest"),
            ("source_sha", "0" * 40, "available locally"),
            ("prior_decisions", [{"id": "SQ-0002", "decision": "deferred",
                                  "reviewer": "Reviewer", "rationale": "outside scope"}], "outside included scope"),
        )
        for key, value, message in cases:
            with self.subTest(key=key, message=message), self.assertRaisesRegex(ValueError, message):
                build_review(ROOT, {**baseline, key: value})

    def test_excluded_instance_and_related_question_are_omitted(self):
        self.manifest["scope"]["include"] = [{"id": "SQ-0127", "rationale": "Forecast review"}]
        self.manifest["scope"]["exclude"] = [
            {"id": "SQI-0132", "rationale": "Instance deferred"},
            {"id": "SQ-0128", "rationale": "Related question deferred"},
        ]
        review = build_review(ROOT, self.manifest)
        records = review["packets"]["SQ-0127"]["catalog_records"]
        self.assertEqual(records["instances"], [])
        self.assertFalse(any(row["question"]["id"] == "SQ-0128" for row in records["related_questions"]))

    def test_snapshot_is_pinned_when_source_drifts(self):
        repo = self.make_repo()
        (repo / "README.md").write_text("Unrelated work")
        self.commit(repo)
        initial = build_review(repo, self.manifest)
        self.assertEqual(initial["revision"]["status"], "different-commit-same-evidence")
        path = repo / "catalog/questions.yaml"
        path.write_text(path.read_text().replace("maximum observed", "changed maximum", 1))
        self.assertEqual(initial, build_review(repo, self.manifest))
        self.commit(repo)
        drifted = build_review(repo, self.manifest)
        self.assertEqual(drifted["revision"]["status"], "evidence-drift")
        self.assertIn({"code": "evidence-drift"}, drifted["advisory_findings"])
        self.assertEqual(initial["packets"], drifted["packets"])

    def test_reports_missing_and_unverified_execution(self):
        repo = self.make_repo()
        results = repo / "benchmarks/results.json"
        entries = json.loads(results.read_text())
        next(row for row in entries if row["instance_id"] == "SQI-0001")["actual"] = 999
        results.write_text(json.dumps(entries))
        self.manifest["source_sha"] = self.commit(repo)
        review = build_review(repo, self.manifest)
        record = review["packets"]["SQI-0001"]["catalog_records"]["instances"][0]
        self.assertEqual(record["execution"], {"status": "unverified"})
        results.unlink()
        self.manifest["source_sha"] = self.commit(repo)
        review = build_review(repo, self.manifest)
        record = review["packets"]["SQI-0001"]["catalog_records"]["instances"][0]
        self.assertEqual(record["execution"], {"status": "missing"})

    def test_restricted_and_unknown_dataset_refs_are_redacted(self):
        repo = self.make_repo()
        self.manifest["scope"]["include"][1]["rationale"] = "SECRET"
        self.manifest["prior_decisions"] = [
            {"id": "SQI-0001", "reviewer": "Earlier Reviewer", "decision": "deferred", "rationale": "SECRET"}
        ]
        datasets = repo / "benchmarks/datasets.yaml"
        original = load_yaml(datasets)
        for distribution in ("restricted", "unregistered"):
            with self.subTest(distribution=distribution):
                data = deepcopy(original)
                if distribution == "restricted":
                    data["datasets"][0].update(distribution="restricted", title="SECRET")
                else:
                    data["datasets"].pop(0)
                datasets.write_text(yaml.safe_dump(data))
                self.manifest["source_sha"] = self.commit(repo)
                review = build_review(repo, self.manifest)
                packet = review["packets"]["SQI-0001"]
                instance = packet["catalog_records"]["instances"][0]
                self.assertEqual(instance["execution"], {"status": "withheld"})
                self.assertEqual(set(instance["instance"]), {"id", "question_id", "review_status"})
                self.assertEqual(instance["sources"], {})
                self.assertIsNone(packet["prior_decision"])
                for value in (json_text(review), markdown(review)):
                    for token in ("SECRET", "synthetic/generated/SQI-0001.csv", "Find peak observed",
                                  "catalog/instances.yaml", "catalog/evaluations.yaml"):
                        self.assertNotIn(token, value)
