# Scheduled Instagram Reels

Posts one Class 10 Reel a day at 1:00 PM IST through the Instagram API
(Instagram Login product, `graph.instagram.com`). The videos live in the
`girishshankaran/solvecraft-posts` repo and are read from
`raw.githubusercontent.com`, so this repo only holds the schedule and the code.

## Files

| File | Purpose |
| --- | --- |
| `schedule.json` | One entry per post: `date`, `time` (IST), `video` file name, `caption` |
| `publish_instagram.py` | dry-run / check / publish. Never posts the same caption twice |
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

CI runs `.github/workflows/publish.yml` at 13:11 IST and again at 15:00 IST.
Both runs are safe: a post is only due on its own date, and anything already on
the account is skipped. Trigger it manually from the Actions tab to choose a
mode (`dry-run`, `check`, `publish`) or a single video.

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
