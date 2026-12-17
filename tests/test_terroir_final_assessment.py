"""Regression checks for the #38 independent acceptance gate."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_terroir_final_assessment import REPORT, audit_report


class FinalAssessmentTest(unittest.TestCase):
    def test_accepted_denominators(self):
        result = audit_report(REPORT)
        self.assertEqual(result["fixture_status_counts"], {"tested-sufficient": 13, "tested-insufficient": 20})
        self.assertEqual(result["fixture_projections"], 7)
        self.assertEqual((result["eligible_pairs"], result["replayed_pairs"], result["unreplayed_pairs"]), (12, 1, 11))
        self.assertEqual(sum(result["role_structure_counts"].values()), 66)
        self.assertEqual(sorted(result["role_evidence_counts"].values()), [24, 42])

    def test_changed_replay_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            replay = Path(folder) / "replay.json"
            data = json.loads(REPORT.read_bytes())
            data["p1"]["controls"].pop()
            replay.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "Replay differs"):
                audit_report(replay)


if __name__ == "__main__":
    unittest.main()
