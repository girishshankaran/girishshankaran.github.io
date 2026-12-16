#!/usr/bin/env python3
"""Publish scheduled YouTube Shorts through the YouTube Data API v3.

Modes
  dry-run  Show what would happen. Makes no API calls, needs no credentials.
  check    Validate the OAuth credentials, fetch the channel's recent titles and verify the
           video URL is reachable. Nothing is uploaded.
  publish  Do everything above, then upload the video (privacy per entry, default public).
           Never uploads a title that is already on the channel, so repeated runs cannot
           create duplicates.

A post is "due" when its time has passed and it is no more than 36 hours old (IST) - the same
window as the Instagram publisher, so a missed run catches up instead of losing the post.

Environment
  YT_CLIENT_ID      Google OAuth client id (Desktop app)
  YT_CLIENT_SECRET  Google OAuth client secret
  YT_REFRESH_TOKEN  OAuth refresh token for the YouTube channel (one-time consent flow)
  YT_CHANNEL_ID     Optional but recommended: the channel uploads must land on
                    (e.g. UCK8ZiZMA3SxZB6_mFeQ1pVQ). When set, dedupe reads this
                    channel's uploads and the run fails if an upload lands elsewhere.
  YT_PRIVACY        Optional; default "public" (also "private" or "unlisted")
  YT_BASE_URL       Where the MP4 files are hosted (public URL)
"""
import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BASE = "https://raw.githubusercontent.com/girishshankaran/solvecraft-posts/main/"
OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
API_BASE = "https://www.googleapis.com/youtube/v3"
UPLOAD_BASE = "https://www.googleapis.com/upload/youtube/v3/videos"
CHUNK_SIZE = 8 * 1024 * 1024

CATCH_UP_HOURS = 36


def log(msg):
    print(msg, flush=True)


class ApiError(Exception):
    pass


def http(method, url, data=None, headers=None, timeout=90):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        raise ApiError(f"{method} {url} failed with HTTP {e.code}: {e.read().decode()[:600]}")
    except urllib.error.URLError as e:
        raise ApiError(f"{method} {url} could not connect: {e.reason}")


def access_token():
    need = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
    missing = [k for k in need if not os.environ.get(k, "").strip()]
    if missing:
        raise ApiError(f"missing environment variables: {', '.join(missing)}")
    data = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"].strip(),
        "client_secret": os.environ["YT_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["YT_REFRESH_TOKEN"].strip(),
        "grant_type": "refresh_token",
    }).encode()
    _, _, body = http("POST", OAUTH_TOKEN_URL, data=data,
                      headers={"Content-Type": "application/x-www-form-urlencoded"})
    tok = json.loads(body or b"{}").get("access_token")
    if not tok:
        raise ApiError("OAuth did not return an access token (check YT_* secrets)")
    return tok


def api(token, path, params=None, method="GET", body=None):
    url = f"{API_BASE}/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = {"Authorization": f"Bearer {token}"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    _, _, raw = http(method, url, data=data, headers=headers)
    return json.loads(raw or b"{}")


def recent_titles(token, limit=25):
    """Titles of the target channel's most recent uploads (for dedupe)."""
    ch_id = os.environ.get("YT_CHANNEL_ID", "").strip()
    if ch_id:
        mine = api(token, "channels", {"part": "contentDetails", "mine": "true"})
        if ch_id not in [i["id"] for i in mine.get("items", [])]:
            raise ApiError(
                f"the OAuth token does not own YT_CHANNEL_ID {ch_id}; "
                "redo the consent flow and select the right channel")
        ch = api(token, "channels", {"part": "contentDetails", "id": ch_id})
    else:
        ch = api(token, "channels", {"part": "contentDetails", "mine": "true"})
    uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    items = api(token, "playlistItems",
                {"part": "snippet", "playlistId": uploads, "maxResults": str(limit)})
    return [i["snippet"]["title"] for i in items.get("items", [])]


