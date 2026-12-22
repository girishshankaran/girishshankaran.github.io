#!/usr/bin/env python3
"""Publish scheduled LinkedIn video posts through the LinkedIn REST API.

Modes
  dry-run  Show what would happen. Makes no API calls, needs no token.
  check    Validate the token/author, check dedupe access and verify the video
           URL is reachable. Uploads and posts nothing.
  publish  Do everything above, then upload the video (Videos API) and create
           the post (Posts API). Skips anything already in the ledger or, when
           the token can read the author's posts, already on the profile.

A post is "due" when its time has passed and it is no more than 36 hours old
(IST) - the same catch-up window as the Instagram and YouTube publishers.

Unlike Instagram and YouTube, a LinkedIn member token cannot read back the
member's own posts (r_member_social is restricted) and the Posts API has no
idempotency key. Successful post URNs are therefore recorded in
linkedin_published.json, which the publish workflow commits, so repeated runs
skip posts that are already live. Organization tokens with r_organization_social
get a second guard: recent post commentary is checked before posting.

Environment
  LI_ACCESS_TOKEN   LinkedIn access token (required for check / publish)
  LI_AUTHOR_URN     Optional: urn:li:person:<id> or urn:li:organization:<id>.
                    Defaults to the member who owns the token (via /v2/userinfo).
  LI_VERSION        Marketing API version in YYYYMM form, default 202611
  LI_API_HOST       Default https://api.linkedin.com
  LI_BASE_URL       Where the MP4 files are hosted (public URL)
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BASE = "https://raw.githubusercontent.com/girishshankaran/solvecraft-posts/main/"
DEFAULT_API_HOST = "https://api.linkedin.com"
DEFAULT_VERSION = "202611"
CATCH_UP_HOURS = 36
MAX_COMMENTARY = 3000


def log(msg):
    print(msg, flush=True)


class ApiError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def _safe_url(url):
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def http(method, url, data=None, headers=None, timeout=90):
    """Perform an HTTP request. Returns (status, lower-case headers, body bytes)."""
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, hdrs, resp.read()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:800]
        raise ApiError(f"{method} {_safe_url(url)} failed with HTTP {e.code}: {body}", e.code)
    except urllib.error.URLError as e:
        raise ApiError(f"{method} {_safe_url(url)} could not connect: {e.reason}")


class Api:
    def __init__(self, host, version, token):
        self.host = host.rstrip("/")
        self.version = version
        self.token = token

    def headers(self, json_body=False):
        h = {
            "Authorization": f"Bearer {self.token}",
            "LinkedIn-Version": self.version,
            "X-Restli-Protocol-Version": "2.0.0",
        }
        if json_body:
            h["Content-Type"] = "application/json"
        return h

    def call(self, method, path, params=None, body=None, extra_headers=None, timeout=90):
        url = f"{self.host}/{path.lstrip('/')}"
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        headers = self.headers(json_body=body is not None)
        if extra_headers:
            headers.update(extra_headers)
        data = json.dumps(body).encode() if body is not None else None
        _, hdrs, raw = http(method, url, data=data, headers=headers, timeout=timeout)
        if not raw:
            return {}, hdrs
        try:
            return json.loads(raw.decode("utf-8")), hdrs
        except json.JSONDecodeError:
            raise ApiError(f"{method} {path} returned non-JSON: {raw[:200]!r}")

    # --- LinkedIn operations -------------------------------------------------
    def userinfo(self):
        data, _ = self.call("GET", "v2/userinfo")
        return data

    def list_recent_posts(self, author, count=50):
        data, _ = self.call(
            "GET", "rest/posts",
            params={"q": "author", "author": author, "count": str(count), "sortBy": "CREATED"},
            extra_headers={"X-RestLi-Method": "FINDER"},
        )
        return data.get("elements", [])

    def initialize_video(self, author, size):
        data, _ = self.call("POST", "rest/videos?action=initializeUpload", body={
            "initializeUploadRequest": {
                "owner": author,
                "fileSizeBytes": size,
                "uploadCaptions": False,
                "uploadThumbnail": False,
            }
        })
        value = (data or {}).get("value") or {}
        if not value.get("video") or not value.get("uploadInstructions"):
            raise ApiError(f"unexpected initializeUpload response: {str(data)[:300]}")
        return value

    def finalize_video(self, video_urn, upload_token, part_ids):
        self.call("POST", "rest/videos?action=finalizeUpload", body={
            "finalizeUploadRequest": {
                "video": video_urn,
                "uploadToken": upload_token,
                "uploadedPartIds": part_ids,
            }
        })

    def video_status(self, video_urn):
        data, _ = self.call("GET", "rest/videos/" + urllib.parse.quote(video_urn, safe=""))
        return data.get("status", ""), data.get("processingFailureReason", "")

    def create_post(self, author, commentary, video_urn):
        body = {
            "author": author,
            "commentary": commentary,
            "visibility": "PUBLIC",
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": [],
            },
            "content": {"media": {"id": video_urn}},
            "lifecycleState": "PUBLISHED",
            "isReshareDisabledByAuthor": False,
        }
        _, hdrs = self.call("POST", "rest/posts", body=body, timeout=120)
        return hdrs.get("x-restli-id") or hdrs.get("x-restli-urn") or ""


def norm(text):
    return " ".join((text or "").split())


def commentary_hash(text):
    return hashlib.sha256(norm(text).encode("utf-8")).hexdigest()[:16]


def entry_commentary(e):
    return e.get("commentary") or e.get("caption") or ""


def load_schedule(path):
    with open(path, encoding="utf-8") as f:
        entries = json.load(f)
    for e in entries:
        for k in ("date", "time", "video"):
            if k not in e:
                raise SystemExit(f"schedule entry is missing '{k}': {e}")
        if not entry_commentary(e):
            raise SystemExit(f"schedule entry has no commentary/caption: {e}")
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
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def download(url):
    _, _, body = http("GET", url, timeout=300)
    if not body:
        raise ApiError(f"the video at {url} is empty")
    return body


def load_ledger(path):
    if not os.path.exists(path):
        return {}
    try:
        data = json.load(open(path, encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError) as e:
        log(f"WARNING: could not read ledger {path}: {e}")
        return {}


def save_ledger(path, ledger):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(ledger, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def wait_available(api, video_urn, timeout, interval):
    deadline = time.time() + timeout
    while True:
        status, reason = api.video_status(video_urn)
        if status == "AVAILABLE":
            return
        if status == "PROCESSING_FAILED":
            raise ApiError(f"LinkedIn could not process the video: {reason or 'PROCESSING_FAILED'}")
        if time.time() > deadline:
            raise ApiError(f"Timed out waiting for LinkedIn to process the video (last status: {status})")
        time.sleep(interval)


def upload_video(api, author, data, poll_timeout, poll_interval):
    """Upload the MP4 through the Videos API and return its video URN."""
    value = api.initialize_video(author, len(data))
    video_urn = value["video"]
    upload_token = value.get("uploadToken", "")
    part_ids = []
    for inst in value["uploadInstructions"]:
        first, last = int(inst["firstByte"]), int(inst["lastByte"])
        chunk = data[first:last + 1]
        status, hdrs, _ = http(
            "PUT", inst["uploadUrl"], data=chunk,
            headers={"Content-Type": "application/octet-stream"}, timeout=300)
        if status not in (200, 201):
            raise ApiError(f"video part upload failed with HTTP {status}")
        etag = (hdrs.get("etag") or "").strip().strip('"')
        if not etag:
            raise ApiError("video part upload returned no ETag header")
        part_ids.append(etag)
    api.finalize_video(video_urn, upload_token, part_ids)
    log(f"   uploaded {len(data)} bytes in {len(part_ids)} part(s); waiting for LinkedIn to process...")
    wait_available(api, video_urn, poll_timeout, poll_interval)
    log("   video processed and accepted by LinkedIn.")
    return video_urn


def resolve_author(api, explicit):
    """Return (author_urn, identity_name) using LI_AUTHOR_URN or the token's member."""
    author = explicit or None
    if author and not (author.startswith("urn:li:person:") or author.startswith("urn:li:organization:")):
        raise ApiError("LI_AUTHOR_URN must be urn:li:person:<id> or urn:li:organization:<id>")
    name = ""
    try:
        info = api.userinfo() or {}
        name = info.get("name") or info.get("given_name", "")
        if not author:
            sub = info.get("sub")
            if not sub:
                raise ApiError("the token's /v2/userinfo response has no 'sub' member id")
            author = f"urn:li:person:{sub}"
    except ApiError as e:
        if e.status == 401:
            raise ApiError(f"the LinkedIn token was rejected. {e}", 401)
        if not author:
            raise ApiError(
                "could not resolve the member URN from the token (needs the 'openid' "
                "scope). Set LI_AUTHOR_URN to urn:li:person:<id> or "
                "urn:li:organization:<id>. " + str(e))
        log(f"   note: /v2/userinfo unavailable ({e.status}); using LI_AUTHOR_URN {author}")
    return author, name


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["dry-run", "check", "publish"], default="dry-run")
    ap.add_argument("--schedule", default=os.path.join(HERE, "schedule_linkedin.json"))
    ap.add_argument("--ledger", default=os.path.join(HERE, "linkedin_published.json"))
    ap.add_argument("--only", help="act on this one video file regardless of its date")
    ap.add_argument("--now", help="override the current IST time, e.g. '2026-12-22 12:05' (testing)")
    ap.add_argument("--poll-interval", type=float, default=5.0)
    ap.add_argument("--poll-timeout", type=float, default=300.0)
    a = ap.parse_args(argv)

    now = datetime.strptime(a.now, "%Y-%m-%d %H:%M").replace(tzinfo=IST) if a.now else datetime.now(IST)
    base = os.environ.get("LI_BASE_URL", DEFAULT_BASE)
    entries = load_schedule(a.schedule)
    due = select(entries, now, a.only)
    log(f"Now (IST): {now:%Y-%m-%d %H:%M} | mode: {a.mode} | {len(due)} post(s) due")
    if not due:
        log("Nothing due. Done.")
        return 0

    if a.mode == "dry-run":
        for e in due:
            url = e.get("video_url") or (base.rstrip("/") + "/" + e["video"])
            log(f"\n== {e['date']} {e['time']}  {e['video']}")
            log(f"   would use video: {url}")
            log(f"   commentary: {norm(entry_commentary(e))[:120]}...")
        return 0

    token = os.environ.get("LI_ACCESS_TOKEN", "").strip()
    if not token:
        log("ERROR: LI_ACCESS_TOKEN is not set.")
        return 2
    api = Api(
        os.environ.get("LI_API_HOST", DEFAULT_API_HOST).strip().rstrip("/"),
        os.environ.get("LI_VERSION", DEFAULT_VERSION).strip(),
        token,
    )
    try:
        author, name = resolve_author(api, os.environ.get("LI_AUTHOR_URN", "").strip())
    except ApiError as e:
        log(f"ERROR: {e}")
        return 3
    log(f"Author: {author}" + (f" ({name})" if name else ""))

    can_read = False
    recent = []
    try:
        recent = api.list_recent_posts(author)
        can_read = True
        log(f"Read access OK; {len(recent)} recent post(s) fetched for dedupe.")
    except ApiError as e:
        if e.status == 401:
            log(f"ERROR: the LinkedIn token was rejected. {e}")
            return 3
        log(f"Note: cannot list recent posts (HTTP {e.status}); "
            "dedupe will rely on the ledger only.")

    ledger = load_ledger(a.ledger)
    failures = 0
    for e in due:
        url = e.get("video_url") or (base.rstrip("/") + "/" + e["video"])
        commentary = entry_commentary(e)
        chash = commentary_hash(commentary)
        log(f"\n== {e['date']} {e['time']}  {e['video']}")
        try:
            rec = ledger.get(e["video"])
            if rec and rec.get("commentary_hash") == chash:
                log(f"   already published ({rec.get('post_urn') or 'recorded'}). Skipping.")
                continue
            if can_read:
                match = next(
                    (p for p in recent if norm(p.get("commentary")) == norm(commentary)),
                    None,
                )
                if match is not None:
                    urn = match.get("id", "")
                    ledger[e["video"]] = {
                        "post_urn": urn,
                        "published_at": datetime.now(IST).isoformat(timespec="seconds"),
                        "commentary_hash": chash,
                    }
                    save_ledger(a.ledger, ledger)
                    log(f"   already on LinkedIn ({urn}). Recorded in ledger. Skipping.")
                    continue
            if not video_reachable(url):
                raise ApiError(f"the video is not reachable at {url}")
            if len(commentary) > MAX_COMMENTARY:
                raise ApiError(f"commentary is {len(commentary)} chars (LinkedIn allows {MAX_COMMENTARY})")
            if a.mode == "check":
                log("   CHECK ONLY: token/author valid, video reachable, not uploading.")
                continue
            video_urn = upload_video(api, author, download(url), a.poll_timeout, a.poll_interval)
            try:
                post_urn = api.create_post(author, commentary, video_urn)
            except ApiError as err:
                if err.status == 422 and "duplicate" in str(err).lower():
                    log("   LinkedIn says this content is already posted. Relying on its duplicate guard; "
                        "check the profile and add the URN to the ledger if needed.")
                    continue
                raise ApiError(
                    f"{err} — the post may or may not be live; check the profile before "
                    "retrying (not recorded in the ledger)")
            ledger[e["video"]] = {
                "post_urn": post_urn,
                "published_at": datetime.now(IST).isoformat(timespec="seconds"),
                "commentary_hash": chash,
            }
            save_ledger(a.ledger, ledger)
            link = f"https://www.linkedin.com/feed/update/{post_urn}/" if post_urn else ""
            log(f"   PUBLISHED {post_urn or '(no URN returned)'} {link}".rstrip())
        except ApiError as err:
            failures += 1
            log(f"   FAILED: {err}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
