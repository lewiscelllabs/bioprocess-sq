import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from benchmark_qualification import RECORDS, SCHEMA, load_qualification, read_yaml, scientific_hash
from generate_benchmark_index import build_benchmark_index, load_datasets
from generate_catalog_explorer import build_index, render
from generate_review_packets import assemble
from qualification_diagnostics import diagnose


class QualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = build_index()["questions"]
        cls.datasets, cls.refs = load_datasets(ROOT)
        cls.document = read_yaml(ROOT / RECORDS)
        schema = json.loads((ROOT / SCHEMA).read_text())
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(schema, format_checker=FormatChecker())

    def test_pilot_covers_25_legacy_fixtures_and_preserves_reference_distinctions(self):
        index = build_benchmark_index(ROOT, self.questions)
        records = index["qualification"]["by_instance"]
        views = [row for group in records.values() for row in group]
        covered = {row["dataset"]["id"] for row in views} - {"stub-FEED"}
        # Every qualification record targets a registered dataset.
        self.assertTrue(covered <= self.datasets.keys())
        # Disclosed gap: fixture-censored-forecast, the replacement control #233
        # required, has no #32 qualification record yet. Qualification records are
        # maintained in benchmarks/qualifications.yaml under #32/#227, so this PR
        # registers the dataset and reports the gap rather than writing the record.
        self.assertEqual(self.datasets.keys() - covered, {"fixture-censored-forecast"})
        self.assertEqual(len(views), 29)
        self.assertTrue(all(row["human_review"]["status"] == "pending" for row in views))
        self.assertEqual(index["counts"]["Recorded synthetic passes"], 25)
        self.assertEqual(records["SQI-0004"][0]["assessment"], "unsuitable")
        self.assertEqual(records["SQI-0001"][0]["diagnostics"]["distinct_units"], 1)
        self.assertEqual(len(records["SQI-0002"]), 2)
        self.assertEqual({row["dataset"]["id"] for row in records["SQI-0002"]},
                         {"fixture-SQI-0001", "fixture-SQI-0002"})
        self.assertEqual(records["SQI-0008"][0]["diagnostics"]["partition_group_counts"], [10, 20])
        self.assertEqual(records["SQI-0008"][0]["diagnostics"]["flags"], {})
        self.assertEqual(records["SQI-0008"][0]["criteria"]["computational_independence"]["status"], "supported")
        self.assertIn("feature-after-cutoff", records["SQI-0217"][0]["diagnostics"]["flags"])
        feed, confounded = records["SQI-0099"]
        self.assertEqual(feed["diagnostics"]["flags"], {"sparse-arms": 2})
        self.assertEqual(confounded["expected_result"], "insufficient_evidence")
        self.assertEqual(confounded["criteria"]["reference_correctness"]["status"], "supported")
        self.assertEqual(confounded["criteria"]["estimand_identifiability"]["status"], "not_supported")
        overall = index["qualification"]["coverage"][0]
        self.assertEqual((overall["sq"], overall["sqi"]), (27, 27))
        self.assertEqual(index["qualification"]["catalog_pin"]["instances"], 286)

    def test_review_and_public_export_exclude_unapproved_details(self):
        collections = ("questions", "instances", "evaluations", "objectives", "domains", "patterns")
        catalog = {key: {row["id"]: row for row in read_yaml(ROOT / f"catalog/{key}.yaml")[key]}
                   for key in collections}
        manifest = {
            "source_sha": "f" * 40, "scope": {"include": [{"id": "SQI-0099", "rationale": "Pilot"}], "exclude": []},
            "reviewers": [], "prior_decisions": [],
        }
        review = assemble(ROOT, manifest, catalog, self.datasets, self.refs)
        packet = review["packets"]["SQI-0099"]["catalog_records"]["instances"][0]
        self.assertEqual(len(packet["qualification"]), 2)
        self.assertEqual(packet["execution"]["status"], "planned")
        self.assertNotIn("reviewer", packet["qualification"][0]["human_review"])
        self.assertNotIn("oracle_artifact", json.dumps(packet))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / "benchmarks", root / "benchmarks")
            shutil.copytree(ROOT / "schemas", root / "schemas")
            shutil.copytree(ROOT / "synthetic", root / "synthetic")
            path = root / RECORDS
            contents = path.read_text().replace("  distribution: public", "  distribution: restricted", 1)
            path.write_text(contents.replace("The observed maximum is the largest of six reported VCD values.",
                                             "QUALIFICATION_PRIVATE_SENTINEL", 1))
            oracle = root / "benchmarks/synthetic/interface-v0/oracle/planted-effects.yaml"
            oracle.write_text("HIDDEN_ORACLE_SENTINEL")
            projection = load_qualification(root, self.datasets, self.questions)
            self.assertNotIn("SQI-0001", projection["by_instance"])
            html = render({"benchmark": {"qualification": projection}})
            self.assertNotIn("QUALIFICATION_PRIVATE_SENTINEL", html)
            self.assertNotIn("HIDDEN_ORACLE_SENTINEL", html)
            self.assertNotIn("planted-effects.yaml", html)

    def test_stale_inputs_withhold_decision_and_review_status_edit_does_not(self):
        questions = copy.deepcopy(self.questions)
        instance = next(i for question in questions for i in question["instances"] if i["id"] == "SQI-0001")
        original = scientific_hash(instance)
        instance["review_status"] = "approved"
        self.assertEqual(scientific_hash(instance), original)
        instance["question"] += " Material change."
        view = load_qualification(ROOT, self.datasets, questions)["by_instance"]["SQI-0001"][0]
        self.assertEqual(view["evidence_status"], "stale")
        for key in ("assessment", "human_review", "diagnostics"):
            self.assertNotIn(key, view)

    def test_schema_enforces_review_and_explicit_non_identifiability(self):
        self.validator.validate(self.document)
        mutations = (
            ("QUAL-0001-FIXTURE", lambda record: record["human_review"].update(status="approved")),
            ("QUAL-0001-FIXTURE", lambda record: record["criteria"].pop("computational_independence")),
            ("QUAL-0099-CONFOUNDED", lambda record: record.update(expected_result="value")),
            ("QUAL-0099-CONFOUNDED", lambda record: record["criteria"]["estimand_identifiability"].update(
                status="supported")),
        )
        for record_id, mutate in mutations:
            with self.subTest(record=record_id):
                doc = copy.deepcopy(self.document)
                mutate(next(row for row in doc["records"] if row["id"] == record_id))
                self.assertFalse(self.validator.is_valid(doc))


