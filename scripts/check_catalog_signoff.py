"""Publish the catalog sign-off status from the trusted main workflow."""

import json
import os
import re
import subprocess
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

STATUS = "catalog-signoff"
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
    git("fetch", "--no-tags", "origin", f"refs/pull/{number}/head", "refs/heads/main")
    merge_base = git("merge-base", base, head).decode().strip()
    # Disabling rename detection represents renames as deletion plus addition.
    paths = git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", merge_base, head)
    return any(path.startswith(b"catalog/") for path in paths.split(b"\0"))


def has_signoff(comments, head, active_member):
    command = f"/catalog-signoff {head}"
    return any(
        comment["body"].rstrip() == command
        and comment["user"]["type"] == "User"
        and active_member(comment["user"]["login"])
        for comment in comments
    )


def issue_comments(repo, number, token):
    page = 1
    while True:
        comments = api(f"{repo}/issues/{number}/comments?per_page=100&page={page}", token)
        if not isinstance(comments, list):
            raise ValueError("Unexpected GitHub comment response.")
        yield from comments
        if len(comments) < 100:
            return
        page += 1


def active_member(team_path, login, token):
    try:
        membership = api(f"{team_path}/memberships/{quote(login, safe='')}", token)
    except HTTPError as error:
        if error.code == 404:
            return False
        raise
    return membership["state"] == "active"


def evaluate(number, repo, read_token, app_token):
    pr_path = f"{repo}/pulls/{number}"
    pr = api(pr_path, read_token)
    if pr["state"] != "open" or pr["base"]["ref"] != "main":
        return
    base = pr["base"]["sha"]
    head = pr["head"]["sha"]
    if not SHA.fullmatch(base) or not SHA.fullmatch(head):
        raise ValueError("GitHub returned an invalid commit SHA.")

    def publish(state, description):
        api(f"{repo}/statuses/{head}", app_token, {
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
            if not has_signoff(
                issue_comments(repo, number, read_token), head,
                lambda login: active_member(team_path, login, app_token),
            ):
                publish("failure", f"Moderator must comment /catalog-signoff {head}")
                return
            message = "Active moderator signed off on this commit."

        current = api(pr_path, read_token)
        if (current["state"], current["base"]["ref"], current["base"]["sha"],
                current["head"]["sha"]) != ("open", "main", base, head):
            publish("failure", "PR changed during evaluation. Re-run the policy.")
            return
    except ValueError:
        publish("failure", "Could not verify the PR. See the policy run for details.")
        raise
    except Exception:
        publish("error", "Could not verify changed paths or team membership. See the policy run.")
        raise
    publish("success", message)


if __name__ == "__main__":
    number = int(os.environ["PR_NUMBER"])
    if number < 1:
        raise ValueError("Expected a positive pull request number.")
    evaluate(number, f'/repos/{os.environ["GITHUB_REPOSITORY"]}',
             os.environ["GH_TOKEN"], os.environ["SIGNOFF_TOKEN"])
