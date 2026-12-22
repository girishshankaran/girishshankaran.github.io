# Scheduled Instagram Reels

Posts two Reels a day at 12:00 PM and 6:00 PM IST through the Instagram API
(Instagram Login product, `graph.instagram.com`). All videos live in the public
`girishshankaran/solvecraft-posts` repo (new schedule entries can carry their own
`video_url`; older entries fall back to the publisher's default base URL). They are
read from `raw.githubusercontent.com`. YouTube Shorts follow the same two slots;
LinkedIn gets the noon slot only (one post a day) — see the LinkedIn section below.

## Files

| File | Purpose |
| --- | --- |
| `schedule.json` | One entry per post: `date`, `time` (IST), `video` file name, `caption` |
| `schedule_youtube.json` | Same timing, plus `title` / `description` / `tags` for YouTube (built by `build_youtube_schedule.py`) |
| `schedule_linkedin.json` | One entry per day (12:00 IST noon slot): `date`, `time`, `video`, `commentary` |
| `publish_instagram.py` | dry-run / check / publish. Never posts the same caption twice |
| `publish_youtube.py` | dry-run / check / publish for YouTube Shorts. Never uploads the same title twice |
| `publish_linkedin.py` | dry-run / check / publish for LinkedIn videos. Skips anything already in the publish ledger |
| `build_youtube_schedule.py` | Regenerates `schedule_youtube.json` from `schedule.json` + the caption files / shorts specs |
| `build_linkedin_schedule.py` | Regenerates `schedule_linkedin.json` from `schedule.json` (noon slots, keeps hand-edited commentary) |
| `linkedin_text.py` | Builds LinkedIn commentary from an Instagram caption or content-bank spec |
| `get_yt_refresh_token.py` | One-time local helper that gets the YouTube OAuth refresh token |
| `get_linkedin_token.py` | One-time local helper that gets a LinkedIn access token |
| `check_token_expiry.py` | Exits non-zero when the Instagram token has ≤10 days left, so GitHub emails you |
| `check_linkedin_token_expiry.py` | Same for the LinkedIn token |
| `token_expiry.txt` | The day (YYYY-MM-DD) you generated the current Instagram token - **not committed** |
| `linkedin_token_expiry.txt` | The day you generated the LinkedIn token - **not committed** |
| `linkedin_published.json` | Ledger of published LinkedIn posts (video → post URN); committed by the publish workflow |

## One-time setup

1. In the [Meta for Developers](https://developers.facebook.com/) app, add the
   **Instagram Graph API** product and the *Instagram Login* product, with
   permissions `instagram_basic`, `instagram_content_publish`,
   `instagram_manage_insights` (and `pages_read_engagement` if the app asks).
2. Generate a **User access token** for the Instagram account and put it in the
   repo secret `IG_ACCESS_TOKEN`. User tokens last about 60 days.
3. Put the account name (without `@`) in the secret `IG_EXPECT_USERNAME`, so a
   token for the wrong account aborts instead of posting.
4. Put that day's date in `tools/publish/token_expiry.txt`.
5. Add posts to `schedule.json` and push the matching MP4 to the
   `solvecraft-posts` repo.

## Running it

CI runs `.github/workflows/publish.yml` eleven times a day — 11:35, 12:01,
13:11, 13:45, 15:00, 16:30, 17:31, 18:01, 18:45, 20:00 and 21:30 IST — with a
job per platform (Instagram, YouTube and LinkedIn), so a GitHub scheduler hiccup
costs a delay, not a lost post (the 36 h catch-up window is the final safety net).
All runs are safe: a post is only due once its time has passed, and anything
already on the account, channel or LinkedIn ledger is skipped. Trigger it manually
from the Actions tab to choose a mode (`dry-run`, `check`, `publish`) or a single
video.

### Manual scheduling retired

The older hand-scheduled Instagram posts have been replaced by the pipeline.
Posts are now scheduled automatically two per day at 12:00 PM and 6:00 PM IST,
and the caption/title dedupe protects against duplicates.


Locally:

```sh
python3 tools/publish/publish_instagram.py --mode dry-run
IG_ACCESS_TOKEN=... python3 tools/publish/publish_instagram.py --mode check --only short35_lens_formula.mp4
```

`check` uploads the video and waits for Instagram to process it, but does not
publish - useful for confirming a video is accepted before its date.

## YouTube Shorts (publish-youtube job in publish.yml)

Published by the `publish-youtube` job inside `publish.yml`, on the same crons
and the same 36 h catch-up as Instagram (`publish_youtube.yml` is dispatch-only —
GitHub never fired that workflow's own schedule, so scheduling lives where it is
proven to fire). Uploads go through the YouTube Data API v3 (`videos.insert`,
resumable). Dedupe compares the **title** against the channel's 25 most recent
uploads. One-time setup:

1. In [Google Cloud](https://console.cloud.google.com/): create a project, enable
   **YouTube Data API v3**, set up the **OAuth consent screen** (External; add your
   Google account as a test user).
2. Credentials → Create OAuth client ID → **Desktop app**. Note the client id and secret.
3. Get the refresh token (opens the consent screen, prints the token):

   ```sh
   python3 tools/publish/get_yt_refresh_token.py --client-id ... --client-secret ...
   ```

4. Add repo secrets: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`
   (optional `YT_PRIVACY`, default `public`).
5. Rebuild the schedule whenever shorts change, then test:

   ```sh
   python3 tools/publish/build_youtube_schedule.py
   gh workflow run "Publish YouTube Shorts" -f mode=check
   ```

Notes: default API quota allows ~6 uploads/day (we use 1); `mode=check` validates
credentials without uploading; a video that misses its day is caught up within 36 h
like Instagram, and anything already on the channel is skipped.

## LinkedIn (publish-linkedin job in publish.yml)

Posts **one video a day at 12:00 PM IST** (the noon slot from `schedule.json`) via
the LinkedIn REST API: the Videos API uploads the MP4 from `solvecraft-posts`
(initialize → PUT parts → finalize → wait for `AVAILABLE`), then the Posts API
creates a public feed post with that video and the entry's `commentary`. The
commentary is generated from the Instagram caption (`linkedin_text.py`): the
worked-example line stays, Instagram's "Scan the QR / Link in bio" line is replaced
with the Google Play CTA, and `#Reels` is dropped. Specs with `li_hook` / `li_body`
use those instead.

Setup (one-time):

1. In the [LinkedIn Developer Portal](https://www.linkedin.com/developers/apps),
   create an app (LinkedIn asks for a company page). Under **Products**, add
   **Sign In with LinkedIn using OpenID Connect** (`openid profile`) and
   **Share on LinkedIn** (`w_member_social`). To post as a **company page**, also
   add the **Community Management API** (`w_organization_social`,
   `r_organization_social` — access may need approval).
2. Under **Auth → Authorized redirect URLs**, add `http://localhost:8765/callback`
   (exact match). Copy the Client ID and Primary Client Secret.
3. Get a token (opens the consent screen, catches the redirect on localhost):
   ```sh
   python3 tools/publish/get_linkedin_token.py --client-id ... --client-secret ...
   # company page: add --scope "openid profile w_organization_social r_organization_social"
   ```
4. Add repo secrets:
   ```sh
   gh secret set LI_ACCESS_TOKEN
   gh secret set LI_AUTHOR_URN   # optional: urn:li:organization:<page-id>; omit for your personal profile
   ```
   Personal-profile tokens resolve the member URN via `/v2/userinfo`.
5. Put that day's date in `tools/publish/linkedin_token_expiry.txt` (not committed).
6. Build the schedule and test:
   ```sh
   python3 tools/publish/build_linkedin_schedule.py
   python3 tools/publish/publish_linkedin.py --mode dry-run
   gh workflow run "Publish scheduled posts" -f mode=check
   ```

### Posting as the ZetaShift Labs page

The page is `linkedin.com/company/zetashift-labs` → `urn:li:organization:143633145`.
Posting as the page needs the **Community Management API**, which LinkedIn vets
before it hands out the scopes:

1. The member who authorises the token must be an **ADMINISTRATOR** (or
   `CONTENT_ADMINISTRATOR`) of the page.
2. Under **Settings**, verify the app against the page, and make sure the page
   itself is verified. Vetting checks the organisation's legal name, registered
   address, website and a **business email on that domain**
   (`support@zetashiftlabs.com`); personal email addresses are rejected.
3. **Products → Community Management API → Request access** opens the access
   request form. Approval grants **Development tier** (manage your own pages);
   **Standard tier** needs a screen recording of the app on top of that. A rejected
   app cannot re-apply — it has to be replaced by a new app.
4. Once approved, get the token with
   `--scope "openid profile w_organization_social r_organization_social"` and set
   `LI_AUTHOR_URN=urn:li:organization:143633145`.

The numeric page ID is visible in the public page HTML, which avoids the
Organization Lookup API (that one needs `rw_organization_admin`):

```sh
curl -s https://www.linkedin.com/company/zetashift-labs/ | grep -o 'urn:li:organization:[0-9]*' | head -1
```

Until the page token exists the same publisher works unchanged from a personal
profile (leave `LI_AUTHOR_URN` unset) — `schedule_linkedin.json` needs no rebuild.

Notes:

- **Token lifetime:** access tokens last 60 days (refresh tokens need special
  approval). `check_linkedin_token_expiry.py` runs in the `token-health` job and
  fails at ≤10 days left, like the Instagram check. If `LI_ACCESS_TOKEN` is not set
  at all, the workflow logs a warning and skips LinkedIn instead of failing.
- **Dedupe:** LinkedIn member tokens cannot read back the member's own posts and
  the Posts API has no idempotency key. Every successful post URN is recorded in
  `linkedin_published.json` and the workflow commits that ledger, so retry crons
  skip a post that is already live. Organization tokens with `r_organization_social`
  also check the author's recent posts before posting.
- **Video limits:** 3 seconds–30 minutes, 75 KB–500 MB, MP4 (our shorts are well
  inside these). Commentary max 3000 characters.
- **Environment overrides:** `LI_VERSION` (default `202611`), `LI_API_HOST`,
  `LI_BASE_URL`, `LI_AUTHOR_URN`. A 426 error means LinkedIn retired that API
  version — bump `LI_VERSION`.
- **Manual posting:** if a run times out at the Posts API step, the post may or may
  not be live; check the profile before re-running and add the URN to the ledger if
  needed. `--only <video.mp4>` with `--mode check` / `publish` acts on a single entry.

## Replenishing the queue (replenish.yml)

`.github/workflows/replenish.yml` keeps the runway full. It runs every Sunday at
09:00 IST and can be triggered on demand (Actions → *Replenish shorts queue* → Run
workflow). Optional inputs filter the selection: `board` (CBSE/ICSE/Any),
`class_level` (10/11/12/Any), `subject` (Maths/Physics/Chemistry/Biology/Computer
Science/Any) and a free-text `topic`. Any/blank inputs randomly pick matching specs
from the CBSE/ICSE Class X–XII content bank. Each run:

1. randomly picks `count` specs from `tools/shorts/content_bank.json` (filtered by the
   selected board/class/subject/topic); specs declare `subject`, `board` and `class`
   (older specs fall back to parsing `badge`);
2. renders them with `tools/shorts/generate_shorts.py` into the checked-out
   `girishshankaran/solvecraft-posts` repo (public, so the publishers fetch them from
   `raw.githubusercontent.com`; new schedule entries carry a `video_url` pointing at
   `solvecraft-posts/main/`);
3. appends entries to `schedule.json` and `schedule_youtube.json` (two-per-day
   cadence, 12:00 and 18:00 IST) and to `schedule_linkedin.json` (noon slots only,
   one post per day) continuing after the last scheduled slot; and
4. commits + pushes the new MP4s to `solvecraft-posts` (main), then commits + pushes the
   schedules (`schedule.json`, `schedule_youtube.json`, `schedule_linkedin.json`) and
   trimmed bank here.

This workflow needs a repo secret `POSTS_PUSH_TOKEN`: a fine-grained PAT with
**Contents: Read and write** on `girishshankaran/solvecraft-posts` (the built-in
`GITHUB_TOKEN` cannot push to another repo). Add it with:

```sh
gh secret set POSTS_PUSH_TOKEN --repo girishshankaran/girishshankaran.github.io
```

LinkedIn commentary is derived from `ig_caption`; specs may also supply
`li_hook` / `li_body` to override the generated text.

When the bank is empty the run is a no-op. Top up `tools/shorts/content_bank.json`
(`stem`, `slug`, `board`, `class` (10/11/12, optional if `badge` says `CLASS 10`),
`badge`, `subject`, `title`, `subtitle`, `step1`, `step2`, `answer`, `ig_caption`,
`yt_title`, `yt_hashtags`) and the next run extends the schedule. For CBSE & ICSE
specs use `"board": "CBSE & ICSE"`; the filters match either board. Replenished
shorts link to the Learn index (`/learn/`) rather than a per-topic Learn page.

Local test: `python3 tools/shorts/replenish.py --count 1 --dry-run`
(filtered example: `--board ICSE --class 12 --subject Physics --topic optics`).

## External cron (recommended - GitHub's scheduler is best-effort)

GitHub's `schedule` event has no SLA: we have seen runs delayed for hours and a whole
afternoon skipped. The catch-up window means a missed run costs a delay, not a lost
post - but for on-time posting, trigger the workflows from outside:

1. Create a fine-grained PAT (this repo, **Actions: Read and write**, no expiry) and
   store it in your password manager.
2. In [cron-job.org](https://cron-job.org) (free tier supports custom headers), create
   a job with:
   - **URL:** `POST https://api.github.com/repos/girishshankaran/girishshankaran.github.io/actions/workflows/publish.yml/dispatches`
   - **Headers:** `Authorization: Bearer <PAT>`, `Accept: application/vnd.github+json`
   - **Body:** `{"ref": "master", "inputs": {"mode": "publish"}}`
   - **Schedule:** daily at 12:01 and 18:01 Asia/Kolkata
3. Each dispatch runs the Instagram, YouTube and LinkedIn jobs. (A second job
   dispatching `publish_youtube.yml` still works if you ever want a YouTube-only
   trigger.)

GitHub's own crons stay in place as a second line of defence, and the 36 h catch-up
window remains the final safety net.
