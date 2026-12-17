"""P2 structural checks plus opt-in replay of the actual verified freeze.

No test creates a new simulated study or commits controlled data. Set
TERROIR_P2_BUNDLE to the privately regenerated #210 bundle to run integration.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_terroir_corpus import replay, checked_context
from terroir_corpus import BINDINGS, binding, validate_source, SourceError, GRID


class CorpusContractTests(unittest.TestCase):
    def test_pins_from_accepted_main(self):
        from hashlib import sha256
        spec = binding()
        self.assertEqual(spec["context"]["grid_hours"], list(GRID))
        self.assertEqual(spec["context"]["source_unit"], "cell/L")
        for path, expected in spec["pins"].items():
            archived = subprocess.check_output(["git", "show", f"{spec['source_commit']}:{path}"], cwd=ROOT)
            self.assertEqual(sha256(archived).hexdigest(), expected, path)
            self.assertEqual(sha256((ROOT/path).read_bytes()).hexdigest(), expected, path)

    def test_analyst_boundary_rejects_unexpected_fields(self):
        for field in ("oracle", "runner", "reference", "identity_map", "expected_answer"):
            with self.subTest(field=field), self.assertRaises(SourceError):
                validate_source([{field: "must not enter CDM"}])

    def test_strict_gate_blocks_replay_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp, patch(
            "check_terroir_corpus.verify_bundle", side_effect=ValueError("strict digest mismatch")
        ) as verify, patch("check_terroir_corpus.project_analyst") as project:
            with self.assertRaisesRegex(ValueError, "strict digest mismatch"):
                replay(Path(tmp))
            verify.assert_called_once()
            project.assert_not_called()

    def test_missing_bundle_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises((ValueError, OSError)):
                checked_context(Path(tmp))


@unittest.skipUnless(os.environ.get("TERROIR_P2_BUNDLE"), "requires privately verified exact #210 freeze")
class FrozenCorpusReplayTests(unittest.TestCase):
    def test_exact_canonical_replay_and_controls(self):
        report = replay(Path(os.environ["TERROIR_P2_BUNDLE"]))
        self.assertEqual(report["inputs"]["controlled_inventory_verified"], 72)
        self.assertEqual(report["inputs"]["portable_verified"], 25)
        self.assertEqual(report["counts"], dict(study=1, experimental_unit=12, sample=72, assay=72,
                                               observation=72, observation_version=72))
        self.assertEqual(report["source_observations_preserved"], 72)
        self.assertEqual(report["supporting_source_records_verified"], 302)
        self.assertEqual(report["metrics"]["matched"], 12)
        self.assertEqual(report["metrics"]["compared"], 12)
        self.assertLessEqual(report["metrics"]["max_absolute_error"], 1e-9)
        self.assertEqual(report["metrics"]["last_required_result_hour"], 120)
        self.assertEqual(set(report["controls"]), {"wrong-source-unit", "wrong-source-window", "wrong-source-grain",
            "wrong-canonical-unit", "missing-source-endpoint", "missing-selected-endpoint",
            "incorrect-analytical-scale", "all-final-endpoints-missing"})
        self.assertEqual(report["controls"]["missing-source-endpoint"]["answered"], 11)
        self.assertEqual(report["controls"]["missing-selected-endpoint"]["answered"], 11)
        self.assertEqual(report["controls"]["incorrect-analytical-scale"]["matched"], 11)
        self.assertEqual(report["controls"]["all-final-endpoints-missing"]["outcome"], "abstained")
        # Aggregate-only output is intentionally safe to include as evidence.
        encoded = json.dumps(report)
        for prefix in ("core-measurement-", "core-runs-", "identity-map.json", "oracle/core/"):
            self.assertNotIn(prefix, encoded)


if __name__ == "__main__":
    unittest.main()
