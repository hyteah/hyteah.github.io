#!/usr/bin/env python3
"""Static site generator for hengyiteah.com. Standard library only.

Usage:  python3 build.py            -> writes the site into dist/
Content lives in site.json, data/*.json and content/.  See CLAUDE.md.
"""
import datetime
import hashlib
import html
import json
import re
import shutil
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from icons import ICONS, svg as icon_svg

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
TODAY = datetime.date.today().isoformat()


def asset(path):
    """URL of a stylesheet or script with a content hash, so browsers never pair a new page with an old cached copy."""
    return f"/{path}?v={hashlib.sha256((ROOT / 'static' / path).read_bytes()).hexdigest()[:8]}"


def load(p):
    with open(ROOT / p, encoding="utf-8") as f:
        return json.load(f)


site = load("site.json")
PUBS = load("data/publications.json")
META = load("data/meta.json")
THEMES = load("data/themes.json")
SKILLS = load("data/skills.json")
WIKI = load("data/wiki.json")
TOOLS = load("content/tools.json")
WRITING_DATA = load("content/writing.json")
WRITING = WRITING_DATA["items"]
SERIES = WRITING_DATA["series"]
VIDEOS = load("content/videos.json")
LIVE_VIDEOS = [v for v in VIDEOS["videos"] if v.get("youtube_id") or v.get("file")]  # the Videos section stays hidden until there is one

BASE = site["base_url"].rstrip("/")
ME = site["name"]
EMAIL = site["email"]
PORTRAIT = (ROOT / "static/img/portrait.jpg").exists()

# Wiki pages that stand in for a method / theme key (for summaries on those pages).
SKILL_WIKI = {
    "lca": "life-cycle-assessment", "plca": "prospective-lca-and-scale-up", "slca": "social-lca",
    "lcsa": "life-cycle-sustainability-assessment", "tea": "techno-economic-analysis",
    "mfa": "material-flow-population-projection-modeling", "sd": "system-dynamics-modeling",
    "meth": "allocation-methods-functional-unit", "part": "participatory-experiential-knowledge",
    "pb": "planetary-boundaries-downscaling", "policy": None,
}
THEME_WIKI = {
    "bat": "battery-energy-storage", "nano": "nanomaterials-green-synthesis", "bio": "bio-based-chemicals-biomass",
    "energy": "renewable-energy-systems", "circ": "circular-economy-waste", "land": "land-resources-planetary-boundaries",
}
STAGES = [
    ("lab", "Start at the bench", "Prospective LCA of emerging materials, done with the chemists who make them.", "plca"),
    ("sys", "Zoom out to systems", "Material flow analysis, system dynamics and techno-economic analysis for industries, waste flows and business models.", "sd"),
    ("soc", "Ask who is affected", "Social LCA of supply chains, and better methods for the field.", "slca"),
    ("pol", "Land it in policy", "Scenarios for EV policy, recycling mandates, vehicle exports and forestry.", "policy"),
]
WIKI_EXCLUDE = {"index", "log"}

# --------------------------------------------------------------------------- helpers

def esc(s):
    return html.escape(str(s), quote=True)


def slugify(s):
    s = html.unescape(s).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)


def inline_md(s):
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def md(text):
    """Minimal Markdown: headings, paragraphs, lists, blockquotes, hr, inline bold/italic/links/code."""
    for k, v in {"email": EMAIL, "n_all": META["n_all"], "n_liu": len(LIU), "cites_all": f"{META['cites_all']:,}",
                 "h_all": META["h_all"], "cites_date": META["cites_date"]}.items():
        text = text.replace("{{" + k + "}}", str(v))
    lines = text.split("\n")
    out, para, i = [], [], 0

    def flush():
        if para:
            out.append("<p>" + inline_md(" ".join(para)) + "</p>")
            para.clear()

    while i < len(lines):
        l = lines[i]
        if not l.strip():
            flush(); i += 1; continue
        m = re.match(r"^(#{1,4})\s+(.*)", l)
        if m:
            flush(); n = len(m.group(1)); t = m.group(2)
            out.append(f'<h{n} id="{slugify(t)}">{inline_md(t)}</h{n}>'); i += 1; continue
        if re.match(r"^[-*]\s", l):
            flush(); items = []
            while i < len(lines) and re.match(r"^[-*]\s", lines[i]):
                items.append(inline_md(lines[i][2:])); i += 1
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"); continue
        if re.match(r"^\d+\.\s", l):
            flush(); items = []
            while i < len(lines) and re.match(r"^\d+\.\s", lines[i]):
                items.append(inline_md(re.sub(r"^\d+\.\s", "", lines[i]))); i += 1
            out.append("<ol>" + "".join(f"<li>{x}</li>" for x in items) + "</ol>"); continue
        if l.startswith(">"):
            flush(); q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(lines[i].lstrip("> ")); i += 1
            out.append("<blockquote><p>" + inline_md(" ".join(q)) + "</p></blockquote>"); continue
        if l.strip() == "---":
            flush(); out.append("<hr>"); i += 1; continue
        para.append(l.strip()); i += 1
    flush()
    return "\n".join(out)


def front_matter(text):
    meta = {}
    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        for line in fm.strip().split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        return meta, body.strip()
    return meta, text


def write(path, content):
    p = DIST / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def page_path(url):
    url = url.strip("/")
    return (url + "/index.html") if url else "index.html"


# --------------------------------------------------------------------------- data prep

_slugs = set()
for p in PUBS:
    if p.get("wiki"):
        s = p["wiki"]
    else:
        last = p["authors"][0].split()[-1]
        s = f"{p['year']}-{slugify(last)}-{slugify(' '.join(p['title'].split()[:5]))}"
    while s in _slugs:
        s += "-2"
    _slugs.add(s)
    p["slug"] = s
    p["url"] = f"/papers/{s}/"

PUB_BY_ID = {p["id"]: p for p in PUBS}
PUB_BY_WIKI = {p["wiki"]: p for p in PUBS if p.get("wiki")}
CORE = [p for p in PUBS if p["group"] == "core"]
LIU = [p for p in PUBS if p["group"] == "liu"]
CORE.sort(key=lambda p: (-p["year"], not p["lead"], p["title"]))
LIU.sort(key=lambda p: (-p["year"], p["title"]))

