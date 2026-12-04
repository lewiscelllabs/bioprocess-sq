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
from generate_benchmark_index import PREVIEW_LIMIT, build_benchmark_index, load_datasets, summarize
from generate_catalog_explorer import build_index, render


class BenchmarkIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_index()

    def test_joins_and_counts(self):
        index = build_benchmark_index(ROOT, self.catalog["questions"])
        fixtures = list((ROOT / "synthetic/generated").glob("*.csv"))
        self.assertEqual(len(fixtures), index["counts"]["Browsable datasets"])
        self.assertEqual(len(fixtures), index["counts"]["Recorded synthetic passes"])
        self.assertEqual(self.catalog["counts"]["evaluations"], len(index["evaluations"]))
        self.assertEqual(self.catalog["evaluation_statuses"]["planned"], index["counts"]["Planned evaluations"])
        self.assertEqual(index, build_benchmark_index(ROOT, self.catalog["questions"]))
        dataset = index["datasets"]["fixture-SQI-0001"]
        self.assertEqual(dataset["row_count"], 6)
        self.assertEqual(dataset["unit_count"], 1)
        self.assertEqual(dataset["columns"]["vcd"]["max"], 8)
        self.assertNotIn("vcd", dataset["variables"])
        self.assertIsNone(index["datasets"]["fixture-SQI-0015"]["unit_count"])

    def test_shared_dataset_and_stale_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("benchmarks", "synthetic", "scripts", "catalog"):
                shutil.copytree(ROOT / name, root / name)
            questions = copy.deepcopy(self.catalog["questions"])
            instances = [row for question in questions for row in question["instances"]]
            first = next(row for row in instances if row["id"] == "SQI-0001")
            second = next(row for row in instances if row["id"] == "SQI-0002")
            second["evaluation"]["dataset_ref"] = first["evaluation"]["dataset_ref"]
            path = root / first["evaluation"]["dataset_ref"]
            path.write_text(path.read_text().replace("R01", "R02"))
            index = build_benchmark_index(root, questions)
            linked = [row for row in index["evaluations"] if row["dataset_id"] == "fixture-SQI-0001"]
            self.assertCountEqual(["SQI-0001", "SQI-0002"], [row["instance_id"] for row in linked])
            self.assertTrue(all(row["result"]["status"] == "Stale or unverified result" for row in linked))
            self.assertTrue(all(row["result"]["observed"] is None for row in linked))
            self.assertEqual(index["counts"]["Datasets"], len(list((root / "synthetic/generated").glob("*.csv"))))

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
