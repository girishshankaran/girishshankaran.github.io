#!/usr/bin/env python3
"""Generate SolveCraft Class 10 vertical Shorts/Reels (1080x1920, 30 fps, 16s)
and the matching captions markdown file in the solvecraft-posts style.

Usage:
  python3 tools/shorts/generate_shorts.py --out-dir social-media/shorts
"""
import argparse
import math
import os
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30
DURATION = 16.0
TOTAL_FRAMES = int(FPS * DURATION)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FONT_DIR = os.path.join(HERE, "fonts")
QR_PATH = os.path.join(ROOT, "solvecraft-qr.png")

# 12 rotating diagonal gradient palettes matched to solvecraft-posts (mod 12)
PALETTES = [
    ((125, 89, 231), (251, 109, 147)),   # 0: Purple -> Pink
    ((45, 160, 179), (87, 70, 217)),     # 1: Teal -> Indigo
    ((53, 178, 133), (18, 109, 187)),    # 2: Mint -> Cobalt
    ((252, 151, 79), (229, 49, 108)),    # 3: Orange -> Magenta
    ((62, 107, 205), (147, 69, 216)),    # 4: Royal Blue -> Violet
    ((203, 80, 115), (89, 59, 208)),     # 5: Rose -> Deep Purple
    ((42, 144, 202), (27, 187, 147)),    # 6: Sky Blue -> Emerald
    ((133, 89, 222), (27, 169, 160)),    # 7: Violet -> Teal
    ((231, 80, 105), (251, 148, 58)),    # 8: Coral Red -> Amber
    ((80, 80, 205), (19, 148, 197)),     # 9: Indigo -> Cyan
    ((62, 160, 133), (56, 89, 217)),     # 10: Seafoam -> Indigo
    ((252, 116, 160), (253, 169, 59)),   # 11: Pink -> Gold
]

# Per-subject visual identity: a palette pool (so subjects are recognisable in
# the feed) plus a blob layout for the gradient background. Specs whose subject
# is not listed fall back to the full palette rotation and layout 0.
SUBJECT_STYLES = {
    "maths": {"palettes": (0, 3, 5, 8, 11), "blobs": 0},
    "math": {"palettes": (0, 3, 5, 8, 11), "blobs": 0},
    "physics": {"palettes": (1, 4, 6, 9), "blobs": 1},
    "chemistry": {"palettes": (2, 7, 10), "blobs": 2},
    "biology": {"palettes": (2, 10, 11), "blobs": 2},
    "computer science": {"palettes": (4, 9, 1, 7), "blobs": 3},
}

# Translucent blob ellipses per background variant: (x0, y0, x1, y1, alpha).
BLOB_LAYOUTS = [
    [(-200, -200, 400, 400, 22), (760, 1250, 1300, 1790, 22)],        # 0: original
    [(680, -260, 1340, 400, 26), (-260, 1300, 380, 1860, 24)],        # 1: top-right + bottom-left
    [(-180, -180, 360, 360, 20), (540, -300, 1140, 240, 18),
     (700, 1330, 1340, 1880, 24)],                                    # 2: three small
    [(620, 480, 1420, 1280, 20), (-220, 1420, 320, 1960, 24)],        # 3: big right blob
]

# Near-black gradients for the dark theme, one tint per subject.
DARK_BGS = {
    "maths": ((18, 14, 32), (48, 24, 58)),
    "math": ((18, 14, 32), (48, 24, 58)),
    "physics": ((10, 16, 30), (16, 42, 68)),
    "chemistry": ((10, 22, 18), (16, 48, 42)),
    "biology": ((12, 22, 14), (20, 48, 32)),
    "computer science": ((12, 12, 26), (32, 26, 72)),
}
DEFAULT_DARK_BG = ((12, 12, 20), (36, 28, 66))

# Four rotating looks, alternating light and dark so consecutive shorts never
# share a template:
#   0: light gradient + white solution card      (current look)
#   1: dark background + dark card + neon answer
#   2: light gradient + floating steps + answer band (no card)
#   3: dark background + white card
VARIANT_COUNT = 4


SUBSCRIPT_MAP = dict(zip("₀₁₂₃₄₅₆₇₈₉", "0123456789"))
SUPERSCRIPT_MAP = dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"))
FALLBACK_CHARS = set("Ωθ→⇌∥Δ√π≠≤≥≈·°")

NAVY_TEXT = (37, 32, 63)
SUB_NOTE = (85, 85, 104)
GREEN_ANS = (36, 175, 113)
BADGE_YELLOW = (250, 218, 56)
BADGE_TEXT = (37, 32, 63)
CTA_NAVY = (25, 26, 62)
PILL_BG = (238, 244, 246)
BRAND_PURPLE = (87, 59, 219)
CARD_BG = (248, 250, 252)

PLAY_URL = "https://play.google.com/store/apps/details?id=com.girishks.snapsolve"

