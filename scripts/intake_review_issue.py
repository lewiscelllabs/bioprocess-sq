"""Process a public Scientific Review issue from a trusted GitHub Actions event."""

import json
import os
from pathlib import Path
import re
import subprocess

from preview_review_decisions import load_json
from submit_hosted_review import REPOSITORY, SubmissionError, github, submit

TITLE = "[Scientific review] "


def read_submission(body):
    if not isinstance(body, str) or len(body.encode()) > 60_000:
        raise SubmissionError("The issue needs a review payload within the size limit. Submit a smaller batch from Scientific Review.")
    match = re.fullmatch(r"### Review decisions\r?\n(?:\r?\n)?```json\r?\n([^\r\n]+)\r?\n```", body.strip())
    if not match:
        raise SubmissionError("Open a fresh prefilled issue from Scientific Review with the complete decision payload.")
    try:
        return load_json(match[1])
    except (ValueError, RecursionError):
        raise SubmissionError("The decision payload is malformed. Open a fresh prefilled issue from Scientific Review.") from None


def process(event, token, *, api=github, submitter=submit):
    if (event["action"] != "opened" or event["repository"]["full_name"] != REPOSITORY
            or event["repository"]["private"] or event["repository"]["default_branch"] != "main"):
        return False
    issue = event["issue"]
    if not issue["title"].startswith(TITLE) or issue["user"]["type"] != "User":
        return False
    number = issue["number"]
    if type(number) is not int or number < 1:
        return False
    try:
        url = submitter(token, read_submission(issue["body"]), issue["user"]["login"], number, api=api)
        message = f"Review pull request: {url}"
        success = True
    except ValueError as error:
        message = f"Submission could not be applied. {error}"
        success = False
    except (OSError, subprocess.SubprocessError, TypeError, KeyError, RecursionError):
        message = "Submission could not be completed. Retry the same draft or ask a maintainer to inspect the workflow run."
        success = False
    api(f"/repos/{REPOSITORY}/issues/{number}/comments", token, {"body": message})
    return success


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    raise SystemExit(0 if process(event, os.environ["GH_TOKEN"]) else 1)