for s in SKILLS.values():
    s["count"] = 0
for t in THEMES.values():
    t["count"] = 0
HEAT = {sk: {th: 0 for th in THEMES} for sk in SKILLS}
for p in CORE:
    for sk in p["skills"]:
        SKILLS[sk]["count"] += 1
        if p["theme"] in HEAT[sk]:
            HEAT[sk][p["theme"]] += 1
    if p["theme"] in THEMES:
        THEMES[p["theme"]]["count"] += 1
HEAT_MAX = max(v for row in HEAT.values() for v in row.values())

YEARS = sorted({p["year"] for p in PUBS})
GEO_COUNT = len(META["geo"])
TOOL_BY_PAPER = {t["paper"]: t for t in TOOLS if t.get("paper")}
VIDEO_BY_PAPER = {v["paper"]: v for v in LIVE_VIDEOS if v.get("paper")}


def wiki_href(key):
    if key in PUB_BY_WIKI:
        return PUB_BY_WIKI[key]["url"]
    if key in WIKI and key not in WIKI_EXCLUDE:
        return f"/wiki/{key}/"
    return None


def wiki_body(key, drop_h1=True):
    """Clean a wiki page's HTML for publishing: rewrite links, drop local-file sections."""
    h = WIKI[key]["h"]
    if drop_h1:
        h = re.sub(r"<h1>.*?</h1>\s*", "", h, count=1, flags=re.S)
    # drop "Files" section (local PDFs)
    h = re.sub(r"<h2>Files</h2>.*?(?=<h2>|<p><em>Notes compiled|$)", "", h, flags=re.S)

    def fix(m):
        key2 = m.group(1)
        href = wiki_href(key2)
        return f'href="{href}"' if href else 'href="#" data-dead="1"'

    h = re.sub(r'href="#([^"]+)"', fix, h)
    h = re.sub(r'<a href="#" data-dead="1">(.*?)</a>', r"\1", h, flags=re.S)
    h = re.sub(r'<a href="raw/[^"]*"[^>]*>(.*?)</a>', r"\1", h, flags=re.S)
    return h


def wiki_summary(key):
    """First blockquote (one-line gloss) + the 'Summary' section, if present."""
    if not key or key not in WIKI:
        return ""
    h = wiki_body(key)
    gloss = re.search(r"<blockquote>(.*?)</blockquote>", h, flags=re.S)
    summ = re.search(r"<h2>Summary</h2>\s*(.*?)(?=<h2>|$)", h, flags=re.S)
    parts = []
    if gloss:
        parts.append('<blockquote class="gloss">' + gloss.group(1) + "</blockquote>")
    if summ:
        parts.append(summ.group(1))
    return "\n".join(parts)


# --------------------------------------------------------------------------- shell

NAV = [("/tools/", "Tools"), ("/papers/", "Papers"), ("/writing/", "Writing"), ("/videos/", "Videos"),
       ("/wiki/", "Wiki"), ("/about/", "About")]
if not LIVE_VIDEOS:
    NAV = [n for n in NAV if n[0] != "/videos/"]
FOOT_VIDEOS = '<a href="/videos/">Videos</a> · ' if LIVE_VIDEOS else ""

ICON_SUN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
ICON_MOON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'
ICON_ARROW = '<svg class="arr" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'


def social_links():
    labels = {"scholar": "Google Scholar", "orcid": "ORCID", "linkedin": "LinkedIn", "github": "GitHub",
              "youtube": "YouTube", "researchgate": "ResearchGate", "researchmap": "researchmap"}
    out = []
    for k, url in site["links"].items():
        if url:
            out.append(f'<a href="{esc(url)}" rel="me noopener" target="_blank">{labels[k]}</a>')
    return out


