"""Frozen population, display safety and full public artifact regressions."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from catalog_yaml import safe_load
from explorer_corpus import DIRECTORY, MAX_BYTES, MAX_ROWS, build_corpus, contexts, coverage, study_preview
from explorer_prototype import BASE, build_prototype
from frozen_portfolio import V1, frozen_records
from generate_catalog_explorer import build_index


class ExplorerCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = build_index()
        cls.pilot = build_corpus(ROOT, cls.index)

    def test_frozen_counts_and_multiple_contexts(self):
        pilot = self.pilot
        self.assertEqual(pilot["pin"]["commit"], V1)
        self.assertEqual([pilot["pin"][k] for k in ("questions", "instances", "evaluations", "patterns")],
                         [221, 286, 286, 52])
        self.assertLessEqual(len(json.dumps(pilot).encode()), MAX_BYTES)
        rows = pilot["contexts"]
        self.assertEqual(len({row["id"] for row in rows}), 3)
        self.assertEqual(pilot["coverage"]["proposed"], {"sq": 2, "sqi": 2})
        self.assertFalse(any(row["available"] for row in rows))
        self.assertEqual(next(r["studies"] for r in rows if r["sqi"] == "SQI-0217"), [])
        for field in ("commit", "catalog_tree"):
            with self.assertRaises(ValueError):
                frozen_records({**pilot["pin"], field: "0" * 40})

    def test_zoned_protocol_bindings(self):
        config = safe_load((ROOT / DIRECTORY / "evaluation-templates.yaml").read_bytes())
        entities = safe_load((ROOT / DIRECTORY / "analyst/entities.yaml").read_bytes())["entities"]
        frozen = frozen_records(self.pilot["pin"])
        template = config["templates"][0]
        template["inputs"].append({"name": "SECRET_INPUT", "zone": "runner", "required": True})
        template["acceptance"]["statement"] = "SECRET_RULE"
        rows = contexts(config, entities, frozen, {}, set())
        self.assertNotIn("SECRET_", json.dumps(rows))
        self.assertEqual(rows[0]["inputs"], ["outcome", "test_arm", "comparator_arm"])
        self.assertEqual(rows[0]["reference"]["requires"], template["requires_reference_properties"])
        self.assertEqual(rows[0]["execution"]["status"], "planned")
        self.assertEqual(rows[0]["studies"], ["FEED"])
        for status in ("executable-fixture", "executed"):
            config["bindings"][0]["design_status"] = status
            with self.assertRaisesRegex(ValueError, "cannot attest"):
                contexts(config, entities, frozen, {}, set())

    def test_stage_counts_do_not_propagate(self):
        rows = deepcopy(self.pilot["contexts"])
        for row in rows[:2]:
            row["available"] = True
            row["execution"]["status"] = "verified-fail"
        self.assertEqual(coverage(rows)["executed"], {"sq": 1, "sqi": 1})
        self.assertEqual(coverage(rows)["qualified"]["sqi"], 0)
        rows[0]["execution"]["status"] = "verified-pass"
        rows[1]["execution"]["status"] = "unverified"
        self.assertEqual(coverage(rows)["qualified"]["sq"], 0)

    def test_independent_scientific_review_and_evidence_revisions(self):
        live = deepcopy(self.index)
        sq = next(sq for sq in live["questions"] if sq["id"] == "SQ-0092")
        child = next(c for c in sq["instances"] if c["id"] == "SQI-0099")
        sq.update(review_status="approved", review_note="A public audit")
        child.update(review_status="reviewed")
        live["questions"].append({**sq, "id": "SQ-9999", "instances": []})
        child["evaluation"]["metric"] = "New measurement"
        projected = build_corpus(ROOT, live)
        self.assertEqual(projected["pin"], self.pilot["pin"])
        self.assertEqual(projected["comparison"]["added_sq"], self.pilot["comparison"]["added_sq"] + 1)
        self.assertEqual(projected["contexts"][0]["link"], "revised")
        self.assertEqual(projected["contexts"][0]["qualification"], {"status": "pending"})
        for record, field in [(child, "question"), (sq, "signature"), (child["evaluation"], "instance_id")]:
            with self.subTest(field=field):
                old = record[field]
                record[field] = "replacement"
                self.assertEqual(build_corpus(ROOT, live)["contexts"][0]["link"], "mismatch")
                record[field] = old
        sq["instances"].remove(child)
        self.assertEqual(build_corpus(ROOT, live)["contexts"][0]["link"], "mismatch")

    def test_bounded_public_joins(self):
        entities = safe_load((ROOT / DIRECTORY / "analyst/entities.yaml").read_bytes())["entities"]
        entities["observations"] *= MAX_ROWS
        entities["observations"][0]["latent"] = "SECRET"
        preview = study_preview(entities)
        self.assertEqual(len(preview["rows"]), MAX_ROWS)
        self.assertGreater(preview["total"], MAX_ROWS)
        self.assertNotIn("SECRET", json.dumps(preview))
        entities["assays"][preview["rows"][0]["assay"]]["view"] = "oracle"
        with self.assertRaises(ValueError):
            study_preview(entities)

    def test_all_distributed_files_exclude_sentinels(self):
        # Use a disposable local clone so both the checkout and the committed
        # review snapshot contain the adversarial data. No remote writes.
        with TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(ROOT), str(root)], check=True)
            pilot = root / DIRECTORY
            (pilot / "oracle/planted-effects.yaml").write_text("truth: SECRET_ORACLE")
            (root / BASE / "oracle/planted-truth.yaml").write_text("truth: SECRET_PROTOTYPE")
            (root / "review/private.json").write_text('{"note":"SECRET_REVIEW"}')
            manifest = root / "benchmarks/datasets.yaml"
            data = safe_load(manifest.read_bytes())
            private, public = data["datasets"][:2]
            private.update(distribution="restricted", title="SECRET_TITLE")
            (root / private["path"]).write_text("x\nSECRET_ROW\n")
            public.update(reference_truth="SECRET_REFERENCE")
            public["variables"][next(iter(public["variables"]))]["scorer"] = "SECRET_SCORER"
            manifest.write_text(yaml.safe_dump(data))
            path = root / "catalog/evaluations.yaml"
            plans = safe_load(path.read_bytes())
            plan = next(p for p in plans["evaluations"] if p["dataset_ref"] == public["path"])
            plan.update(oracle="SECRET_ANSWER", acceptance_criterion="SECRET_CRITERION")
            path.write_text(yaml.safe_dump(plans))
            subprocess.run(["git", "add", "-A"], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            "commit", "-qm", "Synthetic disclosure test"], cwd=root, check=True)
            site = root / "site"

            def run(script, *args):
                subprocess.run([sys.executable, f"scripts/{script}.py", *args], cwd=root,
                               check=True, stdout=subprocess.DEVNULL)

            run("build_hosted_review", site / "review")
            # The sentinel mutations intentionally change pinned MIAYBE inputs.
            # The default hosted build must reject that drift, not publish it.
            rejected = subprocess.run(
                [sys.executable, "scripts/generate_catalog_explorer.py", "--hosted-review",
                 "--output", site / "index.html"], cwd=root, capture_output=True, text=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("MIAYBE evidence input drift: benchmarks/datasets.yaml", rejected.stderr)
            self.assertFalse((site / "index.html").exists())

            # Continue the adversarial catalog/review disclosure test without
            # MIAYBE only in this clone. corpus_browser.cjs scans the unmodified,
            # MIAYBE-enabled Pages artifact separately.
            run("generate_catalog_explorer", "--hosted-review", "--no-miaybe-capture",
                "--output", site / "index.html", "--write-semantic-index", site / "semantic.json")
            run("generate_catalog_explorer", "--output", site / "offline.html")
            self.assertNotIn('id="miaybe-tab"', (site / "index.html").read_text())
            self.assertTrue((site / "review/index.json").is_file())
            self.assertEqual(build_corpus(root, self.index)["state"], "ready")
            for file in site.rglob("*"):
                if file.is_file():
                    self.assertFalse(b"SECRET_" in file.read_bytes(), str(file))
            self.assertEqual(build_prototype(root, self.index), {"version": 1, "state": "stale"})
            for relative in ["evaluation-templates.yaml", "analyst/entities.yaml"]:
                source = pilot / relative
                original = source.read_bytes()
                source.write_bytes(original + b"\n# SECRET_NEW_INPUT")
                result = build_corpus(root, self.index)
                self.assertEqual(result["state"], "stale")
                self.assertNotIn("contexts", result)
                self.assertNotIn("preview", result)
                source.write_bytes(original)
