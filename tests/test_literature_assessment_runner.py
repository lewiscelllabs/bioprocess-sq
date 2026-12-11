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
            with self.assertRaisesRegex(ValueError, "Invalid demand"):
                runner.validate_response(response, self.packets, self.rubric["dimensions"])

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