class DiagnosticTests(unittest.TestCase):
    def test_design_missingness_date_and_leakage_failures(self):
        policy = dict(
            unit_key="run", sample_key="sample", arm_keys=["arm"], between_unit_arms=True,
            block_key="batch", min_arms=2, min_units_per_arm=2,
            time_key="sampled", required_times=[0, 3], unique_unit_times=True, required=["marker"],
            split_key="partition", split_group_key="run", forecast_origin=3,
            features={"marker": {"sampled_at": "sampled", "available_at": "available"},
                      "future": {"sampled_at": 4, "available_at": 4}},
            forbidden_features=["future"],
            ranges={"marker": dict(min=0, max=100, basis="mathematical", source="Percentage scale")},
        )
        rows = [
            dict(run="R1", sample="S1", arm="A", batch="B1", sampled=3, available=4, marker=101, partition="train"),
            dict(run="R1", sample="S1", arm="A", batch="B1", sampled=3, available=2, marker=2, partition="test"),
            dict(run="R2", sample="S2", arm="B", batch="B2", sampled=0, available="", marker="", partition="test"),
            dict(run="R2", sample="S3", arm="B", batch="B2", sampled=0, available="", marker=2, partition="test"),
        ]
        result = diagnose(rows, policy)
        self.assertEqual((result["rows"], result["distinct_units"], result["distinct_samples"]), (4, 2, 3))
        self.assertEqual(result["flags"], {
            "missing-required": 1, "sparse-arms": 2, "arm-pairs-without-shared-block": 1,
            "repeated-unit-time": 2, "missing-scheduled-times": 2, "partition-overlap": 1,
            "unknown-feature-timing": 1, "availability-before-sampling": 1, "feature-after-cutoff": 1,
            "outside-declared-range:marker": 1, "forbidden-feature": 1,
        })


if __name__ == "__main__":
    unittest.main()
