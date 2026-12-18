#!/usr/bin/env python3
"""One-time Google sign-in for the Google Ads MCP. Usage: python3 auth.py /path/to/client_secret.json
Opens the browser, the owner signs in, and the sign-in is saved in ~/.config/google-ads-mcp/credentials.json (owner-only).
Nothing secret is printed."""
import http.server
import json
import os
import secrets
import sys
import urllib.parse
import urllib.request
import webbrowser

import core

SCOPE = "https://www.googleapis.com/auth/adwords"


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    raw = json.load(open(argv[1], encoding="utf-8"))
    client = raw.get("installed") or raw.get("web") or raw
    if not client.get("client_id") or not client.get("client_secret"):
        sys.exit("This file has no client_id and client_secret. Download the JSON of a 'Desktop app' OAuth client.")
    state, got = secrets.token_urlsafe(16), {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            if q.get("state", [""])[0] == state:
                got.update(code=q.get("code", [""])[0], error=q.get("error", [""])[0])
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<p>Done. You can close this tab and go back to the terminal.</p>")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    redirect = f"http://127.0.0.1:{srv.server_address[1]}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": client["client_id"], "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state})
    print("Opening the browser. Sign in with the Google account that manages the ads.\nIf it does not open, paste this address:\n" + url)
    webbrowser.open(url)
    while "code" not in got:
        srv.handle_request()
    if not got["code"]:
        sys.exit("Google returned no code: " + (got.get("error") or "unknown reason"))
    data = urllib.parse.urlencode({"code": got["code"], "client_id": client["client_id"], "client_secret": client["client_secret"],
                                   "redirect_uri": redirect, "grant_type": "authorization_code"}).encode()
    with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=data), timeout=60) as r:
        tok = json.loads(r.read().decode())
    if not tok.get("refresh_token"):
        sys.exit("Google sent no long-lived sign-in. Remove this app at myaccount.google.com/permissions and run again.")
    core.HOME.mkdir(parents=True, exist_ok=True)
    path = core.HOME / "credentials.json"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"client_id": client["client_id"], "client_secret": client["client_secret"], "refresh_token": tok["refresh_token"]}, f)
    os.chmod(path, 0o600)
    print(f"Sign-in saved in {path} (readable by you only). Next: python3 core.py status")


if __name__ == "__main__":
    main(sys.argv)
