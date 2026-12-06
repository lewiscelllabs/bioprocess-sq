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
from review_fixture import SOURCE_SHA


class ReviewPacketsTest(unittest.TestCase):
    def setUp(self):
        self.manifest = load_yaml(ROOT / "review/example-review-manifest.yaml")
        self.manifest["source_sha"] = SOURCE_SHA

    def build(self, manifest=None, **kwargs):
        return build_review(ROOT, manifest if manifest is not None else self.manifest, SOURCE_SHA, **kwargs)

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

    def test_fixture_queue_filters_and_packet_provenance(self):
        review = self.build()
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

    def test_queue_filters_distinguish_persisted_statuses(self):
        repo = self.make_repo()
        path = repo / "catalog/instances.yaml"
        document = load_yaml(path)
        statuses = {"SQI-0001": "approved", "SQI-0132": "deferred"}
        for instance in document["instances"]:
            if instance["id"] in statuses:
                instance["review_status"] = statuses[instance["id"]]
        path.write_text(yaml.safe_dump(document))
        self.manifest["source_sha"] = self.commit(repo)
        review = build_review(repo, self.manifest)

        cases = (
            ("SQ", "pending", {"SQ-0001", "SQ-0127"}),
            ("SQI", "pending", set()),
            ("SQI", "approved", {"SQI-0001"}),
            ("SQI", "deferred", {"SQI-0132"}),
        )
        for kind, status, expected in cases:
            with self.subTest(kind=kind, status=status):
                filtered = filter_queue(review, SimpleNamespace(
                    kind=kind, objective=None, domain=None, review_status=status,
                ))
                self.assertEqual({row["id"] for row in filtered["queue"]}, expected)
                self.assertEqual(set(filtered["packets"]), expected)

    def test_deterministic_and_prior_decision_is_metadata(self):
        baseline = self.build()["packets"]["SQ-0001"]
        self.manifest["prior_decisions"].append({
            "id": "SQ-0001", "reviewer": "Earlier reviewer", "decision": "deferred", "rationale": "Await review",
        })
        first = self.build()
        reordered = deepcopy(self.manifest)
        reordered["scope"]["include"].reverse()
        self.assertEqual(json_text(first), json_text(self.build(reordered)))
        packet = first["packets"]["SQ-0001"]
        self.assertEqual(packet["prior_decision"]["decision"], "deferred")
        self.assertEqual(packet["catalog_records"], baseline["catalog_records"])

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
                self.build({**baseline, key: value})

    def test_excluded_instance_and_related_question_are_omitted(self):
        self.manifest["scope"]["include"] = [{"id": "SQ-0127", "rationale": "Forecast review"}]
        self.manifest["scope"]["exclude"] = [
            {"id": "SQI-0132", "rationale": "Instance deferred"},
            {"id": "SQ-0128", "rationale": "Related question deferred"},
        ]
        review = self.build()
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
        review = build_review(repo, self.manifest, preflight=True)
        record = review["packets"]["SQI-0001"]["catalog_records"]["instances"][0]
        self.assertEqual(record["execution"], {"status": "unverified"})
        self.assertIn("execution-unverified", {item["rule"] for item in review["preflight"]["findings"]})
        results.unlink()
        self.manifest["source_sha"] = self.commit(repo)
        review = build_review(repo, self.manifest, preflight=True)
        record = review["packets"]["SQI-0001"]["catalog_records"]["instances"][0]
        self.assertEqual(record["execution"], {"status": "missing"})
        self.assertIn("execution-missing", {item["rule"] for item in review["preflight"]["findings"]})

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
                review = build_review(repo, self.manifest, preflight=True)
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

    def test_preflight_compares_visible_siblings_in_parent_packet(self):
        repo = self.make_repo()
        instances = repo / "catalog/instances.yaml"
        evaluations = repo / "catalog/evaluations.yaml"
        for path, name, original, changes in (
            (instances, "instances", "SQI-0001", {"id": "SQI-9001", "evaluation_id": "EVAL-9001"}),
            (evaluations, "evaluations", "EVAL-0001", {"id": "EVAL-9001", "instance_id": "SQI-9001"}),
        ):
            document = load_yaml(path)
            record = next(row for row in document[name] if row["id"] == original)
            document[name].append({**record, **changes})
            path.write_text(yaml.safe_dump(document))

        def findings():
            review = build_review(repo, self.manifest, preflight=True)
            return [row for row in review["preflight"]["findings"] if row["rule"].startswith("sqi-")]

        self.manifest["source_sha"] = self.commit(repo)
        match, = findings()
        self.assertEqual((match["id"], match["record_id"], match["rule"], match["severity"]),
                         ("SQ-0001", "SQI-0001", "sqi-structured-match", "review"))
        self.assertEqual(match["evidence"]["candidate_id"], "SQI-9001")

        self.manifest["scope"]["exclude"] = [{"id": "SQI-9001", "rationale": "Out of scope"}]
        self.assertEqual(findings(), [])
        self.manifest["scope"]["exclude"] = []

        document = load_yaml(evaluations)
        document["evaluations"][-1]["dataset_ref"] = "restricted.csv"
        evaluations.write_text(yaml.safe_dump(document))
        self.manifest["source_sha"] = self.commit(repo)
        self.assertEqual(findings(), [])

    def test_preflight_clean_and_ambiguous_fixture_cases(self):
        plain = self.build()
        review = self.build(preflight=True)
        self.assertEqual({key: value for key, value in review.items() if key != "preflight"}, plain)
        self.assertEqual(review["preflight"]["source_sha"], self.manifest["source_sha"])
        findings = review["preflight"]["findings"]
        self.assertFalse(any(row["record_id"] in {"SQ-0001", "SQI-0001"} for row in findings))
        self.assertFalse(any(row["rule"] in {"forecast-cutoff", "independent-unit-split"}
                             for row in findings))
        overlap = next(row for row in findings if row["rule"] == "recorded-overlap")
        self.assertEqual(overlap["record_id"], "SQ-0127")
        self.assertEqual(overlap["evidence"]["candidate_id"], "SQ-0128")
        self.assertEqual(overlap["category"], "scientific")
        self.assertEqual(review, self.build(preflight=True))
        filtered = filter_queue(review, SimpleNamespace(
            kind="SQI", objective="forecasting", domain=None, review_status=None
        ))
        self.assertEqual(filtered["preflight"]["findings"], [])
        self.assertIn("No preflight findings", markdown(filtered))

    def test_preflight_reports_structural_changes_and_possible_leakage(self):
        repo = self.make_repo()
        pinned = self.manifest["source_sha"]
        path = repo / "catalog/questions.yaml"
        path.write_text(path.read_text().replace("    objective_id: characterization", "    objective_id: prediction", 1))
        path = repo / "catalog/evaluations.yaml"
        data = load_yaml(path)
        forecast = next(row for row in data["evaluations"] if row["id"] == "EVAL-0132")
        forecast.update(analysis_plan="Fit using features from future time points.", split_policy="Random split rows",
                        metric="TBD")
        data["evaluations"][0]["oracle"] = None
        path.write_text(yaml.safe_dump(data))
        (repo / "benchmarks/results.json").unlink()
        changed = self.commit(repo)
        review = build_review(repo, {**self.manifest, "source_sha": changed}, preflight=True)
        findings = {(row["id"], row["rule"]): row for row in review["preflight"]["findings"]}
        self.assertEqual(findings["SQ-0001", "signature-objective"]["severity"], "error")
        self.assertEqual(findings["SQI-0001", "catalog-schema"]["category"], "structural")
        self.assertEqual(findings["SQI-0001", "execution-missing"]["category"], "execution")
        self.assertEqual(findings["SQI-0001", "synthetic-evidence-inputs"]["evidence"]["fields"], ["oracle"])
        for rule in ("forecast-cutoff", "independent-unit-split", "evaluation-gaps"):
            self.assertEqual(findings["SQI-0132", rule]["category"], "scientific")
        packet = review["packets"]["SQI-0132"]["catalog_records"]["instances"][0]
        self.assertEqual(packet["execution"], {"status": "planned"})
        self.assertEqual(packet["instance"]["review_status"], "pending")
        self.assertFalse(self.git(repo, "status", "--porcelain"))
        stale = build_review(repo, self.manifest, preflight=True)["preflight"]
        self.assertEqual(stale["revision_status"], "evidence-drift")
        self.assertEqual(stale["source_sha"], pinned)
        self.assertEqual([row["rule"] for row in stale["findings"]], ["recorded-overlap"])

    def test_preflight_explicit_assessment_import(self):
        assessment = {
            "record_id": "SQ-0127", "candidate_id": "SQ-0128", "relation": "partial_overlap",
            "role": "critic", "model": "Example local model v1",
            "evidence_fields": ["/catalog_records/question/signature/target_or_estimand"],
            "uncertainty": "High", "limitations": "Text only", "rationale": "Compare time anchors.",
            "suggested_action": "Inspect both temporal scopes.",
        }
        imported = {"schema_version": 1, "source_sha": self.manifest["source_sha"], "assessments": [assessment]}
        review = self.build(assessments=imported)
        row = next(row for row in review["preflight"]["findings"] if row["rule"] == "imported-advisory")
        self.assertEqual(row["assessment"]["model"], "Example local model v1")
        self.assertEqual(row["category"], "scientific")
        self.assertEqual(review["packets"], self.build()["packets"])
        cases = (
            ({**imported, "source_sha": "0" * 40}, "stale"),
            ({**imported, "assessments": [assessment, assessment]}, "duplicate"),
            ({**imported, "assessments": [{**assessment, "review_status": "approved"}]}, "invalid advisory input"),
            ({**imported, "assessments": [{**assessment, "candidate_id": "SQ-0002"}]}, "absent from"),
            ({**imported, "assessments": [{**assessment, "evidence_fields": [
                "/catalog_records/question/signature/missing"]}]}, "unavailable"),
        )
        for document, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                self.build(assessments=document)
