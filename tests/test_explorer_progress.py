"""The dashboard must not attach changed live evidence to the frozen portfolio."""
from copy import deepcopy
from unittest import TestCase

from test_catalog_explorer import ROOT
from explorer_corpus import build_corpus
from generate_catalog_explorer import bind_progress, build_index
from shared_study_coverage import public_projection


class ProgressTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = build_index()
        cls.index["benchmark"] = {"shared_study_plan": public_projection(ROOT),
                                  "corpus": build_corpus(ROOT, cls.index)}

    def test_pin_and_revision(self):
        index = deepcopy(self.index)
        rows = index["benchmark"]["shared_study_plan"]["mappings"]
        bind_progress(index)
        digest = index["benchmark_revision"]
        self.assertTrue(all(row["current"] for row in rows))
        sq = index["questions"][0]
        sq["review_status"] = "approved"
        bind_progress(index)
        self.assertEqual(digest, index["benchmark_revision"])
        instance = sq["instances"][0]
        instance["evaluation"]["metric"] = "changed"
        bind_progress(index)
        self.assertEqual([r["sqi_id"] for r in rows if not r["current"]], [instance["id"]])
        self.assertNotEqual(digest, index["benchmark_revision"])

    def test_missing_preview_does_not_remove_fixture_links(self):
        index = deepcopy(self.index)
        index["benchmark"]["corpus"] = {"state": "unavailable"}
        plan = index["benchmark"]["shared_study_plan"]
        bind_progress(index)
        self.assertTrue(all(row["current"] for row in plan["mappings"]))
        plan["catalog_pin"]["commit"] = "0" * 40
        bind_progress(index)
        self.assertFalse(any(row["current"] for row in plan["mappings"]))
