"""Regression checks for the #199 handoff and the public projection."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from benchmark_qualification import FROZEN_SUMMARY, load_frozen_qualification
from frozen_portfolio import frozen_records


class FrozenQualificationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads((ROOT / FROZEN_SUMMARY).read_bytes())
        catalog = frozen_records(cls.summary["catalog_pin"])
        cls.questions = [{"instances": [{**catalog["instances"][row["sqi"]],
                                         "evaluation": catalog["evaluations"][row["evaluation"]]}
                                        for row in cls.summary["contexts"]]}]

    def test_denominator_controls_and_noninterfering_views(self):
        counts = self.summary["coverage"]
        self.assertEqual(sum(row["sqi"] for row in counts.values()), 286)
        self.assertEqual([counts[k]["sqi"] for k in ("eligible", "limited", "pending", "unsupported")],
                         [4, 3, 276, 3])
        self.assertEqual(self.summary["catalog_pin"]["questions"], 221)
        controls = set()
        for record in self.summary["contexts"]:
            if record["negative_control"]:
                controls.add(record["sqi"])
                prop = record["negative_control"]["properties"]["estimand_identifiability"]
                self.assertEqual(prop["status"], "not_supported")
            if record["decision"] == "eligible":
                self.assertEqual([view["changed_auxiliary_readings"] for view in record["views"].values()
                                  if view["status"] == "same_required_evidence"], [144, 72])
                self.assertTrue(all(view["same_required_readings"] == record["diagnostics"]["required_readings"]
                                    for view in record["views"].values()
                                    if view["status"] == "same_required_evidence"))
            self.assertEqual(record["views"]["reduced-omics"]["status"], "inapplicable")
        self.assertEqual(controls, {"SQI-0270", "SQI-0243"})

    def test_projection_fails_closed_and_marks_scientific_drift(self):
        projected = load_frozen_qualification(ROOT, self.questions)
        self.assertTrue(all(r["evidence_status"] == "current" for r in projected["contexts"]))
        modified = deepcopy(self.questions)
        modified[0]["instances"][0]["evaluation"]["analysis_plan"] = "Different calculation"
        stale, *_ = load_frozen_qualification(ROOT, modified)["contexts"]
        self.assertEqual(stale["evidence_status"], "stale")
        self.assertNotIn("properties", stale)
        with TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertIsNone(load_frozen_qualification(root, self.questions))
            path = root / FROZEN_SUMMARY
            path.parent.mkdir(parents=True)
            path.write_text("{}")
            with self.assertRaisesRegex(ValueError, "Unrecognized"):
                load_frozen_qualification(root, self.questions)

    def test_public_aggregate_excludes_controlled_identifiers(self):
        document = (ROOT / FROZEN_SUMMARY).read_text()
        for text in ("oracle/", "runner/", '"runs"', "reference_field", "identity-map", "run-0759"):
            self.assertNotIn(text, document)


if __name__ == "__main__":
    unittest.main()
