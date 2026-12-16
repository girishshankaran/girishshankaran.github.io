# -*- coding: utf-8 -*-
"""Build the deployable site (_site/) for zetashiftlabs.com.
Copies the site, then generates /learn pages whose publish date (IST) has arrived, and updates the sitemap.
Usage: python3 tools/learn/build_site.py [--today YYYY-MM-DD] [--all] [--out DIR] [--root DIR]"""
import argparse, html, json, os, re, shutil, sys
from datetime import datetime, timezone, timedelta
from learn_data import TOPICS as _T1
from learn_data_2 import TOPICS as _T2
from learn_data_3 import TOPICS as _T3
for _t in _T1:
    _t.setdefault("date", "2026-11-25")  # first 8 pages are already live
ALL_TOPICS = _T1 + _T2 + _T3
TOPICS = []  # filled in build() with the topics whose date has arrived

SITE = "https://zetashiftlabs.com"
PLAY = "https://play.google.com/store/apps/details?id=com.girishks.snapsolve"
PUBLISHED = "2026-11-25"
SUBJECT_ORDER = ["Maths", "Physics", "Chemistry", "Computer Science"]
esc = lambda s: html.escape(s, quote=True)

CSS = """/* Learn section styles. Builds on the variables and base styles in ../index.css */
.learn-nav{position:fixed;top:0;left:0;right:0;z-index:1000;background:rgba(10,10,26,.88);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);border-bottom:1px solid var(--border-color)}
.learn-nav-inner{max-width:var(--container-width);margin:0 auto;padding:10px 24px;display:flex;align-items:center;gap:16px}
.learn-brand{display:flex;align-items:center;gap:10px;font-family:var(--font-heading);font-weight:700;font-size:1.25rem}
.learn-brand img{width:34px;height:34px;border-radius:8px;border:1px solid rgba(123,97,255,.3);object-fit:cover}
.learn-brand b{background:var(--gradient-primary);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
.learn-links{display:flex;gap:4px;margin-left:auto}
.learn-links a{padding:8px 14px;border-radius:var(--radius-full);color:var(--text-secondary);font-size:.9rem;font-weight:500;transition:color var(--transition-fast)}
.learn-links a:hover,.learn-links a[aria-current]{color:var(--text-primary)}
.learn-cta{padding:10px 20px;font-size:.85rem}
.learn-toggle{display:none;font-size:1.5rem;line-height:1;padding:6px 10px;color:var(--text-primary)}
@media (max-width:820px){
 .learn-links{display:none;position:absolute;top:100%;left:0;right:0;flex-direction:column;background:rgba(10,10,26,.97);padding:12px 24px 16px;border-bottom:1px solid var(--border-color);margin-left:0}
 .learn-links.open{display:flex}
 .learn-toggle{display:block;margin-left:auto}
 .learn-cta{display:none}
}
.learn-main{max-width:760px;margin:0 auto;padding:120px 24px 72px}
.learn-main.wide{max-width:1100px}
.crumbs{font-size:.85rem;color:var(--text-muted);margin-bottom:18px}
.crumbs a:hover{color:var(--accent-secondary)}
.learn-main h1{font-family:var(--font-heading);font-size:clamp(2rem,5vw,2.9rem);line-height:1.15;margin:14px 0 14px}
.lead{color:var(--text-secondary);font-size:1.1rem;line-height:1.7;margin-bottom:28px}
.learn-main h2{font-family:var(--font-heading);font-size:1.5rem;margin:44px 0 14px}
.card{background:var(--bg-card);border:1px solid var(--border-color);border-radius:var(--radius-lg);padding:22px 24px}
.problem{border-left:4px solid var(--accent-secondary)}
.answer{border-left:4px solid var(--accent-success);margin-top:16px}
.label{display:block;text-transform:uppercase;letter-spacing:1.5px;font-size:.75rem;font-weight:700;color:var(--accent-secondary);margin-bottom:6px}
.answer .label{color:var(--accent-success)}
.problem p{font-size:1.15rem}
.answer p{font-family:var(--font-heading);font-size:1.5rem;color:var(--accent-success)}
.idea{color:var(--text-secondary);line-height:1.8}
.learn-main code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:rgba(123,97,255,.15);border:1px solid var(--border-color);padding:1px 6px;border-radius:6px;font-size:.92em;color:var(--text-primary)}
.math{font-family:var(--font-heading);font-weight:500;color:var(--text-primary);overflow-wrap:anywhere}
.steps{list-style:none;counter-reset:step;display:grid;gap:12px;padding:0}
.steps li{counter-increment:step;position:relative;padding:16px 18px 16px 64px;background:var(--bg-glass);border:1px solid var(--border-color);border-radius:var(--radius-md);color:var(--text-secondary);line-height:1.7}
.steps li::before{content:counter(step);position:absolute;left:16px;top:14px;width:32px;height:32px;border-radius:50%;background:var(--gradient-primary);color:#fff;display:grid;place-items:center;font-weight:700;font-size:.9rem}
.steps strong{display:block;color:var(--text-primary);margin-bottom:2px}
.mistakes{list-style:disc;padding-left:22px;display:grid;gap:10px;color:var(--text-secondary);line-height:1.7}
details.practice{background:var(--bg-glass);border:1px solid var(--border-color);border-radius:var(--radius-md);margin-bottom:12px}
details.practice summary{cursor:pointer;padding:16px 18px;font-weight:600;list-style:none}
details.practice summary::-webkit-details-marker{display:none}
details.practice summary::before{content:"▸";display:inline-block;margin-right:10px;color:var(--accent-secondary);transition:transform var(--transition-fast)}
details.practice[open] summary::before{transform:rotate(90deg)}
details.practice summary:focus-visible,.learn-main a:focus-visible,.btn:focus-visible{outline:2px solid var(--accent-secondary);outline-offset:3px}
details.practice .sol{padding:0 18px 16px 40px;color:var(--text-secondary);line-height:1.7}
.cta-card{display:flex;gap:24px;align-items:center;margin:48px 0 8px;background:var(--gradient-glow);border:1px solid var(--border-glow)}
.cta-card img{width:120px;height:120px;border-radius:12px;background:#fff;padding:6px;flex-shrink:0}
.cta-card h2{margin:0 0 8px!important;font-size:1.3rem!important}
.cta-card p{color:var(--text-secondary);margin-bottom:16px;line-height:1.6}
@media (max-width:600px){.cta-card{flex-direction:column;text-align:center}}
.related{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(220px,1fr))}
.related a,.topic-card{display:block;background:var(--bg-card);border:1px solid var(--border-color);border-radius:var(--radius-md);padding:16px 18px;transition:all var(--transition-fast)}
.related a:hover,.topic-card:hover{border-color:var(--border-glow);transform:translateY(-2px);background:var(--bg-glass-hover)}
.related small,.topic-card small{display:block;color:var(--text-muted);margin-top:4px;font-size:.8rem}
.topic-card strong{display:block;font-family:var(--font-heading);font-size:1.05rem}
.topic-card p{color:var(--text-secondary);font-size:.9rem;margin-top:8px;line-height:1.5}
.learn-main.wide .related{grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.subject-block{margin-top:40px}
.subject-block h2{margin:0 0 16px!important}
.note{font-size:.85rem;color:var(--text-muted);margin-top:36px}
.learn-footer{border-top:1px solid var(--border-color);padding:32px 24px;text-align:center;color:var(--text-muted);font-size:.9rem}
.learn-footer nav{display:flex;gap:20px;justify-content:center;flex-wrap:wrap;margin-bottom:12px}
.learn-footer a:hover{color:var(--accent-secondary)}
"""

