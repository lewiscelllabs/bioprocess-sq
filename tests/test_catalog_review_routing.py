import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import request_catalog_review as routing

HEAD = "a" * 40
BASE = "b" * 40
REPO = "/repos/lewiscelllabs/bioprocess-sq"


class TestCatalogReviewRouting(unittest.TestCase):
    def route(self, *, changed=True, draft=False, author="contributor", members=(),
              teams=(), users=(), reviews=(), slug="moderators"):
        requests = []

        def api(path, token, payload=None):
            if path == f"{REPO}/pulls/42":
                self.assertEqual(token, "read")
                return {
                    "state": "open", "draft": draft,
                    "user": {"login": author, "type": "Bot" if author.endswith("[bot]") else "User"},
                    "base": {"ref": "main", "sha": BASE},
                    "head": {"sha": HEAD},
                }
            if path.startswith(f"/orgs/lewiscelllabs/teams/{slug}/memberships/"):
                self.assertEqual(token, "app")
                return {"state": "active" if path.rsplit("/", 1)[-1] in members else "pending"}
            if path.startswith(f"{REPO}/pulls/42/reviews?"):
                self.assertEqual(token, "read")
                return list(reviews)
            if path == f"{REPO}/pulls/42/requested_reviewers":
                self.assertEqual(token, "app")
                if payload:
                    requests.append(payload)
                return {"teams": teams, "users": users}
            self.fail(path)

        with (
            patch.object(routing, "api", side_effect=api),
            patch.object(routing, "catalog_changed", return_value=changed),
            patch.dict(os.environ, CATALOG_SIGNOFF_TEAM=slug),
        ):
            routing.route(42, REPO, "read", "app")
        return requests

    def test_ready_catalog_requests_configured_team(self):
        for author in ("contributor", "publication-app[bot]"):
            self.assertEqual(self.route(author=author, slug="configured-team"),
                             [{"team_reviewers": ["configured-team"]}])

    def test_no_request_for_docs_drafts_or_moderator_authors(self):
        self.assertEqual(self.route(changed=False, slug=""), [])
        self.assertEqual(self.route(draft=True, slug=""), [])
        self.assertEqual(self.route(author="member", members=["member"]), [])

    def test_pending_team_or_moderator_prevents_repeat_request(self):
        self.assertEqual(self.route(teams=[{"slug": "moderators"}]), [])
        self.assertEqual(self.route(members=["member"], users=[{"login": "member", "type": "User"}]), [])

    def test_current_moderator_approval_prevents_repeat_request(self):
        review = {"user": {"login": "member", "type": "User"}, "state": "APPROVED", "commit_id": HEAD}
        self.assertEqual(self.route(members=["member"], reviews=[review]), [])
        review["commit_id"] = BASE
        self.assertEqual(self.route(members=["member"], reviews=[review]), [{"team_reviewers": ["moderators"]}])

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
                with patch.object(routing, "git", side_effect=git):
                    self.assertTrue(routing.catalog_changed(42, base, head))
