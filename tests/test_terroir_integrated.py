"""P4 regressions on existing analyst fixture and #271/66 role feedback."""
from contextlib import closing
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_terroir_integrated import (a, ROOT, load_yaml, new_database,
                                      semantic_checks, feedback, compare, run)


class IntegratedTests(unittest.TestCase):
    def test_fixture_semantic_queries_and_unresolved(self):
        source = a.analyst_projection(load_yaml(ROOT/a.INPUT))
        with closing(new_database()) as db:
            a.load_analyst(db, source)
            result = semantic_checks(db)
            self.assertEqual(result["traversal_row_counts"]["observation-provenance"], 92)
            self.assertEqual(result["traversal_row_counts"]["prospective-gate"], 4)
            self.assertEqual(result["traversal_row_counts"]["design"], 16)
            self.assertEqual(result["traversal_row_counts"]["replicate"], 28)
            self.assertEqual(result["traversal_row_counts"]["route-conjunction"], 7)
            self.assertEqual(result["unresolved_record_counts"]["nonprovided-value"], 8)
            self.assertGreater(result["unresolved_record_counts"]["unqualified-numeric"], 0)
            with self.assertRaisesRegex(ValueError, "Semantic query mismatch"):
                compare(db, "SELECT 1", [(2,)], "deliberately wrong mapping")

    def test_feedback_cannot_claim_full_role_coverage(self):
        data = feedback()
        self.assertEqual(len(data["roles"]), 66)
        self.assertTrue(any(r["scope_status"] == "untested" for r in data["roles"].values()))
        for role in ("clone-id", "recipe-id", "material-lot-id", "culture-mode"):
            self.assertEqual(data["roles"][role]["scope_status"], "untested")
        self.assertEqual(data["roles"]["unit-id"]["scope_status"], "scoped-evidence-only")
        self.assertTrue(all(r["scientific_outcome"] == "not-tested" for r in data["occurrences"]
                            if r["mapping_status"] == "untested"))

    def test_failed_frozen_replay_blocks_mapping(self):
        with patch("check_terroir_integrated.p1.replay") as p1, \
             patch("check_terroir_integrated.p2.replay", side_effect=ValueError("strict gate")), \
             patch("check_terroir_integrated.semantic_snapshots") as mapping:
            p1.return_value = {"preservation":[{"matches_analyst_projection":True}]*7,
                               "controls":[{"matches_reference":True}]*33}
            with self.assertRaisesRegex(ValueError,"strict gate"):
                run(Path("/unavailable"))
            mapping.assert_not_called()
