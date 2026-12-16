#!/usr/bin/env python3
"""Replenish the short-video pipeline from the content bank.

Takes the next N unused specs from tools/shorts/content_bank.json, renders the
MP4s into videos/ (served from this public repo via raw.githubusercontent.com),
appends matching entries to tools/publish/schedule.json and
tools/publish/schedule_youtube.json (continuing the daily 13:00 IST cadence
after the last scheduled date), and removes the consumed specs from the bank.

Usage:
  python3 tools/shorts/replenish.py --count 7
  python3 tools/shorts/replenish.py --count 7 --dry-run
"""
import argparse
import importlib.util
import json
import os
import re
import sys
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BANK = os.path.join(HERE, "content_bank.json")
SCHED_IG = os.path.join(ROOT, "tools", "publish", "schedule.json")
SCHED_YT = os.path.join(ROOT, "tools", "publish", "schedule_youtube.json")
VIDEOS_DIR = os.path.join(ROOT, "videos")
RAW_BASE = "https://raw.githubusercontent.com/girishshankaran/girishshankaran.github.io/master/videos/"
PLAY_URL = "https://play.google.com/store/apps/details?id=com.girishks.snapsolve"
LEARN_INDEX = "https://zetashiftlabs.com/learn/"
PUBLISH_TIME = "13:00"


def load_generator():
    path = os.path.join(HERE, "generate_shorts.py")
    spec = importlib.util.spec_from_file_location("gen", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def yt_description(spec):
    first_line = spec["ig_caption"].splitlines()[0]
    return (
        f"{first_line}\n\n"
        f"More worked examples and practice questions: {LEARN_INDEX}\n\n"
        "Snap a photo of any Math, Physics, Chemistry or CS problem and get a step-by-step solution with SolveCraft.\n"
        f"Get the app: {PLAY_URL}\n\n"
        f"{spec['yt_hashtags']}"
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--count", type=int, default=7, help="How many specs to take from the content bank.")
    ap.add_argument("--dry-run", action="store_true", help="Show what would be added; render and write nothing.")
    a = ap.parse_args(argv)

    bank = json.load(open(BANK, encoding="utf-8"))
    ig = json.load(open(SCHED_IG, encoding="utf-8"))
    yt = json.load(open(SCHED_YT, encoding="utf-8"))

    if not bank:
        print("Content bank is empty - add new specs to tools/shorts/content_bank.json first.")
        return 0

    nums = [int(m.group(1)) for e in ig if (m := re.search(r"short(\d+)_", e["video"]))]
    next_num = max(nums) + 1 if nums else 62
    last_iso = max(e["date"] for e in ig)
    next_date = datetime.strptime(last_iso, "%Y-%m-%d") + timedelta(days=1)

    take = bank[: max(0, a.count)]
    if not take:
        print("Nothing to do (count=0).")
        return 0

    gen = load_generator()
    os.makedirs(VIDEOS_DIR, exist_ok=True)
    fonts = gen.load_fonts()
    qr_img = gen.build_qr_image(400)

    new_ig, new_yt = [], []
    for i, spec in enumerate(take):
        num = next_num + i
        day = next_date + timedelta(days=i)
        iso = day.strftime("%Y-%m-%d")
        filename = f"short{num:02d}_{spec['stem']}.mp4"
        full = dict(spec)
        full["filename"] = filename
        full["iso_date"] = iso
        full["date"] = f"{day.strftime('%b')} {day.day}"
        full["palette_idx"] = (num - 55) % len(gen.PALETTES)
        out_mp4 = os.path.join(VIDEOS_DIR, filename)
        print(f"Rendering {filename} ({iso}) ...", flush=True)
        if not a.dry_run:
            gen.render_short(full, out_mp4, fonts, qr_img)
            print(f"  done ({os.path.getsize(out_mp4) // 1024} KB)", flush=True)
        url = RAW_BASE + filename
        new_ig.append({
            "date": iso,
            "time": PUBLISH_TIME,
            "video": filename,
            "caption": spec["ig_caption"],
            "video_url": url,
        })
        tags = [t.lstrip("#") for t in spec["yt_hashtags"].split() if t.startswith("#")]
        new_yt.append({
            "date": iso,
            "time": PUBLISH_TIME,
            "video": filename,
            "title": spec["yt_title"],
            "description": yt_description(spec),
            "tags": tags,
            "video_url": url,
        })

    if a.dry_run:
        print(f"Dry run: would render {len(take)} shorts.")
        for e in new_ig:
            print(f"  {e['date']} {e['time']}  {e['video']}")
        return 0

    ig.extend(new_ig)
    yt.extend(new_yt)
    ig.sort(key=lambda e: (e["date"], e["time"]))
    yt.sort(key=lambda e: (e["date"], e["time"]))
    with open(SCHED_IG, "w", encoding="utf-8") as f:
        json.dump(ig, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(SCHED_YT, "w", encoding="utf-8") as f:
        json.dump(yt, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(BANK, "w", encoding="utf-8") as f:
        json.dump(bank[len(take):], f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Rendered {len(take)} shorts; schedule now runs to {ig[-1]['date']}; "
          f"content bank has {len(bank) - len(take)} specs left.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
