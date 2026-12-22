#!/usr/bin/env python3
"""Build schedule_linkedin.json from the Instagram schedule (noon slot only).

LinkedIn gets one post per day: the 12:00 IST entry from schedule.json, with
commentary generated from the Instagram caption. An existing commentary in
schedule_linkedin.json is kept when present, so hand edits survive rebuilds.
Replenished shorts are appended to both files by tools/shorts/replenish.py.

  python3 tools/publish/build_linkedin_schedule.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from linkedin_text import commentary_from_caption  # noqa: E402

INSTAGRAM_SCHEDULE = os.path.join(HERE, "schedule.json")
OUTPUT = os.path.join(HERE, "schedule_linkedin.json")
# LinkedIn posts once per day, at the noon slot.
LINKEDIN_TIMES = ["12:00"]
# First day covered by the LinkedIn queue (the day the automation went live).
START_DATE = "2026-12-22"


def main():
    instagram = json.load(open(INSTAGRAM_SCHEDULE, encoding="utf-8"))
    existing = {}
    if os.path.exists(OUTPUT):
        for e in json.load(open(OUTPUT, encoding="utf-8")):
            if e.get("commentary"):
                existing[e["video"]] = e["commentary"]

    entries = []
    for e in instagram:
        if e["time"] not in LINKEDIN_TIMES or e["date"] < START_DATE:
            continue
        entry = {
            "date": e["date"],
            "time": e["time"],
            "video": e["video"],
            "commentary": existing.get(e["video"]) or commentary_from_caption(e["caption"]),
        }
        if "video_url" in e:
            entry["video_url"] = e["video_url"]
        entries.append(entry)

    entries.sort(key=lambda x: (x["date"], x["time"]))
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Wrote {len(entries)} LinkedIn entries -> {OUTPUT}")
    if entries:
        print(f"  first: {entries[0]['date']} {entries[0]['time']}  {entries[0]['video']}")
        print(f"  last:  {entries[-1]['date']} {entries[-1]['time']}  {entries[-1]['video']}")


if __name__ == "__main__":
    main()
