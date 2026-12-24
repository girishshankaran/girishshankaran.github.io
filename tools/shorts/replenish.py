#!/usr/bin/env python3
"""Replenish the short-video pipeline from the content bank.

Takes N unused specs from tools/shorts/content_bank.json, renders the MP4s into
the solvecraft-posts repo (served via raw.githubusercontent.com), appends
matching entries to tools/publish/schedule.json and
tools/publish/schedule_youtube.json (two slots per day, 12:00 and 18:00 IST,
continuing after the last scheduled slot) plus tools/publish/schedule_linkedin.json
(noon slot only, one post per day), and removes the consumed specs from the bank.

Specs are filtered by optional board / class / subject / topic inputs and the
final selection is made randomly from the matching specs. Omitted filters
accept any spec from the CBSE/ICSE Class X-XII curriculum bank.

Each rendered short carries its series number ("PART N" badge on-screen, a
"(Part N)" suffix on the YouTube title), and the Instagram caption is built
hook-first: the question (the spec's `subtitle`, or an explicit `ig_hook`)
leads, the worked answer follows. The voiceover is synthesised from the same
fields - set SHORTS_TTS_VOICE / SHORTS_TTS_RATE to tune it.

Usage:
  python3 tools/shorts/replenish.py --count 7
  python3 tools/shorts/replenish.py --count 7 --board CBSE --class 10 --subject Maths
  python3 tools/shorts/replenish.py --count 7 --dry-run
"""
import argparse
import importlib.util
import json
import os
import random
import re
import sys
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BANK = os.path.join(HERE, "content_bank.json")
PUBLISH_DIR = os.path.join(ROOT, "tools", "publish")
SCHED_IG = os.path.join(PUBLISH_DIR, "schedule.json")
SCHED_YT = os.path.join(PUBLISH_DIR, "schedule_youtube.json")
SCHED_LI = os.path.join(PUBLISH_DIR, "schedule_linkedin.json")
VIDEOS_DIR = os.path.join(ROOT, "videos")
RAW_BASE = "https://raw.githubusercontent.com/girishshankaran/solvecraft-posts/main/"
PLAY_URL = "https://play.google.com/store/apps/details?id=com.girishks.snapsolve"
LEARN_INDEX = "https://zetashiftlabs.com/learn/"
PUBLISH_TIMES = ["12:00", "18:00"]
# LinkedIn gets the noon slot only: one post per day.
LINKEDIN_TIMES = ["12:00"]

sys.path.insert(0, PUBLISH_DIR)
from linkedin_text import commentary_from_spec  # noqa: E402


