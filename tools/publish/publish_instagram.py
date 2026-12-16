#!/usr/bin/env python3
"""Publish scheduled Instagram Reels through the Instagram API (Instagram Login).

Modes
  dry-run  Show what would happen. Makes no API calls, needs no token.
  check    Validate the token and create a Reel container, wait until Instagram has processed
           the video, then stop. Nothing is published (the container expires after 24 h).
  publish  Do everything above, then publish. Skips anything already on the account.

A post is "due" when its time has passed and it is no more than 36 hours old (IST). The 36 h
window lets a run that was missed by GitHub's scheduler catch up the next day instead of losing
the post; because publish mode first looks at the account's recent media and never posts a
caption that is already there, repeated runs cannot create duplicates.

Environment
  IG_ACCESS_TOKEN       Instagram User access token (required for check / publish)
  IG_EXPECT_USERNAME    If set, abort unless the token belongs to this username
  IG_USER_ID            Optional; defaults to "me"
  IG_GRAPH_HOST         Default https://graph.instagram.com
  IG_API_VERSION        Default v26.0
  VIDEO_BASE_URL        Where the MP4 files are hosted (public URL)
"""
import argparse, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BASE = "https://raw.githubusercontent.com/girishshankaran/solvecraft-posts/main/"


def log(msg):
    print(msg, flush=True)


class ApiError(Exception):
    pass


class Api:
    def __init__(self, host, version, token, user="me"):
        self.root = f"{host.rstrip('/')}/{version}"
        self.token = token
        self.user = user

    def call(self, method, path, params=None):
        url = f"{self.root}/{path}"
        data, headers = None, {"Authorization": f"Bearer {self.token}"}
        if method == "GET":
            if params:
                url += "?" + urllib.parse.urlencode(params)
        else:
            data = urllib.parse.urlencode(params or {}).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            raise ApiError(f"{method} {path} failed with HTTP {e.code}: {e.read().decode()[:600]}")
        except urllib.error.URLError as e:
            raise ApiError(f"{method} {path} could not connect: {e.reason}")

    # --- Instagram operations -------------------------------------------------
    def whoami(self):
        return self.call("GET", "me", {"fields": "user_id,username"})

    def recent_captions(self, limit=30):
        data = self.call("GET", f"{self.user}/media", {"fields": "id,caption,timestamp,permalink", "limit": str(limit)})
        return data.get("data", [])

    def create_reel(self, video_url, caption):
        res = self.call("POST", f"{self.user}/media", {
            "media_type": "REELS", "video_url": video_url, "caption": caption, "share_to_feed": "true"})
        return res["id"]

    def wait_ready(self, container_id, timeout, interval):
        deadline = time.time() + timeout
        while True:
            st = self.call("GET", container_id, {"fields": "status_code,status"})
            code = st.get("status_code")
            if code == "FINISHED":
                return
            if code in ("ERROR", "EXPIRED"):
                raise ApiError(f"Instagram could not process the video: {code} {st.get('status', '')}")
            if time.time() > deadline:
                raise ApiError(f"Timed out waiting for Instagram to process the video (last status: {code})")
            time.sleep(interval)

    def publish(self, container_id):
        return self.call("POST", f"{self.user}/media_publish", {"creation_id": container_id})["id"]

    def permalink(self, media_id):
        try:
            return self.call("GET", media_id, {"fields": "permalink"}).get("permalink", "")
        except ApiError:
            return ""

    def publishing_usage(self):
        try:
            d = self.call("GET", f"{self.user}/content_publishing_limit", {"fields": "quota_usage,config"})
            return d.get("data", [{}])[0]
        except ApiError:
            return {}


def norm(text):
    return " ".join((text or "").split())


def load_schedule(path):
    with open(path, encoding="utf-8") as f:
        entries = json.load(f)
    for e in entries:
        for k in ("date", "time", "video", "caption"):
            if k not in e:
                raise SystemExit(f"schedule entry is missing '{k}': {e}")
        datetime.strptime(e["date"], "%Y-%m-%d")
        datetime.strptime(e["time"], "%H:%M")
    return entries