def head(title, desc, canonical, jsonld):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <!-- Analytics load only after consent (see ../consent.js) -->
    <script src="../consent.js" defer></script>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{esc(title)} | ZetaShift Labs</title>
    <meta name="description" content="{esc(desc)}">
    <meta name="author" content="ZetaShift Labs">
    <link rel="canonical" href="{canonical}">
    <meta property="og:title" content="{esc(title)}">
    <meta property="og:description" content="{esc(desc)}">
    <meta property="og:type" content="article">
    <meta property="og:url" content="{canonical}">
    <meta property="og:site_name" content="ZetaShift Labs">
    <meta property="og:image" content="{SITE}/zetashift-logo.jpg">
    <meta name="twitter:card" content="summary">
    <meta name="twitter:title" content="{esc(title)}">
    <meta name="twitter:description" content="{esc(desc)}">
    <link rel="icon" type="image/x-icon" href="../favicon.ico">
    <link rel="icon" type="image/png" sizes="192x192" href="../favicon-192x192.png">
    <link rel="apple-touch-icon" sizes="180x180" href="../apple-touch-icon.png">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="../index.css">
    <link rel="stylesheet" href="learn.css">
    <script type="application/ld+json">
{json.dumps(jsonld, ensure_ascii=False, indent=2)}
    </script>
