"""Regression tests for the #210 assembly smoke candidate."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from assemble_corpus import (DIRECTORY, DICTIONARY, EXAMPLE, build, checksum, enforce_budgets,
                             grouped_partitions, merge_entities, read_records, verify_candidate)
from corpus_tranches import namespace, seal_scalar_outcomes
from corpus_views import observations, validate_views
from explorer_corpus import ASSEMBLY_SUMMARY, assembly_summary
from validate_corpus_interfaces import load_yaml
from validate_multimodal_entities import validate_entities


class AssemblyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config_path = DIRECTORY / "smoke.yaml"
        cls.config = load_yaml(cls.config_path)
        cls.fixture = load_yaml(EXAMPLE / "analyst/entities.yaml")
        cls.register = load_yaml(EXAMPLE / "derivation-register.yaml")

    def test_regeneration_and_matrix_roundtrip(self):
        with TemporaryDirectory() as directory:
            first, second = Path(directory) / "first", Path(directory) / "second"
            summary = build(self.config_path, first)
            self.assertEqual(summary, build(self.config_path, second))
            self.assertEqual(summary, assembly_summary(ROOT, self.fixture["catalog_pin"]))
            manifest_path = first / "candidate-manifest.json"
            manifest = verify_candidate(first, checksum(manifest_path))
            self.assertEqual(manifest["status"], "assembly-smoke")
            self.assertEqual(manifest_path.read_bytes(), (second / manifest_path.name).read_bytes())
            artifacts = manifest["artifacts"]
            for item in artifacts:
                self.assertEqual(checksum(second / item["path"]), item["sha256"])
            for mid, expected in self.fixture["tables"]["matrices"].items():
                blocks = [a for a in artifacts if a.get("matrix") == mid]
                axes = json.loads((first / blocks[0]["axes"]).read_bytes())
                values = list(read_records(first, blocks))
                self.assertEqual(axes["assay_ids"], expected["assay_ids"])
                self.assertEqual([f["id"] for f in axes["features"]], expected["feature_ids"])
                self.assertEqual([a["assay"] for a in values], expected["assay_ids"])
                self.assertEqual([a["cells"] for a in values], expected["cells"])
            self.assertEqual(len([a for a in artifacts if a["role"] == "oracle"]), 1)
            coverage = json.loads((first / "runner/coverage.json").read_bytes())
            self.assertEqual(len({r["sq"] for r in coverage["pairs"]}), 221)
            self.assertEqual(len({(r["sqi"], r["evaluation"]) for r in coverage["pairs"]}), 286)
            self.assertEqual(coverage["generation"], {"pending": 283, "unsupported": 3})
            self.assertEqual(coverage["generated_contexts"], 0)
            with self.assertRaises(FileExistsError):
                build(self.config_path, first)
            (first / "surprise").write_text("unlisted", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unexpected"):
                verify_candidate(first, checksum(manifest_path))
            (first / "surprise").unlink()
            (first / artifacts[0]["path"]).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "artifact mismatch"):
                verify_candidate(first, checksum(manifest_path))

    def test_recompressed_shard_verifies_only_in_portable_mode(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "candidate"
            build(self.config_path, output)
            manifest_path = output / "candidate-manifest.json"
            digest = checksum(manifest_path)
            manifest = verify_candidate(output, digest)
            shard = next(a for a in manifest["artifacts"] if a["format"] == "jsonl+gzip")
            path = output / shard["path"]
            body = gzip.decompress(path.read_bytes())
            path.write_bytes(gzip.compress(body, compresslevel=1, mtime=42))
            with self.assertRaisesRegex(ValueError, "artifact mismatch"):
                verify_candidate(output, digest)
            verify_candidate(output, digest, portable=True)
            path.write_bytes(gzip.compress(b"X" + body[1:], mtime=42))
            with self.assertRaisesRegex(ValueError, "Uncompressed shard identity differs"):
                verify_candidate(output, digest, portable=True)

    def test_sealing_withholds_endpoint_aliases_and_future_metadata(self):
        tables = deepcopy(self.fixture["tables"])
        tables["matrices"] = {}
        sealed = seal_scalar_outcomes(tables, {"R1"}, cutoff=36)
        self.assertNotIn("S2", tables["samples"])
        self.assertNotIn("PROD1", tables["assays"])
        self.assertTrue({"ME6", "ME7", "ME8"} <= sealed["measurements"].keys())
        self.assertIn("ME1", tables["measurements"])
        self.assertEqual(tables["outcomes"], {})
        self.assertEqual(validate_entities(dict(self.fixture, tables=tables), load_yaml(DICTIONARY)), [])

    def test_views_keep_truth_and_identifiers_and_enforce_cutoff(self):
        tables = deepcopy(self.fixture["tables"])
        views = deepcopy(self.config["views"])
        views["reduced"]["rules"] = [r for r in views["reduced"]["rules"] if r["id"] != "thinning"]
        cuts = validate_views(views, tables, self.register)
        seed = self.config["seed"]
        reduced = list(observations(tables, views["reduced"], seed, cuts=cuts["reduced"], origin=36))
        clean = list(observations(tables, views["reference-complete"], seed, origin=36))
        self.assertIn("CELL2", {row["assay"] for row in clean})
        self.assertNotIn("CELL2", {row["assay"] for row in reduced})
        delayed, = [r for r in observations(tables, views["reduced"], seed, cuts=cuts["reduced"])
                    if r["assay"] == "CELL2"]
        self.assertEqual((delayed["sampled_at"], delayed["available_at"]), (24, 39))
        self.assertEqual(reduced, [r for r in clean if r["assay"] != "CELL2"])
        stress = list(observations(tables, views["measurement-stress"], seed))
        lactate, = [row for row in stress if row["feature"] == "lactate"]
        self.assertEqual((lactate["state"], lactate["value"], lactate["limit"]), ("below_limit", None, 2.5))
        self.assertEqual(tables, self.fixture["tables"])

        def released():
            return list(observations(tables, views["reduced"], seed, cuts=cuts["reduced"]))
        visible = released()
        tables["measurements"]["ME7"]["value"] += 100
        tables["matrices"]["MX2"]["cells"][0][0]["value"] += 100
        self.assertEqual(released(), visible)
        self.assertEqual(list(observations(tables, views["reference-complete"], seed, runs={"missing"})), [])

    def test_source_namespaces_preserve_all_typed_joins(self):
        dictionary = load_yaml(DICTIONARY)
        core, core_ids = namespace(self.fixture, "core", dictionary)
        media, media_ids = namespace(self.fixture, "media", dictionary)
        merged = merge_entities([core, media], "check", dictionary)
        self.assertEqual(validate_entities(merged, dictionary), [])
        self.assertEqual(len(merged["tables"]["studies"]), 2)
        core_matrix = merged["tables"]["matrices"][core_ids["matrices"]["MX1"]]
        self.assertEqual(core_matrix["assay_ids"], [core_ids["assays"]["RNA1"]])
        self.assertEqual(core_matrix["feature_ids"], [core_ids["features"]["rna-hc"]])
        self.assertNotEqual(core_ids["runs"]["R1"], media_ids["runs"]["R1"])

    def test_conflicting_identity_and_group_leakage_rejected(self):
        other = deepcopy(self.fixture)
        other["tables"]["runs"]["R1"]["scale_l"] += 1
        with self.assertRaisesRegex(ValueError, "conflicting shared runs/R1"):
            merge_entities([self.fixture, other], "smoke", load_yaml(DICTIONARY))
        tables = deepcopy(self.fixture["tables"])
        tables["runs"]["R2"] = {**tables["runs"]["R1"], "unit": "vessel-b", "lineage": "L0"}
        for grain in ("founder", "clone", "site", "campaign"):
            with self.assertRaisesRegex(ValueError, f"leakage for {grain}"):
                grouped_partitions(tables, [grain], {"train": ["R1"], "test": ["R2"]}, {"R1", "R2"})
        with self.assertRaisesRegex(ValueError, "cover"):
            grouped_partitions(tables, ["unit"], {"train": ["R1"]}, {"R1", "R2"})

    def test_public_summary_fails_closed_and_caps_are_enforced(self):
        with TemporaryDirectory() as location:
            path = Path(location) / ASSEMBLY_SUMMARY
            path.parent.mkdir(parents=True)
            path.write_bytes((ROOT / ASSEMBLY_SUMMARY).read_bytes().replace(b"assembly-smoke", b"oracle/path"))
            self.assertIsNone(assembly_summary(Path(location), self.fixture["catalog_pin"]))
        with self.assertRaisesRegex(ValueError, "budget exceeded"):
            enforce_budgets([], {"max_peak_rss_bytes": 2}, {"caps": {"max_peak_rss_bytes": 1}})


if __name__ == "__main__":
    unittest.main()