SHORTS = [
    {
        "filename": "short55_nature_of_roots.mp4",
        "date": "Dec 12",
        "iso_date": "2026-12-12",
        "board": "CBSE & ICSE",
        "badge": "CLASS 10 • CBSE & ICSE",
        "subject": "Maths",
        "palette_idx": 0,
        "title": "Nature of roots",
        "subtitle": "For x² − 6x + 9 = 0,\nfind the nature of the roots.",
        "step1": "D = b² − 4ac = 36 − 36",
        "step2": "D = 0",
        "answer": "Real and equal roots",
        "slug": "nature-of-roots-quadratic",
        "ig_caption": (
            "Class 10 maths 📐 For x² − 6x + 9 = 0: D = b² − 4ac = 36 − 36 = 0, "
            "so the roots are real and equal (x = 3).\n"
            "Scan the QR or find SolveCraft on Google Play 📲 Link in bio!\n"
            "#Class10 #CBSE #ICSE #QuadraticEquations #SolveCraft #Reels"
        ),
        "yt_title": "Nature of roots: discriminant of x² − 6x + 9 = 0 (Class 10)",
        "yt_hashtags": "#Shorts #SolveCraft #Class10 #CBSE #ICSE #QuadraticEquations",
        "li_hook": "What the discriminant tells you 📐",
        "li_body": (
            "For x² − 6x + 9 = 0, D = b² − 4ac = 36 − 36 = 0, so the quadratic has real and equal roots at x = 3. "
            "A Class 10 topic for both CBSE and ICSE."
        ),
    },
    {
        "filename": "short56_centripetal_force.mp4",
        "date": "Dec 13",
        "iso_date": "2026-12-13",
        "board": "CBSE",
        "badge": "CLASS 11 • CBSE",
        "subject": "Physics",
        "palette_idx": 1,
        "title": "Centripetal\nforce",
        "subtitle": "A 0.5 kg ball moves in a circle\nof radius 2 m at 4 m/s.",
        "step1": "F = m v² ÷ r",
        "step2": "F = 0.5 × 16 ÷ 2",
        "answer": "F = 4 N",
        "slug": "centripetal-force-worked-example",
        "ig_caption": (
            "Class 11 physics 🌀 A 0.5 kg ball circles at 4 m/s with r = 2 m: "
            "F = m v² ÷ r = 0.5 × 16 ÷ 2 = 4 N toward the centre.\n"
            "Scan the QR or find SolveCraft on Google Play 📲 Link in bio!\n"
            "#Class11 #CBSE #Physics #CircularMotion #SolveCraft #Reels"
        ),
        "yt_title": "Centripetal force worked example: m v² / r (Class 11 CBSE)",
        "yt_hashtags": "#Shorts #SolveCraft #Class11 #CBSE #Physics #CircularMotion",
        "li_hook": "The force that keeps it moving in a circle 🌀",
        "li_body": (
            "A 0.5 kg ball moving at 4 m/s in a circle of radius 2 m needs F = m v² ÷ r = 4 N of centripetal force. "
            "A Class 11 CBSE Circular Motion staple."
        ),
    },
    {
        "filename": "short57_le_chatelier.mp4",
        "date": "Dec 14",
        "iso_date": "2026-12-14",
        "board": "CBSE",
        "badge": "CLASS 12 • CBSE",
        "subject": "Chemistry",
        "palette_idx": 2,
        "title": "Le Chatelier's\nprinciple",
        "subtitle": "N₂ + 3H₂ ⇌ 2NH₃ is exothermic.\nWhat happens if you heat it?",
        "step1": "Heat is absorbed by the reverse reaction",
        "step2": "Equilibrium shifts to the left",
        "answer": "NH₃ yield drops",
        "slug": "le-chatelier-principle-haber",
        "ig_caption": (
            "Class 12 chemistry 🧪 In the exothermic Haber process N₂ + 3H₂ ⇌ 2NH₃, "
            "heating shifts the equilibrium to the left, so the yield of NH₃ falls.\n"
            "Scan the QR or find SolveCraft on Google Play 📲 Link in bio!\n"
            "#Class12 #CBSE #Chemistry #Equilibrium #SolveCraft #Reels"
        ),
        "yt_title": "Le Chatelier's principle: heating the Haber process (Class 12 CBSE)",
        "yt_hashtags": "#Shorts #SolveCraft #Class12 #CBSE #Chemistry #Equilibrium",
        "li_hook": "Heat it, and the yield falls 🧪",
        "li_body": (
            "N₂ + 3H₂ ⇌ 2NH₃ releases heat. By Le Chatelier's principle, raising the temperature "
            "shifts the equilibrium toward the reactants, reducing the ammonia yield. A core Class 12 CBSE Equilibrium idea."
        ),
    },
    {
        "filename": "short58_gp_sum.mp4",
        "date": "Dec 15",
        "iso_date": "2026-12-15",
        "board": "CBSE",
        "badge": "CLASS 11 • CBSE",
        "subject": "Maths",
        "palette_idx": 3,
        "title": "Sum of a GP",
        "subtitle": "Find the sum of 2 + 6 + 18 + …\nup to 5 terms.",
        "step1": "a = 2,  r = 3,  n = 5",
        "step2": "S = 2(3⁵ − 1) ÷ (3 − 1)",
        "answer": "S = 242",
        "slug": "geometric-progression-sum",
        "ig_caption": (
            "Class 11 maths 🔢 Sum 2 + 6 + 18 + … for 5 terms: a = 2, r = 3, "
            "so S = 2(3⁵ − 1) ÷ (3 − 1) = 2 × 242 ÷ 2 = 242.\n"
            "Scan the QR or find SolveCraft on Google Play 📲 Link in bio!\n"
            "#Class11 #CBSE #SequencesAndSeries #Maths #SolveCraft #Reels"
        ),
        "yt_title": "Geometric progression: sum of first 5 terms (Class 11 CBSE)",
        "yt_hashtags": "#Shorts #SolveCraft #Class11 #CBSE #SequencesAndSeries #Maths",
        "li_hook": "Summing a geometric series in one line 🔢",
        "li_body": (
            "For 2 + 6 + 18 + … with a = 2, r = 3 and n = 5, S = a(rⁿ − 1)/(r − 1) = 2(243 − 1)/2 = 242. "
            "A Class 11 CBSE Sequences and Series example."
        ),
    },
    {
        "filename": "short59_list_comprehension.mp4",
        "date": "Dec 16",
        "iso_date": "2026-12-16",
        "board": "CBSE",
        "badge": "CLASS 12 • CBSE",
        "subject": "Computer Science",
        "palette_idx": 4,
        "title": "List\ncomprehension",
        "subtitle": "What does this return?\n[x**2 for x in range(1, 6)]",
        "step1": "x takes 1, 2, 3, 4, 5",
        "step2": "Collect x² for each value of x",
        "answer": "[1, 4, 9, 16, 25]",
        "slug": "python-list-comprehension-example",
        "ig_caption": (
            "Class 12 computer science 💻 [x**2 for x in range(1, 6)] runs over x = 1…5 "
            "and collects x², returning [1, 4, 9, 16, 25].\n"
            "Scan the QR or find SolveCraft on Google Play 📲 Link in bio!\n"
            "#Class12 #CBSE #ComputerScience #Python #SolveCraft #Reels"
        ),
        "yt_title": "Python list comprehension: [x**2 for x in range(1, 6)] (Class 12 CBSE)",
        "yt_hashtags": "#Shorts #SolveCraft #Class12 #CBSE #ComputerScience #Python",
        "li_hook": "One line instead of a loop 💻",
        "li_body": (
            "[x**2 for x in range(1, 6)] iterates x from 1 to 5 and collects x², "
            "so the result is [1, 4, 9, 16, 25]. A Class 12 CBSE Computer Science Python topic."
        ),
    },
    {
        "filename": "short60_work_done.mp4",
        "date": "Dec 17",
        "iso_date": "2026-12-17",
        "board": "CBSE & ICSE",
        "badge": "CLASS 10 • CBSE & ICSE",
        "subject": "Physics",
        "palette_idx": 5,
        "title": "Work done",
        "subtitle": "A 50 N force pushes a box\n10 m along the ground.",
        "step1": "W = F × s × cos θ",
        "step2": "θ = 0°,  cos θ = 1",
        "answer": "W = 500 J",
        "slug": "work-done-force-displacement",
        "ig_caption": (
            "Class 10 physics 📦 A 50 N force moves a box 10 m in its own direction: "
            "W = F × s × cos θ = 50 × 10 × 1 = 500 J.\n"
            "Scan the QR or find SolveCraft on Google Play 📲 Link in bio!\n"
            "#Class10 #CBSE #ICSE #Physics #WorkEnergyPower #SolveCraft #Reels"
        ),
        "yt_title": "Work done: W = F s cos θ worked example (Class 10)",
        "yt_hashtags": "#Shorts #SolveCraft #Class10 #CBSE #ICSE #Physics #WorkEnergyPower",
        "li_hook": "Work done in two lines 📦",
        "li_body": (
            "A 50 N force pushing a box 10 m in the same direction gives W = F × s × cos θ = 50 × 10 = 500 J. "
            "Covered in both CBSE and ICSE Class 10."
        ),
    },
    {
        "filename": "short61_ideal_gas.mp4",
        "date": "Dec 18",
        "iso_date": "2026-12-18",
        "board": "CBSE",
        "badge": "CLASS 11 • CBSE",
        "subject": "Chemistry",
        "palette_idx": 6,
        "title": "Ideal gas law",
        "subtitle": "0.5 mol of gas at 300 K and 1 atm\noccupies what volume?",
        "step1": "PV = nRT,  R = 0.0821 L·atm",
        "step2": "V = 0.5 × 0.0821 × 300",
        "answer": "V ≈ 12.3 L",
        "slug": "ideal-gas-law-volume",
        "ig_caption": (
            "Class 11 chemistry 🧪 0.5 mol at 300 K and 1 atm: PV = nRT gives "
            "V = 0.5 × 0.0821 × 300 = 12.3 L.\n"
            "Scan the QR or find SolveCraft on Google Play 📲 Link in bio!\n"
            "#Class11 #CBSE #Chemistry #StatesOfMatter #SolveCraft #Reels"
        ),
        "yt_title": "Ideal gas law: volume of 0.5 mol at 300 K (Class 11 CBSE)",
        "yt_hashtags": "#Shorts #SolveCraft #Class11 #CBSE #Chemistry #StatesOfMatter",
        "li_hook": "Finding a gas volume in one step 🧪",
        "li_body": (
            "With PV = nRT, n = 0.5 mol, T = 300 K and R = 0.0821 L·atm/mol·K at 1 atm, "
            "V = 0.5 × 0.0821 × 300 ≈ 12.3 L. A Class 11 CBSE States of Matter calculation."
        ),
    },
]