</head>
<body>
"""

NAV = f"""    <header class="learn-nav">
        <div class="learn-nav-inner">
            <a class="learn-brand" href="../index.html"><img src="../zetashift-logo-128.jpg" alt="ZetaShift Labs logo" width="34" height="34"><span>ZetaShift <b>Labs</b></span></a>
            <nav class="learn-links" id="learn-links" aria-label="Main">
                <a href="../index.html">Home</a>
                <a href="../index.html#products">Products</a>
                <a href="index.html" aria-current="page">Learn</a>
                <a href="../index.html#contact">Contact</a>
            </nav>
            <a class="btn btn-primary learn-cta" href="{PLAY}" target="_blank" rel="noopener noreferrer" data-play>Get the app</a>
            <button class="learn-toggle" id="learn-toggle" type="button" aria-label="Toggle menu" aria-expanded="false" aria-controls="learn-links">&#9776;</button>
        </div>
    </header>
"""

FOOT = """    <footer class="learn-footer">
        <nav aria-label="Footer">
            <a href="../index.html">Home</a>
            <a href="index.html">Learn</a>
            <a href="../privacy-policy.html">Privacy Policy</a>
            <a href="../terms-of-service.html">Terms of Service</a>
            <a href="../index.html#contact">Contact</a>
        </nav>
        <p>&copy; 2026 ZetaShift Labs. All rights reserved.</p>
    </footer>
    <script>
    (function () {
        var t = document.getElementById('learn-toggle'), l = document.getElementById('learn-links');
        if (t && l) t.addEventListener('click', function () {
            var open = l.classList.toggle('open');
            t.setAttribute('aria-expanded', String(open));
        });
        document.querySelectorAll('[data-play]').forEach(function (a) {
            a.addEventListener('click', function () {
                if (typeof gtag === 'function') gtag('event', 'app_download_click', {event_category: 'Engagement', event_label: 'SolveCraft - Learn page', app_name: 'SolveCraft', platform: 'Android'});
                if (typeof clarity === 'function') clarity('event', 'app_download_click');
            });
        });
    })();
    </script>
