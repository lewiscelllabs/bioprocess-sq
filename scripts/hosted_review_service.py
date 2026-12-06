"""WSGI entry point for the GitHub Pages Scientific Review companion service."""

from http.cookies import CookieError, SimpleCookie
import json
import logging
import os
import secrets
import subprocess
from threading import Lock
from time import monotonic
from urllib.parse import parse_qs, urlencode, urlsplit

from preview_review_decisions import MAX_BYTES, load_json
from submit_hosted_review import SubmissionError, github, require_reviewer, submit


class ExpiringValues:
    def __init__(self):
        self.values = {}
        self.lock = Lock()

    def put(self, value, lifetime):
        key = secrets.token_urlsafe(32)
        with self.lock:
            now = monotonic()
            self.values = {key: item for key, item in self.values.items() if item[0] > now}
            if len(self.values) >= 1024:
                raise SubmissionError("The review service is busy. Try signing in again shortly.")
            self.values[key] = (now + lifetime, value)
        return key

    def get(self, key, *, consume=False):
        with self.lock:
            item = self.values.pop(key, None) if consume else self.values.get(key)
        if not item or item[0] <= monotonic():
            raise SubmissionError("GitHub sign-in expired or was interrupted. Open the submission again.")
        return item[1]


def configuration():
    origin = os.environ["REVIEW_PAGES_ORIGIN"]
    callback = os.environ["REVIEW_OAUTH_CALLBACK"]
    for value in (origin, callback):
        url = urlsplit(value)
        if url.scheme != "https" or not url.hostname or url.username or url.query or url.fragment:
            raise ValueError("Configure HTTPS Pages origin and OAuth callback URLs.")
    if urlsplit(origin).path:
        raise ValueError("REVIEW_PAGES_ORIGIN must be an origin without a path or trailing slash.")
    return origin, callback, os.environ["REVIEW_OAUTH_CLIENT_ID"], os.environ["REVIEW_OAUTH_CLIENT_SECRET"]


states = ExpiringValues()
sessions = ExpiringValues()


def application(environ, start_response):
    origin, callback, client_id, secret = configuration()
    method, path = environ["REQUEST_METHOD"], environ["PATH_INFO"]
    request_origin = environ.get("HTTP_ORIGIN")
    headers = [("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Vary", "Origin"),
               ("Referrer-Policy", "no-referrer")]
    if request_origin == origin:
        headers += [("Access-Control-Allow-Origin", origin), ("Access-Control-Allow-Methods", "POST, OPTIONS"),
                    ("Access-Control-Allow-Headers", "Authorization, Content-Type")]

    def respond(status, body=b"", kind="application/json", extra=()):
        start_response(status, [*headers, ("Content-Type", kind), ("Content-Length", str(len(body))), *extra])
        return [body]

    def popup(payload):
        # Only JSON data is interpolated, with HTML-significant characters escaped.
        nonce = secrets.token_urlsafe(18)
        data = json.dumps(payload).replace("<", "\\u003c")
        target = json.dumps(origin).replace("<", "\\u003c")
        body = (f'<!doctype html><title>Scientific Review sign-in</title>'
                f'<script nonce="{nonce}">if(window.opener)window.opener.postMessage({data},{target});'
                f'window.close();</script>').encode()
        return respond("200 OK", body, "text/html; charset=utf-8",
                       [("Content-Security-Policy", f"default-src 'none'; script-src 'nonce-{nonce}'"),
                        ("Set-Cookie", "__Host-review-state=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Lax")])

    try:
        if method == "GET" and path == "/login":
            state = states.put(True, 300)
            location = "https://github.com/login/oauth/authorize?" + urlencode({
                "client_id": client_id, "redirect_uri": callback, "scope": "public_repo", "state": state,
            })
            cookie = f"__Host-review-state={state}; Path=/; Max-Age=300; Secure; HttpOnly; SameSite=Lax"
            return respond("302 Found", extra=[("Location", location), ("Set-Cookie", cookie)])
        if method == "GET" and path == "/callback":
            query = parse_qs(environ["QUERY_STRING"])
            try:
                state = query.get("state", [""])[0]
                cookies = SimpleCookie(environ.get("HTTP_COOKIE", ""))
                if ("__Host-review-state" not in cookies or
                        not secrets.compare_digest(cookies["__Host-review-state"].value.encode(), state.encode())):
                    raise SubmissionError("GitHub sign-in could not be verified. Try again.")
                states.get(state, consume=True)
                if "code" not in query:
                    raise SubmissionError("GitHub sign-in was canceled. Try again to submit your draft.")
                token = github("/login/oauth/access_token", data={
                    "client_id": client_id, "client_secret": secret, "code": query["code"][0],
                    "redirect_uri": callback,
                }, oauth=True).get("access_token")
                if not token:
                    raise SubmissionError("GitHub sign-in failed. Try again.")
                login = require_reviewer(token)
                return popup({"session": sessions.put(token, 1800), "login": login})
            except CookieError:
                return popup({"error": "GitHub sign-in could not be verified. Try again."})
            except SubmissionError as error:
                return popup({"error": str(error)})
        if path != "/submit":
            return respond("404 Not Found")
        if request_origin != origin:
            return respond("403 Forbidden")
        if method == "OPTIONS":
            return respond("204 No Content")
        if method != "POST":
            return respond("405 Method Not Allowed")
        if environ.get("CONTENT_TYPE") != "application/json":
            return respond("415 Unsupported Media Type")
        auth = environ.get("HTTP_AUTHORIZATION", "")
        if not auth.startswith("Bearer "):
            return respond("401 Unauthorized", b'{"error":"Sign in to GitHub first."}')
        try:
            token = sessions.get(auth.removeprefix("Bearer "))
        except SubmissionError as error:
            return respond("401 Unauthorized", json.dumps({"error": str(error)}).encode())
        size = int(environ.get("CONTENT_LENGTH") or 0)
        if not 0 < size <= MAX_BYTES:
            raise SubmissionError("Submit a decision payload smaller than 5 MiB.")
        request = load_json(environ["wsgi.input"].read(size))
        url = submit(token, request)
        return respond("200 OK", json.dumps({"url": url}).encode())
    except (SubmissionError, ValueError) as error:
        return respond("400 Bad Request", json.dumps({"error": str(error)}).encode())
    except (OSError, subprocess.SubprocessError, TypeError, KeyError, RecursionError):
        logging.exception("Hosted scientific review operation failed")
        return respond("503 Service Unavailable", b'{"error":"The review service could not finish. Retry the same draft or contact a maintainer."}')
