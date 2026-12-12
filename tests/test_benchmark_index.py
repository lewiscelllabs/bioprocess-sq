import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from generate_benchmark_index import PREVIEW_LIMIT, build_benchmark_index, coverage_index, load_datasets, summarize
from catalog_yaml import safe_load
from generate_catalog_explorer import build_index, render


class BenchmarkIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_index()

    def test_joins_and_counts(self):
        index = build_benchmark_index(ROOT, self.catalog["questions"])
        legacy = list((ROOT / "synthetic/generated").glob("*.csv"))
        # Browsable datasets follow the registry, which since #233's replacement
        # control also carries purpose-built fixtures outside synthetic/generated
        # (#235). Recorded synthetic passes still count only the legacy fixtures,
        # because a newly registered fixture has no recorded pass until it is run
        # through the benchmark runners.
        registry = safe_load((ROOT / "benchmarks/datasets.yaml").read_bytes())["datasets"]
        browsable = [d for d in registry if d["distribution"] == "public"]
        self.assertEqual(len(browsable), index["counts"]["Browsable datasets"])
        self.assertGreater(len(browsable), len(legacy))
        self.assertEqual(len(legacy), index["counts"]["Recorded synthetic passes"])
        for dataset in registry:
            with self.subTest(dataset=dataset["id"]):
                self.assertTrue((ROOT / dataset["path"]).exists())
        self.assertEqual(self.catalog["counts"]["evaluations"], len(index["evaluations"]))
        self.assertEqual(self.catalog["evaluation_statuses"]["planned"], index["counts"]["Planned evaluations"])
        self.assertEqual(index, build_benchmark_index(ROOT, self.catalog["questions"]))
        dataset = index["datasets"]["fixture-SQI-0001"]
        self.assertEqual(dataset["row_count"], 6)
        self.assertEqual(dataset["unit_count"], 1)
        self.assertEqual(dataset["columns"]["vcd"]["max"], 8)
        self.assertEqual(dataset["variables"]["vcd"]["unit"], "10^6 cells/mL")
        self.assertNotIn("unit", dataset["variables"].get("titer", {}))
        self.assertTrue(all(dataset["title"] and dataset["description"] and dataset["families"]
                            for dataset in index["datasets"].values()))
        self.assertEqual(index["coverage"]["sq"][1], self.catalog["counts"]["questions"])
        self.assertEqual(index["coverage"]["sqi"], [len(legacy), self.catalog["counts"]["instances"]])
        for sq in self.catalog["questions"]:
            for domain in sq["domain_ids"]:
                self.assertGreater(index["coverage"]["cells"][sq["objective_id"]][domain]["sq"][1], 0)
        self.assertIsNone(index["datasets"]["fixture-SQI-0015"]["unit_count"])

    def test_shared_dataset_and_stale_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("benchmarks", "synthetic", "scripts", "catalog", "schemas"):
                shutil.copytree(ROOT / name, root / name)
            questions = copy.deepcopy(self.catalog["questions"])
            instances = [row for question in questions for row in question["instances"]]
            first = next(row for row in instances if row["id"] == "SQI-0001")
            second = next(row for row in instances if row["id"] == "SQI-0002")
            second["evaluation"]["dataset_ref"] = first["evaluation"]["dataset_ref"]
            catalog_path = root / "catalog/instances.yaml"
            catalog = yaml.safe_load(catalog_path.read_text())
            instance = next(row for row in catalog["instances"] if row["id"] == first["id"])
            instance["review_status"] = "rejected" if instance["review_status"] == "approved" else "approved"
            catalog_path.write_text(yaml.safe_dump(catalog))
            index = build_benchmark_index(root, questions)
            result = next(row["result"] for row in index["evaluations"] if row["instance_id"] == first["id"])
            self.assertEqual(result["status"], "verified-pass")

            instance["question"] += " Changed scientific question."
            catalog_path.write_text(yaml.safe_dump(catalog))
            index = build_benchmark_index(root, questions)
            result = next(row["result"] for row in index["evaluations"] if row["instance_id"] == first["id"])
            self.assertEqual(result["status"], "unverified")
            path = root / first["evaluation"]["dataset_ref"]
            path.write_text(path.read_text().replace("R01", "R02"))
            index = build_benchmark_index(root, questions)
            linked = [row for row in index["evaluations"] if row["dataset_id"] == "fixture-SQI-0001"]
            self.assertCountEqual(["SQI-0001", "SQI-0002"], [row["instance_id"] for row in linked])
            self.assertEqual(index["coverage"]["sqi"][0], 25)
            self.assertTrue(all(row["result"]["status"] == "unverified" for row in linked))
            self.assertTrue(all(row["result"]["observed"] is None for row in linked))
            registry = safe_load((root / "benchmarks/datasets.yaml").read_bytes())["datasets"]
            self.assertEqual(index["counts"]["Datasets"], len(registry))

    def test_large_csv_and_malformed_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "trial.csv"
            path.write_text("v,run,group\n" + "".join(
                f"{i if i % 2 else ''},R{i // 2},A\n" for i in range(400)
            ))
            summary = summarize(path, {"unit_key": "run", "group_keys": ["group"]})
            self.assertEqual(summary["row_count"], 400)
            self.assertEqual(len(summary["preview"]), PREVIEW_LIMIT)
            self.assertEqual(summary["columns"]["v"]["missing"], 200)
            self.assertEqual(summary["columns"]["v"]["max"], 399)
            self.assertEqual(summary["columns"]["v"]["mean"], 200)
            self.assertAlmostEqual(summary["columns"]["v"]["variance"], 13400)
            self.assertEqual(sum(summary["columns"]["v"]["bins"]), 200)
            self.assertEqual(summary["groups"], [[["A"], 400, 200]])
            path.write_text("v,run\n1\n")
            with self.assertRaisesRegex(ValueError, "incorrect column count"):
                summarize(path, {})
            path.write_text("v,v\n1,2\n")
            with self.assertRaisesRegex(ValueError, "unique"):
                summarize(path, {})

    def test_experimental_manifest_redaction_and_escaping(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "benchmarks").mkdir()
            (root / "public.csv").write_text("x\n</script><script>bad()</script>\n")
            manifest = {"version": 1, "datasets": [
                {"id": "private", "path": "secret.csv", "source_type": "experimental",
                 "distribution": "restricted", "limitations": "sensitive"},
                {"id": "public", "path": "public.csv", "source_type": "experimental",
                 "distribution": "public"},
                {"id": "absent", "path": "absent.csv", "source_type": "experimental",
                 "distribution": "public"},
            ]}
            (root / "benchmarks/datasets.yaml").write_text(yaml.safe_dump(manifest))
            questions = copy.deepcopy(self.catalog["questions"][:1])
            instance = questions[0]["instances"][0]
            instance["evaluation"].update(dataset_ref="secret.csv", analysis_plan="sensitive")
            index = build_benchmark_index(root, questions)
            self.assertNotIn("sensitive", json.dumps([index, questions]))
            self.assertNotIn("secret.csv", json.dumps([index, questions]))
            self.assertFalse(index["datasets"]["private"]["available"])
            self.assertFalse(index["datasets"]["absent"]["available"])
            self.assertNotIn("<script>bad()", render({"benchmark": index}))
            self.assertIn(r"\u003c/script>", render({"benchmark": index}))
            manifest["datasets"][1]["path"] = "../public.csv"
            (root / "benchmarks/datasets.yaml").write_text(yaml.safe_dump(manifest))
            with self.assertRaisesRegex(ValueError, "repository-relative"):
                load_datasets(root)

    def test_coverage_counts_shared_contexts_and_multiple_domains(self):
        questions = [{"id": "SQ-1", "objective_id": "describe", "domain_ids": ["growth", "growth", "quality"],
                      "instances": [{"id": "SQI-1"}, {"id": "SQI-2"}, {"id": "SQI-3"}]}]
        datasets = {"d1": {"available": True}, "d2": {"available": True}, "d3": {"available": False}}
        entries = [{"question_id": "SQ-1", "instance_id": sqi, "dataset_id": dataset}
                   for sqi, dataset in [("SQI-1", "d1"), ("SQI-1", "d2"), ("SQI-2", "d1"), ("SQI-3", "d3")]]
        coverage = coverage_index(questions, datasets, entries)
        self.assertEqual(coverage["sq"], [1, 1])
        self.assertEqual(coverage["sqi"], [2, 3])
        self.assertEqual(coverage["cells"]["describe"], {
            "growth": {"sq": [1, 1], "sqi": [2, 3]},
            "quality": {"sq": [1, 1], "sqi": [2, 3]},
        })

    def test_large_trajectory_sample_and_hidden_columns(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "profile.csv"
            path.write_text("run,day,v,secret\n" + "".join(
                f"R{run},{day},{day},unpublished\n" for run in range(15) for day in range(150)
            ))
            summary = summarize(path, {"unit_key": "run", "time_key": "day",
                                       "variables": {"secret": {"role": "latent-truth"}}})
            self.assertEqual(summary["row_count"], 2250)
            self.assertEqual(len(summary["preview"]), 100)
            self.assertEqual(len(summary["chart_rows"]), 12 * 24)
            self.assertEqual(summary["chart_rows"][23], ["R0", "149", "149"])
            self.assertNotIn("unpublished", json.dumps(summary))
            self.assertNotIn("secret", summary["columns"])