def palette_for(spec, num):
    """Pick a palette index biased by subject so each subject has its own look."""
    style = SUBJECT_STYLES.get(str(spec.get("subject", "")).strip().lower())
    pool = style["palettes"] if style else tuple(range(len(PALETTES)))
    return pool[num % len(pool)]


def subject_key(subject):
    s = str(subject or "").strip().lower()
    if "math" in s:
        return "maths"
    if "physic" in s:
        return "physics"
    if "chem" in s:
        return "chemistry"
    if "biolog" in s:
        return "biology"
    if "computer" in s or s == "cs":
        return "computer science"
    return s


def variant_for(spec):
    """Rotate the four looks by the short's series number (0..3)."""
    n = spec.get("part") or spec.get("palette_idx") or 0
    return n % VARIANT_COUNT


def dark_bg_for(spec):
    """Near-black gradient tinted for the spec's subject."""
    return DARK_BGS.get(subject_key(spec.get("subject")), DEFAULT_DARK_BG)






def load_fonts():
    fallback_candidates = [
        "/Library/Fonts/Arial Unicode.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    fallback = next((p for p in fallback_candidates if os.path.exists(p)), fallback_candidates[-1])
    return {
        "poppins_bold": os.path.join(FONT_DIR, "Poppins-Bold.ttf"),
        "poppins_semi": os.path.join(FONT_DIR, "Poppins-SemiBold.ttf"),
        "poppins_med": os.path.join(FONT_DIR, "Poppins-Medium.ttf"),
        "poppins_reg": os.path.join(FONT_DIR, "Poppins-Regular.ttf"),
        "fallback": fallback,
    }


def make_gradient_bg(c1, c2, variant=0):
    """Build 1080x1920 diagonal gradient + translucent circular blobs (layout varies by subject)."""
    # Diagonal interpolation across 1080x1920 using fast 1D/row construction
    # Diagonal parameter t = (x/W + y/H) / 2
    img = Image.new("RGBA", (W, H))
    px = bytearray(W * H * 4)
    r1, g1, b1 = c1
    r2, g2, b2 = c2
    dr, dg, db = r2 - r1, g2 - g1, b2 - b1
    # Compute at 270x480 and upscale bilinearly for speed & zero banding
    sw, sh = 270, 480
    small = bytearray(sw * sh * 3)
    idx = 0
    for y in range(sh):
        ty = y / (sh - 1)
        for x in range(sw):
            t = 0.5 * (x / (sw - 1) + ty)
            small[idx] = int(r1 + dr * t)
            small[idx + 1] = int(g1 + dg * t)
            small[idx + 2] = int(b1 + db * t)
            idx += 3
    grad = Image.frombytes("RGB", (sw, sh), bytes(small)).resize((W, H), Image.Resampling.BILINEAR).convert("RGBA")

    # Add the subtle translucent blobs
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for x0, y0, x1, y1, alpha in BLOB_LAYOUTS[variant % len(BLOB_LAYOUTS)]:
        od.ellipse((x0, y0, x1, y1), fill=(255, 255, 255, alpha))
    img = Image.alpha_composite(grad, overlay)
    return img


def make_decoration_layer(subject, fonts):
    """Faint subject-themed artwork scattered through the background margins.

    Kept to the outer margins (top band, bottom band, side columns) so it never
    competes with the title, the solution card or the QR card.
    """
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    col = (255, 255, 255, 24)
    fb = fonts["fallback"]

    def txt(s, x, y, size):
        d.text((x, y), s, font=ImageFont.truetype(fb, size), fill=col)

    def outline(kind, coords, width=7):
        if kind == "circle":
            d.ellipse(coords, outline=col, width=width)
        elif kind == "rect":
            d.rounded_rectangle(coords, radius=24, outline=col, width=width)
        elif kind == "poly":
            d.polygon(coords, outline=col, width=width)
        elif kind == "line":
            d.line(coords, fill=col, width=width, joint="curve")

    def sine(x0, x1, y_mid, amp, period, width=7, vertical=False):
        pts = []
        n = 60
        for i in range(n + 1):
            f = i / n
            if vertical:
                y = y_mid + (x1 - x0) * f
                x = x0 + amp * math.sin(2 * math.pi * (y - y_mid) / period)
            else:
                x = x0 + (x1 - x0) * f
                y = y_mid + amp * math.sin(2 * math.pi * (x - x0) / period)
            pts.append((x, y))
        d.line(pts, fill=col, width=width, joint="curve")

    def atom(cx, cy, r):
        nonlocal layer, d
        for ang in (0, 60, 120):
            m = Image.new("RGBA", (2 * r + 40, 120), (0, 0, 0, 0))
            md = ImageDraw.Draw(m)
            md.ellipse((20, 34, 2 * r + 20, 86), outline=col, width=7)
            m = m.rotate(ang, expand=True, resample=Image.Resampling.BICUBIC)
            # alpha_composite, not paste-with-mask: a mask paste would square
            # the low stroke alpha (24 -> ~2) and make the orbits invisible.
            tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            tmp.paste(m, (cx - m.width // 2, cy - m.height // 2))
            layer = Image.alpha_composite(layer, tmp)
        d = ImageDraw.Draw(layer)
        d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=col)

    def hexagon(cx, cy, r, inner=False):
        pts = [(cx + r * math.cos(math.radians(60 * i - 90)),
                cy + r * math.sin(math.radians(60 * i - 90))) for i in range(6)]
        d.polygon(pts, outline=col, width=7)
        if inner:
            d.ellipse((cx - r * 0.42, cy - r * 0.42, cx + r * 0.42, cy + r * 0.42),
                      outline=col, width=6)

    key = subject_key(subject)
    if key == "maths":
        txt("π", 60, 1630, 150)
        txt("√", 900, 1650, 150)
        txt("∑", 950, 370, 120)
        outline("circle", (30, 430, 170, 570))
        outline("poly", [(790, 1640), (1050, 1640), (920, 1860)])
        outline("line", [(40, 640), (170, 640), (170, 770)])
    elif key == "physics":
        atom(105, 445, 75)
        txt("F = ma", 70, 1655, 84)
        sine(760, 1050, 1740, 42, 220)
        txt("→", 975, 500, 110)
    elif key == "chemistry":
        hexagon(120, 460, 105, inner=True)
        txt("pH", 955, 360, 100)
        txt("mol", 70, 1660, 110)
        # flask
        outline("poly", [(880, 1640), (940, 1640), (940, 1720), (1030, 1850),
                         (850, 1850), (940, 1720)])
        outline("line", [(905, 1600), (905, 1640), (975, 1640), (975, 1600)])
    elif key == "biology":
        txt("DNA", 905, 355, 90)
        # double helix, left margin
        for phase in (0, math.pi):
            pts = [(95 + 50 * math.sin(2 * math.pi * y / 190 + phase), y)
                   for y in range(340, 700, 8)]
            d.line(pts, fill=col, width=7, joint="curve")
        for y in range(360, 700, 46):
            d.line([(95 - 46, y), (95 + 46, y)], fill=col, width=5)
        outline("circle", (870, 1630, 1050, 1810))
        outline("circle", (925, 1685, 995, 1755))
        outline("circle", (60, 1660, 170, 1770))
    elif key == "computer science":
        txt("</>", 55, 1640, 140)
        txt("{ }", 905, 1655, 130)
        txt("01001", 935, 355, 72)
        outline("line", [(45, 360), (45, 540), (115, 540)])
        outline("line", [(1035, 540), (1035, 360), (965, 360)])
        outline("rect", (880, 1630, 1055, 1660))
    else:
        txt("+", 90, 1650, 130)
        txt("+", 950, 380, 110)
        outline("circle", (40, 400, 170, 530))
        outline("circle", (900, 1650, 1050, 1800))
        sine(760, 1040, 1740, 38, 200)
    return layer


def get_runs(text, base_font_path, fallback_path, size):
    """Split text into drawable glyph runs supporting sub/superscripts and fallback glyphs."""
    base_font = ImageFont.truetype(base_font_path, size)
    sub_size = max(12, int(round(size * 0.64)))
    sub_font = ImageFont.truetype(base_font_path, sub_size)
    fb_font = ImageFont.truetype(fallback_path, size)
    arrow_font = ImageFont.truetype(fallback_path, int(round(size * 1.08)))

    runs = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch in SUBSCRIPT_MAP:
            runs.append((SUBSCRIPT_MAP[ch], sub_font, int(round(size * 0.34))))
            i += 1
        elif ch in SUPERSCRIPT_MAP:
            runs.append((SUPERSCRIPT_MAP[ch], sub_font, -int(round(size * 0.08))))
            i += 1
        elif ch == "→":
            runs.append((ch, arrow_font, -int(round(size * 0.04))))
            i += 1
        elif ch in FALLBACK_CHARS:
            runs.append((ch, fb_font, 0))
            i += 1
        else:
            j = i
            while j < len(text) and text[j] not in SUBSCRIPT_MAP and text[j] not in SUPERSCRIPT_MAP and text[j] not in FALLBACK_CHARS:
                j += 1
            runs.append((text[i:j], base_font, 0))
            i = j
    return runs


def measure_runs(draw, runs):
    total_w = 0
    for seg, fnt, _ in runs:
        total_w += draw.textlength(seg, font=fnt)
    return total_w


def draw_centered_rich_text(draw, center_x, y_top, text, base_font_path, fallback_path, size, color, line_gap=18):
    """Draw multi-line centered text with subscript/superscript/symbol support."""
    lines = text.split("\n")
    cur_y = y_top
    for line in lines:
        runs = get_runs(line, base_font_path, fallback_path, size)
        total_w = measure_runs(draw, runs)
        cur_x = center_x - total_w / 2.0
        for seg, fnt, y_off in runs:
            draw.text((cur_x, cur_y + y_off), seg, font=fnt, fill=color)
            cur_x += draw.textlength(seg, font=fnt)
        cur_y += size + line_gap


def draw_brand_pill(layer, fonts):
    d = ImageDraw.Draw(layer)
    # Pill (60, 201) to (379, 279)
    d.rounded_rectangle((60, 201, 379, 279), radius=39, fill=PILL_BG)
    # Purple circle at (100, 240), r=23
    d.ellipse((77, 217, 123, 263), fill=BRAND_PURPLE)
    s_font = ImageFont.truetype(fonts["poppins_bold"], 27)
    sw = d.textlength("S", font=s_font)
    d.text((100 - sw / 2, 222), "S", font=s_font, fill=(255, 255, 255, 255))
    brand_font = ImageFont.truetype(fonts["poppins_bold"], 31)
    d.text((138, 220), "SolveCraft", font=brand_font, fill=NAVY_TEXT + (255,))


def build_qr_image(size=400):
    qr = Image.open(QR_PATH).convert("L")
    qr = qr.resize((size, size), Image.Resampling.NEAREST)
    # Map dark modules to CTA_NAVY (25, 26, 62) and white modules to pure white
    out = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    mask = qr.point(lambda p: 255 if p < 128 else 0)
    navy_img = Image.new("RGBA", (size, size), CTA_NAVY + (255,))
    out.paste(navy_img, (0, 0), mask)
    return out


def make_card_layer(top_y, bottom_y, radius=44, shadow_alpha=38,
                    fill=CARD_BG, shadow_color=(10, 12, 35)):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((108, top_y + 12, 988, bottom_y + 12), radius=radius,
                        fill=shadow_color + (shadow_alpha,))
    d.rounded_rectangle((100, top_y, 980, bottom_y), radius=radius, fill=fill + (255,))
    return layer


def make_part_pill(part, fonts):
    """Top-right 'PART N' pill mirroring the brand pill, so the series is visible on-screen."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    txt = f"PART {part}"
    f = ImageFont.truetype(fonts["poppins_bold"], 30)
    tw = d.textlength(txt, font=f)
    pad_x = 30
    bx1 = 1020  # right margin mirrors the brand pill's 60px left margin
    bx0 = int(round(bx1 - tw - pad_x * 2))
    d.rounded_rectangle((bx0, 201, bx1, 279), radius=39, fill=BADGE_YELLOW + (255,))
    d.text((bx0 + pad_x, 217), txt, font=f, fill=BADGE_TEXT + (255,))
    return layer


def make_badge_layer(badge_text, fonts):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = ImageFont.truetype(fonts["poppins_bold"], 27)
    tw = d.textlength(badge_text, font=f)
    pad_x = 30
    bx0, by0 = 100, 760
    bx1, by1 = int(round(bx0 + tw + pad_x * 2)), 826
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=33, fill=BADGE_YELLOW + (255,))
    d.text((bx0 + pad_x, by0 + 16), badge_text, font=f, fill=BADGE_TEXT + (255,))
    return layer


def make_step_layer(y_center, text, fonts, size, color, bold=True, shadow=None):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fpath = fonts["poppins_bold"] if bold else fonts["poppins_semi"]
    # Auto-shrink slightly if wider than card inner width (800px)
    cur_size = size
    while cur_size > 26:
        runs = get_runs(text, fpath, fonts["fallback"], cur_size)
        if measure_runs(d, runs) <= 780:
            break
        cur_size -= 2
    y_top = int(round(y_center - cur_size * 0.62))
    if shadow:
        draw_centered_rich_text(d, W / 2.0 + 4, y_top + 5, text, fpath,
                                fonts["fallback"], cur_size, shadow + (110,), line_gap=12)
    draw_centered_rich_text(d, W / 2.0, y_top, text, fpath, fonts["fallback"], cur_size, color + (255,), line_gap=12)
    return layer


def make_answer_band(text, fonts):
    """Answer in a solid accent band (used by the card-less light variant)."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((150, 1246, 930, 1406), radius=42, fill=GREEN_ANS + (255,))
    size = 56
    while size > 26:
        runs = get_runs(text, fonts["poppins_bold"], fonts["fallback"], size)
        if measure_runs(d, runs) <= 700:
            break
        size -= 2
    y_top = int(round(1326 - size * 0.62))
    draw_centered_rich_text(d, W / 2.0, y_top, text, fonts["poppins_bold"],
                            fonts["fallback"], size, (255, 255, 255, 255), line_gap=12)
    return layer


def make_qr_card_content(qr_img, fonts):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    head_font = ImageFont.truetype(fonts["poppins_bold"], 44)
    foot_font = ImageFont.truetype(fonts["poppins_reg"], 28)
    head = "Scan to get the app"
    hw = d.textlength(head, font=head_font)
    d.text((540 - hw / 2, 825), head, font=head_font, fill=NAVY_TEXT + (255,))
    layer.paste(qr_img, (540 - qr_img.width // 2, 944), qr_img)
    foot = "Available on Google Play"
    fw = d.textlength(foot, font=foot_font)
    d.text((540 - fw / 2, 1384), foot, font=foot_font, fill=SUB_NOTE + (255,))
    return layer


def make_cta_pill(fonts, dark=False):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fill = (110, 100, 255, 255) if dark else CTA_NAVY + (255,)
    d.rounded_rectangle((170, 1520, 910, 1600), radius=40, fill=fill)
    f = ImageFont.truetype(fonts["poppins_med"], 32)
    txt = "Get SolveCraft on Google Play"
    tw = d.textlength(txt, font=f)
    d.text((540 - tw / 2, 1540), txt, font=f, fill=(255, 255, 255, 255))
    return layer


def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def blend_layer(base, layer, alpha, dy=0, dx=0):
    if alpha <= 0.001:
        return base
    if dy != 0 or dx != 0:
        shifted = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shifted.paste(layer, (int(round(dx)), int(round(dy))))
        layer = shifted
    if alpha < 0.999:
        r, g, b, a = layer.split()
        a = a.point(lambda p: int(p * alpha))
        layer = Image.merge("RGBA", (r, g, b, a))
    return Image.alpha_composite(base, layer)


def render_short(spec, out_path, fonts, qr_img):
    subject = str(spec.get("subject", ""))
    style = SUBJECT_STYLES.get(subject.strip().lower(), {})
    variant = variant_for(spec)
    dark = variant in (1, 3)
    card_style = "dark" if variant == 1 else ("none" if variant == 2 else "white")
    muted2 = bool(spec.get("step2_muted"))

    if dark:
        c1, c2 = dark_bg_for(spec)
    else:
        c1, c2 = PALETTES[spec["palette_idx"] % len(PALETTES)]
    bg = make_gradient_bg(c1, c2, style.get("blobs", 0))
    bg = Image.alpha_composite(bg, make_decoration_layer(subject, fonts))
    draw_brand_pill(bg, fonts)
    part_layer = make_part_pill(spec["part"], fonts) if spec.get("part") else None

    # Pre-render static layers
    title_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(title_layer)
    title_lines = spec["title"].count("\n") + 1
    title_y = 355 if title_lines == 2 else 395
    draw_centered_rich_text(td, 540, title_y, spec["title"], fonts["poppins_bold"], fonts["fallback"], 86, (255, 255, 255, 255), line_gap=16)

    sub_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sub_layer)
    sub_y = 605 if title_lines == 2 else 590
    draw_centered_rich_text(sd, 540, sub_y, spec["subtitle"], fonts["poppins_reg"], fonts["fallback"], 40, (255, 255, 255, 245), line_gap=14)

    # Solution block, styled per variant.
    if card_style == "white":
        sol_card = make_card_layer(802, 1439)
        step1_c, step2_c = NAVY_TEXT, SUB_NOTE if muted2 else NAVY_TEXT
        ans_color, ans_shadow = GREEN_ANS, None
    elif card_style == "dark":
        sol_card = make_card_layer(802, 1439, fill=(23, 26, 46),
                                  shadow_alpha=70, shadow_color=(0, 0, 0))
        step1_c, step2_c = (238, 240, 250), (150, 155, 180) if muted2 else (214, 218, 240)
        ans_color, ans_shadow = (94, 247, 180), None
    else:  # card-less: floating steps with a drop shadow + accent answer band
        sol_card = None
        step1_c = (255, 255, 255)
        step2_c = (198, 203, 232) if muted2 else (255, 255, 255)
        ans_color, ans_shadow = None, None

    badge = make_badge_layer(spec["badge"], fonts)
    step_shadow = (8, 10, 28) if card_style == "none" else None
    step1 = make_step_layer(960, spec["step1"], fonts, 52, step1_c,
                            bold=True, shadow=step_shadow)
    step2 = make_step_layer(
        1140,
        spec["step2"],
        fonts,
        38 if muted2 else 50,
        step2_c,
        bold=True,
        shadow=step_shadow,
    )
    if card_style == "none":
        ans_layer = make_answer_band(spec["answer"], fonts)
    else:
        ans_layer = make_step_layer(1315, spec["answer"], fonts, 56, ans_color,
                                   bold=True)

    qr_card = make_card_layer(746, 1440)
    qr_content = make_qr_card_content(qr_img, fonts)
    cta_pill = make_cta_pill(fonts, dark=dark)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last_key = None
    last_bytes = None

    for f_idx in range(TOTAL_FRAMES):
        t = f_idx / FPS

        # Compute animation states (matches short47 pacing)
        a_title = ease_out_cubic((t - 0.10) / 0.65)
        dy_title = (1.0 - a_title) * 26

        a_sub = ease_out_cubic((t - 1.35) / 0.65)
        dy_sub = (1.0 - a_sub) * 22

        # Solution section enters at 2.65s and cross-fades out at 10.65..11.55s
        a_sol_in = ease_out_cubic((t - 2.65) / 0.70)
        dy_sol_in = (1.0 - a_sol_in) * 26
        a_sol_out = 1.0 - ease_out_cubic((t - 10.65) / 0.85) if t >= 10.65 else 1.0

        a_step1 = a_sol_in * a_sol_out
        a_step2 = ease_out_cubic((t - 4.75) / 0.65) * a_sol_out
        dy_step2 = (1.0 - ease_out_cubic((t - 4.75) / 0.65)) * 18

        a_ans = ease_out_cubic((t - 7.15) / 0.70) * a_sol_out
        dy_ans = (1.0 - ease_out_cubic((t - 7.15) / 0.70)) * 18

        a_qr = ease_out_cubic((t - 10.80) / 0.85)
        a_cta = ease_out_cubic((t - 12.45) / 0.65)
        dy_cta = (1.0 - a_cta) * 20

        # Quantize state key so static segments skip re-compositing
        state_key = (
            round(a_title, 3), round(a_sub, 3),
            round(a_sol_in, 3), round(a_sol_out, 3),
            round(a_step2, 3), round(a_ans, 3),
            round(a_qr, 3), round(a_cta, 3),
        )
        if state_key != last_key:
            frame = bg.copy()
            if part_layer:
                frame = blend_layer(frame, part_layer, a_title)
            frame = blend_layer(frame, title_layer, a_title, dy_title)
            frame = blend_layer(frame, sub_layer, a_sub, dy_sub)
            if a_sol_in * a_sol_out > 0.001:
                if sol_card is not None:
                    frame = blend_layer(frame, sol_card, a_sol_in * a_sol_out, dy_sol_in)
                frame = blend_layer(frame, badge, a_sol_in * a_sol_out, dy_sol_in)
                # The card-less variant slides its content in from the left.
                slide = -(1 - a_step1) * 30 if card_style == "none" else 0
                frame = blend_layer(frame, step1, a_step1, dy_sol_in, dx=slide)
                frame = blend_layer(frame, step2, a_step2, dy_step2, dx=slide)
                if card_style == "none":
                    frame = blend_layer(frame, ans_layer, a_ans, dx=-(1 - a_ans) * 40)
                else:
                    frame = blend_layer(frame, ans_layer, a_ans, dy_ans)
            if a_qr > 0.001:
                frame = blend_layer(frame, qr_card, a_qr)
                frame = blend_layer(frame, qr_content, a_qr)
            if a_cta > 0.001:
                frame = blend_layer(frame, cta_pill, a_cta, dy_cta)
            last_bytes = frame.convert("RGB").tobytes()
            last_key = state_key

        proc.stdin.write(last_bytes)

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with code {rc} for {out_path}")


def write_captions_md(out_path):
    lines = [
        "# SolveCraft Class 10–12 batch (CBSE / ICSE): Dec 12 to Dec 18",
        "",
        "Times (IST): Instagram and YouTube 1:00 PM, LinkedIn 12:00 PM. Each website page goes live that morning.",
        "",
        f"Play Store: {PLAY_URL}",
        "",
    ]
    for s in SHORTS:
        page_url = f"https://zetashiftlabs.com/learn/{s['slug']}.html"
        yt_desc = (
            f"{s['ig_caption'].splitlines()[0]}\n\n"
            f"Full worked example with practice questions: {page_url}\n\n"
            "Snap a photo of any Math, Physics, Chemistry or CS problem and get a step-by-step solution with SolveCraft.\n"
            f"Get the app: {PLAY_URL}\n\n"
            f"{s['yt_hashtags']}"
        )
        lines.extend([
            f"## {s['date']}: {s['filename']} ({s['board']})",
            f"**Website page:** {page_url}",
            "",
            f"**Instagram Reel:** {s['ig_caption']}",
            "",
            f"**YouTube title:** {s['yt_title']}",
            f"**YouTube description:** {yt_desc}",
            "",
            f"**LinkedIn:** {s['li_hook']}",
            "",
            s["li_body"],
            "",
            f"Worked example and practice questions: {page_url}",
            "",
            f"Get SolveCraft on Google Play: {PLAY_URL}",
            "",
            "#EdTech #STEM",
            "",
        ])
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")


def main():
    p = argparse.ArgumentParser(description="Generate SolveCraft Class 10 vertical Shorts/Reels.")
    p.add_argument("--out-dir", default=os.path.join(ROOT, "social-media", "shorts"), help="Output directory for MP4s and captions.")
    p.add_argument("--only", help="Optional substring filter to render a single short.")
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    fonts = load_fonts()
    qr_img = build_qr_image(400)

    for spec in SHORTS:
        if args.only and args.only not in spec["filename"]:
            continue
        out_mp4 = os.path.join(args.out_dir, spec["filename"])
        print(f"Rendering {spec['filename']} -> {out_mp4} ...", flush=True)
        render_short(spec, out_mp4, fonts, qr_img)
        sz = os.path.getsize(out_mp4)
        print(f"  done ({sz // 1024} KB)", flush=True)

    cap_path = os.path.join(args.out_dir, "captions_videos6.md")
    write_captions_md(cap_path)
    print(f"Wrote captions -> {cap_path}")


if __name__ == "__main__":
    main()
