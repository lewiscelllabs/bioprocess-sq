"""Audit the browser boundary independently of the synthetic runner."""
from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from catalog_yaml import safe_load
from explorer_prototype import (BASE, FILES, REFERENCES, RESULTS, TEMPLATES, build_prototype,
                                related_qualification)
from generate_benchmark_index import build_benchmark_index
from generate_catalog_explorer import build_index
from run_template_pilot import build_analyst_bundle, withhold_rows, read_rows


class PrototypeExplorerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = build_index()
        cls.index["benchmark"] = build_benchmark_index(ROOT, cls.index["questions"])
        cls.view = build_prototype(ROOT, cls.index)

    def test_separate_populations_and_outcomes(self):
        view = self.view
        self.assertEqual(view["state"], "ready")
        self.assertLess(len(json.dumps(view)), 32768)
        self.assertEqual((view["pin"]["questions"], view["pin"]["instances"]), (221, 286))
        rows = view["contexts"]
        # Reconciled with the #203 blocker-resolution PR, which moved SQI-0152's
        # scored contexts onto a purpose-built fixture outside the prototype: this
        # view covers only bindings whose dataset is prototype output, so SQI-0099's
        # two FEED contexts remain and the two MEDIA ones no longer appear.
        self.assertEqual(len({row["id"] for row in rows}), 2)
        self.assertEqual(len({row["dataset"] for row in rows}), 2)
        self.assertEqual({row["sqi"] for row in rows}, {"SQI-0099"})
        self.assertEqual(sum(row["abstained"] for row in rows), 1)
        self.assertEqual({row["cohort"] for row in rows}, {"FEED", "FEED_OBS"})
        self.assertEqual({row["status"] for row in rows}, {"matched"})
        index = self.index["benchmark"]
        self.assertEqual(index["counts"]["Planned evaluations"], 261)
        pilot = index["execution_pilot"]["by_evaluation"]
        runs = [r for cluster in pilot.values() for r in cluster]
        self.assertEqual(len(runs), 15)
        self.assertEqual(sum(r["status"] == "verified-fail" for r in runs), 2)
        self.assertFalse(set(pilot) & {r["evaluation"] for r in rows})
        self.assertTrue(all("error" not in r["metrics"] for r in runs))
        self.assertNotIn("estimate", pilot["EVAL-0010"][0]["metrics"])
        self.assertTrue(all(r["related"] is None for r in pilot["EVAL-0008"]))
        answered, origin = pilot["EVAL-0008"]
        self.assertFalse(answered["disputed"] or answered["provisional"])
        self.assertEqual((origin["source"], origin["status"]), ("method_abstained", "verified-pass"))
        legacy = origin["dataset"] == "b446116111d15af2820ae191f3922cd3ef78c0f7ce00e899f4671e3aac92ff52"
        self.assertEqual((origin["disputed"], origin["provisional"]), (legacy, not legacy))
        if legacy:
            self.assertEqual((origin["basis"], origin["limitations"]), ({}, None))
        else:
            self.assertEqual(origin["qualification"], "pending")
            self.assertEqual(origin["dataset"], index["datasets"]["fixture-censored-forecast"]["sha256"])
            self.assertTrue(origin["basis"]["estimand_identifiability"])
            self.assertTrue(origin["limitations"])
        self.assertEqual(len(index["qualification"]["by_instance"]["SQI-0099"]), 2)
        self.assertNotIn("SQI-0152", index["qualification"]["by_instance"])

    def test_chart_values_and_public_boundary(self):
        plots = self.view["plots"]
        self.assertEqual(plots["timing"], [72, 96])
        self.assertEqual(len(plots["profiles"]), 32)
        for assay, arm, series in plots["profiles"]:
            self.assertIn(assay, ("vcd_counter", "lactate_probe"))
            self.assertEqual(len(series), len(set(h for h, _ in series)))
            self.assertIn(arm, ("early", "late"))
            self.assertEqual(24 in {h for h, _ in series}, arm == "early")
        groups = plots["titers"]
        self.assertEqual([len(groups[k]) for k in ("early", "late", "PB1", "PB2")], [8, 8, 4, 4])
        row = next(r for r in self.view["contexts"] if r["cohort"] == "FEED")
        self.assertAlmostEqual(row["estimate"], (sum(groups["early"]) - sum(groups["late"])) / 8)
        self.assertLess(row["interval"][0], row["estimate"])
        self.assertLess(row["estimate"], row["interval"][1])
        for token in ("share_of_estimand", "BIND-", "REF-", "oracle/", "threshold", "method_evidence", "preparation_deviation",
                      "sensor_artifact", "planted-truth", "0.00379", "3.79e-03", "FC1-R01", "agreement"):
            self.assertNotIn(token, json.dumps(self.view))

    def test_only_authoritative_corrected_basis_and_explicit_links(self):
        refs = {r["id"]: r for r in safe_load((ROOT / REFERENCES).read_bytes())["references"]}
        results = json.loads((ROOT / RESULTS).read_bytes())
        for row in self.view["contexts"]:
            result = next(r for r in results if r["instance"] == row["sqi"]
                          and (r["outcome_source"] == "method_abstained") == row["abstained"])
            ref = refs[result["reference"]]
            if "basis" not in ref["properties"]["reference_correctness"]:
                self.assertNotIn("reference", row)
                self.assertIsNone(row["related"])
                continue
            self.assertEqual(row["reference"]["properties"], {
                k: {field: v[field] for field in ("status", "basis")} for k, v in ref["properties"].items()})
            if "qualification_ref" in ref:
                self.assertEqual(row["related"]["id"], ref["qualification_ref"])
                self.assertFalse(row["related"]["same_data"])
            else:
                self.assertIsNone(row["related"])

    def test_no_inferred_missing_stale_or_ambiguous_qualification(self):
        q = deepcopy(self.index["benchmark"]["qualification"])
        records = q["by_instance"]["SQI-0099"]
        binding = {"instance": "SQI-0099", "evaluation": "EVAL-0099"}
        ref = {"qualification_ref": records[0]["id"]}
        self.assertIsNone(related_qualification(q, {}, binding, "different"))
        link = related_qualification(q, ref, binding, "different")
        self.assertFalse(link["same_data"])
        self.assertNotIn("assessment", link)
        records.append({**records[0], "revision": 2})
        self.assertIsNone(related_qualification(q, ref, binding, "different"))
        records.pop()
        records[0]["evidence_status"] = "stale"
        self.assertIsNone(related_qualification(q, ref, binding, "different"))

    def test_drift_withholds_entire_join(self):
        changed = deepcopy(self.index)
        # SQI-0099, not SQI-0152: since the #203 blocker-resolution PR this view
        # covers only the prototype's FEED contexts, so drift must be injected into
        # an instance the view actually joins for the assertion to mean anything.
        instance = next(i for q in changed["questions"] for i in q["instances"] if i["id"] == "SQI-0099")
        instance["evaluation"]["eligibility"] = "edited"
        self.assertEqual(build_prototype(ROOT, changed), {"version": 1, "state": "stale"})
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in FILES:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            for name in (RESULTS, REFERENCES, TEMPLATES, BASE / "protocol.yaml", BASE / "manifest.yaml"):
                path = root / name
                original = path.read_bytes()
                path.write_bytes(original + b"SECRET")
                self.assertEqual(build_prototype(root, self.index), {"version": 1, "state": "stale"})
                path.write_bytes(original)
            (root / RESULTS).unlink()
            self.assertEqual(build_prototype(root, self.index), {"version": 1, "state": "missing"})

    def test_method_bundles_never_receive_review_or_scorer_fields(self):
        doc = safe_load((ROOT / TEMPLATES).read_bytes())
        templates = {t["id"]: t for t in doc["templates"]}
        for b in doc["bindings"]:
            if not b["dataset_ref"].startswith(str(BASE)):
                continue
            rows = read_rows(b["dataset_ref"])
            for row in rows:
                row.update(oracle_answer="SECRET", hidden_label="SECRET")
            template = templates[b["template"]]
            retained, _ = withhold_rows(b, rows)
            bundle, _ = build_analyst_bundle(b, template, retained)
            payload = json.dumps(asdict(bundle))
            for field in ["SECRET", "qualification_ref", "reference_correctness", "REF-", "BIND-"] + [
                    item["name"] for item in template["inputs"] if item["zone"] == "runner"]:
                self.assertNotIn(field, payload)
