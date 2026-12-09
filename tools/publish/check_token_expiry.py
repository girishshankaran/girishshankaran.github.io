#!/usr/bin/env python3
"""Fails (so GitHub emails you) when the Instagram token is close to expiring.
Reads tools/publish/token_expiry.txt, which holds the date you generated the token (YYYY-MM-DD).
Instagram User tokens last about 60 days."""
import os, sys
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "token_expiry.txt")
today = datetime.now(IST).date()
if len(sys.argv) > 1:
    today = datetime.strptime(sys.argv[1], "%Y-%m-%d").date()
if not os.path.exists(path):
    print("token_expiry.txt is not set yet. After generating a token, put that day's date (YYYY-MM-DD) in the file.")
    sys.exit(0)
generated = datetime.strptime(open(path).read().strip(), "%Y-%m-%d").date()
left = (generated + timedelta(days=60) - today).days
print(f"Token generated {generated}; about {left} day(s) left.")
if left <= 10:
    print("RENEW THE TOKEN NOW: generate a new one in the Meta app dashboard, update the IG_ACCESS_TOKEN secret, "
          "and put today's date in tools/publish/token_expiry.txt.")
    sys.exit(1)