def load_generator():
    path = os.path.join(HERE, "generate_shorts.py")
    spec = importlib.util.spec_from_file_location("gen", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def yt_description(spec, caption):
    first_line = caption.splitlines()[0]
    return (
        f"{first_line}\n\n"
        f"More worked examples and practice questions: {LEARN_INDEX}\n\n"
        "Snap a photo of any Math, Physics, Chemistry or CS problem and get a step-by-step solution with SolveCraft.\n"
        f"Get the app: {PLAY_URL}\n\n"
        f"{spec['yt_hashtags']}"
    )


def ig_hook_line(spec):
    """The question that opens the caption, before the answer is revealed."""
    hook = (spec.get("ig_hook") or "").strip()
    if not hook:
        sub = spec.get("subtitle")
        if sub:
            hook = " ".join(sub.split())
    return hook


def build_ig_caption(spec):
    """Hook-first Instagram caption: question, then the existing answer/CTA/hashtags body."""
    body = spec["ig_caption"]
    hook = ig_hook_line(spec)
    if hook and not " ".join(body.split()).startswith(hook):
        body = f"{hook}\n{body}"
    return body


def next_publish_slots(entries, count, times=PUBLISH_TIMES):
    """Return the next `count` unused (date, time) datetimes after the schedule."""
    def parse(e):
        return datetime.strptime(f"{e['date']} {e['time']}", "%Y-%m-%d %H:%M")

    occupied = {parse(e) for e in entries}
    if occupied:
        last_dt = max(occupied)
        day = last_dt.date()
    else:
        day = datetime.now().date()
        last_dt = datetime.combine(day, datetime.min.time())
    slots = []
    while len(slots) < count:
        for t in times:
            dt = datetime.strptime(f"{day.isoformat()} {t}", "%Y-%m-%d %H:%M")
            if dt > last_dt and dt not in occupied:
                slots.append(dt)
                if len(slots) == count:
                    break
        day += timedelta(days=1)
    return slots


CLASS_ALIASES = {
    "x": "10", "10": "10", "class 10": "10", "class x": "10",
    "xi": "11", "11": "11", "class 11": "11", "class xi": "11",
    "xii": "12", "12": "12", "class 12": "12", "class xii": "12",
}
SUBJECT_ALIASES = {
    "math": "maths", "maths": "maths", "mathematics": "maths",
    "physics": "physics", "chemistry": "chemistry", "biology": "biology",
    "cs": "computer science", "computer science": "computer science",
    "computer": "computer science", "informatics practices": "computer science",
}


def _norm(value):
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def spec_classes(spec):
    raw = _norm(spec.get("class") or spec.get("grade") or spec.get("class_level"))
    values = set()
    if raw:
        alias = CLASS_ALIASES.get(raw)
        if alias:
            values.add(alias)
        values.update(re.findall(r"\b(?:10|11|12)\b", raw))
        for token in re.findall(r"\b(xii|xi|x)\b", raw):
            values.add(CLASS_ALIASES[token])
    badge = _norm(spec.get("badge"))
    values.update(re.findall(r"\b(?:10|11|12)\b", badge))
    return values


def spec_boards(spec):
    text = f"{_norm(spec.get('board'))} {_norm(spec.get('badge'))}"
    boards = set()
    if "cbse" in text:
        boards.add("cbse")
    if "icse" in text:
        boards.add("icse")
    return boards


def spec_subject(spec):
    raw = _norm(spec.get("subject"))
    return SUBJECT_ALIASES.get(raw, raw)


def matches_spec(spec, board, class_level, subject, topic):
    if board and board not in spec_boards(spec):
        return False
    wanted_class = CLASS_ALIASES.get(_norm(class_level), _norm(class_level))
    if wanted_class and wanted_class not in spec_classes(spec):
        return False
    wanted_subject = SUBJECT_ALIASES.get(_norm(subject), _norm(subject))
    if wanted_subject and wanted_subject != spec_subject(spec):
        return False
    if topic:
        haystack = " ".join(_norm(spec.get(k)) for k in (
            "title", "subtitle", "slug", "stem", "li_hook", "subject", "badge"
        ))
        if topic not in haystack:
            return False
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--count", type=int, default=7, help="How many specs to take from the content bank.")
    ap.add_argument("--board", default="Any", help="CBSE, ICSE or Any (default).")
    ap.add_argument("--class", dest="class_level", default="Any",
                    help="Class 10/X, 11/XI, 12/XII or Any (default).")
    ap.add_argument("--subject", default="Any",
                    help="Maths, Physics, Chemistry, Biology, Computer Science or Any (default).")
    ap.add_argument("--topic", default="", help="Optional free-text topic filter.")
    ap.add_argument("--seed", type=int, default=None, help="Optional random seed for repeatable picks.")
    ap.add_argument("--videos-dir", default=VIDEOS_DIR,
                    help="Directory to write rendered MP4s into (default: ./videos).")
    ap.add_argument("--dry-run", action="store_true", help="Show what would be added; render and write nothing.")
    a = ap.parse_args(argv)

    bank = json.load(open(BANK, encoding="utf-8"))
    ig = json.load(open(SCHED_IG, encoding="utf-8"))
    yt = json.load(open(SCHED_YT, encoding="utf-8"))
    li = json.load(open(SCHED_LI, encoding="utf-8")) if os.path.exists(SCHED_LI) else []

    if not bank:
        print("Content bank is empty - add new specs to tools/shorts/content_bank.json first.")
        return 0

    board = _norm(a.board)
    if board in ("", "any", "auto"):
        board = ""
    class_level = _norm(a.class_level)
    if class_level in ("", "any", "auto"):
        class_level = ""
    subject = _norm(a.subject)
    if subject in ("", "any", "auto"):
        subject = ""
    topic = _norm(a.topic)

    candidates = [
        (i, spec) for i, spec in enumerate(bank)
        if matches_spec(spec, board, class_level, subject, topic)
    ]
    if not candidates:
        print("No specs in the content bank match the selected "
              f"board={a.board!r} class={a.class_level!r} subject={a.subject!r} topic={a.topic!r}.")
        return 1

    count = max(0, a.count)
    if count == 0:
        print("Nothing to do (count=0).")
        return 0

    rng = random.Random(a.seed)
    rng.shuffle(candidates)
    chosen = candidates[:count]
    take = [spec for _, spec in chosen]
    chosen_indices = {i for i, _ in chosen}
    remaining = [spec for i, spec in enumerate(bank) if i not in chosen_indices]

    videos_dir = os.path.abspath(a.videos_dir)
    nums = [int(m.group(1)) for e in ig if (m := re.search(r"short(\d+)_", e["video"]))]
    if os.path.isdir(videos_dir):
        for name in os.listdir(videos_dir):
            if (m := re.match(r"short(\d+)_", name)):
                nums.append(int(m.group(1)))
    next_num = max(nums) + 1 if nums else 62
    slots = next_publish_slots(ig + yt, len(take))

    gen = load_generator()
    os.makedirs(videos_dir, exist_ok=True)
    fonts = gen.load_fonts()
    qr_img = gen.build_qr_image(400)

    new_ig, new_yt, new_li = [], [], []
    for i, (spec, slot) in enumerate(zip(take, slots)):
        num = next_num + i
        iso = slot.strftime("%Y-%m-%d")
        time_str = slot.strftime("%H:%M")
        filename = f"short{num:02d}_{spec['stem']}.mp4"
        caption = build_ig_caption(spec)
        full = dict(spec)
        full["filename"] = filename
        full["iso_date"] = iso
        full["date"] = f"{slot.strftime('%b')} {slot.day}"
        full["part"] = num
        full["palette_idx"] = gen.palette_for(spec, num)
        out_mp4 = os.path.join(videos_dir, filename)
        print(f"Rendering {filename} ({iso} {time_str}) ...", flush=True)
        if not a.dry_run:
            gen.render_short(full, out_mp4, fonts, qr_img)
            print(f"  done ({os.path.getsize(out_mp4) // 1024} KB)", flush=True)
        url = RAW_BASE + filename
        new_ig.append({
            "date": iso,
            "time": time_str,
            "video": filename,
            "caption": caption,
            "video_url": url,
        })
        tags = [t.lstrip("#") for t in spec["yt_hashtags"].split() if t.startswith("#")]
        new_yt.append({
            "date": iso,
            "time": time_str,
            "video": filename,
            "title": f"{spec['yt_title']} · Part {num}",
            "description": yt_description(spec, caption),
            "tags": tags,
            "video_url": url,
        })
        if time_str in LINKEDIN_TIMES:
            new_li.append({
                "date": iso,
                "time": time_str,
                "video": filename,
                "commentary": commentary_from_spec({**spec, "ig_caption": caption}),
                "video_url": url,
            })

    if a.dry_run:
        print(f"Dry run: would render {len(take)} shorts "
              f"({len(new_li)} LinkedIn posts, noon slots).")
        for e in new_ig:
            print(f"  {e['date']} {e['time']}  {e['video']}")
        return 0

    ig.extend(new_ig)
    yt.extend(new_yt)
    li.extend(new_li)
    ig.sort(key=lambda e: (e["date"], e["time"]))
    yt.sort(key=lambda e: (e["date"], e["time"]))
    li.sort(key=lambda e: (e["date"], e["time"]))
    with open(SCHED_IG, "w", encoding="utf-8") as f:
        json.dump(ig, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(SCHED_YT, "w", encoding="utf-8") as f:
        json.dump(yt, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(SCHED_LI, "w", encoding="utf-8") as f:
        json.dump(li, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(BANK, "w", encoding="utf-8") as f:
        json.dump(remaining, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Rendered {len(take)} shorts; IG/YT run to {ig[-1]['date']}, "
          f"LinkedIn to {li[-1]['date'] if li else '-'}; "
          f"content bank has {len(remaining)} specs left.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
