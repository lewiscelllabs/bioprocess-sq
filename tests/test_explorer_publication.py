"""Exercise disclosure before rendering and across complete distribution files."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from catalog_yaml import safe_load
import explorer_prototype as prototype
import generate_catalog_explorer as generator
from generate_benchmark_index import load_datasets


class PublicationTests(unittest.TestCase):
    def test_digest_alias_and_restriction_override(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "benchmarks").mkdir()
            source = ROOT / "benchmarks/evaluation/fixtures/censored-forecast/runs.csv"
            (root / "renamed.csv").write_bytes(source.read_bytes())
            entry = dict(id="renamed", path="renamed.csv", source_type="synthetic")
            for access in ("public", "restricted"):
                entry["distribution"] = access
                (root / "benchmarks/datasets.yaml").write_text(yaml.safe_dump(
                    {"version": 1, "datasets": [entry]}))
                with patch("generate_benchmark_index.summarize", side_effect=AssertionError):
                    dataset = load_datasets(root)[0]["renamed"]
                if access == "public":
                    self.assertEqual(dataset["distribution"], "aggregate-only")
                else:
                    self.assertFalse(dataset["available"])
                    self.assertNotIn("sha256", dataset)
                self.assertNotIn("path", dataset)

    def test_control_rows_and_relative_uncertainty_never_distributed(self):
        with TemporaryDirectory() as folder:
            root = Path(folder) / "repo"
            subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(ROOT), str(root)], check=True)
            registry = root / "benchmarks/datasets.yaml"
            document = safe_load(registry.read_bytes())
            # A public CSV with no private column roles, registered under another ID.
            relative = "benchmarks/evaluation/fixtures/alias/measurements.csv"
            path = root / relative
            path.parent.mkdir(parents=True)
            document["datasets"].append(dict(
                id="alias", path=relative, source_type="synthetic", distribution="public",
                unit_key="run", time_key="time", group_keys=["split"], title="SECRET_TITLE",
                description="SECRET_DESCRIPTION", featured_variable="target",
                variables={"target": {"description": "SECRET_VARIABLE"}}))
            registry.write_text(yaml.safe_dump(document))

            def replace_targets(offset):
                # Include test rows both inside and beyond the 100-row preview.
                path.write_text("run,split,time,intermediate,target\n" + "".join(
                    f"SECRET_{i},{'train' if i < 80 else 'test'},{i},{8100000+i},{offset+i}\n"
                    for i in range(120)))
                dataset = load_datasets(root)[0]["alias"]
                self.assertEqual(dataset.pop("sha256"), sha256(path.read_bytes()).hexdigest())
                self.assertEqual(dataset["distribution"], "aggregate-only")
                self.assertEqual(dataset["columns"], {})
                return dataset

            # Neither sampled observations nor derived values (bins, means, etc.)
            # may change when protected measurements change.
            self.assertEqual(replace_targets(9200000), replace_targets(9300000))
            subprocess.run(["git", "add", "-A"], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            "commit", "-qm", "Adversarial public control"], cwd=root, check=True)
            site = root / "site"
            subprocess.run([sys.executable, "scripts/build_hosted_review.py", site / "review"],
                           cwd=root, check=True)
            # Simulate a wider upstream public projection, including future keys.
            project = prototype.public_projection

            def wider(*args):
                view = project(*args)
                for ref in view["references"]:
                    ref["numerical_uncertainty"] = {
                        "magnitude": 0.00001234, "units": "g/L",
                        "share_of_estimand": "SECRET_RATIO", "other": {"nested": "SECRET_FUTURE"}}
                return view

            allowed = {"magnitude": 0.00001234, "units": "g/L"}
            with patch.object(generator, "ROOT", root), patch.object(prototype, "public_projection", wider):
                for name, args in [("offline", []), ("index", ["--hosted-review", "--no-miaybe-capture"])]:
                    html = site / (name + ".html")
                    with patch.object(sys, "argv", ["generate", *args, "--output", str(html),
                            "--write-semantic-index", str(site / (name + ".json"))]):
                        generator.main()
                    data = json.loads(re.search(r'<script id="catalog-data" type="application/json">([^<]+)',
                                                html.read_text())[1])["benchmark"]
                    self.assertEqual(data["datasets"]["alias"]["distribution"], "aggregate-only")
                    rows = data["prototype"]["contexts"]
                    self.assertTrue(rows)
                    for row in rows:
                        self.assertEqual(row["reference"]["numerical"], allowed)
            self.assertTrue((site / "review/manifest.yml").exists())
            self.assertTrue((site / "review/index.json").exists())
            for file in site.rglob("*"):
                if file.is_file():
                    self.assertIsNone(re.search(rb"SECRET_|share_of_estimand|measurements\.csv|\b(?:8100|9300)\d{3}\b",
                                                file.read_bytes()), str(file))
