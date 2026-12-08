"""Request moderator review for ready, outside-authored catalog PRs."""

import json
import os
import re
import subprocess
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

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
        "refs/heads/main")
    merge_base = git("merge-base", base, head).decode().strip()
    # Disabling rename detection represents renames as deletion plus addition.
    paths = git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", merge_base, head)
    return any(path.startswith(b"catalog/") for path in paths.split(b"\0"))


def has_current_moderator_approval(path, head, token, is_moderator):
    latest = {}
    page = 1
    while True:
        query = urlencode({"per_page": 100, "page": page})
        reviews = api(f"{path}/reviews?{query}", token)
        for review in reviews:
            user = review["user"]
            if user and user["type"] == "User" and review["state"] in (
                "APPROVED", "CHANGES_REQUESTED", "DISMISSED",
            ):
                latest[user["login"]] = review
        if len(reviews) < 100:
            break
        page += 1
    return any(review["state"] == "APPROVED" and review["commit_id"] == head
               and is_moderator(login) for login, review in latest.items())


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


def route(number, repo, read_token, app_token):
    pr_path = f"{repo}/pulls/{number}"
    pr = api(pr_path, read_token)
    if pr["state"] != "open" or pr["draft"] or pr["base"]["ref"] != "main":
        return
    base, head = pr["base"]["sha"], pr["head"]["sha"]
    if not all(SHA.fullmatch(value) for value in (base, head)):
        raise ValueError("GitHub returned an invalid commit SHA.")
    if not catalog_changed(number, base, head):
        return

    slug = os.environ.get("CATALOG_SIGNOFF_TEAM", "")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("Set CATALOG_SIGNOFF_TEAM to the GitHub team slug.")
    team_path = f'/orgs/{repo.split("/")[2]}/teams/{slug}'

    def is_moderator(login):
        return active_member(team_path, login, app_token)

    author = pr["user"]
    if author["type"] == "User" and is_moderator(author["login"]):
        return
    if not has_current_moderator_approval(pr_path, head, read_token, is_moderator):
        request_moderator_review(pr_path, slug, app_token, is_moderator)


if __name__ == "__main__":
    number = int(os.environ["PR_NUMBER"])
    if number < 1:
        raise ValueError("Expected a positive pull request number.")
    route(number, f'/repos/{os.environ["GITHUB_REPOSITORY"]}',
          os.environ["GH_TOKEN"], os.environ["ROUTING_TOKEN"])
