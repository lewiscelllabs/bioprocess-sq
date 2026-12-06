"""Validate public review decisions and open a pull request for an authenticated GitHub issue author."""

import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from build_hosted_review import public_manifest
from generate_review_packets import git
from preview_review_decisions import audit_path, load_json, preview, validate_export

REPOSITORY = "lewiscelllabs/bioprocess-sq"
REMOTE = f"https://github.com/{REPOSITORY}.git"
BASE = "main"


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()


class SubmissionError(ValueError):
    pass


def github(path, token=None, data=None):
    host = "https://api.github.com"
    headers = {"Accept": "application/json", "User-Agent": "bioprocess-sq-review"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(host + path, encoded(data) if data is not None else None, headers)
    try:
        with urlopen(request, timeout=20) as response:
            return load_json(response.read())
    except HTTPError as error:
        if error.code in (401, 403, 404):
            raise SubmissionError("GitHub denied access. Check reviewer access and the repository’s Actions permissions.") from None
        if error.code == 422:
            raise SubmissionError("GitHub rejected the branch or pull request. Check repository rules and try again.") from None
        raise SubmissionError("GitHub is unavailable. Try the same submission again.") from None
    except (OSError, URLError):
        raise SubmissionError("GitHub is unavailable. Try the same submission again.") from None


def require_reviewer(login, token, api=github):
    if not isinstance(login, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,39}", login):
        raise SubmissionError("The submission needs an authenticated GitHub issue author.")
    permission = api(f"/repos/{REPOSITORY}/collaborators/{login}/permission", token)
    if permission.get("permission") not in {"write", "maintain", "admin"}:
        raise SubmissionError("Submit from a GitHub account with write access to the catalog repository.")


def prepare_inputs(request, login):
    # Validate the incoming shape before reading a revision or constructing paths.
    if not isinstance(request, dict) or request.keys() != {"source_sha", "catalog_version", "scope_ids", "decisions"}:
        raise SubmissionError("Invalid decision submission.")
    sha, version, rows = (request[key] for key in ("source_sha", "catalog_version", "decisions"))
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise SubmissionError("Invalid catalog revision. Reload the catalog.")
    if not isinstance(rows, list) or not rows or any(not isinstance(row, dict) for row in rows):
        raise SubmissionError("Select at least one valid decision.")
    decisions = [{**row, "reviewer": login} for row in rows]
    if any(not isinstance(row.get("record_id"), str) for row in decisions):
        raise SubmissionError("Invalid decision record ID.")
    decisions.sort(key=lambda row: row["record_id"])
    ids = [row["record_id"] for row in decisions]
    if request["scope_ids"] != ids:
        raise SubmissionError("Selected IDs must match the submitted decisions in sorted order.")
    identity = {"source_sha": sha, "catalog_version": version, "decisions": decisions}
    digest = sha256(encoded(identity)).hexdigest()
    name = f"Hosted review {digest}"
    export = {**identity, "schema_version": 1, "review_name": name, "scope_ids": ids}
    validate_export(export)
    return export, digest


def make_patch(repo, export, login, comparison, issue_url=None, *, legacy=False):
    try:
        git(repo, "merge-base", "--is-ancestor", export["source_sha"], comparison)
    except ValueError:
        raise SubmissionError("This catalog revision is unavailable on main. Reload the current catalog.") from None
    manifest = public_manifest(repo, export["source_sha"], login, export["review_name"], legacy=legacy)
    if manifest["catalog_version"] != export["catalog_version"]:
        raise SubmissionError("The submitted catalog version differs from the pinned revision. Reload the catalog.")
    selected = set(export["scope_ids"])
    manifest["scope"]["include"] = [row for row in manifest["scope"]["include"] if row["id"] in selected]
    manifest["prior_decisions"] = [row for row in manifest["prior_decisions"] if row["id"] in selected]
    if len(manifest["scope"]["include"]) != len(selected):
        raise SubmissionError("One or more records are outside the public review scope. Reload the catalog.")
    return preview(repo, encoded(manifest), encoded(export), comparison, submission_issue=issue_url, legacy=legacy)


def apply_and_validate(repo, patch):
    result = subprocess.run(["git", "apply"], input=patch.encode(), cwd=repo, capture_output=True)
    if result.returncode:
        raise SubmissionError("The generated decision patch could not be applied. Reload the catalog.")
    for command in ("generate_catalog_summary.py", "validate_catalog.py"):
        result = subprocess.run([sys.executable, f"scripts/{command}"], cwd=repo, capture_output=True, timeout=90)
        if result.returncode:
            raise SubmissionError(f"Catalog validation failed in {command}. Ask a maintainer to inspect the proposed decisions.")


def verify_branch(repo, ref, export, login):
    """Verify a retry and return the issue recorded by the original branch."""
    try:
        ancestry = git(repo, "rev-list", "--parents", "-n", "1", ref).decode().split()
        if len(ancestry) != 2:
            raise ValueError("Expected a single review commit")
        commit, parent = ancestry
        git(repo, "merge-base", "--is-ancestor", parent, f"origin/{BASE}")
        audit = git(repo, "show", f"{commit}:{audit_path(export['review_name'])}").decode()
        record = load_json(audit.split("```json\n", 1)[1].rsplit("\n```", 1)[0])
        original_issue = record["submission_issue"]
        if not isinstance(original_issue, str) or not re.fullmatch(
            rf"https://github\.com/{REPOSITORY}/issues/[1-9][0-9]*", original_issue
        ):
            raise ValueError("Invalid review issue")
        # Older retained PRs used an audit-only Pending/Deferred policy. Rebuild
        # that tree only when verifying a retry, never for a new proposal.
        patch = make_patch(repo, export, login, parent, original_issue,
                           legacy="status_policy_version" not in record)
        with TemporaryDirectory(prefix="verify-review-") as directory:
            checkout = Path(directory) / "checkout"
            git(repo, "worktree", "add", "--quiet", "--detach", str(checkout), parent)
            try:
                apply_and_validate(checkout, patch)
                git(checkout, "add", "--", "catalog", "review", "docs/instance_index.tsv")
                if git(checkout, "write-tree") != git(repo, "rev-parse", f"{commit}^{{tree}}"):
                    raise ValueError("Branch tree differs")
            finally:
                git(repo, "worktree", "remove", "--force", str(checkout))
        return original_issue
    except (ValueError, KeyError, IndexError, subprocess.SubprocessError):
        raise SubmissionError("An existing review branch differs from this submission. Ask a maintainer to inspect it.") from None


def submit(token, request, login, issue_number, *, api=github, remote=REMOTE):
    require_reviewer(login, token, api)
    if type(issue_number) is not int or issue_number < 1:
        raise SubmissionError("Invalid GitHub issue number.")
    issue_url = f"https://github.com/{REPOSITORY}/issues/{issue_number}"
    export, digest = prepare_inputs(request, login)
    branch = f"scientific-review/{digest}"
    pulls = f"/repos/{REPOSITORY}/pulls"
    query = "?" + urlencode({"state": "all", "head": f"{REPOSITORY.split('/')[0]}:{branch}", "base": BASE})

    with TemporaryDirectory(prefix="submit-review-") as directory:
        repo = Path(directory)
        git(repo, "clone", "--quiet", "--no-tags", "--branch", BASE, remote, ".")
        comparison = git(repo, "rev-parse", "HEAD").decode().strip()
        existing = api(pulls + query, token)
        if existing:
            # A merged PR's branch may have been deleted. Verify its retained PR ref.
            number = existing[0]["number"]
            if not isinstance(number, int):
                raise SubmissionError("GitHub returned an invalid pull request reference.")
            git(repo, "fetch", "--quiet", "origin", f"refs/pull/{number}/head")
            verify_branch(repo, "FETCH_HEAD", export, login)
            return existing[0]["html_url"]

        patch = make_patch(repo, export, login, comparison, issue_url)
        apply_and_validate(repo, patch)
        git(repo, "add", "--", "catalog", "review", "docs/instance_index.tsv")
        git(repo, "-c", "user.name=Scientific Review", "-c", "user.email=scientific-review@users.noreply.github.com",
            "commit", "-m", "Record hosted scientific review decisions")

        # Recheck the base immediately before writing. A retry can use the new
        # base if only files outside pinned evidence changed.
        git(repo, "fetch", "--quiet", "origin", BASE)
        if git(repo, "rev-parse", "FETCH_HEAD").decode().strip() != comparison:
            raise SubmissionError("The catalog changed during submission. Retry to revalidate against current evidence.")
        credential = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_COUNT": "1",
               "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
               "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {credential}"}
        push = subprocess.run(["git", "push", f"--force-with-lease=refs/heads/{branch}:",
                               "origin", f"HEAD:refs/heads/{branch}"],
                              cwd=repo, env=env, capture_output=True, timeout=60)
        if push.returncode:
            try:
                git(repo, "fetch", "--quiet", "origin", f"refs/heads/{branch}")
            except ValueError:
                raise SubmissionError("GitHub could not create the review branch. Check write permission and repository rules, then retry.") from None
            issue_url = verify_branch(repo, "FETCH_HEAD", export, login)
        try:
            return api(pulls, token, {
                "head": branch, "base": BASE,
                "title": "Scientific review decisions for " + ", ".join(export["scope_ids"][:5])
                         + (" and more" if len(export["scope_ids"]) > 5 else ""),
                "body": f"Submitted by @{login} in {issue_url} from catalog commit `{export['source_sha']}`. "
                        "See the decision record for scope, evidence and rationale. Maintainer review is required.",
            })["html_url"]
        except SubmissionError:
            existing = api(pulls + query, token)
            if existing:
                return existing[0]["html_url"]
            raise
