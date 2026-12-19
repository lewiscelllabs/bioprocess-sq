import contextlib
import io
from pathlib import Path
import tempfile
import unittest

import yaml

from scripts.generate_catalog_summary import BEGIN, END, build_summary, main, replace_summary


class CatalogSummaryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.catalog = Path(temporary.name)
        self.rows = {
            "objectives": [{"id": "obj1"}],
            "domains": [{"id": "dom1"}],
            "patterns": [{"id": "SQP-0001"}],
            "questions": [
                {"id": "SQ-0001", "scope": "core-upstream"},
                {"id": "SQ-0002", "scope": "extension"},
            ],
            "instances": [
                {"id": "SQI-0001", "question_id": "SQ-0001"},
                {"id": "SQI-0002", "question_id": "SQ-0001"},
            ],
            "evaluations": [
                {"id": "EVAL-0001", "execution_status": "executed-synthetic"},
                {"id": "EVAL-0002", "execution_status": "planned"},
            ],
            "supporting": [{"id": "SQ-0003"}],
        }
        for key in self.rows:
            self.write_collection(key)
        self.readme = self.catalog / "README.md"
        self.readme.write_text(f"Intro\n{BEGIN}\nOld summary\n{END}\n\nManual notes", encoding="utf-8")

    def write_collection(self, key, **overrides):
        document = {
            "schema_version": "1.0",
            "catalog_version": "2.0-review",
            "status": "pending",
            key: self.rows[key],
        }
        document.update(overrides)
        (self.catalog / f"{key}.yaml").write_text(yaml.safe_dump(document), encoding="utf-8")

    def test_counts_and_distinct_coverage_follow_records(self):
        summary = build_summary(self.catalog)
        self.assertIn("[questions.yaml](questions.yaml) | 2 |", summary)
        self.assertIn("[supporting.yaml](supporting.yaml) | 1 |", summary)
        self.assertIn("`core-upstream` (1), `extension` (1)", summary)
        self.assertIn("1 / 2", summary)
        self.assertIn("`executed-synthetic` (1), `planned` (1)", summary)

        self.rows["questions"].append({"id": "SQ-0004", "scope": "extension"})
        self.rows["instances"][1]["question_id"] = "SQ-0004"
        self.rows["evaluations"][0]["execution_status"] = "planned"
        self.rows["supporting"].clear()
        for key in ("questions", "instances", "evaluations", "supporting"):
            self.write_collection(key)
        summary = build_summary(self.catalog)
        self.assertIn("[questions.yaml](questions.yaml) | 3 |", summary)
        self.assertIn("[supporting.yaml](supporting.yaml) | 0 |", summary)
        self.assertIn("`extension` (2)", summary)
        self.assertIn("2 / 3", summary)
        self.assertIn("`planned` (2)", summary)
        self.assertNotIn("executed-synthetic", summary)

    def test_check_and_idempotency(self):
        original = self.readme.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()) as error:
            self.assertEqual(main(["--check"], catalog=self.catalog), 1)
        self.assertIn("summary is stale", error.getvalue())
        self.assertEqual(self.readme.read_bytes(), original)

        self.assertEqual(main([], catalog=self.catalog), 0)
        generated = self.readme.read_bytes()
        self.assertTrue(generated.startswith(f"Intro\n{BEGIN}\n".encode()))
        self.assertTrue(generated.endswith(f"{END}\n\nManual notes".encode()))
        self.assertEqual(main(["--check"], catalog=self.catalog), 0)
        self.assertEqual(main([], catalog=self.catalog), 0)
        self.assertEqual(self.readme.read_bytes(), generated)

    def test_invalid_markers(self):
        for readme in ("Text only", BEGIN, f"{END}\n{BEGIN}", f"{BEGIN}\n{BEGIN}\n{END}"):
            with self.subTest(readme=readme), self.assertRaisesRegex(ValueError, "summary markers"):
                replace_summary(readme, "New summary")

    def test_crlf_and_surrounding_bytes_survive(self):
        original = f"Intro\r\n{BEGIN}\r\nOld\r\n{END}\r\nManual"
        expected = f"Intro\r\n{BEGIN}\r\nNew\r\nSummary\r\n{END}\r\nManual"
        self.assertEqual(replace_summary(original, "New\nSummary"), expected)

    def test_invalid_inputs_fail_without_editing_readme(self):
        path = self.catalog / "supporting.yaml"
        original = self.readme.read_bytes()
        cases = [
            (None, "supporting.yaml"),
            ("supporting: [", "invalid YAML"),
            ("supporting: {}", "supporting array"),
        ]
        for document, message in cases:
            with self.subTest(document=document), contextlib.redirect_stderr(io.StringIO()) as error:
                if document is None:
                    path.unlink()
                else:
                    path.write_text(document, encoding="utf-8")
                self.assertEqual(main([], catalog=self.catalog), 1)
                self.assertIn(message, error.getvalue())
                self.assertEqual(self.readme.read_bytes(), original)

    def test_metadata_must_agree_across_collections(self):
        for field in ("catalog_version", "schema_version", "status"):
            with self.subTest(field=field):
                self.write_collection("supporting", **{field: "mismatch"})
                with self.assertRaisesRegex(ValueError, f"inconsistent {field}"):
                    build_summary(self.catalog)

    def test_duplicate_ids_within_and_across_collections(self):
        for records in ([{"id": "SQ-0001"}], self.rows["supporting"] * 2):
            with self.subTest(records=records):
                self.write_collection("supporting", supporting=records)
                with self.assertRaisesRegex(ValueError, "duplicate ID"):
                    build_summary(self.catalog)

    def test_instances_must_reference_canonical_questions(self):
        self.rows["instances"][0]["question_id"] = "SQ-0003"
        self.write_collection("instances")
        with self.assertRaisesRegex(ValueError, "unknown canonical question"):
            build_summary(self.catalog)


