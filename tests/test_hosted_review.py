import json
import subprocess
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from build_hosted_review import public_manifest
from intake_review_issue import process, read_submission
from generate_review_packets import ROOT, build_review, git
from submit_hosted_review import SubmissionError, make_patch, prepare_inputs, submit
from review_fixture import SOURCE_SHA


class CurrentCatalogReviewSmokeTest(unittest.TestCase):
    def test_public_queue_reflects_source_records_and_preflight_preserves_packets(self):
        sha = git(ROOT, "rev-parse", "HEAD").decode().strip()
        manifest = public_manifest(ROOT, sha)
        plain = build_review(ROOT, manifest, sha)
        review = build_review(ROOT, manifest, sha, preflight=True)
        self.assertEqual({key: value for key, value in review.items() if key != "preflight"}, plain)
        self.assertEqual(review["preflight"]["source_sha"], sha)

        expected = {}
        for collection in ("questions", "instances"):
            source = yaml.safe_load(git(ROOT, "show", f"{sha}:catalog/{collection}.yaml"))
            expected.update({
                row["id"]: row["review_status"] for row in source[collection]
            })
        for row in manifest["scope"]["exclude"]:
            del expected[row["id"]]
        self.assertEqual({row["id"]: row["review_status"] for row in review["queue"]}, expected)
        self.assertEqual(set(review["packets"]), set(expected))


class HostedReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sha = SOURCE_SHA
        cls.manifest = public_manifest(ROOT, cls.sha)
        cls.sq = "SQ-0001"
        cls.sqi = "SQI-0001"

    def request(self, *pairs):
        return {"source_sha": self.sha, "catalog_version": self.manifest["catalog_version"],
                "scope_ids": sorted(key for key, _ in pairs), "decisions": [
            {"record_id": key, "record_type": key.split("-")[0], "reviewer": "@selected-account",
             "date": "2026-12-06", "decision": status, "rationale": "Synthetic smoke-test decision.",
             "evidence": "Commit-pinned public packet.", "exclusions": "", "objections": "", "equivalence": []}
            for key, status in pairs
        ]}

    def test_out_of_scope_version_and_invalid_disposition(self):
        request = self.request(("SQ-999999", "deferred"))
        export, _ = prepare_inputs(request, "reviewer")
        with self.assertRaisesRegex(SubmissionError, "public review scope"):
            make_patch(ROOT, export, "reviewer", self.sha)
        with self.assertRaisesRegex(ValueError, "invalid or incomplete"):
            prepare_inputs(self.request((self.sq, "invalid")), "reviewer")
        request = self.request((self.sq, "reviewed"))
        request["catalog_version"] = "wrong-version"
        export, _ = prepare_inputs(request, "reviewer")
        with self.assertRaisesRegex(ValueError, "catalog version"):
            make_patch(ROOT, export, "reviewer", self.sha)

    def test_single_record_deferral_updates_catalog_and_audit(self):
        export, _ = prepare_inputs(self.request((self.sqi, "deferred")), "reviewer")
        patch = make_patch(ROOT, export, "reviewer", self.sha)
        self.assertEqual(patch.count("diff --git"), 2)
        self.assertIn("+  review_status: deferred", patch)
        self.assertIn('"decision": "deferred"', patch)
        self.assertIn('"reviewer": "reviewer"', patch)
        self.assertNotIn("@selected-account", patch)

    def test_audited_deferral_and_later_merged_decisions(self):
        with TemporaryDirectory() as directory:
            checkout = Path(directory)
            git(checkout, "clone", "--quiet", "--no-local", str(ROOT), ".")
            git(checkout, "checkout", "--detach", self.sha)
            before = build_review(checkout, self.manifest, self.sha)
            statuses = {row["id"]: row["review_status"] for row in before["queue"]}
            self.assertEqual(statuses[self.sqi], "pending")
            self.assertIsNone(before["packets"][self.sqi]["prior_decision"])

            def apply(pairs, source, name):
                request = self.request(*pairs)
                request["source_sha"] = source
                export, _ = prepare_inputs(request, "reviewer")
                patch = make_patch(checkout, export, "reviewer", source)
                subprocess.run(["git", "apply"], cwd=checkout, input=patch.encode(), check=True)
                git(checkout, "add", ".")
                git(checkout, "-c", "user.name=Test", "-c", "user.email=test@example.test", "commit", "-m", name)
                sha = git(checkout, "rev-parse", "HEAD").decode().strip()
                review = build_review(checkout, public_manifest(checkout, sha), sha)
                return sha, review

            sha, first = apply([(self.sq, "reviewed"), (self.sqi, "deferred")], self.sha, "Initial review")
            self.assertEqual(first["packets"][self.sqi]["prior_decision"]["decision"], "deferred")
            _, later = apply([(self.sq, "approved"), (self.sqi, "rejected")], sha, "Review resumed")
            self.assertEqual(later["packets"][self.sqi]["prior_decision"]["decision"], "rejected")
            after = {row["id"]: row["review_status"] for row in later["queue"]}
            self.assertEqual(after, {**statuses, self.sq: "approved", self.sqi: "rejected"})

    def test_permissions_checked_before_any_git_write(self):
        def api(path, token, data=None):
            self.assertTrue(path.endswith("/collaborators/reviewer/permission"))
            return {"permission": "read"}
        with self.assertRaisesRegex(SubmissionError, "write access"):
            submit("token", self.request((self.sq, "reviewed")), "reviewer", 123, api=api, remote="/nonexistent")

    def test_issue_intake_uses_event_author_and_posts_result(self):
        payload = self.request((self.sq, "reviewed"))
        issue = {
            "title": "[Scientific review] SQ",
            "user": {"login": "actual-reviewer", "type": "User"},
            "number": 123,
            "body": "### Review decisions\n\n```json\n" + json.dumps(payload) + "\n```",
        }
        event = {"action": "opened", "repository": {"full_name": "lewiscelllabs/bioprocess-sq",
                 "private": False, "default_branch": "main"}, "issue": issue}
        comments = []

        def api(path, token, data):
            self.assertTrue(path.endswith("/issues/123/comments"))
            comments.append(data["body"])

        def submitter(token, request, login, number, *, api):
            self.assertEqual((token, request, login, number), ("token", payload, "actual-reviewer", 123))
            return "https://github.com/lewiscelllabs/bioprocess-sq/pull/2"

        self.assertTrue(process(event, "token", api=api, submitter=submitter))
        self.assertIn("/pull/2", comments[-1])
        issue["body"] = "Edited, incomplete payload"
        self.assertFalse(process(event, "token", api=api, submitter=submitter))
        self.assertIn("fresh prefilled issue", comments[-1])
        with self.assertRaisesRegex(SubmissionError, "smaller batch"):
            read_submission("a" * 60_001)
        payload["scope_ids"] = []
        with self.assertRaisesRegex(SubmissionError, "Selected IDs"):
            prepare_inputs(payload, "actual-reviewer")

    def test_mixed_submission_pr_failure_retry_and_stale_evidence(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            remote = root / "remote.git"
            git(root, "init", "--bare", str(remote))
            git(ROOT, "push", str(remote), f"{self.sha}:refs/heads/main")
            prs = []
            fail = True
            url = "https://github.com/lewiscelllabs/bioprocess-sq/pull/1"

            def api(path, token, data=None):
                nonlocal fail
                if path.endswith("/collaborators/reviewer/permission"):
                    return {"permission": "write"}
                if data is None:
                    return prs
                if fail:
                    fail = False
                    raise SubmissionError("Simulated PR failure after branch push")
                branch = "refs/heads/" + data["head"]
                git(remote, "update-ref", "refs/pull/1/head", git(remote, "rev-parse", branch).decode().strip())
                prs.append({"number": 1, "html_url": url})
                return prs[0]

            request = self.request((self.sq, "reviewed"), (self.sqi, "approved"))
            with self.assertRaisesRegex(SubmissionError, "Simulated PR failure"):
                submit("token", request, "reviewer", 123, api=api, remote=str(remote))
            self.assertEqual(submit("token", request, "reviewer", 123, api=api, remote=str(remote)), url)
            self.assertEqual(submit("token", request, "reviewer", 123, api=api, remote=str(remote)), url)
            self.assertEqual(submit("token", request, "reviewer", 124, api=api, remote=str(remote)), url)
            self.assertEqual(len(prs), 1)
            paths = git(remote, "diff", "--name-only", "main", "refs/pull/1/head").decode().splitlines()
            self.assertEqual({path for path in paths if not path.startswith("review/decisions/")},
                             {"catalog/questions.yaml", "catalog/instances.yaml", "docs/instance_index.tsv"})
            audit = next(path for path in paths if path.startswith("review/decisions/"))
            content = git(remote, "show", f"refs/pull/1/head:{audit}").decode()
            record = json.loads(content.split("```json\n")[1].split("\n```")[0])
            self.assertEqual({row["record_id"]: row["proposed_status"] for row in record["decisions"]},
                             {self.sq: "reviewed", self.sqi: "approved"})
            self.assertTrue(record["submission_issue"].endswith("/issues/123"))
            self.assertRegex(record["manifest_sha256"], "[a-f0-9]{64}")
            self.assertRegex(record["export_sha256"], "[a-f0-9]{64}")

            checkout = root / "maintainer"
            git(root, "clone", "--branch", "main", str(remote), str(checkout))
            path = checkout / "catalog/questions.yaml"
            path.write_bytes(path.read_bytes() + b"\n# Simulated evidence change\n")
            git(checkout, "add", "catalog/questions.yaml")
            git(checkout, "-c", "user.name=Test", "-c", "user.email=test@example.test", "commit", "-m", "Change evidence")
            git(checkout, "push", "origin", "main")
            prs.clear()
            with self.assertRaisesRegex(ValueError, "evidence is stale"):
                submit("token", self.request((self.sq, "deferred")), "reviewer", 125, api=api, remote=str(remote))


if __name__ == "__main__":
    unittest.main()
