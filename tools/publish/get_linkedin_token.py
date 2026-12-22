#!/usr/bin/env python3
"""One-time helper: get a LinkedIn access token for publish_linkedin.py.

Create a LinkedIn app at https://www.linkedin.com/developers/apps, add
http://localhost:8765/callback under Auth -> Authorized redirect URLs, and make
sure the app has the products for the scopes you need:

  member profile:    http://localhost:8765/callback  scope "openid profile w_member_social"
  company page:      add --scope "openid profile w_organization_social r_organization_social"

Then run:

  python3 tools/publish/get_linkedin_token.py --client-id XXX --client-secret YYY

It opens the consent screen, catches the redirect on localhost, exchanges the
code for an access token and prints it. Access tokens last 60 days.
"""
import argparse
import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event

AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
DEFAULT_SCOPE = "openid profile w_member_social"
DEFAULT_PORT = 8765

got_code = Event()
result = {"code": None, "error": None, "state": None}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if "error" in qs:
            result["error"] = qs["error"][0]
        elif "code" in qs:
            result["code"] = qs["code"][0]
        if "code" in qs or "error" in qs:
            result["state"] = (qs.get("state") or [None])[0]
            body = b"Authorized. You can close this tab." if "code" in qs else b"Authorization failed."
            got_code.set()
        else:
            body = b"Waiting for the LinkedIn redirect..."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--client-id", required=True)
    ap.add_argument("--client-secret", required=True)
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--scope", default=DEFAULT_SCOPE,
                    help=f"Space-delimited scopes (default: {DEFAULT_SCOPE!r})")
    a = ap.parse_args()

    redirect = f"http://localhost:{a.port}/callback"
    state = secrets.token_urlsafe(16)
    auth_url = AUTH_URL + "?" + urllib.parse.urlencode({
        "response_type": "code",
        "client_id": a.client_id,
        "redirect_uri": redirect,
        "state": state,
        "scope": a.scope,
    })

    print("Opening the LinkedIn consent screen in your browser...")
    print(f"If it does not open, visit:\n\n  {auth_url}\n")
    print(f"Make sure {redirect} is listed under Auth -> Authorized redirect URLs in your LinkedIn app.\n")
    import webbrowser
    webbrowser.open(auth_url)

    server = HTTPServer(("127.0.0.1", a.port), Handler)
    server.timeout = 300
    while not got_code.is_set():
        server.handle_request()
    server.server_close()
    if result["error"]:
        sys.exit(f"LinkedIn returned an error: {result['error']}")
    if not result["code"]:
        sys.exit("No authorization code received.")
    if result["state"] != state:
        sys.exit("State mismatch in the OAuth redirect; aborting.")

    data = urllib.parse.urlencode({
        "grant_type": "authorization_code",
        "code": result["code"],
        "client_id": a.client_id,
        "client_secret": a.client_secret,
        "redirect_uri": redirect,
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            tok = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"Token exchange failed with HTTP {e.code}: {e.read().decode()[:500]}")

    access = tok.get("access_token")
    if not access:
        sys.exit(f"No access token in response: {tok}")
    days = int(tok.get("expires_in", 5184000)) // 86400

    member_urn = ""
    try:
        req = urllib.request.Request("https://api.linkedin.com/v2/userinfo",
                                     headers={"Authorization": f"Bearer {access}"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            info = json.loads(resp.read().decode())
        if info.get("sub"):
            member_urn = f"urn:li:person:{info['sub']}"
            print(f"Signed in as {info.get('name', '(unknown)')} -> {member_urn}")
    except Exception as e:  # identity lookup is a convenience only
        print(f"(Could not read /v2/userinfo: {e})")

    print(f"\nScopes granted: {tok.get('scope', a.scope)}")
    print(f"Access token (valid about {days} days; store as the LI_ACCESS_TOKEN repo secret):\n\n  {access}\n")
    if member_urn:
        print(f"Personal-profile posting uses the token owner automatically ({member_urn}).")
    print("For a company page, set the repo secret LI_AUTHOR_URN=urn:li:organization:<page-id>.")
    print("Also put today's date (YYYY-MM-DD) in tools/publish/linkedin_token_expiry.txt (local only).")


if __name__ == "__main__":
    main()
