import io
import json
import os
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import hosted_review_service as service


ORIGIN = "https://example.github.io"


class ServiceTest(unittest.TestCase):
    def setUp(self):
        settings = patch.dict(os.environ, {
            "REVIEW_PAGES_ORIGIN": ORIGIN, "REVIEW_OAUTH_CALLBACK": "https://review.example/callback",
            "REVIEW_OAUTH_CLIENT_ID": "client", "REVIEW_OAUTH_CLIENT_SECRET": "secret",
        })
        settings.start()
        self.addCleanup(settings.stop)

    def request(self, path, method="GET", origin=None, query="", cookie="", session="", body=b""):
        environ = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query,
                   "HTTP_ORIGIN": origin, "HTTP_COOKIE": cookie, "HTTP_AUTHORIZATION": f"Bearer {session}",
                   "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(body)),
                   "wsgi.input": io.BytesIO(body)}
        response = []
        result = b"".join(service.application(environ, lambda status, headers: response.extend([status, dict(headers)])))
        return *response, result

    def test_oauth_state_session_and_origin(self):
        status, headers, _ = self.request("/login")
        self.assertEqual(status, "302 Found")
        state = parse_qs(urlsplit(headers["Location"]).query)["state"][0]
        cookie = headers["Set-Cookie"].split(";")[0]
        query = urlencode({"state": state, "code": "github-code"})
        with patch.object(service, "github", return_value={"access_token": "github-token"}) as oauth, \
                patch.object(service, "require_reviewer", return_value="maintainer"):
            _, _, rejected = self.request("/callback", query=query)
            self.assertIn(b"could not be verified", rejected)
            oauth.assert_not_called()
            _, _, verified = self.request("/callback", query=query, cookie=cookie)
            self.assertIn(b'"login": "maintainer"', verified)
            self.assertNotIn(b"github-token", verified)
            session = re.search(rb'"session": "([^"]+)"', verified)[1].decode()
            _, _, replayed = self.request("/callback", query=query, cookie=cookie)
            self.assertIn(b"expired", replayed)
            oauth.assert_called_once()

        with patch.object(service, "submit", return_value="https://github.com/lewiscelllabs/bioprocess-sq/pull/1") as submit:
            status, headers, _ = self.request("/submit", "OPTIONS", ORIGIN)
            self.assertEqual(status, "204 No Content")
            self.assertEqual(headers["Access-Control-Allow-Origin"], ORIGIN)
            status, _, _ = self.request("/submit", "POST", "https://other.example", session=session, body=b"{}")
            self.assertEqual(status, "403 Forbidden")
            status, _, _ = self.request("/submit", "POST", ORIGIN, session="unknown", body=b"{}")
            self.assertEqual(status, "401 Unauthorized")
            submit.assert_not_called()
            status, _, result = self.request("/submit", "POST", ORIGIN, session=session, body=b"{}")
            self.assertEqual(status, "200 OK")
            self.assertTrue(json.loads(result)["url"].endswith("/pull/1"))
            submit.assert_called_once_with("github-token", {})


if __name__ == "__main__":
    unittest.main()
