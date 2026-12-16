#!/usr/bin/env python3
"""Build schedule_youtube.json from the Instagram schedule plus the caption sources.

The timing (date/time/video) is taken from schedule.json so YouTube and Instagram
stay in lockstep. The title/description come from whichever source has them:

  * shorts in tools/shorts/generate_shorts.py  -> yt_title + the caption template
  * captions_videos4.md (short34-47)           -> the "**YouTube title:**" /
                                                 "**YouTube description:**" blocks

Run after adding new shorts to generate_shorts.py:

  python3 tools/publish/build_youtube_schedule.py
"""
import importlib.util
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
INSTAGRAM_SCHEDULE = os.path.join(HERE, "schedule.json")
OUTPUT = os.path.join(HERE, "schedule_youtube.json")
# Caption files with "**YouTube title:**" / "**YouTube description:**" blocks, searched in order.
# specs (generate_shorts.py) win over these; these fill in shorts whose specs are not in the
# generator (batch 2 and the Dec 20 - Jan 2 batch).
CAPTIONS_SOURCES = [
    os.path.join(ROOT, "social-media", "shorts", "captions_videos5.md"),
    os.path.join(ROOT, "social-media", "shorts", "captions_videos4.md"),
    os.path.expanduser("~/Documents/Projects/solvecraft-posts/captions_videos4.md"),
    os.path.expanduser("~/Documents/Projects/solvecraft-posts/captions_videos5.md"),
]

PLAY_URL = "https://play.google.com/store/apps/details?id=com.girishks.snapsolve"


def load_shorts_specs():
    path = os.path.join(ROOT, "tools", "shorts", "generate_shorts.py")
    spec = importlib.util.spec_from_file_location("gen", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {s["filename"]: s for s in mod.SHORTS}


def description_from_spec(s):
    """Rebuild the YouTube description exactly as captions_videos6.md renders it."""
    page = f"https://zetashiftlabs.com/learn/{s['slug']}.html"
    first_line = s["ig_caption"].splitlines()[0]
    return (
        f"{first_line}\n\n"
        f"Full worked example with practice questions: {page}\n\n"
        "Snap a photo of any Math, Physics, Chemistry or CS problem and get a step-by-step solution with SolveCraft.\n"
        f"Get the app: {PLAY_URL}\n\n"
        f"{s['yt_hashtags']}"
    )


def parse_captions_md(path):
    """Extract {video: (yt_title, yt_description)} from a captions_videos*.md file."""
    out = {}
    if not os.path.exists(path):
        return out
    text = open(path, encoding="utf-8").read()
    for section in re.split(r"\n## ", text):
        m_file = re.match(r"[^:]+:\s*(\S+\.mp4)", section)
        m_title = re.search(r"\*\*YouTube title:\*\* (.+)", section)
        m_desc = re.search(r"\*\*YouTube description:\*\* (.*?)(?=\n\n\*\*|\Z)", section, re.S)
        if m_file and m_title and m_desc:
            out[m_file.group(1)] = (m_title.group(1).strip(), m_desc.group(1).strip())
    return out


def main():
    specs = load_shorts_specs()
    from_captions = {}
    for path in CAPTIONS_SOURCES:
        for video, meta in parse_captions_md(path).items():
            from_captions.setdefault(video, meta)
    instagram = json.load(open(INSTAGRAM_SCHEDULE, encoding="utf-8"))

    entries, skipped = [], []
    for e in instagram:
        video = e["video"]
        if video in specs:
            s = specs[video]
            title, desc = s["yt_title"], description_from_spec(s)
        elif video in from_captions:
            title, desc = from_captions[video]
        else:
            skipped.append(video)
            continue
        entry = {"date": e["date"], "time": e["time"], "video": video,
                 "title": title, "description": desc,
                 "tags": [t.lstrip("#") for t in desc.splitlines()[-1].split() if t.startswith("#")]}
        if "video_url" in e:
            entry["video_url"] = e["video_url"]
        if "privacy" in e:
            entry["privacy"] = e["privacy"]
        entries.append(entry)

    entries.sort(key=lambda x: (x["date"], x["time"]))
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Wrote {len(entries)} YouTube entries -> {OUTPUT}")
    if skipped:
        print("Skipped (no YouTube metadata):", ", ".join(skipped))


if __name__ == "__main__":
    main()
