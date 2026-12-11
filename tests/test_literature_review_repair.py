import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import repair_literature_priority_reviews as repair
import run_literature_priority_assessment as runner


class LiteratureReviewRepairTest(unittest.TestCase):
    def test_preview_and_paid_followup_preserve_the_original_run(self):
        flagged = {"value": None, "pmids": [], "status": "invalid_model_output", "rationale": "Invalid citation."}
        valid = {"value": 1, "pmids": ["123"], "rationale": "Relevant evidence."}
        result = {"dimensions_scored": 2, "rows": [
            {"sq_id": "SQ-0080", "catalog_commit": "pin", "proposer_model": "test", "critic_model": "test",
             "candidate_pmids": ["123"], "scores": {"demand": flagged, "actionability": valid}},
            {"sq_id": "SQ-0081", "catalog_commit": "pin", "scores": {"demand": valid}},
        ]}
        score = {"value": 2, "pmids": ["456"], "rationale": "Relevant evidence in the expanded packet."}
        model_response = {"rows": [{"sq_id": "SQ-0080", "scores": {"demand": score}}]}
        protocol = {"catalog_commit": "pin", "anchors": {"demand": [], "actionability": []}, "time_windows": {}}
        questions = {"SQ-0080": {"question": "What affects temperature?", "signature": {}}}
        records = {pmid: {"pmid": pmid, "abstract": "Temperature effects."} for pmid in ("123", "456", "789")}
        records["123"]["abstract"] = "Baseline study."

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "run").mkdir()
            repair.write_json(directory / "run" / "manifest.json", {"recent_end": "2026-01-01"})
            repair.write_json(directory / "priority-reviews.json", result)
            repair.write_json(directory / "pubmed-cache.json", records)
            (directory / "run" / "screening.tsv").write_text(
                "pmid\tdisposition\n123\tselected\n456\tselected\n789\texcluded_preliminary\n", encoding="utf-8",
            )
            response = json.dumps({
                "model": "test", "choices": [
                    {"finish_reason": "stop", "message": {"content": json.dumps(model_response)}},
                ],
            }).encode()
            command = ["repair.py", "--out-dir", tmp]
            with patch.object(repair, "PROTOCOL_DIR", directory), patch.object(repair, "read_yaml", return_value=protocol), \
                    patch.object(repair, "load_catalog", return_value=questions), \
                    patch.object(runner, "http", return_value=response) as api, \
                    patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}), patch("builtins.print"):
                with patch.object(sys, "argv", command):
                    repair.main()
                    self.assertEqual(api.call_count, 0)
                with patch.object(sys, "argv", [*command, "--apply"]):
                    repair.main()
                    repair.main()
                self.assertEqual(api.call_count, 2)
                request = json.loads(json.loads(api.call_args_list[0].args[0].data)["messages"][1]["content"])
                self.assertEqual(request["rubric"]["dimensions"], ["demand"])
                self.assertEqual([article["pmid"] for article in request["questions"][0]["articles"]], ["123", "456"])

            self.assertEqual(repair.read_json(directory / "priority-reviews.json"), result)
            output = repair.read_json(directory / "priority-reviews-repaired.json")
            self.assertEqual(output["dimensions_scored"], 3)
            self.assertEqual(output["rows"][1], result["rows"][1])
            repaired = output["rows"][0]
            self.assertEqual(repaired["scores"], {"demand": score, "actionability": valid})
            self.assertEqual(repaired["followup_review"]["original_scores"]["demand"], flagged)