def select(entries, now, only):
    if only:
        hit = [e for e in entries if e["video"] == only]
        if not hit:
            raise SystemExit(f"'{only}' is not in the schedule")
        return hit
    out = []
    for e in entries:
        due = datetime.strptime(f"{e['date']} {e['time']}", "%Y-%m-%d %H:%M").replace(tzinfo=IST)
        if due <= now and now - due <= timedelta(hours=36):
            out.append(e)
    return out


def video_reachable(url):
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["dry-run", "check", "publish"], default="dry-run")
    ap.add_argument("--schedule", default=os.path.join(HERE, "schedule.json"))
    ap.add_argument("--only", help="act on this one video file regardless of its date")
    ap.add_argument("--now", help="override the current IST time, e.g. '2026-12-21 13:05' (testing)")
    ap.add_argument("--poll-interval", type=float, default=10.0)
    ap.add_argument("--poll-timeout", type=float, default=600.0)
    a = ap.parse_args(argv)

    now = datetime.strptime(a.now, "%Y-%m-%d %H:%M").replace(tzinfo=IST) if a.now else datetime.now(IST)
    base = os.environ.get("VIDEO_BASE_URL", DEFAULT_BASE)
    entries = load_schedule(a.schedule)
    due = select(entries, now, a.only)
    log(f"Now (IST): {now:%Y-%m-%d %H:%M} | mode: {a.mode} | {len(due)} post(s) due")
    if not due:
        log("Nothing due. Done.")
        return 0

    api = None
    if a.mode != "dry-run":
        token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
        if not token:
            log("ERROR: IG_ACCESS_TOKEN is not set.")
            return 2
        api = Api(os.environ.get("IG_GRAPH_HOST", "https://graph.instagram.com"),
                  os.environ.get("IG_API_VERSION", "v26.0"), token, os.environ.get("IG_USER_ID", "me"))
        try:
            who = api.whoami()
        except ApiError as e:
            log(f"ERROR: the token was rejected. {e}")
            return 3
        log(f"Token belongs to @{who.get('username')} (id {who.get('user_id')})")
        expect = os.environ.get("IG_EXPECT_USERNAME", "").strip().lstrip("@").lower()
        if expect and (who.get("username", "").lower() != expect):
            log(f"ERROR: expected @{expect} but the token is for @{who.get('username')}. Aborting.")
            return 4
        usage = api.publishing_usage()
        if usage:
            log(f"Publishing quota usage in the last 24 h: {usage.get('quota_usage')}")

    failures = 0
    for e in due:
        url = e.get("video_url") or (base.rstrip("/") + "/" + e["video"])
        log(f"\n== {e['date']} {e['time']}  {e['video']}")
        if a.mode == "dry-run":
            log(f"   would use video: {url}")
            log(f"   caption: {norm(e['caption'])[:110]}...")
            continue
        try:
            if a.mode == "publish":
                for m in api.recent_captions():
                    if norm(m.get("caption")) == norm(e["caption"]):
                        log(f"   already published ({m.get('permalink', m.get('id'))}). Skipping.")
                        break
                else:
                    m = None
                if m is not None:
                    continue
            if not video_reachable(url):
                raise ApiError(f"the video is not reachable at {url}")
            cid = api.create_reel(url, e["caption"])
            log(f"   container created: {cid}. Waiting for Instagram to process the video...")
            api.wait_ready(cid, a.poll_timeout, a.poll_interval)
            log("   video processed and accepted by Instagram.")
            if a.mode == "check":
                log("   CHECK ONLY: not publishing.")
                continue
            media_id = api.publish(cid)
            log(f"   PUBLISHED media {media_id} {api.permalink(media_id)}")
        except ApiError as err:
            failures += 1
            log(f"   FAILED: {err}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
