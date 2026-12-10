import io
import json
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
MERGE = "c" * 40
REPO = "/repos/lewiscelllabs/bioprocess-sq"


def review(login, sha=HEAD, state="APPROVED", actor_type="User", body=None):
    return {"user": {"login": login, "type": actor_type}, "state": state, "commit_id": sha, "body": body}


class TestCatalogSignoff(unittest.TestCase):
    def run_policy(self, *, changed=True, reviews=(), members=(), author="contributor",
                   membership_error=None, current_head=HEAD, team="test-moderators", signal_changed=False,
                   requested=None, expect_request=None, draft=False, routing_error=False):
        statuses = []
        requests = []
        pr_reads = 0

        def api(path, token, payload=None):
            nonlocal pr_reads
            if path == f"{REPO}/pulls/42":
                pr_reads += 1
                return {
                    "state": "open", "draft": draft, "mergeable": True, "merge_commit_sha": MERGE,
                    "user": {"login": author, "type": "Bot" if author.endswith("[bot]") else "User"},
                    "base": {"ref": "main", "sha": BASE},
                    "head": {"sha": HEAD if pr_reads == 1 else current_head},
                }
            if path == f"{REPO}/statuses/{MERGE}":
                self.assertEqual(token, "app")
                self.assertEqual(payload["context"], "catalog-moderator-signoff")
                statuses.append(payload["state"])
            elif path.startswith(f"{REPO}/pulls/42/reviews?"):
                self.assertEqual(token, "read")
                return list(reviews)
            elif path == f"{REPO}/pulls/42/requested_reviewers":
                self.assertEqual(token, "app")
                if payload:
                    requests.append(payload)
                    if routing_error:
                        raise HTTPError(path, 422, "Unprocessable Entity", {},
                                        io.BytesIO(b'{"message":"Team cannot be requested"}'))
                return requested or {"teams": [], "users": []}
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
            patch.object(policy, "git", return_value=b"signal.yml" if signal_changed else b""),
            patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com", GITHUB_RUN_ID="1",
                       CATALOG_SIGNOFF_TEAM=team),
        ):
            if membership_error == 403:
                with self.assertRaises(HTTPError):
                    policy.evaluate(42, REPO, "read", "app")
            elif routing_error:
                with self.assertRaisesRegex(RuntimeError, "HTTP 422.*Team cannot be requested"):
                    policy.evaluate(42, REPO, "read", "app")
            elif changed and not team:
                with self.assertRaisesRegex(ValueError, "CATALOG_SIGNOFF_TEAM"):
                    policy.evaluate(42, REPO, "read", "app")
            else:
                policy.evaluate(42, REPO, "read", "app")
        self.assertEqual(statuses[0], "pending")
        if expect_request is not None:
            self.assertEqual(requests, [{"team_reviewers": [team]}] if expect_request else [])
        return statuses[-1]

    def test_docs_only(self):
        self.assertEqual(self.run_policy(changed=False, team="", expect_request=False), "success")

    def test_missing_team_fails_closed(self):
        self.assertEqual(self.run_policy(team=""), "failure")

    def test_moderator_author_requires_explicit_current_approval(self):
        options = dict(author="member", members=["member"], expect_request=False)
        self.assertEqual(self.run_policy(**options), "failure")
        for sha, login, state, body, expected in (
            (HEAD, "member", "COMMENTED", policy.SELF_APPROVE, "success"),
            (BASE, "member", "COMMENTED", policy.SELF_APPROVE, "failure"),
            (HEAD, "someone-else", "COMMENTED", policy.SELF_APPROVE, "failure"),
            (HEAD, "member", "COMMENTED", "looks good", "failure"),
            (HEAD, "member", "APPROVED", policy.SELF_APPROVE, "failure"),
        ):
            with self.subTest(sha=sha, login=login, state=state, body=body):
                self.assertEqual(self.run_policy(reviews=[review(login, sha, state, body=body)],
                                                 **options), expected)

    def test_non_moderator_author_cannot_self_approve(self):
        self.assertEqual(self.run_policy(
            author="outside", reviews=[review("outside", state="COMMENTED", body=policy.SELF_APPROVE)],
            expect_request=True), "failure")

    def test_non_moderator_cannot_change_review_signal_with_catalog(self):
        self.assertEqual(self.run_policy(reviews=[review("member")], members=["member"],
                                         signal_changed=True), "failure")

    def test_route_to_configured_team(self):
        self.assertEqual(self.run_policy(team="configured-team", expect_request=True), "failure")
        self.assertEqual(self.run_policy(author="publication-app[bot]", expect_request=True), "failure")
        self.assertEqual(self.run_policy(reviews=[review("member")], members=["member"],
                                         expect_request=False), "success")

    def test_draft_waits_for_ready_for_review(self):
        self.assertEqual(self.run_policy(draft=True, expect_request=False), "failure")

    def test_routing_rejection_fails_closed(self):
        self.assertEqual(self.run_policy(routing_error=True, expect_request=True), "error")

    def test_pending_team_or_moderator_prevents_repeat_request(self):
        for requested in (
            {"teams": [{"slug": "test-moderators"}], "users": []},
            {"teams": [], "users": [{"login": "member", "type": "User"}]},
        ):
            with self.subTest(requested=requested):
                self.assertEqual(self.run_policy(members=["member"], requested=requested,
                                                 expect_request=False), "failure")

    def test_latest_review_controls(self):
        for state in ("DISMISSED", "CHANGES_REQUESTED"):
            with self.subTest(state=state):
                self.assertEqual(self.run_policy(reviews=[review("member"), review("member", state=state)],
                                                 members=["member"]), "failure")
        self.assertEqual(self.run_policy(reviews=[review("member"), review("member", state="COMMENTED")],
                                         members=["member"]), "success")

    def test_review_event_resolves_fork_by_repo_id(self):
        run = {"workflow_run": {"head_repository": {"id": 12, "owner": {"login": "fork-owner"}},
                                "head_branch": "catalog-update", "pull_requests": []}}
        matching = {"number": 42, "head": {"repo": {"id": 12}, "ref": "catalog-update"}}
        other = {"number": 43, "head": {"repo": {"id": 13}, "ref": "catalog-update"}}
        with tempfile.TemporaryDirectory() as folder:
            event = Path(folder) / "event.json"
            event.write_text(json.dumps(run))
            with (patch.dict(os.environ, GITHUB_EVENT_PATH=str(event)),
                  patch.object(policy, "paginated", return_value=[matching, other]) as prs):
                self.assertEqual(list(policy.review_run_prs(REPO, "read")), [42])
                prs.assert_called_once_with(f"{REPO}/pulls", "read", state="open", base="main",
                                            head="fork-owner:catalog-update")

    def test_external_author_needs_member(self):
        self.assertEqual(self.run_policy(author="external", reviews=[review("external")]), "failure")
        self.assertEqual(self.run_policy(author="external", reviews=[review("member")],
                                         members=["member"]), "success")

    def test_old_and_changed_head(self):
        self.assertEqual(self.run_policy(reviews=[review("member", BASE)],
                                         members=["member"]), "failure")
        self.assertEqual(self.run_policy(reviews=[review("member")], members=["member"],
                                         current_head=BASE), "failure")

    def test_missing_membership_fails_closed(self):
        for code, expected in [(403, "error"), (404, "failure")]:
            with self.subTest(code=code):
                self.assertEqual(self.run_policy(reviews=[review("member")],
                                                 membership_error=code), expected)

    def test_review_bot_pr_requires_human_member(self):
        author = "publication-app[bot]"
        self.assertEqual(self.run_policy(author=author), "failure")
        self.assertEqual(self.run_policy(author=author, reviews=[review(author, actor_type="Bot")],
                                         members=[author]), "failure")
        self.assertEqual(self.run_policy(author=author, reviews=[review("member")],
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
