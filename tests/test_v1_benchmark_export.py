"""Exercise the local packaging boundary and the pinned evidence projection."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import export_v1_benchmark as release


def row_file(root, table, rows):
    path = root / "data" / "tables" / table / "part-00000.jsonl"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"".join(release.canonical(row) for row in rows))


class EvidenceTest(unittest.TestCase):
    def test_pinned_evidence_status_only(self):
        inputs = release.source_data()
        summary = release.projected_evidence(inputs)
        coverage = summary["coverage"]
        self.assertEqual((coverage["catalog_sq"], coverage["catalog_pairs"]), (221, 286))
        self.assertEqual(coverage["generation"], {"generated": 7, "pending": 276, "unsupported": 3})
        self.assertEqual(coverage["baseline_execution"], {"matched": 4, "diagnostic": 3})
        self.assertEqual(coverage["advisory_qualification"], {"eligible": 4, "limited": 3})
        self.assertEqual((coverage["alternate_executions"], coverage["inapplicable_combinations"]), (8, 13))
        self.assertEqual({record["outcome"] for record in summary["negative_controls"]},
                         {"insufficient_evidence"})
        for row in summary["context_views"]:
            self.assertEqual(set(row), set(release.EVIDENCE_FIELDS))
            self.assertTrue(all(isinstance(state, str) for state in row["reference_properties"].values()))

    def test_task_scopes_are_linked_and_contain_no_runner_or_reference_fields(self):
        inputs = release.source_data()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            row_file(root, "arms", [
                {"id": "m", "cohort": "media-factorial"},
                {"id": "q", "cohort": "quality-investigation"},
                {"id": "other", "cohort": "other"},
            ])
            n_by_prefix = {"core": (12, "other"), "media": (32, "m"),
                           "lineage": (432, "other"), "quality": (32, "q")}
            row_file(root, "runs", [
                {"id": f"{prefix}-{i}", "arm": arm}
                for prefix, (n, arm) in n_by_prefix.items() for i in range(n)
            ] + [{"id": "quality-unrelated", "arm": "other"}, {"id": "omics-unrelated", "arm": "other"}])
            row_file(root, "features", [{"id": name} for name in sorted({
                feature for _, _, features, _ in release.TASK_INPUTS.values() for feature in features
            })])
            tasks = release.task_records(root, inputs["execution"], inputs["qualification"])
        self.assertEqual(len(tasks), 7)
        for task in tasks:
            self.assertEqual(set(task), {"sqi", "evaluation", "context", "view", "runs",
                                         "features", "cutoff_hours", "split_policy"})
            self.assertEqual(task["split_policy"], "no_assigned_split")
            self.assertNotIn("quality-unrelated", task["runs"])
            self.assertNotIn("omics-unrelated", task["runs"])
        handling = next(task for task in tasks if task["sqi"] == "SQI-0243")
        self.assertEqual(handling["cutoff_hours"], 96)


class LocalExportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.bundle = self.root / "bundle"
        self.output = self.root / "candidate"
        self.analyst = self.bundle / "analyst/tables/runs/part-00000.jsonl.gz"
        self.raw = b'{"id":"run-1"}\n'
        self.analyst.parent.mkdir(parents=True)
        self.analyst.write_bytes(gzip.compress(self.raw))
        oracle = self.bundle / "oracle/sentinel.json"
        oracle.parent.mkdir()
        oracle.write_text('{"answer":"never export this"}', encoding="utf-8")

        source = self.analyst.relative_to(self.bundle).as_posix()
        entry = {"path": source, "role": "analyst", "inflated_bytes": len(self.raw),
                 "content_sha256": sha256(self.raw).hexdigest(), "rows": 1}
        patcher = patch.object(release, "payloads", return_value=(
            {source: entry}, {release.release_path(source): entry}
        ))
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = patch.object(release, "local_metadata", return_value={
            "README.md": b"card\n", "schemas/dictionary.yaml": b"{}\n",
            "manifests/tasks.jsonl": b"{}\n", "evidence/summary.json": b"{}\n",
        })
        patcher.start()
        self.addCleanup(patcher.stop)
        self.inputs = release.source_data()

    def test_dry_run_and_recompressed_source_produce_same_candidate(self):
        planned = release.export(self.bundle, None, self.inputs, dry_run=True)
        self.assertFalse(self.output.exists())
        self.analyst.write_bytes(gzip.compress(self.raw, compresslevel=1))
        release.export(self.bundle, self.output, self.inputs)
        self.assertEqual(planned, (self.output / release.RELEASE).read_bytes())
        self.assertNotIn("oracle", json.loads(planned)["files"])
        self.assertFalse((self.output / "oracle").exists())
        release.validate(self.output, self.inputs)

    def test_changed_or_extra_source_is_rejected_before_output(self):
        extra = self.bundle / "analyst/unlisted.txt"
        extra.write_text("unexpected", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unexpected analyst payload"):
            release.export(self.bundle, self.output, self.inputs)
        extra.unlink()
        self.analyst.write_bytes(gzip.compress(self.raw.replace(b"run-1", b"run-2")))
        with self.assertRaisesRegex(ValueError, "content digest"):
            release.export(self.bundle, self.output, self.inputs)
        self.assertFalse(self.output.exists())

    def test_candidate_rejects_extra_paths_and_forged_metadata(self):
        release.export(self.bundle, self.output, self.inputs)
        extra = self.output / "runner"
        extra.mkdir()
        with self.assertRaisesRegex(ValueError, "Unlisted"):
            release.validate(self.output, self.inputs)
        extra.rmdir()
        card = self.output / "README.md"
        card.unlink()
        card.symlink_to(self.bundle / "oracle/sentinel.json")
        with self.assertRaisesRegex(ValueError, "nonregular"):
            release.validate(self.output, self.inputs)
        card.unlink()
        card.write_bytes(b"forged card\n")
        with self.assertRaisesRegex(ValueError, "metadata differs"):
            release.validate(self.output, self.inputs)

    def test_rehashed_candidate_payload_still_fails_the_source_pin(self):
        release.export(self.bundle, self.output, self.inputs)
        payload = "data/tables/runs/part-00000.jsonl"
        changed = self.raw.replace(b"run-1", b"run-2")
        (self.output / payload).write_bytes(changed)
        sums = self.output / release.CHECKSUMS
        sums.write_text(sums.read_text().replace(sha256(self.raw).hexdigest(),
                                                 sha256(changed).hexdigest()))
        with self.assertRaisesRegex(ValueError, "differs from the pinned freeze"):
            release.validate(self.output, self.inputs)

    def test_existing_destination_is_never_replaced(self):
        self.output.mkdir()
        with self.assertRaisesRegex(ValueError, "new output path"):
            release.export(self.bundle, self.output, self.inputs)
        self.assertTrue(self.output.is_dir())