def shell(title, body, desc, url, jsonld=None, cls="", noindex=False):
    full_title = f"{title} · {ME}" if title != ME else f"{ME} · {site['role']}"
    canonical = BASE + url
    ld = ""
    if jsonld:
        ld = '<script type="application/ld+json">' + json.dumps(jsonld, ensure_ascii=False) + "</script>"
    nav_links = "".join(
        f'<a href="{href}" {"aria-current=page" if url.startswith(href) else ""}>{label}</a>' for href, label in NAV)
    socials = " · ".join(social_links())
    aff = "<br>".join(f'<a href="{esc(a["url"])}" target="_blank" rel="noopener">{esc(a["name"])}</a>' for a in site["affiliations"])
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
{robots}
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:site_name" content="{esc(ME)}">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#fbfaf7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0f1214" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@500;600;700;800&family=Inter:wght@400;500;600&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{asset("css/style.css")}">
<script>document.documentElement.classList.add('js');try{{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}</script>
{ld}
</head>
<body class="{cls}">
<a class="skip" href="#main">Skip to content</a>
<header class="nav">
  <div class="wrap nav-in">
    <a class="brand" href="/"><span class="brand-mark" aria-hidden="true"></span>{esc(ME)}</a>
    <nav class="nav-links" id="nav-links">{nav_links}<a class="btn btn-sm" href="/work-with-me/">Work with me</a></nav>
    <div class="nav-tools">
      <button class="icon-btn" id="theme-toggle" aria-label="Toggle dark mode"><span class="i-sun">{ICON_SUN}</span><span class="i-moon">{ICON_MOON}</span></button>
      <button class="icon-btn nav-burger" id="nav-burger" aria-label="Menu" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
    </div>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="footer">
  <div class="wrap foot-grid">
    <div>
      <div class="foot-name">{esc(ME)}</div>
      <p class="muted">{esc(site['role'])}<br>{esc(site['location'])}</p>
      <p><a href="mailto:{esc(EMAIL)}">{esc(EMAIL)}</a></p>
      <p class="muted small">{socials}</p>
    </div>
    <div>
      <div class="foot-h">Affiliations</div>
      <p class="small">{aff}</p>
    </div>
    <div>
      <div class="foot-h">Site</div>
      <p class="small"><a href="/tools/">Tools</a> · <a href="/papers/">Papers</a> · <a href="/methods/">Methods</a> · <a href="/themes/">Themes</a><br><a href="/writing/">Writing</a> · {FOOT_VIDEOS}<a href="/wiki/">Wiki</a> · <a href="/about/">About</a> · <a href="/cv/">CV</a><br><a href="/work-with-me/">Work with me</a> · <a href="/students/">Join me</a></p>
      <p class="muted small">Static HTML, no trackers. Updated {TODAY}.</p>
    </div>
  </div>
</footer>
<script src="{asset("js/main.js")}" defer></script>
</body>
</html>"""


def emit(url, title, body, desc, **kw):
    write(page_path(url), shell(title, body, desc, url, **kw))
    SITEMAP.append(url)


SITEMAP = []

# --------------------------------------------------------------------------- components

def theme_chip(key, link=True):
    t = THEMES[key]
    inner = f'<span class="dot" style="--c:{t["col"]}"></span>{esc(t["name"])}'
    return f'<a class="chip" href="/themes/{key}/">{inner}</a>' if link else f'<span class="chip">{inner}</span>'


def skill_chip(key):
    s = SKILLS[key]
    return f'<a class="chip chip-sk" style="--c:{s["col"]}" href="/methods/{key}/" title="{esc(s["name"])}">{esc(s["abbr"])}</a>'


def fmt_authors(p, short=False):
    names = p["authors"]
    if short and len(names) > 4:
        names = names[:3] + ["…"] + [names[-1]]
    out = []
    for n in names:
        out.append(f"<strong>{esc(n)}</strong>" if n == ME else esc(n))
    return ", ".join(out)


def role_badges(p):
    b = []
    if "First author" in p["roles"]:
        b.append('<span class="badge badge-lead">First author</span>')
    elif "Corresponding" in p["roles"]:
        b.append('<span class="badge badge-lead">Corresponding</span>')
    elif p["lead"]:
        b.append('<span class="badge badge-lead">Lead</span>')
    return "".join(b)


def paper_row(p, show_hook=True):
    themes = [p["theme"]] + p.get("theme2", [])
    data = f'data-year="{p["year"]}" data-theme="{" ".join(themes)}" data-skills="{" ".join(p["skills"])}" data-lead="{int(p["lead"])}" data-first="{int("First author" in p["roles"])}"'
    venue = esc(p["journal"])
    cites = f'<span class="muted">· {p["cites"]} citation{"s" if p["cites"] != 1 else ""}</span>' if p.get("cites") else ""
    hook = f'<p class="hook">{esc(p["hook"])}</p>' if show_hook and p.get("hook") else ""
    tool = TOOL_BY_PAPER.get(p["slug"])
    toolhtml = f' <a class="badge badge-tool" href="/tools/{tool["slug"]}/">Tool</a>' if tool else ""
    if p["slug"] in VIDEO_BY_PAPER:
        toolhtml += f' <a class="badge badge-tool" href="{p["url"]}#video">Video</a>'
    chips = "".join(skill_chip(k) for k in p["skills"]) if p["group"] == "core" else ""
    tcol = THEMES.get(p["theme"], {}).get("col", "#8f9aa6")
    return f"""<li class="pub" {data}>
  <div class="pub-left"><span class="ico-box" style="--c:{tcol}">{icon_svg(p.get("icon", "flask"))}</span><span class="pub-year mono">{p["year"]}</span></div>
  <div class="pub-body">
    <a class="pub-title" href="{p["url"]}">{esc(p["title"])}</a>
    <div class="pub-meta">{fmt_authors(p, short=True)} · <em>{venue}</em> {cites}</div>
    {hook}
    <div class="pub-tags">{role_badges(p)}{toolhtml}{chips}</div>
  </div>
</li>"""


def heatmap(compact=False):
    cols = "".join(
        f'<a class="hm-col" href="/themes/{k}/" style="--c:{t["col"]}"><span class="dot"></span><span>{esc(t["name"])}</span></a>'
        for k, t in THEMES.items())
    rows = []
    for sk, s in SKILLS.items():
        cells = []
        for th in THEMES:
            v = HEAT[sk][th]
            pct = int(100 * v / HEAT_MAX) if v else 0
            lab = f'{v} paper{"s" if v != 1 else ""} on {THEMES[th]["name"]} using {s["name"]}' if v else f'No papers yet: {s["name"]} × {THEMES[th]["name"]}'
            cells.append(
                f'<a class="hm-cell{" empty" if not v else ""}{" hi" if pct >= 55 else ""}" style="--p:{pct}%" href="/papers/?skill={sk}&theme={th}" aria-label="{esc(lab)}" data-tip="{esc(lab)}">{v or ""}</a>')
        rows.append(
            f'<a class="hm-row" href="/methods/{sk}/" style="--c:{s["col"]}"><span class="hm-abbr mono">{esc(s["abbr"])}</span><span class="hm-name">{esc(s["name"])}</span><span class="hm-n mono">{s["count"]}</span></a>'
            + "".join(cells))
    return f'<div class="heatmap{" compact" if compact else ""}" style="--ncol:{len(THEMES)}"><div class="hm-corner"></div>{cols}{"".join(rows)}</div>'


def cover_svg(kind, accent, title=""):
    """Abstract generated cover for a tool card."""
    import random
    rnd = random.Random(title)
    els = []
    if kind == "lab":
        for i in range(18):
            x, y, r = rnd.randint(20, 380), rnd.randint(20, 220), rnd.randint(4, 26)
            els.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{accent}" opacity="{rnd.uniform(.15,.7):.2f}"/>')
        els.append(f'<path d="M40 200 C 120 60, 200 240, 360 80" stroke="{accent}" stroke-width="3" fill="none" opacity=".8"/>')
    elif kind == "soc":
        pts = [(rnd.randint(30, 370), rnd.randint(30, 210)) for _ in range(12)]
        for i, (x, y) in enumerate(pts):
            for j in range(i + 1, len(pts)):
                if rnd.random() < .25:
                    x2, y2 = pts[j]
                    els.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{accent}" stroke-width="1.5" opacity=".45"/>')
        for x, y in pts:
            els.append(f'<circle cx="{x}" cy="{y}" r="{rnd.randint(5,12)}" fill="{accent}" opacity=".85"/>')
    else:
        for i in range(7):
            y = 40 + i * 28
            els.append(f'<path d="M0 {y} C 100 {y-30}, 200 {y+30}, 400 {y}" stroke="{accent}" stroke-width="{2+i*.6:.1f}" fill="none" opacity="{.25+i*.1:.2f}"/>')
    return f'<svg class="cover" viewBox="0 0 400 240" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="400" height="240" fill="{accent}" opacity=".08"/>{"".join(els)}</svg>'


def video_player(v):
    """A self-hosted file from static/video/, or a click-to-load YouTube preview."""
    if v.get("file"):
        return f'<video class="video" controls playsinline preload="none" poster="/video/{esc(v["poster"])}" aria-label="{esc(v["title"])}"><source src="/video/{esc(v["file"])}" type="video/mp4"><a href="/video/{esc(v["file"])}">Download the video</a></video>'
    return f'<lite-yt class="video" data-id="{esc(v["youtube_id"])}"><a href="https://www.youtube.com/watch?v={esc(v["youtube_id"])}" target="_blank" rel="noopener"><img src="https://i.ytimg.com/vi/{esc(v["youtube_id"])}/hqdefault.jpg" alt="" loading="lazy"><span class="play"></span></a></lite-yt>'


def video_ld(v):
    ld = {"@context": "https://schema.org", "@type": "VideoObject", "name": v["title"], "description": v["summary"],
          "uploadDate": v["date"], "author": {"@type": "Person", "name": ME}}
    if v.get("file"):
        ld["contentUrl"], ld["thumbnailUrl"] = BASE + "/video/" + v["file"], BASE + "/video/" + v["poster"]
    else:
        ld["embedUrl"] = "https://www.youtube.com/embed/" + v["youtube_id"]
        ld["thumbnailUrl"] = f"https://i.ytimg.com/vi/{v['youtube_id']}/hqdefault.jpg"
    if v.get("duration"):
        m, s = v["duration"].split(":")
        ld["duration"] = f"PT{int(m)}M{int(s)}S"
    return ld


def tool_card(t):
    status = '<span class="badge badge-soon">Coming soon</span>' if t["status"] != "live" else '<span class="badge badge-live">Live</span>'
    return f"""<a class="card tool-card reveal" href="/tools/{t["slug"]}/">
  <div class="cover-wrap">{cover_svg(t["cover"], t["accent"], t["title"])}</div>
  <div class="card-body">
    <div class="card-top">{status}<span class="muted small">{" · ".join(esc(x) for x in t["tech"])}</span></div>
    <h3>{esc(t["title"])}</h3>
    <p>{esc(t["one_liner"])}</p>
  </div>
</a>"""


def section(title, lead="", more=None, body="", id_=None, cls=""):
    more_html = f'<a class="more" href="{more[0]}">{esc(more[1])} {ICON_ARROW}</a>' if more else ""
    lead_html = f'<p class="lead">{lead}</p>' if lead else ""
    idattr = f' id="{id_}"' if id_ else ""
    return f"""<section class="sec {cls}"{idattr}><div class="wrap">
  <div class="sec-head"><div><h2>{title}</h2>{lead_html}</div>{more_html}</div>
  {body}
</div></section>"""


# --------------------------------------------------------------------------- pages

def build_home():
    portrait = ('<img class="portrait" src="/img/portrait.jpg" alt="Portrait of Heng Yi Teah" width="520" height="640">'
                if PORTRAIT else '<div class="portrait portrait-ph" role="img" aria-label="Portrait placeholder"><span>HT</span></div>')
    photo = site.get("hero_photo")
    if photo:
        visual = f"""<figure class="hero-photo"><img src="/img/{esc(photo['file'])}" alt="{esc(photo['alt'])}" width="{photo['width']}" height="{photo['height']}"><figcaption>{esc(photo['caption'])}</figcaption></figure>"""
    else:
        visual = f"""{portrait}
    <div class="float-chip chip-a"><span class="mono">{META['cites_all']}</span> citations</div>
    <div class="float-chip chip-b">{esc(site['location'])}</div>"""
    hero = f"""<section class="hero"><div class="wrap hero-grid{' has-photo' if photo else ''}">
  <div class="hero-text">
    <p class="eyebrow">{esc(site['role'])}</p>
    <h1>I check whether <em>green tech</em> is really green.</h1>
    <p class="hero-sub">{esc(site['hero_sub'])}</p>
    <div class="cta">
      <a class="btn" href="/work-with-me/">Work with me {ICON_ARROW}</a>
      <a class="btn btn-ghost" href="/students/">Join me as a student</a>
      <a class="btn btn-ghost" href="/tools/">Explore the tools</a>
    </div>
  </div>
  <div class="hero-visual">
    {visual}
  </div>
</div></section>"""

    stats = [(META["n_all"], "publications"), (META["n_lead"], "as lead author"), (META["cites_all"], "Crossref citations"),
             (META["h_all"], "h-index"), (f"{YEARS[0]}–{YEARS[-1]}", "years publishing"), (GEO_COUNT, "case-study geographies")]
    stat_html = "".join(f'<div class="stat"><div class="stat-n mono">{v}</div><div class="stat-l">{l}</div></div>' for v, l in stats)
    stats_sec = f'<section class="stats"><div class="wrap stat-grid">{stat_html}</div></section>'

    stages = "".join(
        f'<a class="card stage reveal" href="/methods/{sk}/"><div class="stage-n mono">0{i+1}</div><h3>{esc(t)}</h3><p>{esc(d)}</p></a>'
        for i, (k, t, d, sk) in enumerate(STAGES))
    stages_sec = section("Four moves, one question", "Every project runs the same arc: start from real data at the bench, zoom out to the system, ask who is affected, and land the result where a decision is made.",
                         body=f'<div class="grid4">{stages}</div>', more=("/about/", "More about how I work"))

    map_sec = section("Which methods, for which questions",
                      f"{len(CORE)} core papers, {len(SKILLS)} methods, {len(THEMES)} themes. Darker means more papers. Click a cell to see them, a row for the method, a column for the theme.",
                      body=f'<div class="reveal">{heatmap()}</div>', id_="map", more=("/papers/", "All papers"))

    tools_sec = section("Tools", "Apps that let you run the analysis behind a paper yourself. Python and Streamlit, open where possible.",
                        body='<div class="grid3">' + "".join(tool_card(t) for t in TOOLS[:3]) + "</div>", more=("/tools/", "All tools"))

    hl = []
    for h in META["highlights"]:
        p = PUB_BY_ID[h["id"]]
        hl.append(f"""<a class="card hl reveal" href="{p['url']}" style="--c:{THEMES.get(p['theme'],{}).get('col','#0f7a5c')}">
  <div class="hl-top"><span class="ico-box" style="--c:{THEMES.get(p['theme'],{}).get('col','#8f9aa6')}">{icon_svg(p.get('icon', 'flask'))}</span><div class="hl-big">{esc(h['big'])}</div></div>
  <p class="hl-why">{esc(h['why'])}</p>
  <div class="hl-src">{esc(p['journal'])} · {p['year']}</div>
</a>""")
    hl_sec = section("Selected results", "Six papers that show the range, from cell chemistry to social metrics.",
                     body=f'<div class="grid3">{"".join(hl)}</div>', more=("/papers/", f"All {META['n_all']} papers"))

    w_items = "".join(
        f'<li><a href="{esc(w["url"]) if w.get("url") else "/writing/"}"><span class="muted small">{esc(SERIES["name_zh"])} · {w["date"][:4]}</span><br><span class="zh">{esc(w["title_zh"])}</span><br><span class="muted small">{esc(w["title"])}</span></a></li>'
        for w in WRITING[:3])
    v_items = "".join(
        f'<li><a href="/videos/"><span class="muted small">{v["date"][:4]}</span><br>{esc(v["title"])}</a></li>' for v in LIVE_VIDEOS[:3])
    v_card = f'<div class="card card-pad reveal"><h3>Videos</h3><ul class="plain">{v_items}</ul><a class="more" href="/videos/">All videos {ICON_ARROW}</a></div>' if LIVE_VIDEOS else ""
    wv_sec = section("Writing and video" if LIVE_VIDEOS else "Writing", f"A newspaper column in Sin Chew Daily, Malaysia,{' and short explainers,' if LIVE_VIDEOS else ''} for people who will never read the papers.", body=f"""
<div class="{'grid2' if LIVE_VIDEOS else ''}">
  <div class="card card-pad reveal"><h3>{esc(SERIES["name_zh"])} · {esc(SERIES["name"])}</h3><ul class="plain">{w_items}</ul><a class="more" href="/writing/">All writing {ICON_ARROW}</a></div>
  {v_card}
</div>""")

    offers = "".join(
        f'<div class="offer reveal"><div class="offer-n mono">0{i+1}</div><h3>{esc(o["title"])}</h3><p>{esc(o["text"])}</p><p class="small muted">For: {esc(o["for"])}</p></div>'
        for i, o in enumerate(site["offer"]))
    offer_sec = f"""<section class="sec sec-dark" id="offer"><div class="wrap">
  <div class="sec-head"><div><h2>What I can do for you</h2><p class="lead">Three kinds of work I take on, for companies, agencies and research groups.</p></div></div>
  <div class="grid3">{offers}</div>
  <div class="cta"><a class="btn btn-light" href="/work-with-me/">How an engagement runs {ICON_ARROW}</a><a class="btn btn-ghost-light" href="mailto:{esc(EMAIL)}">Email me</a></div>
</div></section>"""

    jsonld = [{
        "@context": "https://schema.org", "@type": "Person", "name": ME, "alternateName": site["alternate_names"], "email": "mailto:" + EMAIL, "url": BASE,
        "jobTitle": "Sustainability scientist and life cycle systems analyst",
        "affiliation": [{"@type": "Organization", "name": a["name"], "url": a["url"]} for a in site["affiliations"]],
        "knowsAbout": site["keywords"], "sameAs": [u for u in site["links"].values() if u],
    }, {"@context": "https://schema.org", "@type": "WebSite", "name": ME, "url": BASE}]
    body = hero + stats_sec + stages_sec + map_sec + tools_sec + hl_sec + wv_sec + offer_sec
    desc = f"{ME}: sustainability scientist and consultant applying life cycle assessment, social LCA, techno-economic analysis and AI-assisted tools to emerging technologies. {site['tagline']}"
    write("index.html", shell(ME, body, desc, "/", jsonld=jsonld, cls="home"))
    SITEMAP.append("/")


def build_papers():
    theme_f = "".join(f'<button class="chip" data-f="theme" data-v="{k}" style="--c:{t["col"]}"><span class="dot"></span>{esc(t["name"])}</button>' for k, t in THEMES.items())
    skill_f = "".join(f'<button class="chip chip-sk" data-f="skill" data-v="{k}" style="--c:{s["col"]}" title="{esc(s["name"])}">{esc(s["abbr"])}</button>' for k, s in SKILLS.items())
    rows = "".join(paper_row(p) for p in CORE)
    liu = "".join(paper_row(p, show_hook=False) for p in LIU)
    body = f"""<section class="sec"><div class="wrap">
  <div class="page-head"><h1>Papers</h1><p class="lead">{META['n_all']} works since {YEARS[0]}: {len(CORE)} in my core systems-analysis portfolio and {len(LIU)} supporting collaborations in soil chemistry. They include {sum(p.get("note") == "Book chapter" for p in PUBS)} book chapters. Citation counts are from Crossref ({META['cites_date']}) and usually run lower than Google Scholar.</p></div>
  <div class="filters" id="filters">
    <div class="f-row"><span class="f-lab">Theme</span>{theme_f}</div>
    <div class="f-row"><span class="f-lab">Method</span>{skill_f}</div>
    <div class="f-row"><span class="f-lab">Role</span><button class="chip" data-f="role" data-v="lead">Lead author</button><button class="chip" data-f="role" data-v="first">First author</button>
      <button class="chip chip-clear" id="f-clear" hidden>Clear ×</button><span class="f-count muted small" id="f-count"></span></div>
  </div>
  <ol class="pubs" id="pubs">{rows}</ol>
  <h2 class="h-sub">Collaborations with Prof. Yu-Ting Liu's group</h2>
  <p class="lead">Environmental soil chemistry and remediation at National Chung Hsing University, Taiwan. The group designs sorbents and minerals for Cr(VI), phosphate, Pb, As and Tl and probes their mechanisms with synchrotron X-ray spectroscopy. My role in these was supporting, so they sit apart from the core portfolio and are not counted in its method and theme numbers.</p>
  <ol class="pubs pubs-liu">{liu}</ol>
</div></section>"""
    emit("/papers/", "Papers", body, f"All {META['n_all']} publications by {ME} on life cycle assessment, prospective LCA, social LCA, techno-economic analysis and system dynamics, filterable by theme and method.")

    for p in PUBS:
        themes = [p["theme"]] + p.get("theme2", [])
        chips = "".join(theme_chip(t) for t in themes if t in THEMES) + "".join(skill_chip(k) for k in p["skills"])
        credit = f'<p class="small muted">Contribution: {esc(", ".join(p["credit"]))}.</p>' if p.get("credit") else ""
        note = f'<p class="small muted">{esc(p["note"])}</p>' if p.get("note") else ""
        notes = ""
        if p.get("wiki"):
            notes = f"""<section class="notes"><h2>Notes</h2><p class="small muted">Compiled from the full text for my <a href="/wiki/">research wiki</a>. Page numbers refer to the PDF; check key numbers against the paper before quoting.</p>{wiki_body(p['wiki'])}</section>"""
        tool = TOOL_BY_PAPER.get(p["slug"])
        toolbox = f'<a class="card card-pad tool-link" href="/tools/{tool["slug"]}/"><span class="badge badge-tool">Tool</span><h3>{esc(tool["title"])}</h3><p>{esc(tool["one_liner"])}</p></a>' if tool else ""
        vid = VIDEO_BY_PAPER.get(p["slug"])
        video = f'<section id="video"><h2>Watch: the idea in {esc(vid.get("duration", "a few"))} minutes</h2><div class="video-frame">{video_player(vid)}</div><p class="small muted">{esc(vid["summary"])}</p></section>' if vid else ""
        related = [q for q in CORE if q is not p and q["theme"] == p["theme"]][:3]
        rel = ("<h2>Related papers</h2><ol class=\"pubs\">" + "".join(paper_row(q, show_hook=False) for q in related) + "</ol>") if related and p["group"] == "core" else ""
        hook = f'<p class="lead">{esc(p["hook"])}</p>' if p.get("hook") else ""
        venue = f'<em>{esc(p["journal"])}</em>'
        doi_html = f' · <a href="https://doi.org/{esc(p["doi"])}" target="_blank" rel="noopener">doi:{esc(p["doi"])}</a>' if p.get("doi") else ""
        if p.get("link"):
            doi_html += f' · <a href="{esc(p["link"])}" target="_blank" rel="noopener">Full text</a>'
        if p.get("vol"):
            venue += f' {esc(p["vol"])}'
        if p.get("page"):
            venue += f', {esc(p["page"])}'
        body = f"""<article class="sec"><div class="wrap narrow">
  <p class="crumbs"><a href="/papers/">Papers</a> / {p['year']}</p>
  <span class="ico-box ico-lg" style="--c:{THEMES.get(p['theme'], {}).get('col', '#8f9aa6')}">{icon_svg(p.get('icon', 'flask'))}</span>
  <h1 class="paper-h1">{esc(p['title'])}</h1>
  {hook}
  <div class="paper-meta">
    <p>{fmt_authors(p)}</p>
    <p>{venue} ({p['year']}){doi_html}{" · " + str(p['cites']) + (" citations" if p['cites'] != 1 else " citation") if p.get('cites') else ""}</p>
    <p>{role_badges(p)} {chips}</p>
    {credit}{note}
  </div>
  {toolbox}
  {video}
  {notes}
  {rel}
</div></article>"""
        ld = {"@context": "https://schema.org", "@type": "ScholarlyArticle", "headline": p["title"],
              "author": [{"@type": "Person", "name": a} for a in p["authors"]],
              "datePublished": str(p["year"]), "isPartOf": {"@type": "Periodical", "name": p["journal"]},
              "url": BASE + p["url"]}
        if p.get("note") == "Book chapter":
            ld["@type"], ld["isPartOf"] = "Chapter", {"@type": "Book", "name": p["journal"]}
        if p.get("doi"):
            ld["identifier"] = "https://doi.org/" + p["doi"]
        if p.get("hook"):
            ld["abstract"] = p["hook"]
        emit(p["url"], p["title"], body, p.get("hook") or f"{p['title']} ({p['journal']}, {p['year']}).", jsonld=ld)


def build_methods_themes():
    cards = "".join(
        f'<a class="card card-pad reveal" href="/methods/{k}/" style="--c:{s["col"]}"><div class="card-top"><span class="chip chip-sk" style="--c:{s["col"]}">{esc(s["abbr"])}</span><span class="mono muted">{s["count"]} papers</span></div><h3>{esc(s["name"])}</h3><p>{esc(s["d"])}</p></a>'
        for k, s in SKILLS.items())
    body = f'<section class="sec"><div class="wrap"><div class="page-head"><h1>Methods</h1><p class="lead">The systems-analysis toolbox, with the number of core papers that use each approach.</p></div><div class="grid3">{cards}</div><h2 class="h-sub">Methods × themes</h2>{heatmap()}</div></section>'
    emit("/methods/", "Methods", body, f"Life cycle assessment, prospective LCA, social LCA, LCSA, techno-economic analysis, material flow analysis and system dynamics: the methods {ME} uses, with papers for each.")

    for k, s in SKILLS.items():
        papers = [p for p in CORE if k in p["skills"]]
        wk = SKILL_WIKI.get(k)
        summ = wiki_summary(wk)
        more = f'<p><a class="more" href="/wiki/{wk}/">Full wiki page: {esc(WIKI[wk]["t"])} {ICON_ARROW}</a></p>' if wk else ""
        body = f"""<section class="sec"><div class="wrap narrow">
  <p class="crumbs"><a href="/methods/">Methods</a></p>
  <h1><span class="chip chip-sk chip-lg" style="--c:{s['col']}">{esc(s['abbr'])}</span> {esc(s['name'])}</h1>
  <p class="lead">{esc(s['d'])}</p>
  {summ}{more}
  <h2>{len(papers)} papers</h2>
  <ol class="pubs">{"".join(paper_row(p) for p in papers)}</ol>
</div></section>"""
        emit(f"/methods/{k}/", s["name"], body, f"{s['name']}: {s['d']} Papers by {ME} using this method.")

    cards = "".join(
        f'<a class="card card-pad reveal" href="/themes/{k}/" style="--c:{t["col"]}"><div class="card-top"><span class="chip"><span class="dot" style="--c:{t["col"]}"></span>{esc(t["name"])}</span><span class="mono muted">{t["count"]} papers</span></div><p>{esc(t["blurb"])}</p></a>'
        for k, t in THEMES.items())
    body = f'<section class="sec"><div class="wrap"><div class="page-head"><h1>Themes</h1><p class="lead">Six thematic clusters across {YEARS[0]}–{YEARS[-1]}.</p></div><div class="grid3">{cards}</div></div></section>'
    emit("/themes/", "Themes", body, f"Research themes of {ME}: batteries and critical materials, nanomaterials, palm oil and the bio-based economy, renewable energy, circular economy, land and ecosystems.")

    for k, t in THEMES.items():
        papers = [p for p in CORE if p["theme"] == k or k in p.get("theme2", [])]
        wk = THEME_WIKI.get(k)
        summ = wiki_summary(wk)
        more = f'<p><a class="more" href="/wiki/{wk}/">Full wiki page: {esc(WIKI[wk]["t"])} {ICON_ARROW}</a></p>' if wk else ""
        body = f"""<section class="sec"><div class="wrap narrow">
  <p class="crumbs"><a href="/themes/">Themes</a></p>
  <h1><span class="dot dot-lg" style="--c:{t['col']}"></span> {esc(t['name'])}</h1>
  <p class="lead">{esc(t['blurb'])}</p>
  {summ}{more}
  <h2>{len(papers)} papers</h2>
  <ol class="pubs">{"".join(paper_row(p) for p in papers)}</ol>
</div></section>"""
        emit(f"/themes/{k}/", t["name"], body, f"{t['name']}: {t['blurb']} Papers by {ME} on this theme.")


def build_tools():
    cards = "".join(tool_card(t) for t in TOOLS)
    body = f"""<section class="sec"><div class="wrap">
  <div class="page-head"><h1>Tools</h1><p class="lead">Interactive apps that let you run the analysis behind a paper yourself. Built in Python, usually as Streamlit apps; each one opens in a new tab and may take a few seconds to wake up.</p></div>
  <div class="grid3">{cards}</div>
</div></section>"""
    emit("/tools/", "Tools", body, f"Interactive Streamlit and Python tools by {ME} for prospective LCA scale-up, social hotspot analysis and life cycle allocation.")
    for t in TOOLS:
        live = t["status"] == "live" and t.get("launch_url")
        launch = (f'<a class="btn" href="{esc(t["launch_url"])}" target="_blank" rel="noopener">Launch app {ICON_ARROW}</a>' if live
                  else '<span class="btn btn-disabled" aria-disabled="true">Coming soon</span>')
        repo = f' <a class="btn btn-ghost" href="{esc(t["repo_url"])}" target="_blank" rel="noopener">Source code</a>' if t.get("repo_url") else ""
        paper = ""
        if t.get("paper"):
            p = next((q for q in PUBS if q["slug"] == t["paper"]), None)
            if p:
                paper = f'<h2>The paper behind it</h2><ol class="pubs">{paper_row(p)}</ol>'
        body = f"""<article class="sec"><div class="wrap narrow">
  <p class="crumbs"><a href="/tools/">Tools</a></p>
  <div class="cover-wrap cover-hero">{cover_svg(t['cover'], t['accent'], t['title'])}</div>
  <h1>{esc(t['title'])}</h1>
  <p class="lead">{esc(t['one_liner'])}</p>
  <div class="cta">{launch}{repo}</div>
  <p>{esc(t['description'])}</p>
  <p class="small muted">Built with {esc(", ".join(t['tech']))}.</p>
  {paper}
</div></article>"""
        ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": t["title"], "description": t["one_liner"],
              "applicationCategory": "ScienceApplication", "author": {"@type": "Person", "name": ME}, "url": BASE + f"/tools/{t['slug']}/"}
        emit(f"/tools/{t['slug']}/", t["title"], body, t["one_liner"] + " " + t["description"][:140], jsonld=ld)


def build_writing_videos():
    items = []
    for w in sorted(WRITING, key=lambda w: w["date"], reverse=True):
        zh = f'<a href="{esc(w["url"])}" target="_blank" rel="noopener">{esc(w["title_zh"])}</a>' if w.get("url") else esc(w["title_zh"])
        co = f' · with {esc(w["coauthor"])}' if w.get("coauthor") else ""
        items.append(f'<li class="wr reveal"><div class="mono muted small">{w["date"]}</div><div><h3 class="zh">{zh}</h3><p class="wr-en">{esc(w["title"])}<span class="muted small">{co}</span></p><p>{esc(w["summary"])}</p></div></li>')
    body = f"""<section class="sec"><div class="wrap narrow">
  <div class="page-head"><h1><span class="zh">{esc(SERIES['name_zh'])}</span> <span class="muted">·</span> {esc(SERIES['name'])}</h1>
  <p class="lead">{esc(SERIES['intro'])}</p>
  <p class="small muted">{len(WRITING)} columns in <a href="{esc(SERIES['outlet_url'])}" target="_blank" rel="noopener">{esc(SERIES['outlet'])}</a> since {SERIES['since'][:4]}.</p></div>
  <ul class="wr-list">{"".join(items)}</ul>
</div></section>"""
    emit("/writing/", "Writing", body, f"{SERIES['name_zh']}: {ME}'s column in Sin Chew Daily, Malaysia, on electric cars, solar power, carbon tax, carbon credits, haze and the energy transition, explained for general readers.")

    if not LIVE_VIDEOS:
        return
    vids = []
    for v in LIVE_VIDEOS:
        length = f' · {esc(v["duration"])}' if v.get("duration") else ""
        src = next((q for q in PUBS if q["slug"] == v.get("paper")), None)
        link = f'<p><a class="more" href="{src["url"]}">Read about the paper {ICON_ARROW}</a></p>' if src else ""
        vids.append(f'<div class="card">{video_player(v)}<div class="card-body"><div class="mono muted small">{v["date"]}{length}</div><h3>{esc(v["title"])}</h3><p>{esc(v["summary"])}</p>{link}</div></div>')
    ch = f'<a class="btn" href="{esc(VIDEOS["channel_url"])}" target="_blank" rel="noopener">Visit the channel {ICON_ARROW}</a>' if VIDEOS.get("channel_url") else ""
    body = f"""<section class="sec"><div class="wrap">
  <div class="page-head"><h1>Videos</h1><p class="lead">{esc(VIDEOS['intro'])}</p>{ch}</div>
  <div class="{"grid3" if len(vids) > 1 else "video-one"}">{"".join(vids)}</div>
</div></section>"""
    emit("/videos/", "Videos", body, f"Video explainers by {ME} on life cycle assessment, prospective LCA and the tools behind the research.", jsonld=[video_ld(v) for v in LIVE_VIDEOS])


def build_pages():
    for f in sorted((ROOT / "content/pages").glob("*.md")):
        meta, text = front_matter(f.read_text(encoding="utf-8"))
        url = f"/{f.stem}/"
        body = f'<article class="sec"><div class="wrap narrow prose">{md(text)}</div></article>'
        emit(url, meta.get("title", f.stem.title()), body, meta.get("description", ""))


def build_wiki():
    groups = {}
    for k, v in WIKI.items():
        if k in WIKI_EXCLUDE:
            continue
        groups.setdefault(v["g"], []).append(k)
    order = ["Start", "Syntheses", "Themes", "Methods & concepts", "Entities", "People", "Sources"]
    gkeys = [g for g in order if g in groups] + [g for g in groups if g not in order]

    def side(cur=None):
        parts = ['<nav class="wiki-side" id="wiki-side"><input id="wiki-q" type="search" placeholder="Search pages…" aria-label="Search wiki pages">']
        for g in gkeys:
            keys = sorted(groups[g], key=lambda k: WIKI[k]["t"].lower()) if g != "Sources" else sorted(groups[g])
            links = "".join(
                f'<a href="{wiki_href(k)}" {"aria-current=page" if k == cur else ""} data-t="{esc(WIKI[k]["t"].lower())}">{esc(WIKI[k]["t"])}</a>'
                for k in keys)
            parts.append(f'<details {"open" if cur and cur in groups[g] else ""}><summary>{esc(g)} <span class="mono muted">{len(keys)}</span></summary>{links}</details>')
        parts.append("</nav>")
        return "".join(parts)

    def gloss(k):
        m = re.search(r"<blockquote>\s*<p>(.*?)</p>", WIKI[k]["h"], flags=re.S)
        return strip_tags(m.group(1)) if m else ""

    idx = []
    for g in gkeys:
        keys = sorted(groups[g], key=lambda k: WIKI[k]["t"].lower()) if g != "Sources" else sorted(groups[g])
        lis = "".join(f'<li><a href="{wiki_href(k)}">{esc(WIKI[k]["t"])}</a>{(" — " + esc(gloss(k)[:160])) if gloss(k) else ""}</li>' for k in keys)
        idx.append(f'<h2 id="{slugify(g)}">{esc(g)}</h2><ul>{lis}</ul>')
    body = f"""<section class="sec wiki"><div class="wrap wiki-grid">
  {side()}
  <div class="wiki-main prose">
    <h1>Research wiki</h1>
    <p class="lead">A linked set of notes on my papers, the methods and concepts behind them, and the materials, places and institutions involved. It is compiled from the full text of the papers with an LLM assistant, then read and corrected by me; treat it as a map, and check numbers against the papers before quoting. It covers {len(groups.get("Sources", []))} of my core papers; newer additions are on the <a href="/papers/">papers page</a> only.</p>
    {"".join(idx)}
  </div>
</div></section>"""
    emit("/wiki/", "Research wiki", body, f"Research wiki of {ME}: linked notes on life cycle assessment methods, social LCA, prospective LCA, battery and biomass themes, and the papers behind them.", cls="has-wiki")

    for g in gkeys:
        for k in groups[g]:
            if k in PUB_BY_WIKI:
                continue  # sources are served as paper pages
            v = WIKI[k]
            body = f"""<section class="sec wiki"><div class="wrap wiki-grid">
  {side(k)}
  <article class="wiki-main prose">
    <p class="crumbs"><a href="/wiki/">Wiki</a> / {esc(g)}</p>
    <h1>{esc(v['t'])}</h1>
    {wiki_body(k)}
  </article>
</div></section>"""
            d = gloss(k) or f"{v['t']}: a page from the research wiki of {ME}."
            emit(f"/wiki/{k}/", v["t"], body, d[:300], cls="has-wiki")


def build_icons():
    used = {}
    for p in PUBS:
        used.setdefault(p.get("icon"), []).append(p)
    tiles = "".join(
        f'<div class="ico-tile"><span class="ico-box ico-md">{icon_svg(k)}</span><div class="mono small">{k}</div><div class="muted small">{len(used.get(k, []))} paper{"s" if len(used.get(k, [])) != 1 else ""}</div></div>'
        for k in ICONS)
    body = f'<section class="sec"><div class="wrap"><div class="page-head"><h1>Icon library</h1><p class="lead">{len(ICONS)} flat icons used on paper rows, paper pages and highlight cards. Maintained in <code>icons.py</code>; each paper picks one by name in <code>data/publications.json</code>.</p></div><div class="ico-grid">{tiles}</div></div></section>'
    write(page_path("/icons/"), shell("Icon library", body, "Icon library for the site.", "/icons/", noindex=True))


def build_misc():
    body = '<section class="sec"><div class="wrap narrow"><h1>Page not found</h1><p class="lead">That page does not exist. Try the <a href="/">home page</a>, the <a href="/papers/">papers</a> or the <a href="/wiki/">wiki</a>.</p></div></section>'
    write("404.html", shell("Not found", body, "Page not found", "/404.html", noindex=True))
    urls = "".join(f"<url><loc>{esc(BASE + u)}</loc><lastmod>{TODAY}</lastmod></url>" for u in SITEMAP)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    write("favicon.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0f7a5c"/><path d="M18 22h28M32 22v24" stroke="#fff" stroke-width="7" stroke-linecap="round"/></svg>')
    write(".nojekyll", "")
    if site.get("cname"):
        write("CNAME", site["cname"] + "\n")


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for sub in ("css", "js", "img", "video"):
        src = ROOT / "static" / sub
        if src.exists():
            shutil.copytree(src, DIST / sub)
    build_home()
    build_papers()
    build_methods_themes()
    build_tools()
    build_writing_videos()
    build_pages()
    build_wiki()
    build_icons()
    build_misc()
    print(f"built {len(SITEMAP)} pages into {DIST}")


if __name__ == "__main__":
    main()