def upload_video(token, video_path, title, description, tags, privacy):
    size = os.path.getsize(video_path)
    meta = {
        "snippet": {"title": title, "description": description,
                    "tags": tags, "categoryId": "27"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    # uploadType=resumable is required: without it the API treats the metadata body
    # as the media file itself and rejects it ("Media type ... is not supported").
    init_url = f"{UPLOAD_BASE}?uploadType=resumable&part=snippet,status&notifySubscribers=true"
    _, headers, _ = http(
        "POST", init_url, data=json.dumps(meta).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(size),
        })
    session = headers.get("Location") or headers.get("location")
    if not session:
        raise ApiError("no resumable-upload session URL returned")

    with open(video_path, "rb") as f:
        start = 0
        while start < size:
            chunk = f.read(CHUNK_SIZE)
            end = start + len(chunk) - 1
            status, _, body = http(
                "PUT", session, data=chunk,
                headers={"Content-Type": "video/mp4",
                         "Content-Range": f"bytes {start}-{end}/{size}"},
                timeout=300)
            start = end + 1
            if status in (200, 201):
                vid = json.loads(body or b"{}")
                want = os.environ.get("YT_CHANNEL_ID", "").strip()
                got = (vid.get("snippet") or {}).get("channelId", "")
                if want and got and got != want:
                    raise ApiError(
                        f"uploaded to channel {got}, but YT_CHANNEL_ID is {want} - "
                        "the OAuth consent selected the wrong channel; redo it and "
                        "delete the stray video in YouTube Studio")
                return vid.get("id", "")
            if status != 308:
                raise ApiError(f"upload failed with HTTP {status}")
    raise ApiError("upload ended without a video id")


def load_schedule(path):
    with open(path, encoding="utf-8") as f:
        entries = json.load(f)
    for e in entries:
        for k in ("date", "time", "video", "title", "description"):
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
        if due <= now and now - due <= timedelta(hours=CATCH_UP_HOURS):
            out.append(e)
    return out


def video_reachable(url):
    try:
        _, _, _ = http("HEAD", url, timeout=30)
        return True
    except ApiError:
        return False


def norm(text):
    return " ".join((text or "").split())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["dry-run", "check", "publish"], default="dry-run")
    ap.add_argument("--schedule", default=os.path.join(HERE, "schedule_youtube.json"))
    ap.add_argument("--only", help="act on this one video file regardless of its date")
    ap.add_argument("--now", help="override the current IST time, e.g. '2026-12-15 12:10' (testing)")
    a = ap.parse_args(argv)

    now = datetime.strptime(a.now, "%Y-%m-%d %H:%M").replace(tzinfo=IST) if a.now else datetime.now(IST)
    base = os.environ.get("YT_BASE_URL", DEFAULT_BASE)
    entries = load_schedule(a.schedule)
    due = select(entries, now, a.only)
    log(f"Now (IST): {now:%Y-%m-%d %H:%M} | mode: {a.mode} | {len(due)} video(s) due")
    if not due:
        log("Nothing due. Done.")
        return 0

    token = None
    titles = []
    if a.mode != "dry-run":
        try:
            token = access_token()
            titles = recent_titles(token)
            log(f"Channel OK; {len(titles)} recent upload titles fetched for dedupe.")
        except ApiError as e:
            log(f"ERROR: {e}")
            return 3

    failures = 0
    for e in due:
        url = e.get("video_url") or (base.rstrip("/") + "/" + e["video"])
        log(f"\n== {e['date']} {e['time']}  {e['video']}")
        log(f"   title: {e['title']}")
        if a.mode == "dry-run":
            log(f"   would upload from: {url}")
            continue
        try:
            if norm(e["title"]) in {norm(t) for t in titles}:
                log("   already on the channel. Skipping.")
                continue
            if not video_reachable(url):
                raise ApiError(f"the video is not reachable at {url}")
            if a.mode == "check":
                log("   CHECK ONLY: credentials valid, video reachable, not uploading.")
                continue
            privacy = e.get("privacy") or os.environ.get("YT_PRIVACY", "public")
            tags = [t.lstrip("#") for t in e.get("tags", [])] or None
            vid = upload_video(token, _download(url), e["title"],
                               e["description"], tags, privacy)
            log(f"   UPLOADED https://youtu.be/{vid} ({privacy})")
        except ApiError as err:
            failures += 1
            log(f"   FAILED: {err}")
    return 1 if failures else 0


_cache_dir = os.path.join(HERE, ".yt-cache")


def _download(url):
    """Fetch the MP4 to a local cache file (the API needs a local file for chunked upload)."""
    os.makedirs(_cache_dir, exist_ok=True)
    path = os.path.join(_cache_dir, os.path.basename(url))
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    _, _, body = http("GET", url, timeout=300)
    with open(path, "wb") as f:
        f.write(body)
    return path


if __name__ == "__main__":
    sys.exit(main())
