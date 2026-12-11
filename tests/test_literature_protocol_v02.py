"""Check the preregistration without querying databases or scoring studies."""
from pathlib import Path
import subprocess
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "review/priorities/v0.2/protocol.yaml"


class LiteratureProtocolV02Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = yaml.safe_load(PROTOCOL.read_text(encoding="utf-8"))

    def test_catalog_pin_resolves_to_expanded_catalog(self):
        revision = self.protocol["catalog_commit"]
        self.assertEqual(revision, "95eceef96760ae1cebebacabc039ab449a6b1197")
        source = subprocess.check_output(
            ["git", "show", f"{revision}:catalog/instances.yaml"], cwd=ROOT, text=True
        )
        self.assertEqual(len(yaml.safe_load(source)["instances"]), 285)

    def test_screening_cap_covers_all_prespecified_strata(self):
        queries = self.protocol["queries"]
        topics = set(queries["pubmed"]) - {"scope", "process"}
        self.assertEqual(topics, set(queries["europe_pmc"]) - {"scope", "process", "source_filter"})
        self.assertEqual(len(topics), 5)
        self.assertIsNone(queries["pubmed"]["broad-discovery"])
        self.assertIsNone(queries["europe_pmc"]["broad-discovery"])
        sampling = self.protocol["sampling"]
        slots = len(queries) * len(topics) * len(self.protocol["time_windows"])
        self.assertEqual(slots * sampling["records_per_database_topic_window"], 500)
        self.assertEqual(sampling["max_screening_slots"], 500)

    def test_issue_97_scenarios_and_rubric_scale(self):
        self.assertEqual(
            self.protocol["dimensions"],
            ["demand", "actionability", "generalizability", "unmet_need", "economic_value"],
        )
        self.assertEqual(
            self.protocol["scenarios"],
            {
                "balanced": [0.25, 0.25, 0.15, 0.15, 0.20],
                "scientific": [0.30, 0.20, 0.20, 0.25, 0.05],
                "commercial": [0.15, 0.25, 0.10, 0.10, 0.40],
                "equal_dimension": [0.20, 0.20, 0.20, 0.20, 0.20],
            },
        )
        self.assertEqual(set(self.protocol["anchors"]), set(self.protocol["dimensions"]))
        for dimension, anchors in self.protocol["anchors"].items():
            with self.subTest(dimension=dimension):
                self.assertEqual(len(anchors), 6)
                self.assertTrue(all(isinstance(anchor, str) and anchor.strip() for anchor in anchors))
        self.assertTrue(self.protocol["uniform_sq_control"])
