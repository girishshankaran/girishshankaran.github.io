#!/usr/bin/env python3
"""Turn a short's caption or content-bank spec into LinkedIn post commentary."""
PLAY_URL = "https://play.google.com/store/apps/details?id=com.girishks.snapsolve"
CTA = (
    "Snap a photo of any Maths, Physics, Chemistry or CS problem and get a "
    "step-by-step solution with SolveCraft — free on Google Play: " + PLAY_URL
)
# Instagram-only tags that do not belong on LinkedIn.
DROP_TAGS = {"#reels", "#reel", "#shorts", "#short"}
MAX_HASHTAGS = 6


def _clean_tags(tags):
    out, seen = [], set()
    for t in tags:
        t = t.strip().rstrip(".,;")
        if not t.startswith("#") or len(t) < 2:
            continue
        key = t.lower()
        if key in DROP_TAGS or key in seen:
            continue
        seen.add(key)
        out.append(t)
    return out[:MAX_HASHTAGS]


def commentary_from_caption(caption):
    """Build a LinkedIn caption from an Instagram caption.

    Keeps the worked-example explanation, drops the "Scan the QR / Link in bio"
    line that only makes sense on Instagram, and swaps in the SolveCraft CTA.
    """
    lines = [ln.strip() for ln in (caption or "").splitlines() if ln.strip()]
    if not lines:
        raise ValueError("caption is empty")
    tags = []
    if lines[-1].startswith("#"):
        tags = _clean_tags(lines[-1].split())
        lines = lines[:-1]
    body_lines = [
        ln for ln in lines
        if "Scan the QR" not in ln and "Link in bio" not in ln
    ]
    if not body_lines:
        body_lines = [lines[0]]
    if "#solvecraft" not in {t.lower() for t in tags}:
        tags.append("#SolveCraft")
    body = "\n\n".join(body_lines)
    return f"{body}\n\n{CTA}\n\n{' '.join(tags)}"


def commentary_from_spec(spec):
    """Use li_hook / li_body when a spec provides them, else derive from ig_caption."""
    hook = (spec.get("li_hook") or "").strip()
    body = (spec.get("li_body") or "").strip()
    if hook or body:
        parts = [p for p in (hook, body) if p]
        parts.append(CTA)
        parts.append("#EdTech #STEM #SolveCraft")
        return "\n\n".join(parts)
    return commentary_from_caption(spec.get("ig_caption", ""))
