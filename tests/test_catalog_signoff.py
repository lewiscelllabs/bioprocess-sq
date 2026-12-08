import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from scripts import check_catalog_signoff as policy

HEAD = "a" * 40
BASE = "b" * 40
REPO = "/repos/lewiscelllabs/bioprocess-sq"


def comment(login, sha=HEAD, actor_type="User"):
    return {"user": {"login": login, "type": actor_type}, "body": f"/catalog-signoff {sha}"}


class TestCatalogSignoff(unittest.TestCase):
    def run_policy(self, *, changed=True, comments=(), members=(), author="member",
                   membership_error=None, current_head=HEAD, team="test-moderators"):
        statuses = []
        pr_reads = 0

        def api(path, token, payload=None):
            nonlocal pr_reads
            if path == f"{REPO}/pulls/42":
                pr_reads += 1
                return {
                    "state": "open", "user": {"login": author},
                    "base": {"ref": "main", "sha": BASE},
                    "head": {"sha": HEAD if pr_reads == 1 else current_head},
                }
            if path == f"{REPO}/statuses/{HEAD}":
                self.assertEqual(token, "app")
                statuses.append(payload["state"])
            elif path.startswith(f"{REPO}/issues/42/comments?"):
                self.assertEqual(token, "read")
                return list(comments)
            elif path.startswith(f"/orgs/lewiscelllabs/teams/{team}/memberships/"):
                self.assertEqual(token, "app")
                if membership_error:
                    raise HTTPError(path, membership_error, "Unavailable", {}, None)
                return {"state": "active" if path.rsplit("/", 1)[-1] in members else "pending"}
            else:
                self.fail(path)

        with (
            patch.object(policy, "api", side_effect=api),
            patch.object(policy, "catalog_changed", return_value=changed),
            patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com", GITHUB_RUN_ID="1",
                       CATALOG_SIGNOFF_TEAM=team),
        ):
            if membership_error == 403:
                with self.assertRaises(HTTPError):
                    policy.evaluate(42, REPO, "read", "app")
            elif changed and not team:
                with self.assertRaisesRegex(ValueError, "CATALOG_SIGNOFF_TEAM"):
                    policy.evaluate(42, REPO, "read", "app")
            else:
                policy.evaluate(42, REPO, "read", "app")
        self.assertEqual(statuses[0], "pending")
        return statuses[-1]

    def test_docs_only(self):
        self.assertEqual(self.run_policy(changed=False, team=""), "success")

    def test_missing_team_fails_closed(self):
        self.assertEqual(self.run_policy(team=""), "failure")

    def test_member_self_signoff(self):
        self.assertEqual(self.run_policy(comments=[comment("member")], members=["member"]), "success")

    def test_external_author_needs_member(self):
        self.assertEqual(self.run_policy(author="external", comments=[comment("external")]), "failure")
        self.assertEqual(self.run_policy(author="external", comments=[comment("member")],
                                         members=["member"]), "success")

    def test_old_and_changed_head(self):
        self.assertEqual(self.run_policy(comments=[comment("member", BASE)],
                                         members=["member"]), "failure")
        self.assertEqual(self.run_policy(comments=[comment("member")], members=["member"],
                                         current_head=BASE), "failure")

    def test_missing_membership_fails_closed(self):
        for code, expected in [(403, "error"), (404, "failure")]:
            with self.subTest(code=code):
                self.assertEqual(self.run_policy(comments=[comment("member")],
                                                 membership_error=code), expected)

    def test_review_bot_pr_requires_human_member(self):
        author = "publication-app[bot]"
        self.assertEqual(self.run_policy(author=author), "failure")
        self.assertEqual(self.run_policy(author=author, comments=[comment(author, actor_type="Bot")],
                                         members=[author]), "failure")
        self.assertEqual(self.run_policy(author=author, comments=[comment("member")],
                                         members=["member"]), "success")

    def test_deleted_and_renamed_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)

            def git(*args):
                if args[0] == "fetch":
                    return b""
                return subprocess.check_output(["git", "-C", folder, *args], stderr=subprocess.PIPE)

            git("init", "-q")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.com")
            (directory / "catalog").mkdir()
            catalog = directory / "catalog" / "odd\nfile.yaml"
            external = directory / "outside.yaml"
            catalog.write_text("catalog\n")
            external.write_text("outside\n")
            git("add", ".")
            git("commit", "-qm", "base")
            base = git("rev-parse", "HEAD").decode().strip()
            for operation in (lambda: catalog.unlink(), lambda: catalog.rename(directory / "moved.yaml"),
                              lambda: external.rename(directory / "catalog" / "moved.yaml")):
                git("reset", "--hard", base)
                operation()
                git("add", "-A")
                git("commit", "-qm", "change")
                head = git("rev-parse", "HEAD").decode().strip()
                with patch.object(policy, "git", side_effect=git):
                    self.assertTrue(policy.catalog_changed(42, base, head))