class V1SummaryTests(unittest.TestCase):
    def test_live_catalog_and_pinned_evidence_refresh_independently(self):
        import json
        import shutil
        from scripts.generate_catalog_summary import build_v1_summary

        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(source / "catalog", root / "catalog")
            paths = [
                "README.md", "review/terroir/reuse-assessment.json",
                "review/terroir/core-contract.json",
                "review/miaybe-proposal/provisional-specification.json",
                "review/miaybe-proposal/reporting-interface.json",
                "review/requirements/registry.json", "benchmarks/results.json",
                "benchmarks/characterization_results.json",
            ]
            manifest = json.loads((source / paths[1]).read_text())
            for path in set(paths) | set(manifest["pins"]):
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source / path, target)

            catalog = root / "catalog"
            self.assertEqual(main(["--check"], catalog=catalog, v1=True), 0)
            old_readme = (root / "README.md").read_bytes()
            old_summary = (catalog / "README.md").read_bytes()
            questions = catalog / "questions.yaml"
            document = yaml.safe_load(questions.read_text())
            question_count = len(document["questions"]) + 1
            document["questions"].append({"id": "SQ-99999", "scope": "extension"})
            questions.write_text(yaml.safe_dump(document))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["--check"], catalog=catalog, v1=True), 1)
            self.assertEqual(main([], catalog=catalog, v1=True), 0)
            self.assertNotEqual((catalog / "README.md").read_bytes(), old_summary)
            new_readme = (root / "README.md").read_text()
            self.assertIn(f"{question_count} canonical SQs", new_readme)
            self.assertIn(f"{manifest['summary']['untested']}/{manifest['summary']['sqi']} snapshot SQIs", new_readme)
            self.assertNotEqual(new_readme.encode(), old_readme)

            # A different accepted aggregate updates the displayed evidence,
            # not the catalog counts or the underlying pinned source bytes.
            evidence = root / paths[1]
            manifest["summary"]["matched"] -= 1
            manifest["summary"]["abstained"] += 1
            evidence.write_text(json.dumps(manifest))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["--check"], catalog=catalog, v1=True), 1)
            self.assertEqual(main([], catalog=catalog, v1=True), 0)
            self.assertIn(f"{manifest['summary']['matched']} independently matched and "
                          f"{manifest['summary']['abstained']} justified abstentions",
                          (root / "README.md").read_text())
            generated = (root / "README.md").read_bytes()
            self.assertEqual(main([], catalog=catalog, v1=True), 0)
            self.assertEqual(main(["--check"], catalog=catalog, v1=True), 0)
            self.assertEqual((root / "README.md").read_bytes(), generated)

            pin = root / next(iter(manifest["pins"]))
            pin.write_bytes(pin.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "pin mismatch"):
                build_v1_summary(root)
