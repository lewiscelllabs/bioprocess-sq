"""Publish the catalog sign-off status from the trusted main workflow."""

import json
import os
import re
import subprocess
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

STATUS = "catalog-moderator-signoff"
SHA = re.compile(r"[a-f0-9]{40}")


def api(path, token, payload=None):
    request = Request(
        os.environ["GITHUB_API_URL"] + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def git(*args):
    return subprocess.check_output(["git", *args])


def catalog_changed(number, base, head):
    git("fetch", "--no-tags", "origin", f"refs/pull/{number}/head",
        f"refs/pull/{number}/merge", "refs/heads/main")
    merge_base = git("merge-base", base, head).decode().strip()
    # Disabling rename detection represents renames as deletion plus addition.
    paths = git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", merge_base, head)
    return any(path.startswith(b"catalog/") for path in paths.split(b"\0"))


def paginated(path, token, **filters):
    for page in range(1, 10001):
        query = urlencode(dict(filters, per_page=100, page=page))
        entries = api(f"{path}?{query}", token)
        if not isinstance(entries, list):
            raise ValueError("Unexpected paginated GitHub response.")
        yield from entries
        if len(entries) < 100:
            return
    raise ValueError("GitHub pagination did not finish.")


SELF_APPROVE = "/catalog-self-approve"


def author_self_approved(reviews, author, head):
    return any(
        review["user"] and review["user"]["type"] == "User"
        and review["user"]["login"] == author
        and review["state"] == "COMMENTED"
        and review["commit_id"] == head
        and (review.get("body") or "").strip() == SELF_APPROVE
        for review in reviews
    )


def approved_by_moderator(reviews, head, active_member, author):
    latest = {}
    for review in reviews:  # GitHub returns reviews in chronological order.
        user = review["user"]
        if user and user["type"] == "User" and user["login"] != author and review["state"] in (
            "APPROVED", "CHANGES_REQUESTED", "DISMISSED",
        ):
            latest[user["login"]] = review
    return any(
        review["state"] == "APPROVED"
        and review["commit_id"] == head
        and active_member(login)
        for login, review in latest.items()
    )


def review_run_prs(repo, token):
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as stream:
        run = json.load(stream)["workflow_run"]
    if run.get("pull_requests"):
        yield from {pr["number"] for pr in run["pull_requests"]}
        return
    source = run["head_repository"]
    if not source or not run["head_branch"]:
        raise ValueError("Review workflow did not identify its source branch.")
    for pr in paginated(
        f"{repo}/pulls", token, state="open", base="main",
        head=f'{source["owner"]["login"]}:{run["head_branch"]}',
    ):
        if pr["head"]["repo"]["id"] == source["id"] and pr["head"]["ref"] == run["head_branch"]:
            yield pr["number"]


def active_member(team_path, login, token):
    try:
        membership = api(f"{team_path}/memberships/{quote(login, safe='')}", token)
    except HTTPError as error:
        if error.code == 404:
            return False
        raise
    return membership["state"] == "active"


def request_moderator_review(pr_path, slug, token, is_moderator):
    path = f"{pr_path}/requested_reviewers"
    requested = api(path, token)
    if any(team["slug"] == slug for team in requested["teams"]):
        return
    if any(user["type"] == "User" and is_moderator(user["login"]) for user in requested["users"]):
        return
    try:
        api(path, token, {"team_reviewers": [slug]})
    except HTTPError as error:
        # Keep the API explanation on one line even if the response contains newlines.
        response = error.read(2048).decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub rejected the request for team {slug}: HTTP {error.code}, {response!r}") from error


def evaluate(number, repo, read_token, app_token):
    pr_path = f"{repo}/pulls/{number}"
    for _ in range(8):
        pr = api(pr_path, read_token)
        if pr["state"] != "open" or pr["base"]["ref"] != "main":
            return
        if pr["mergeable"] is False:
            return  # GitHub blocks conflicts and there is no usable test merge commit.
        merge = pr["merge_commit_sha"]
        if pr["mergeable"] is True and merge:
            break
        time.sleep(2)
    else:
        raise ValueError("GitHub has not computed the PR test merge commit.")
    base = pr["base"]["sha"]
    head = pr["head"]["sha"]
    if merge in (base, head) or not all(SHA.fullmatch(value) for value in (base, head, merge)):
        raise ValueError("GitHub returned an invalid commit SHA.")

    def publish(state, description):
        api(f"{repo}/statuses/{merge}", app_token, {
            "context": STATUS,
            "state": state,
            "description": description,
            "target_url": (
                f'{os.environ["GITHUB_SERVER_URL"]}{repo.removeprefix("/repos")}'
                f'/actions/runs/{os.environ["GITHUB_RUN_ID"]}'
            ),
        })

    publish("pending", "Checking changed paths and lab sign-off.")
    try:
        if not catalog_changed(number, base, head):
            message = "No changes under catalog/."
        else:
            slug = os.environ.get("CATALOG_SIGNOFF_TEAM", "")
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
                raise ValueError("Set CATALOG_SIGNOFF_TEAM to the GitHub team slug.")
            organization = repo.split("/")[2]
            team_path = f"/orgs/{organization}/teams/{slug}"

            def is_moderator(login):
                return active_member(team_path, login, app_token)

            author = pr["user"]
            moderator_author = author["type"] == "User" and is_moderator(author["login"])
            if git("diff", "--name-only", base, merge, "--",
                   ".github/workflows/catalog-review-signal.yml").strip():
                publish("failure", "Submit review signal workflow changes in a separate PR.")
                return
            reviews = list(paginated(f"{pr_path}/reviews", read_token))
            if moderator_author and author_self_approved(reviews, author["login"], head):
                message = "Moderator author signed off on the current PR head."
            elif approved_by_moderator(reviews, head, is_moderator, author["login"]):
                message = "Active moderator approved the current head."
            else:
                message = ("Submit a Comment review containing /catalog-self-approve."
                           if moderator_author else "A moderator must approve the current PR head.")
                publish("failure", message)
                if not moderator_author and not pr["draft"]:
                    request_moderator_review(pr_path, slug, app_token, is_moderator)
                return

        current = api(pr_path, read_token)
        if (current["state"], current["base"]["ref"], current["base"]["sha"],
                current["head"]["sha"], current["merge_commit_sha"]) != (
                    "open", "main", base, head, merge
                ):
            publish("failure", "PR changed during evaluation. Re-run the policy.")
            return
    except ValueError:
        publish("failure", "Could not verify the PR. See the policy run for details.")
        raise
    except Exception:
        publish("error", "Policy evaluation failed. See the policy run.")
        raise
    publish("success", message)


if __name__ == "__main__":
    repo = f'/repos/{os.environ["GITHUB_REPOSITORY"]}'
    read_token = os.environ["GH_TOKEN"]
    numbers = (
        review_run_prs(repo, read_token) if os.environ["GITHUB_EVENT_NAME"] == "workflow_run"
        else [int(os.environ["PR_NUMBER"])]
    )
    for number in numbers:
        if number < 1:
            raise ValueError("Expected a positive pull request number.")
        evaluate(number, repo, read_token, os.environ["SIGNOFF_TOKEN"])
