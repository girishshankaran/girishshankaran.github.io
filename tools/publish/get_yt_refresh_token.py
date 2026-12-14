#!/usr/bin/env python3
"""One-time helper: get a YouTube refresh token for publish_youtube.py.

Run this locally with the OAuth client id/secret from Google Cloud (Desktop app type):

  python3 tools/publish/get_yt_refresh_token.py --client-id XXX --client-secret YYY

It opens the consent screen in your browser, catches the redirect on localhost, and prints
the refresh token. Put the token in the repo secret YT_REFRESH_TOKEN.
"""
import argparse
import json
import sys
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event

SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
PORT = 8765
got_code = Event()
code_holder = {"code": None}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if "code" in qs:
            code_holder["code"] = qs["code"][0]
            body = b"Authorized. You can close this tab."
            got_code.set()
        else:
            body = b"Missing ?code= in redirect."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--client-id", required=True)
    ap.add_argument("--client-secret", required=True)
    ap.add_argument("--port", type=int, default=PORT)
    a = ap.parse_args()

    redirect = f"http://localhost:{a.port}"
    auth_url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": a.client_id,
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": SCOPES,
        "access_type": "offline",
        "prompt": "consent",
    })

    print("Opening the consent screen in your browser...")
    print(f"If it does not open, visit:\n\n  {auth_url}\n")
    import webbrowser
    webbrowser.open(auth_url)

    server = HTTPServer(("127.0.0.1", a.port), Handler)
    server.timeout = 300
    while not got_code.is_set():
        server.handle_request()
    server.server_close()
    if not code_holder["code"]:
        sys.exit("No authorization code received.")

    data = urllib.parse.urlencode({
        "code": code_holder["code"],
        "client_id": a.client_id,
        "client_secret": a.client_secret,
        "redirect_uri": redirect,
        "grant_type": "authorization_code",
    }).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        tok = json.loads(resp.read().decode())

    refresh = tok.get("refresh_token")
    if not refresh:
        sys.exit(f"No refresh token in response: {tok}")
    print(f"\nRefresh token (store as the YT_REFRESH_TOKEN repo secret):\n\n  {refresh}\n")


if __name__ == "__main__":
    main()
