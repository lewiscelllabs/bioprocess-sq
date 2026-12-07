from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from review_fixture import ROOT
from build_hosted_review import public_manifest
from generate_review_packets import git
from preview_review_decisions import audit_path
from review_pr_summary import MAX_DETAILS, summarize, verify_patch
from submit_hosted_review import SubmissionError, apply_and_validate, make_patch, prepare_inputs


# This revision supports all five review statuses in both catalog schemas.
SOURCE_SHA = "a359f7832b246aad5d9dd256977e81d1521b3e38"

def decision(record_id, outcome):
    return {"record_id": record_id, "record_type": record_id.split("-")[0], "date": "2026-12-06",
            "decision": outcome, "rationale": "A <b>literal</b> **note** @someone #123",
            "evidence": "https://example.org/public", "exclusions": "", "objections": "", "equivalence": []}


class ReviewPRSummaryTest(unittest.TestCase):
    def proposal(self, *rows, legacy=False):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        repo = Path(temporary.name)
        git(repo, "clone", "--quiet", "--shared", str(ROOT), ".")
        git(repo, "checkout", "--detach", SOURCE_SHA)
        request = {"source_sha": SOURCE_SHA, "catalog_version": public_manifest(repo, SOURCE_SHA)["catalog_version"],
                   "scope_ids": sorted(row["record_id"] for row in rows), "decisions": list(rows)}
        export, digest = prepare_inputs(request, "reviewer")
        patch = make_patch(repo, export, "reviewer", SOURCE_SHA, legacy=legacy)
        apply_and_validate(repo, patch)
        return repo, export, f"scientific-review/private-intake/{digest}"

    def test_mixed_reviewed_and_deferred(self):
        repo, export, branch = self.proposal(decision("SQ-0005", "reviewed"), decision("SQI-0002", "deferred"))
        body = summarize(verify_patch(repo, SOURCE_SHA, export), export, "reviewer", branch)
        for expected in ("**Reviewed** (1)", "**Deferred** (1)", "SQ-0005", "SQI-0002",
                         "`pending` → `reviewed`", "`pending` → `deferred`",
                         "<details>", audit_path(export["review_name"]), "Submitted by @reviewer", "Validation"):
            self.assertIn(expected, body)
        for unsafe in ("<b>", "**note**", "@someone", "#123", "https://example.org/public"):
            self.assertNotIn(unsafe, body)
        self.assertIn("&#60;b&#62;", body)

    def test_deferral_only_and_audit_only(self):
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                repo, export, branch = self.proposal(decision("SQI-0002", "deferred"), legacy=legacy)
                body = summarize(verify_patch(repo, SOURCE_SHA, export), export, "reviewer", branch)
                self.assertIn("**Deferred** (1)", body)
                self.assertEqual("audit-only" in body, legacy)

    def test_unexpected_record_and_path_block_publication(self):
        repo, export, _ = self.proposal(decision("SQ-0005", "reviewed"))
        questions = repo / "catalog/questions.yaml"
        original = questions.read_text()
        before, marker, after = original.partition("id: SQ-0002\n")
        self.assertTrue(marker)
        questions.write_text(before + marker + after.replace("review_status:", "unexpected_status:", 1))
        with self.assertRaisesRegex(SubmissionError, "outside the audited decisions"):
            verify_patch(repo, SOURCE_SHA, export)
        questions.write_text(original)
        (repo / "unexpected.txt").write_text("Unexpected")
        with self.assertRaisesRegex(SubmissionError, "unexpected paths"):
            verify_patch(repo, SOURCE_SHA, export)

    def test_audit_status_mismatch_blocks_publication(self):
        repo, export, _ = self.proposal(decision("SQ-0005", "reviewed"))
        audit = repo / audit_path(export["review_name"])
        audit.write_text(audit.read_text().replace('"proposed_status": "reviewed"', '"proposed_status": "approved"'))
        with self.assertRaisesRegex(SubmissionError, "status mismatch"):
            verify_patch(repo, SOURCE_SHA, export)

    def test_private_reference_blocks_publication(self):
        row = decision("SQ-0005", "reviewed")
        row["evidence"] = "https://github.com/lewiscelllabs/bioprocess-sq-review-intake/issues/12"
        repo, export, _ = self.proposal(row)
        with self.assertRaisesRegex(SubmissionError, "Remove private intake references"):
            verify_patch(repo, SOURCE_SHA, export)

    def test_large_batch_bounds_rows_and_text(self):
        rows = [{**decision(f"SQ-{i:04}", "deferred"), "status_before": "pending",
                 "proposed_status": "deferred", "rationale": "!" * 4000, "evidence": "?" * 4000}
                for i in range(1, 1001)]
        record = {"decisions": rows, "advisory_findings": [],
                  "preflight": {"findings": [{"severity": "warning", "record_id": "SQ-0005", "rule": "example"}]}}
        body = summarize(record, {"review_name": "Large review", "source_sha": SOURCE_SHA}, "reviewer", "example")
        self.assertIn("**Deferred** (1000)", body)
        self.assertIn("Additional decisions appear in the full audit.", body)
        self.assertIn("warning · SQ&#45;0005 · example", body)
        self.assertEqual(body.count("Rationale"), MAX_DETAILS)
        self.assertLess(len(body), 60_000)
