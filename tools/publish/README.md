# Scheduled Instagram Reels

Posts one Class 10 Reel a day at 1:00 PM IST through the Instagram API
(Instagram Login product, `graph.instagram.com`). All videos live in the public
`girishshankaran/solvecraft-posts` repo (new schedule entries can carry their own
`video_url`; older entries fall back to the publisher's default base URL). They are
read from `raw.githubusercontent.com`.

## Files

| File | Purpose |
| --- | --- |
| `schedule.json` | One entry per post: `date`, `time` (IST), `video` file name, `caption` |
| `schedule_youtube.json` | Same timing, plus `title` / `description` / `tags` for YouTube (built by `build_youtube_schedule.py`) |
| `publish_instagram.py` | dry-run / check / publish. Never posts the same caption twice |
| `publish_youtube.py` | dry-run / check / publish for YouTube Shorts. Never uploads the same title twice |
| `build_youtube_schedule.py` | Regenerates `schedule_youtube.json` from `schedule.json` + the caption files / shorts specs |
| `get_yt_refresh_token.py` | One-time local helper that gets the YouTube OAuth refresh token |
| `check_token_expiry.py` | Exits non-zero when the token has ≤10 days left, so GitHub emails you |
| `token_expiry.txt` | The day (YYYY-MM-DD) you generated the current token - **not committed** |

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

CI runs `.github/workflows/publish.yml` six times a day — 12:05, 12:31, 13:11,
14:15, 15:00 and 16:30 IST — with a job per platform (Instagram and YouTube), so a
GitHub scheduler hiccup costs a delay, not a lost post (the 36 h catch-up window is
the final safety net). All runs are safe: a post is only due once its time has
passed, and anything already on the account or channel is skipped. Trigger it
manually from the Actions tab to choose a mode (`dry-run`, `check`, `publish`) or a
single video.

### Handover from manual scheduling

Until recently the daily 1:00 PM posts were scheduled by hand in Instagram,
using the ready-made captions in the `solvecraft-posts` repo
(`captions_videos.md` … `captions_videos4.md`). Those keep running for now, so:

- This workflow fires at **13:11 IST**, ten minutes *after* the manual posts
  (~13:01 IST), so the manual ones always win and this run only fills gaps.
- Never put the same date in both places without deleting the manual one first:
  Instagram's scheduler does not dedupe, so the *manual* post would duplicate
  ours. The dedupe here only protects this workflow.
- When manual scheduling stops, delete the remaining manual posts for
  20 Dec onward, then move the cron back to `"31 7 * * *"`.


Locally:

```sh
python3 tools/publish/publish_instagram.py --mode dry-run
IG_ACCESS_TOKEN=... python3 tools/publish/publish_instagram.py --mode check --only short35_lens_formula.mp4
```

`check` uploads the video and waits for Instagram to process it, but does not
publish - useful for confirming a video is accepted before its date.

## YouTube Shorts (publish-youtube job in publish.yml)

Published by the `publish-youtube` job inside `publish.yml`, on the same six crons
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
3. appends entries to `schedule.json` and `schedule_youtube.json`, continuing the daily
   13:00 IST cadence from the day after the current last date; and
4. commits + pushes the new MP4s to `solvecraft-posts` (main), then commits + pushes the
   schedules and trimmed bank here.

This workflow needs a repo secret `POSTS_PUSH_TOKEN`: a fine-grained PAT with
**Contents: Read and write** on `girishshankaran/solvecraft-posts` (the built-in
`GITHUB_TOKEN` cannot push to another repo). Add it with:

```sh
gh secret set POSTS_PUSH_TOKEN --repo girishshankaran/girishshankaran.github.io
```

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
   - **Schedule:** daily at 12:01 Asia/Kolkata
3. One job is enough: its dispatch runs both the Instagram and YouTube jobs. (A
   second job dispatching `publish_youtube.yml` still works if you ever want a
   YouTube-only trigger.)

GitHub's own crons stay in place as a second line of defence, and the 36 h catch-up
window remains the final safety net.