</body>
</html>
"""

def related_for(t):
    same = [o for o in TOPICS if o is not t and o["subject"] == t["subject"]]
    rest = [o for o in TOPICS if o is not t and o["subject"] != t["subject"]]
    return (same + rest)[:3]

def topic_page(t):
    url = f"{SITE}/learn/{t['slug']}.html"
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": t["title"], "description": t["desc"], "inLanguage": "en",
         "datePublished": t["date"], "dateModified": t["date"], "mainEntityOfPage": url,
         "image": f"{SITE}/zetashift-logo.jpg",
         "author": {"@type": "Organization", "name": "ZetaShift Labs", "url": SITE + "/"},
         "publisher": {"@type": "Organization", "name": "ZetaShift Labs", "url": SITE + "/",
                       "logo": {"@type": "ImageObject", "url": f"{SITE}/favicon-192x192.png"}},
         "about": t["subject"], "educationalLevel": t["level"]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Learn", "item": SITE + "/learn/"},
            {"@type": "ListItem", "position": 3, "name": t["title"], "item": url}]}]}
    steps = "\n".join(f"                <li><strong>{s[0]}</strong>{s[1]}</li>" for s in t["steps"])
    mist = "\n".join(f"                <li>{m}</li>" for m in t["mistakes"])
    prac = "\n".join(
        f'            <details class="practice"><summary>{i}. {q}</summary><div class="sol"><strong>Answer:</strong> {a}</div></details>'
        for i, (q, a) in enumerate(t["practice"], 1))
    rel = "\n".join(f'            <a href="{o["slug"]}.html">{o["title"].split(":")[0]}<small>{o["subject"]} · {o["level"]}</small></a>'
                    for o in related_for(t))
    body = f"""{NAV}
    <main class="learn-main">
        <p class="crumbs"><a href="index.html">Learn</a> &rsaquo; {t['subject']}</p>
        <span class="badge-pill">{t['level']} · {t['subject']}</span>
        <h1>{t['title']}</h1>
        <p class="lead">{t['lead']}</p>

        <div class="card problem"><span class="label">Problem</span><p>{t['problem']}</p></div>

        <h2>The key idea</h2>
        <p class="idea">{t['idea']}</p>

        <h2>Step-by-step solution</h2>
        <ol class="steps">
{steps}
        </ol>
        <div class="card answer"><span class="label">Answer</span><p>{t['answer']}</p></div>

        <h2>Common mistakes</h2>
        <ul class="mistakes">
{mist}
        </ul>

        <h2>Try it yourself</h2>
        <section aria-label="Practice questions">
{prac}
        </section>

        <div class="card cta-card">
            <img src="../solvecraft-qr.png" alt="QR code for SolveCraft on Google Play" width="120" height="120" loading="lazy">
            <div>
                <h2>Stuck on a problem like this?</h2>
                <p>Get step-by-step help with Maths, Physics, Chemistry and CS problems in the SolveCraft app.</p>
                <a class="btn btn-primary" href="{PLAY}" target="_blank" rel="noopener noreferrer" data-play>Get SolveCraft on Google Play</a>
            </div>
        </div>

        <h2>More worked examples</h2>
        <div class="related">
{rel}
        </div>
        <p class="note">Grade levels are approximate and vary by school board.</p>
    </main>
{FOOT}"""
    return head(t["title"], t["desc"], url, jsonld) + body

def index_page():
    url = f"{SITE}/learn/"
    title = "Worked Examples for Maths, Physics, Chemistry and CS"
    desc = "Step-by-step worked examples for school Maths, Physics, Chemistry and Computer Science, with common mistakes and practice questions."
    jsonld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
              "url": url, "inLanguage": "en", "publisher": {"@type": "Organization", "name": "ZetaShift Labs", "url": SITE + "/"},
              "hasPart": [{"@type": "Article", "headline": t["title"], "url": f"{SITE}/learn/{t['slug']}.html"} for t in TOPICS]}
    blocks = []
    for subj in SUBJECT_ORDER:
        items = [t for t in TOPICS if t["subject"] == subj]
        if not items: continue
        cards = "\n".join(
            f'            <a class="topic-card" href="{t["slug"]}.html"><strong>{t["title"].split(":")[0]}</strong><small>{t["level"]}</small><p>{t["problem"]}</p></a>'
            for t in items)
        blocks.append(f'        <section class="subject-block" aria-labelledby="s-{subj[:3].lower()}">\n            <h2 id="s-{subj[:3].lower()}">{subj}</h2>\n            <div class="related">\n{cards}\n            </div>\n        </section>')
    body = f"""{NAV}
    <main class="learn-main wide">
        <span class="section-tag">Learn</span>
        <h1>Worked examples for <span class="text-gradient">school STEM</span></h1>
        <p class="lead">Step-by-step solutions to common Maths, Physics, Chemistry and Computer Science problems, with the key idea, common mistakes and practice questions.</p>
{chr(10).join(blocks)}
        <p class="note">Grade levels are approximate and vary by school board.</p>
    </main>
{FOOT}"""
    return head(title, desc, url, jsonld) + body

IGNORE = shutil.ignore_patterns(".git", ".github", ".venv", "venv", "tools", "_site", "__pycache__", "node_modules", ".DS_Store", "learn", "videos")
NEED = ("slug", "subject", "level", "title", "desc", "lead", "problem", "idea", "steps", "answer", "mistakes", "practice", "date")

def validate():
    seen = set()
    for t in ALL_TOPICS:
        missing = [k for k in NEED if k not in t]
        if missing:
            raise SystemExit(f"Topic {t.get('slug', '?')} is missing: {missing}")
        if t["slug"] in seen:
            raise SystemExit(f"Duplicate slug: {t['slug']}")
        seen.add(t["slug"])
        datetime.strptime(t["date"], "%Y-%m-%d")
        if t["subject"] not in SUBJECT_ORDER:
            raise SystemExit(f"Unknown subject '{t['subject']}' in {t['slug']}")

def build(root, out, today, publish_all):
    validate()
    if os.path.exists(out):
        shutil.rmtree(out)
    shutil.copytree(root, out, ignore=IGNORE)
    published = [t for t in ALL_TOPICS if publish_all or t["date"] <= today]
    TOPICS[:] = published
    learn_dir = os.path.join(out, "learn")
    os.makedirs(learn_dir)
    files = {"learn.css": CSS}
    if published:
        files["index.html"] = index_page()
        for t in published:
            files[t["slug"] + ".html"] = topic_page(t)
    for name, content in files.items():
        with open(os.path.join(learn_dir, name), "w", encoding="utf-8") as f:
            f.write(content)
    sm_path = os.path.join(out, "sitemap.xml")
    with open(sm_path, encoding="utf-8") as f:
        xml = f.read()
    xml = re.sub(r"\s*<url>\s*<loc>[^<]*/learn/[^<]*</loc>.*?</url>", "", xml, flags=re.S)
    entries = ""
    if published:
        newest = max(t["date"] for t in published)
        rows = [(f"{SITE}/learn/", newest, "0.8")] + [(f"{SITE}/learn/{t['slug']}.html", t["date"], "0.7") for t in published]
        entries = "".join(f"  <url>\n    <loc>{l}</loc>\n    <lastmod>{d}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>{p}</priority>\n  </url>\n" for l, d, p in rows)
    xml = xml.replace("</urlset>", entries + "</urlset>")
    with open(sm_path, "w", encoding="utf-8") as f:
        f.write(xml)
    upcoming = sorted((t for t in ALL_TOPICS if t not in published), key=lambda t: t["date"])
    print(f"Date (IST): {today}. Published {len(published)} of {len(ALL_TOPICS)} Learn pages. Output: {out}")
    for t in upcoming[:5]:
        print(f"  upcoming {t['date']}  {t['slug']}")
    if len(upcoming) > 5:
        print(f"  ... and {len(upcoming) - 5} more")

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.abspath(os.path.join(here, "..", "..")))
    ap.add_argument("--out", default=None)
    ap.add_argument("--today", default=None, help="override today's date (YYYY-MM-DD), for testing")
    ap.add_argument("--all", action="store_true", help="publish every page regardless of date (local preview)")
    a = ap.parse_args()
    out = a.out or os.path.join(a.root, "_site")
    today = a.today or datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
    build(a.root, out, today, a.all)

if __name__ == "__main__":
    main()
