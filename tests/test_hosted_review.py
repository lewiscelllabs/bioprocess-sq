import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from build_hosted_review import public_manifest
from generate_review_packets import ROOT, git
from submit_hosted_review import SubmissionError, make_patch, prepare_inputs, submit


class HostedReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sha = git(ROOT, "rev-parse", "HEAD").decode().strip()
        cls.manifest = public_manifest(ROOT, cls.sha)
        ids = [row["id"] for row in cls.manifest["scope"]["include"]]
        cls.sq = next(key for key in ids if key.startswith("SQ-"))
        cls.sqi = next(key for key in ids if key.startswith("SQI-"))

    def request(self, *pairs):
        return {"source_sha": self.sha, "catalog_version": self.manifest["catalog_version"], "decisions": [
            {"record_id": key, "record_type": key.split("-")[0], "reviewer": "spoofed",
             "date": "2026-12-06", "decision": status, "rationale": "Synthetic smoke-test decision.",
             "evidence": "Commit-pinned public packet.", "exclusions": "", "objections": "", "equivalence": []}
            for key, status in pairs
        ]}

    def test_out_of_scope_version_and_invalid_disposition(self):
        request = self.request(("SQ-999999", "deferred"))
        export, _ = prepare_inputs(request, "reviewer")
        with self.assertRaisesRegex(SubmissionError, "public pending queue"):
            make_patch(ROOT, export, "reviewer", self.sha)
        with self.assertRaisesRegex(ValueError, "invalid or incomplete"):
            prepare_inputs(self.request((self.sq, "rejected")), "reviewer")
        request = self.request((self.sq, "reviewed"))
        request["catalog_version"] = "wrong-version"
        export, _ = prepare_inputs(request, "reviewer")
        with self.assertRaisesRegex(ValueError, "catalog version"):
            make_patch(ROOT, export, "reviewer", self.sha)

    def test_single_record_deferral_has_only_audit(self):
        export, _ = prepare_inputs(self.request((self.sqi, "deferred")), "reviewer")
        patch = make_patch(ROOT, export, "reviewer", self.sha)
        self.assertEqual(patch.count("diff --git"), 1)
        self.assertIn('"decision": "deferred"', patch)
        self.assertIn('"reviewer": "reviewer"', patch)
        self.assertNotIn("spoofed", patch)

    def test_permissions_checked_before_any_git_write(self):
        def api(path, token, data=None):
            return {"login": "reviewer"} if path == "/user" else {
                "private": False, "default_branch": "main", "permissions": {"push": False}}
        with self.assertRaisesRegex(SubmissionError, "write access"):
            submit("token", self.request((self.sq, "reviewed")), api=api, remote="/nonexistent")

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
                if path == "/user":
                    return {"login": "reviewer"}
                if path.endswith("/bioprocess-sq"):
                    return {"private": False, "default_branch": "main", "permissions": {"push": True}}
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
                submit("token", request, api=api, remote=str(remote))
            self.assertEqual(submit("token", request, api=api, remote=str(remote)), url)
            self.assertEqual(submit("token", request, api=api, remote=str(remote)), url)
            self.assertEqual(len(prs), 1)
            paths = git(remote, "diff", "--name-only", "main", "refs/pull/1/head").decode().splitlines()
            self.assertEqual({path for path in paths if not path.startswith("review/decisions/")},
                             {"catalog/questions.yaml", "catalog/instances.yaml", "docs/instance_index.tsv"})
            audit = next(path for path in paths if path.startswith("review/decisions/"))
            content = git(remote, "show", f"refs/pull/1/head:{audit}").decode()
            record = json.loads(content.split("```json\n")[1].split("\n```")[0])
            self.assertEqual({row["record_id"]: row["proposed_status"] for row in record["decisions"]},
                             {self.sq: "reviewed", self.sqi: "approved"})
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
                submit("token", self.request((self.sq, "deferred")), api=api, remote=str(remote))


if __name__ == "__main__":
    unittest.main()
