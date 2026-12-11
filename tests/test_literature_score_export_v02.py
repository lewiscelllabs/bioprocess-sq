"""Verify the checked-in interim scores and native search sampling snapshot."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "review/priorities/v0.2/run"
SCORES = ROOT / "catalog/priorities/v0.2/sq-scores.tsv"


class LiteratureScoreExportV02Test(unittest.TestCase):
    def test_frozen_sampling_is_reproducible(self):
        manifest = json.loads((RUN / "manifest.json").read_text(encoding="utf-8"))
        snapshot = (RUN / "candidate-ids.jsonl").read_bytes()
        self.assertEqual(hashlib.sha256(snapshot).hexdigest(), manifest["candidate_ids_sha256"])
        pools = {row["cell"]: row["ids"] for row in map(json.loads, snapshot.splitlines())}
        self.assertEqual(len(manifest["cells"]), 20)
        for cell in manifest["cells"]:
            name = cell["cell"]
            with self.subTest(cell=name):
                if cell["status"] == "incomplete":
                    self.assertEqual(cell["selected"], [])
                    self.assertNotIn(name, pools)
                    continue
                pool = pools[name]
                self.assertEqual(len(set(pool)), cell["candidate_id_count"])
                ranked = sorted(
                    pool,
                    key=lambda key: (
                        hashlib.sha256(f"issue-97-v0.2-screen|{name}|{key}".encode()).hexdigest(),
                        key,
                    ),
                )
                self.assertEqual(cell["selected"], ranked[:25])

    def test_export_regenerates_and_preserves_unknowns(self):
        subprocess.run(
            [sys.executable, "scripts/export_literature_priority_scores.py", "--check"],
            cwd=ROOT,
            check=True,
        )
        with SCORES.open(encoding="utf-8", newline="") as file:
            rows = {row["sq_id"]: row for row in csv.DictReader(file, delimiter="\t")}
        self.assertEqual(len(rows), 221)
        self.assertAlmostEqual(sum(float(row["uniform_sq"]) for row in rows.values()), 1)
        example = rows["SQ-0108"]
        self.assertEqual(float(example["balanced_point"]), 53)
        self.assertEqual(example["status"], "complete_provisional")
        example = rows["SQ-0109"]
        self.assertEqual(example["economic_value"], "")
        self.assertEqual(example["balanced_point"], "")
        self.assertEqual(float(example["balanced_upper"]) - float(example["balanced_lower"]), 20)

    def test_candidate_queue_covers_catalog_and_preserves_verified_dispositions(self):
        with SCORES.open(encoding="utf-8", newline="") as stream:
            scores = {row["sq_id"]: row for row in csv.DictReader(stream, delimiter="\t")}
        with (RUN / "sq-candidates.tsv").open(encoding="utf-8", newline="") as stream:
            candidates = {row["sq_id"]: row for row in csv.DictReader(stream, delimiter="\t")}
        self.assertEqual(scores.keys(), candidates.keys())
        for sq, row in candidates.items():
            with self.subTest(sq=sq):
                confirmed = set(filter(None, row["confirmed_pmids"].split(";")))
                ambiguous = set(filter(None, row["ambiguous_pmids"].split(";")))
                lexical = set(filter(None, row["lexical_review_candidates"].split(";")))
                self.assertFalse(confirmed & ambiguous)
                self.assertFalse((confirmed | ambiguous) & lexical)
                if scores[sq]["status"] in {"complete_provisional", "partial"}:
                    self.assertTrue(confirmed)
                if scores[sq]["status"] == "ambiguous_evidence":
                    self.assertTrue(ambiguous)
                    self.assertFalse(confirmed)
