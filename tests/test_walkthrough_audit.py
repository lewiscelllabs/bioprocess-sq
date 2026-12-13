"""The independent walkthrough audit must respect Explorer publication limits."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from audit_walkthrough_controls import check_forecast_publication


class WalkthroughAuditTests(unittest.TestCase):
    def test_audit_runs_against_the_published_index(self):
        result = subprocess.run(
            [sys.executable, "scripts/audit_walkthrough_controls.py"],
            cwd=ROOT, check=True, stdout=subprocess.PIPE, text=True,
        )
        report = json.loads(result.stdout)["disclosure"]
        self.assertEqual(report["forecast_publication"], "aggregate-only")
        self.assertEqual(report["adapter_state"], "ready")

    def test_missing_or_exposed_control_fails_closed(self):
        with self.assertRaises(ValueError):
            check_forecast_publication({})
        protected = {"distribution": "aggregate-only", "available": True, "columns": {}}
        for change in ({"available": False}, {"distribution": "public"}, {"preview": []},
                       {"preview": [["sensitive"]]}, {"headers": ["target"]},
                       {"chart_rows": [{}]}, {"columns": {"target": {"mean": 1}}},
                       {"path": "source.csv"}, {"unit_count": 12}):
            with self.subTest(field=list(change)), self.assertRaises(ValueError) as error:
                check_forecast_publication({"fixture-censored-forecast": protected | change})
            self.assertNotIn("sensitive", str(error.exception))
