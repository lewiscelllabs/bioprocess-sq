import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_literature_priority_assessment as runner


class LiteratureAssessmentRunnerTest(unittest.TestCase):
    def setUp(self):
        self.packets = [{"sq_id": "SQ-0001", "articles": [{"pmid": "1234"}]}]
        self.rubric = {
            "catalog_commit": "catalog-pin",
            "dimensions": ["demand", "actionability", "generalizability", "unmet_need", "economic_value"],
        }
        scores = {
            name: {"value": None, "pmids": [], "rationale": "Evidence is missing."}
            for name in self.rubric["dimensions"]
        }
        scores["demand"] = {"value": 1, "pmids": ["1234"], "rationale": "A single study supports activity."}
        self.response = {"rows": [{"sq_id": "SQ-0001", "scores": scores}]}

    def test_rejects_invented_citations_and_unsupported_numbers(self):
        for bad_pmids in (["9999"], []):
            response = copy.deepcopy(self.response)
            response["rows"][0]["scores"]["demand"]["pmids"] = bad_pmids
            scores, errors = runner.inspect_response(response, self.packets, self.rubric["dimensions"])
            self.assertIn(("SQ-0001", "demand"), errors)
            self.assertNotIn("demand", scores["SQ-0001"])

    def test_completed_batches_resume_without_additional_model_calls(self):
        result = {
            "model": "test-model",
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(self.response)}}],
        }
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner, "http", return_value=json.dumps(result).encode()) as api:
            args = ("test-key", "test-model", "test-model", self.packets, self.rubric, Path(tmp))
            first = list(runner.assess_batch(*args))
            second = list(runner.assess_batch(*args))
        self.assertEqual(api.call_count, 2)
        self.assertEqual(first, second)
        self.assertIsNone(first[0]["scores"]["economic_value"]["value"])
        self.assertEqual(first[0]["scores"]["demand"]["pmids"], ["1234"])

    def test_normalizes_lossless_json_variations(self):
        entry = {"value": 1.0, "pmids": [1234, "1234"], "rationale": "One eligible study."}
        self.assertEqual(runner.normalize_entry(entry, {"1234"}), {
            "value": 1, "pmids": ["1234"], "rationale": "One eligible study.",
        })
        entry["value"] = None
        self.assertEqual(runner.normalize_entry(entry, {"1234"})["pmids"], [])

    def test_retry_targets_invalid_entry_and_keeps_other_valid_scores(self):
        broken = copy.deepcopy(self.response)
        corrected = copy.deepcopy(self.response)
        broken["rows"][0]["scores"]["demand"]["pmids"] = ["9999"]
        corrected["rows"][0]["scores"]["actionability"].update(
            value=2, pmids=["1234"], rationale="A different assessment."
        )
        calls = []

        def response(req, timeout):
            calls.append(json.loads(json.loads(req.data)["messages"][1]["content"]))
            content = broken if len(calls) == 1 else corrected
            return self.api_response(content)

        with patch.object(runner, "http", side_effect=response):
            result = runner.review_model("test-key", "test-model", self.packets, self.rubric)
        self.assertEqual(calls[1]["invalid_entries"][0]["dimension"], "demand")
        self.assertEqual(result["scores"]["SQ-0001"]["demand"]["pmids"], ["1234"])
        self.assertIsNone(result["scores"]["SQ-0001"]["actionability"]["value"])

    def test_persistent_invalid_citation_is_explicitly_flagged(self):
        broken = copy.deepcopy(self.response)
        broken["rows"][0]["scores"]["demand"]["pmids"] = ["9999"]
        with patch.object(runner, "http", return_value=self.api_response(broken)) as api:
            with patch("sys.stderr"):
                result = runner.review_model("test-key", "test-model", self.packets, self.rubric)
        self.assertEqual(api.call_count, 2)
        entry = result["scores"]["SQ-0001"]["demand"]
        self.assertIsNone(entry["value"])
        self.assertEqual(entry["pmids"], [])
        self.assertEqual(entry["status"], "invalid_model_output")

    @staticmethod
    def api_response(content):
        return json.dumps({
            "model": "test-model",
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(content)}}],
        }).encode()
