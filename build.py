#!/usr/bin/env python3
"""Static site generator for The Abroad Mentor. `python newsite/build.py` is idempotent.

Reads site.json + templates/ + src/pages/*.{html,json} + assets/, writes dist/.

  python build.py                         normal build -> dist/
  python build.py --site other.json --out /tmp/x   build with another site.json (e.g. dummy phone numbers)
  python build.py --no-og                 never call node; use cached OG images only
  SITE_JSON=other.json python build.py    same as --site

Pipeline: tokens ({{BRAND}}, {{PHONE}} ...) and conditional blocks ({{#PHONE}}..{{/PHONE}} shown only when set,
{{^PHONE}}..{{/PHONE}} only when empty) -> pages -> contact-link clean-up (no empty tel:/mailto:/wa.me links) ->
fingerprinted assets (css/js/fonts/img) -> per-page Open Graph images (scripts/og.js, cached by content hash in
og-cache/) -> sitemap, robots, llms.txt, llms-full.txt, manifest, _headers, _redirects.
"""
import argparse
import datetime
import hashlib
import html as H
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path

from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
PAGES = HERE / "src" / "pages"
TPL = HERE / "templates"
ASSETS = HERE / "assets"
OG_CACHE = HERE / "og-cache"
OG_VER = "3"

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--site", default=os.environ.get("SITE_JSON", str(HERE / "site.json")))
ap.add_argument("--out", default=str(HERE / "dist"))
ap.add_argument("--no-og", action="store_true")
ARGS = ap.parse_args()
DIST = Path(ARGS.out).resolve()
SITE_PATH = Path(ARGS.site).resolve()
DEFAULT_SITE = SITE_PATH == (HERE / "site.json").resolve()
S = json.loads(SITE_PATH.read_text(encoding="utf8"))
TODAY = datetime.date.today().isoformat()


# ---------------------------------------------------------------- tokens
def digits(s):
    return re.sub(r"\D", "", s or "")


def derive_tokens(S):
    t = {
        "BRAND": S["brand"], "BRAND_SHORT": S.get("brand_short", S["brand"]),
        "DOMAIN": S["domain"].rstrip("/"), "EMAIL": S.get("email", ""), "PHONE": S.get("phone", ""),
        "WHATSAPP": digits(S.get("whatsapp", "")), "INSTAGRAM": S["instagram"], "FOUNDER": S["founder"],
        "FOUNDER_TITLE": S.get("founder_title", "Founder"), "CITY": S["city"], "REGION": S["region"],
        "YEAR": str(datetime.date.today().year),
        "COACHING_PRICE": S.get("coaching_price") or "fee on request",
        "FORM_ENDPOINT": S.get("form_endpoint", ""), "TAGLINE": S.get("tagline", ""),
        "THEME_COLOR": S.get("theme_color", "#0e5a63"),
    }
    t["BRAND_URL"] = urllib.parse.quote(t["BRAND"], safe="{}")
    t["DOMAIN_HOST"] = re.sub(r"^https?://", "", t["DOMAIN"])
    pd = digits(t["PHONE"])
    t["PHONE_TEL"] = ("+" + pd if len(pd) >= 10 else "")
    t["WHATSAPP_URL"] = ("https://wa.me/" + t["WHATSAPP"]) if t["WHATSAPP"] else ""
    t["IG_HANDLE"] = t["INSTAGRAM"].rstrip("/").rsplit("/", 1)[-1]
    t["IG_DM"] = "https://ig.me/m/" + t["IG_HANDLE"]
    # best contact link: WhatsApp if set, else Instagram DM
    t["CONTACT_URL"] = t["WHATSAPP_URL"] or t["IG_DM"]
    t["FOUNDER_INITIALS"] = "".join(w[0] for w in t["FOUNDER"].split()[:2]).upper()
    return t


T = derive_tokens(S)
TOKEN_RE = re.compile(r"\{\{([A-Z_]+)\}\}")
SECTION_RE = re.compile(r"\{\{([#^])([A-Z_]+)\}\}(.*?)\{\{/\2\}\}", re.S)


def sections(text):
    """{{#KEY}}..{{/KEY}} kept when KEY has a value, {{^KEY}}..{{/KEY}} kept when it is empty."""
    prev = None
    while prev != text:
        prev = text
        text = SECTION_RE.sub(lambda m: m.group(3) if (m.group(1) == "#") == bool(T.get(m.group(2))) else "", text)
    return text


def tok(text, js=False):
    text = sections(text)

    def rep(m):
        k = m.group(1)
        if k not in T:
            return m.group(0)
        v = T[k]
        if js:
            v = v.replace("\\", "\\\\").replace("'", "\\'").replace('"', '\\"')
        return v
    return TOKEN_RE.sub(rep, text)


A_RE = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.S)


def fix_contacts(html):
    """No empty tel:/mailto:/wa.me links. Without a WhatsApp number, WhatsApp buttons become Instagram DM buttons."""
    def rep(m):
        attrs, inner = m.group(1), m.group(2)
        hm = re.search(r'href="([^"]*)"', attrs)
        if not hm:
            return m.group(0)
        href = hm.group(1)
        if href in ("tel:", "mailto:") or (href.startswith("tel:") and not digits(href)):
            return ""
        if re.match(r"https://wa\.me/(\?|$)", href):
            attrs = attrs.replace(hm.group(0), f'href="{T["IG_DM"]}"').replace("btn--wa", "btn--ig")
            attrs = re.sub(r'\starget="[^"]*"', "", attrs)
            inner = inner.replace("#i-wa", "#i-ig").replace("on WhatsApp", "on Instagram").replace("WhatsApp us", "Message us on Instagram").replace("WhatsApp", "Instagram")
            return f"<a{attrs}>{inner}</a>"
        return m.group(0)
    html = A_RE.sub(rep, html)
    html = re.sub(r"<li>\s*</li>", "", html)
    return html


def esc(s):
    return H.escape(s, quote=True)


def plain(html):
    return re.sub(r"\s+", " ", BeautifulSoup(html, "html.parser").get_text(" ", strip=True)).strip()


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "section"


def render(tpl, ctx):
    return re.sub(r"\[\[(\w+)\]\]", lambda m: str(ctx.get(m.group(1), "")), tpl)


def tpl(name):
    return (TPL / name).read_text(encoding="utf8")


def short(s, n):
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) <= n:
        return s
    return s[:n - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def hash8(b):
    return hashlib.sha256(b).hexdigest()[:10]


def fmt_date(iso):
    try:
        return datetime.date.fromisoformat(iso).strftime("%-d %b %Y")
    except Exception:
        return iso


# ---------------------------------------------------------------- data
pages = {}
for jp in sorted(PAGES.glob("*.json")):
    d = json.loads(jp.read_text(encoding="utf8"))
    hp = jp.with_suffix(".html")
    d["_body"] = hp.read_text(encoding="utf8") if hp.exists() else ""
    d.setdefault("slug", jp.stem)
    pages[d["slug"]] = d

HUB_ORDER = ["usa", "uk", "canada", "australia", "germany", "ireland", "france", "netherlands", "dubai"]
HUB_BLURB = {
    "usa": "F-1 visa, OPT and STEM master's costs",
    "uk": "1-year master's, CAS and the Graduate Route",
    "canada": "Study permit, PAL and PGWP rules",
    "australia": "Subclass 500, Genuine Student and costs",
    "germany": "Public universities, APS and blocked account",
    "ireland": "Stamp 1G, ILEP courses and living funds",
    "france": "Campus France, fees and visa steps",
    "netherlands": "English-taught masters, costs and permits",
    "dubai": "UAE campuses, fees in rupees, visas",
}
HUB_NAME = {"usa": "USA", "uk": "UK", "canada": "Canada", "australia": "Australia", "germany": "Germany",
            "ireland": "Ireland", "france": "France", "netherlands": "Netherlands", "dubai": "Dubai (UAE)"}
HUB_LONG = {"usa": "the USA", "uk": "the UK", "netherlands": "the Netherlands", "dubai": "Dubai"}
COUNTRY_TOKENS = {
    "usa": {"usa", "us", "f1", "american"}, "uk": {"uk", "british"}, "canada": {"canada"},
    "australia": {"australia", "485"}, "germany": {"germany", "daad", "aps", "studienkolleg"},
    "ireland": {"ireland", "cork", "limerick"}, "france": {"france"}, "netherlands": {"netherlands", "dutch"},
    "dubai": {"dubai", "uae"},
}
TOOLS = [
    ("eligibility", "Check my options", "Four quick questions, then the guides that fit you", "compass"),
    ("cgpa-to-gpa-converter", "CGPA to GPA converter", "Your 10-point CGPA on the US 4.0 scale", "gauge"),
    ("ielts-band-score-calculator", "IELTS band calculator", "Overall band from your four section scores", "calc"),
    ("education-loan-emi-calculator", "Education loan EMI", "EMI, moratorium and total interest in rupees", "rupee"),
]
APP_SCRIPTS = {  # page script -> (WebApplication name, category)
    "gpa-tool.js": ("CGPA to GPA converter", "EducationalApplication"),
    "band-calc.js": ("IELTS band score calculator", "EducationalApplication"),
    "emi-tool.js": ("Education loan EMI calculator", "FinanceApplication"),
    "first-year-cost.js": ("First-year cost calculator", "FinanceApplication"),
    "ielts-fee-calc.js": ("IELTS fee and coaching cost calculator", "FinanceApplication"),
    "telangana-check.js": ("Telangana overseas scholarship eligibility checker", "EducationalApplication"),
    "eligibility.js": ("Study abroad options checker", "EducationalApplication"),
}
ICONS = {
    "compass": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/></svg>',
    "gauge": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 18a8 8 0 1 1 16 0"/><path d="m12 18 4-6"/></svg>',
    "calc": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="5" y="3" width="14" height="18" rx="2.5"/><path d="M8.5 7.5h7M9 12h.01M12 12h.01M15 12h.01M9 16h.01M12 16h.01M15 16h.01"/></svg>',
    "rupee": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 4h10M7 8.5h10M10.5 4c3.5 0 5 2 5 4.5S13.5 13 10 13H7l7.5 7"/></svg>',
    "calendar": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="4" y="5" width="16" height="15" rx="2.5"/><path d="M8 3v4M16 3v4M4 10h16M9 14.5l2 2 4-4"/></svg>',
    "scale": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v16M7 20h10M5 8h14M5 8l-2.5 6a3 3 0 0 0 5 0zM19 8l-2.5 6a3 3 0 0 0 5 0z"/></svg>',
    "eye": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M12 3 5 6v5c0 4.5 3 8 7 10 4-2 7-5.5 7-10V6z"/><path d="m9 12 2 2 4-4" stroke-linecap="round"/></svg>',
    "chat": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M4 5h16v11H9l-5 4z"/><path d="M8 9.5h8M8 12.5h5" stroke-linecap="round"/></svg>',
}

CATS = [
    ("Visas and interviews", re.compile(r"visa|vfs|consulate|f1|aps-|interview|psw|graduate|485")),
    ("Costs and budgets", re.compile(r"cost|cheap|fees|fee-|expensive|statistics|fact-sheet|financial|living|budget")),
    ("English tests and coaching", re.compile(r"ielts|pte|duolingo|gre|toefl|coaching")),
    ("Scholarships and loans", re.compile(r"scholarship|loan|daad|vidya|emi")),
    ("MBA and masters", re.compile(r"mba|^ms-|masters|msc|finance|data-science")),
    ("Planning and choosing", re.compile(r".*")),
]
CAT_SHORT = {"Costs and budgets": "Costs", "Visas and interviews": "Visas", "English tests and coaching": "English tests",
             "Scholarships and loans": "Funding", "MBA and masters": "Courses", "Planning and choosing": "Planning"}


def is_guide(p):
    return p.get("type") in ("guide", "tool", "scholarship", "hub")


def category(slug):
    p = pages.get(slug, {})
    if p.get("type") == "hub":
        return "Country guide"
    if p.get("type") == "tool":
        return "Free tool"
    for name, rx in CATS:
        if rx.search(slug):
            return name
    return "Guide"


def countries_of(slug):
    p = pages.get(slug, {})
    toks = set(slug.split("-"))
    out = [c for c in HUB_ORDER if toks & COUNTRY_TOKENS[c]]
    pc = (p.get("country") or "").lower()
    for c in HUB_ORDER:
        if pc and (pc == c or pc == HUB_NAME[c].lower()) and c not in out:
            out.append(c)
    return out


def url_for(slug):
    return "/" if slug == "index" else "/" + slug + ".html"


def canonical(slug):
    return T["DOMAIN"] + url_for(slug)


def card_title(p):
    t = plain(tok(p.get("h1") or p["title"]))
    return t if len(t) < 78 else plain(tok(p["title"]))


def card_desc(p, n=110):
    return short(plain(tok(p.get("description") or p.get("intro", ""))), n)


# ---------------------------------------------------------------- assets (fingerprinted)
AMAP = {}  # logical path under assets/ -> public URL


def minify_css(css):
    parts = re.split(r'("(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\')', css)
    out = []
    for i, s in enumerate(parts):
        if i % 2:
            out.append(s); continue
        s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
        s = re.sub(r"\s+", " ", s)
        s = re.sub(r"\s*([{};,>])\s*", r"\1", s)
        s = re.sub(r":\s+", ":", s)
        s = s.replace(";}", "}")
        out.append(s)
    return "".join(out).strip()


def put_hashed(logical, data, ext=None):
    p = Path(logical)
    name = f"{p.stem}.{hash8(data)}{ext or p.suffix}"
    dest = DIST / "assets" / p.parent / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    AMAP[logical] = "/assets/" + str(p.parent / name)
    return AMAP[logical]


def tool_js(src):
    """Fill tokens in a tool script; without a WhatsApp number its WhatsApp buttons point to the Instagram DM."""
    if not T["WHATSAPP"]:
        src = src.replace("https://wa.me/{{WHATSAPP}}", T["IG_DM"]).replace("btn--wa", "btn--ig").replace("#i-wa", "#i-ig")
        src = src.replace("on WhatsApp", "on Instagram").replace("WhatsApp", "Instagram")
    return tok(src, js=True)


def build_assets():
    (DIST / "assets").mkdir(parents=True, exist_ok=True)
    for f in sorted((ASSETS / "fonts").glob("*.woff2")):
        put_hashed(f"fonts/{f.name}", f.read_bytes())
    for f in sorted((ASSETS / "fonts").glob("*.txt")):
        (DIST / "assets" / "fonts" / f.name).write_bytes(f.read_bytes())
    for f in sorted((ASSETS / "img").glob("*")):
        if f.is_file():
            put_hashed(f"img/{f.name}", f.read_bytes())
    # 300px variants of the country images for phone-sized cards (srcset)
    from PIL import Image
    import io
    for c in HUB_ORDER:
        src = ASSETS / "img" / f"{c}.webp"
        if src.exists():
            im = Image.open(src)
            if im.width > 340:
                im = im.convert("RGB").resize((300, round(im.height * 300 / im.width)), Image.LANCZOS)
                buf = io.BytesIO(); im.save(buf, "WEBP", quality=80, method=6)
                put_hashed(f"img/{c}-300.webp", buf.getvalue())
    css = (ASSETS / "css" / "site.css").read_text(encoding="utf8")
    css = re.sub(r"url\(\.\./fonts/([\w.-]+)\)", lambda m: f"url({AMAP['fonts/' + m.group(1)]})", css)
    put_hashed("css/site.css", minify_css(css).encode("utf8"))
    put_hashed("js/app.js", (ASSETS / "js" / "app.js").read_bytes())
    for f in sorted((ASSETS / "tools").glob("*.js")):
        put_hashed(f"tools/{f.name}", tool_js(f.read_text(encoding="utf8")).encode("utf8"))
    for sub in ("brand", "icons"):
        shutil.copytree(ASSETS / sub, DIST / "assets" / sub, dirs_exist_ok=True)
    titles = {slug: plain(tok(p["title"])) for slug, p in sorted(pages.items()) if p.get("type") != "redirect"}
    (DIST / "assets" / "tools" / "titles.json").write_text(json.dumps(titles, ensure_ascii=False, sort_keys=True), encoding="utf8")
    shutil.copy(ASSETS / "icons" / "favicon.ico", DIST / "favicon.ico")
    shutil.copy(ASSETS / "icons" / "favicon.svg", DIST / "favicon.svg")


def img_url(name):
    return AMAP.get("img/" + name, "/assets/img/" + name)


def founder_photo(size_cls=""):
    if "img/founder.webp" in AMAP:
        return f'<img src="{AMAP["img/founder.webp"]}" alt="{esc(T["FOUNDER"])}" width="240" height="240" loading="lazy" decoding="async">'
    return f'<span aria-hidden="true">{T["FOUNDER_INITIALS"]}</span>'


def mono():
    if "img/founder.webp" in AMAP:
        return f'<span class="mono"><img src="{AMAP["img/founder.webp"]}" alt="" width="56" height="56" loading="lazy" decoding="async"></span>'
    return f'<span class="mono" aria-hidden="true">{T["FOUNDER_INITIALS"]}</span>'


# ---------------------------------------------------------------- components
ARROW = '<svg class="arr" aria-hidden="true"><use href="#i-arrow"/></svg>'


def nav_countries():
    return "".join(f'<a href="/study-in-{c}.html">{HUB_NAME[c]}</a>' for c in HUB_ORDER)


def nav_countries_mega():
    return "".join(f'<a href="/study-in-{c}.html">{HUB_NAME[c]}<small>{HUB_BLURB[c]}</small></a>' for c in HUB_ORDER)


def nav_tools():
    return "".join(f'<a href="{url_for(s)}">{n}</a>' for s, n, _, _ in TOOLS)


def nav_tools_dd():
    return "".join(f'<a href="{url_for(s)}">{n}<small>{d}</small></a>' for s, n, d, _ in TOOLS)


def foot_countries():
    return "".join(f'<li><a href="/study-in-{c}.html">Study in {HUB_NAME[c]}</a></li>' for c in HUB_ORDER)


def country_cards():
    out = ['<ul class="cgrid">']
    for c in HUB_ORDER:
        small = AMAP.get(f"img/{c}-300.webp")
        srcset = f' srcset="{small} 300w, {img_url(c + ".webp")} 600w" sizes="(min-width:1160px) 360px, (min-width:640px) 31vw, 46vw"' if small else ""
        out.append(f'<li><a class="ccard" href="/study-in-{c}.html"><figure><img src="{img_url(c + ".webp")}"{srcset} alt="" width="600" height="334" loading="lazy" decoding="async"></figure>'
                   f'<b>{HUB_NAME[c]}<svg aria-hidden="true"><use href="#i-arrow"/></svg></b><span>{HUB_BLURB[c]}</span></a></li>')
    out.append(f'<li class="cmore"><a class="ccard ccard--more" href="/cheapest-countries-to-study-abroad-for-indian-students.html"><i aria-hidden="true">{ICONS["compass"]}</i>'
               '<b>Not sure yet?<svg aria-hidden="true"><use href="#i-arrow"/></svg></b><span>Compare countries by cost in rupees</span></a></li>')
    out.append("</ul>")
    return "".join(out)


def tool_cards():
    return '<ul class="tgrid">' + "".join(
        f'<li><a class="tcard tool" href="{url_for(s)}"><i aria-hidden="true">{ICONS[ic]}</i><div><b>{n}</b><span>{d}</span></div></a></li>'
        for s, n, d, ic in TOOLS) + "</ul>"


def guide_card(s, n=110, show_date=True):
    p = pages[s]
    date = f'<small>Updated {fmt_date(p["date"])}</small>' if show_date and p.get("date") else ""
    return (f'<li><a class="tcard" href="{url_for(s)}"><b>{esc(card_title(p))}</b><span class="cat">{category(s)}</span>'
            f'<span>{esc(card_desc(p, n))}</span>{date}</a></li>')


POPULAR = ["ms-in-uk-cost-and-scholarships", "ms-in-germany-cost-and-blocked-account", "study-in-canada-without-ielts",
           "usa-f1-rule-changes-2026-fixed-admission-and-opt-fee-proposal", "study-abroad-intakes-and-deadlines-2027",
           "cheapest-countries-to-study-abroad-for-indian-students", "uk-student-visa-from-india",
           "post-study-work-visa-comparison-for-indian-students", "ielts-exam-fee-in-india"]


def popular_guides():
    return '<ul class="ggrid ggrid--pop">' + "".join(guide_card(s) for s in POPULAR if s in pages) + "</ul>"


def guide_index():
    groups = {c[0]: [] for c in CATS}
    for slug, p in sorted(pages.items()):
        if p.get("type") not in ("guide", "tool", "scholarship") or p.get("noindex"):
            continue
        groups[category(slug) if category(slug) in groups else "Planning and choosing"].append(slug)
    out = ['<h2 id="countries">By country</h2>' + country_cards()]
    for name, sl in groups.items():
        if sl:
            out.append(f'<h2 id="{slugify(name)}">{name}</h2><ul class="ggrid">' + "".join(guide_card(s, 100, False) for s in sl) + "</ul>")
    return "".join(out)


def guide_jump():
    items = ['<a href="#countries">Countries</a>'] + [f'<a href="#{slugify(n)}">{CAT_SHORT[n]}</a>' for n, _ in CATS]
    return '<nav class="jump" aria-label="Guide topics">' + "".join(items) + "</nav>"


def hub_slugs(c, extra=()):
    sl = {s for s, q in pages.items() if q.get("type") in ("guide", "tool", "scholarship") and not q.get("noindex") and c in countries_of(s)}
    sl |= {s for s in extra if s in pages and pages[s].get("type") in ("guide", "tool", "scholarship")}
    return sorted(sl)


def hub_cards(sl):
    groups = {}
    for s in sl:
        groups.setdefault(category(s), []).append(s)
    return "".join(f'<h3>{name}</h3><ul class="ggrid ggrid--c">' + "".join(guide_card(s, 90, False) for s in groups[name]) + "</ul>"
                   for name, _ in CATS if name in groups)


def hub_guides(p, body):
    """Hub pages list every guide of their country as cards. If the content already has an
    'all guides' list (h2#all-guides + ul), that list is upgraded to cards in place."""
    c = p["slug"].replace("study-in-", "")
    if c not in HUB_ORDER:
        return body, ""
    soup = BeautifulSoup(body, "html.parser")
    h = soup.find(id="all-guides")
    if h is not None:
        extra = []
        for sib in list(h.find_next_siblings()):
            if sib.name in ("h2", "section"):
                break
            if sib.name in ("ul", "ol"):
                extra += [a["href"].lstrip("/").split("#")[0].replace(".html", "") for a in sib.find_all("a", href=True)]
                sib.decompose()
        sl = [s for s in hub_slugs(c, extra) if s != p["slug"]]
        wrap = BeautifulSoup(f'<div class="hubg">{hub_cards(sl)}</div>', "html.parser")
        nxt = h.find_next_sibling()
        (nxt if nxt is not None and nxt.name == "p" else h).insert_after(wrap)
        return str(soup), ""
    sl = [s for s in hub_slugs(c) if s != p["slug"]]
    if not sl:
        return body, ""
    return body, (f'<section class="hubg" aria-labelledby="hubg-h"><h2 id="hubg-h">All {HUB_NAME[c]} guides</h2>'
                  f'<p>Every guide for studying in {HUB_LONG.get(c, HUB_NAME[c])}, with the date it was last updated.</p>{hub_cards(sl)}</section>')


def reviewed_guides():
    sl = [s for s, q in sorted(pages.items()) if q.get("type") in ("guide", "scholarship", "tool", "hub") and not q.get("noindex")]
    hubs = [s for s in sl if pages[s].get("type") == "hub"]
    rest = [s for s in sl if s not in hubs]
    return ('<h3>Country guides</h3><ul class="ggrid">' + "".join(guide_card(s, 90) for s in hubs) + "</ul>"
            f'<h3>All other guides ({len(rest)})</h3><ul class="ggrid">' + "".join(guide_card(s, 90) for s in rest) + "</ul>")


def founder_card():
    return (f'<div class="fcard"><div class="fphoto">{founder_photo()}</div><div>'
            f'<h3>{T["FOUNDER"]}</h3><p class="role">{T["FOUNDER_TITLE"]}, {T["BRAND"]}</p>'
            f'<p>{T["FOUNDER"]} is the founder of {T["BRAND"]}. She guides students from the first shortlist to the student visa, and reviews every guide on this site before it is published and when it is updated.</p>'
            f'<p class="press">Quoted in <b>The Times of India</b> on student visa trends</p>'
            f'<div class="links"><a href="/alisha-budhani.html">About {T["FOUNDER"].split()[0]}{ARROW}</a>'
            f'<a href="{T["INSTAGRAM"]}" rel="noopener"><svg aria-hidden="true"><use href="#i-ig"/></svg>@{T["IG_HANDLE"]}</a></div>'
            f'</div></div>')


PRINCIPLES = [
    ("rupee", "Costs in rupees, up front", "Every shortlist shows the full first-year cost in ₹: tuition, living costs, visa and travel, before you apply."),
    ("calendar", "Dated, official sources", "Fees, funds and visa rules are checked against official sites such as GOV.UK, IRCC and DAAD, and each guide shows the date."),
    ("scale", "Honest about fit", "If a university, course or country does not suit your marks or budget, we say so, even if it means a shorter list."),
    ("eye", "No hidden agenda", "You see why each university is on your list, and you stay free to apply wherever you choose."),
    ("shield", "Genuine documents only", "We never prepare or accept fabricated financial or academic records. Your file should stand on its own."),
    ("chat", "No promises we cannot keep", "Universities and embassies decide. We tell you what is realistic and never guarantee an admission or a visa."),
]


def principles():
    return '<ul class="prin">' + "".join(
        f'<li><i aria-hidden="true">{ICONS[ic]}</i><b>{t}</b><span>{d}</span></li>' for ic, t, d in PRINCIPLES) + "</ul>"


def form_html(p=None):
    opts = "".join(f'<option value="{HUB_NAME[c]}">{HUB_NAME[c]}</option>' for c in HUB_ORDER) + '<option value="Other">Other</option>'
    if T["FORM_ENDPOINT"]:
        button, step2 = "Get my free profile check", f'{T["FOUNDER"].split()[0]} or the team replies with honest next steps.'
        fine = "No spam. Your details are used only to reply to your enquiry. No admission or visa outcome is guaranteed."
    elif T["WHATSAPP"]:
        button, step2 = "Send on WhatsApp", "WhatsApp opens with your details filled in. Send it, and we reply there."
        fine = "No spam. Your details go only into your WhatsApp message to us. No admission or visa outcome is guaranteed."
    else:
        button, step2 = "Copy details &amp; open Instagram", f'Your details are copied and Instagram opens. Paste them in a message to @{T["IG_HANDLE"]}.'
        fine = f'Nothing is sent from this page: your details are copied for you to paste into an Instagram message to @{T["IG_HANDLE"]}. No admission or visa outcome is guaranteed.'
    title, lead = "Get a free profile check", "Tell us where you stand. You get a straight answer on what is realistic for your marks, budget and intake."
    if p and p.get("type") == "hub" and p.get("country"):
        title = f"Get a free {p['country']} profile check"
    return render(tpl("form.html"), {"form_title": title, "form_lead": lead, "form_step2": step2, "form_button": button,
                                     "form_fine": fine, "country_options": opts})


def form_section(p=None):
    return f'<section class="sec sec--paper" aria-label="Enquiry"><div class="wrap">{form_html(p)}</div></section>'


def faq_block(faq, inner=False):
    if not faq:
        return ""
    out = [f'<section class="faq" aria-labelledby="faq-h">{"" if inner else "<div class=\"wrap narrow\">"}<h2 id="faq-h">Frequently asked questions</h2>']
    for f in faq:
        a = f["a"].strip()
        if not a.startswith("<"):
            a = f"<p>{a}</p>"
        out.append(f'<details><summary>{esc_keep(f["q"])}</summary><div class="a">{a}</div></details>')
    out.append("</section>" if inner else "</div></section>")
    return "".join(out)


def esc_keep(s):
    return s if "<" in s else esc(s).replace("&#x27;", "'")


def sub_placeholders(html, p):
    if "[[" not in html:
        return html
    m = {"form": form_html(p), "form_section": form_section(p), "country_cards": country_cards(), "tool_cards": tool_cards(),
         "popular_guides": popular_guides(), "guide_index": guide_index(), "guide_jump": guide_jump(),
         "founder_card": founder_card(), "founder_photo": founder_photo(), "principles": principles(),
         "reviewed_guides": reviewed_guides(), "faq": faq_block(p.get("faq"), inner=True), "page_meta": page_meta(p),
         "guide_count": str(sum(1 for q in pages.values() if q.get("type") in ("guide", "scholarship", "tool", "hub") and not q.get("noindex")))}
    return re.sub(r"\[\[(\w+)\]\]", lambda x: m.get(x.group(1), x.group(0)), html)


def page_meta(p):
    date = p.get("date", TODAY)
    return (f'<ul class="meta"><li><span class="chk">Updated <time datetime="{date}">{fmt_date(date)}</time></span></li>'
            f'<li>{mono()}<span>Reviewed by <a class="who" href="/alisha-budhani.html">{T["FOUNDER"]}</a>, {T["FOUNDER_TITLE"]}</span></li></ul>')


# ---------------------------------------------------------------- body processing
def process_body(html, strip_style=True):
    """Add heading ids, wrap tables, add scroll hints. Returns (html, [(id, text)], external_links)."""
    soup = BeautifulSoup(html, "html.parser")
    seen = set(e.get("id") for e in soup.find_all(id=True))
    toc = []
    for h in soup.find_all("h2"):
        txt = h.get_text(" ", strip=True)
        if not h.get("id"):
            base = slugify(txt)[:50]
            i, k = base, 2
            while i in seen:
                i = f"{base}-{k}"; k += 1
            h["id"] = i; seen.add(i)
        toc.append((h["id"], txt))
    tcount = {}
    for tb in soup.find_all("table"):
        cls = tb.get("class", [])
        if "ab-table" not in cls:
            tb["class"] = cls + ["ab-table"]
        if "style" in tb.attrs:
            del tb["style"]
        par = tb.parent
        if not (par and "ab-table-wrap" in par.get("class", [])):
            w = soup.new_tag("div", attrs={"class": "ab-table-wrap", "role": "region", "tabindex": "0"})
            tb.wrap(w)
            par = w
        for th in tb.find_all("th"):
            if not th.get_text(strip=True):
                sp = soup.new_tag("span", attrs={"class": "sr"}); sp.string = "Item"; th.append(sp)
        prev = par.find_previous(["h2", "h3"])
        base = (prev.get_text(" ", strip=True) if prev else "Details")[:60]
        n = tcount.get(base, 0) + 1
        tcount[base] = n
        par["aria-label"] = f"Table: {base}" + (f" ({n})" if n > 1 else "")
        nxt = par.find_next_sibling()
        if not (nxt and "tw-hint" in (nxt.get("class") or [])):
            hint = soup.new_tag("p", attrs={"class": "tw-hint"})
            hint.string = "Scroll sideways to see the whole table."
            par.insert_after(hint)
    ext = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("http"):
            a["rel"] = "noopener"
            if a.get("target") == "_blank":
                del a["target"]
            host = urllib.parse.urlparse(href).netloc.lower()
            if host and T["DOMAIN_HOST"] not in host and not re.search(r"wa\.me|ig\.me|instagram\.com|whatsapp", host):
                ext.append((host, href))
        elif not href.startswith(("/", "#", "mailto:", "tel:", "{{")) and re.match(r"^[\w-]+\.html(#.*)?$", href):
            a["href"] = "/" + href  # relative guide links -> root-absolute
    for fig in soup.find_all("figure", attrs={"role": "group"}):
        del fig["role"]  # role=group is not allowed on <figure> (axe aria-allowed-role)
    if strip_style:
        for el in soup.find_all(style=True):
            del el["style"]
    return str(soup), toc, ext


def sources_box(p, ext):
    seen, items = set(), []
    for host, href in ext:
        h = re.sub(r"^www\.", "", host)
        if h in seen:
            continue
        seen.add(h)
        items.append(f'<li><a href="{esc(href)}" rel="noopener">{esc(h)}</a></li>')
    date = p.get("date", TODAY)
    txt = (f'This guide was last updated on <time datetime="{date}">{fmt_date(date)}</time>. '
           + ("Figures were checked against the sources linked in it, including:" if items else "Confirm fees and rules on the official website before you pay or apply.")
           )
    return (f'<aside class="sources" aria-labelledby="src-h"><h2 id="src-h">Checked and sourced</h2><p>{txt}</p>'
            + (f'<ul>{"".join(items[:12])}</ul>' if items else "") + "</aside>")


def author_box():
    first = T["FOUNDER"].split()[0]
    return (f'<aside class="author" aria-label="About the author">{mono()}<div><p class="k">Written and reviewed by</p>'
            f'<p class="n">{T["FOUNDER"]}, {T["FOUNDER_TITLE"]}</p>'
            f'<p>{first} founded {T["BRAND"]} in {T["CITY"]} and reviews every guide on this site. She has been quoted in The Times of India on student visa trends.</p>'
            f'<p class="l"><a href="/alisha-budhani.html">More about {first}</a><a href="/about.html#editorial-policy">How we check facts</a></p></div></aside>')


def cta_band():
    return (f'<aside class="cta" aria-labelledby="cta-h"><h2 id="cta-h">Want a second opinion on your plan?</h2>'
            f'<p>Share your marks, budget and intake. You get honest next steps, including what does not fit.</p>'
            f'<div class="btns"><a class="btn btn--gold" href="#enquire">Get a free profile check{ARROW}</a>'
            f'<a class="btn btn--ghost" href="{T["CONTACT_URL"]}" rel="noopener">{"Chat on WhatsApp" if T["WHATSAPP"] else "Message on Instagram"}</a></div></aside>')


def related_block(p):
    slug = p["slug"]
    rel, have = [], set()
    for r in p.get("related", []):
        s = r[1].lstrip("/").split("#")[0].replace(".html", "")
        if s in pages and s != slug and s not in have and pages[s].get("type") != "redirect":
            rel.append(s); have.add(s)
    if len(rel) < 3:
        mine = set(countries_of(slug))
        pool = [s for s, q in sorted(pages.items()) if is_guide(q) and s != slug and s not in have and not q.get("noindex")]
        pool.sort(key=lambda s: (not (mine & set(countries_of(s))), category(s) != category(slug), s))
        for s in pool[:3 - len(rel)]:
            rel.append(s); have.add(s)
    rel = rel[:6]
    return (f'<section class="related" aria-labelledby="rel-h"><h2 id="rel-h">Related guides</h2><ul class="ggrid">'
            + "".join(guide_card(s, 90) for s in rel) + "</ul></section>")


def crumbs_of(p):
    crumbs = p.get("crumbs")
    if not crumbs:
        if p.get("type") == "home" or p["slug"] in ("404", "thank-you"):
            return None
        crumbs = [["Home", "/"], [p["title"], None]]
    fixed = []
    for n, u in crumbs:
        if u in ("/#guides",):
            n, u = "Guides", "/guides.html"
        elif u == "/#countries":
            n, u = "Countries", "/guides.html#countries"
        elif u and not u.startswith(("/", "http")):
            u = "/" + u
        fixed.append([n, u])
    return fixed


def crumbs_html(crumbs):
    cl = []
    for i, (n, u) in enumerate(crumbs):
        if i == len(crumbs) - 1 or not u:
            cl.append(f'<li aria-current="page">{esc_keep(n)}</li>')
        else:
            cl.append(f'<li><a href="{u}">{esc_keep(n)}</a></li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(cl)}</ol></nav>'


def read_minutes(p, body_text):
    words = len(body_text.split()) + len(plain(p.get("intro", "")).split())
    return max(p.get("read_min", 0) or 0, max(2, round(words / 220)))


def article_html(p):
    slug = p["slug"]
    body, toc, ext = process_body(sub_placeholders(p["_body"], p))
    body_text = plain(body)
    p["_words"] = len(body_text.split())
    date = p.get("date", TODAY)
    crumbs = crumbs_of(p)
    side = len(toc) >= 3
    p["_side"] = side
    hero = [f'<section class="hero"><div class="wrap narrow art-hd">{crumbs_html(crumbs)}']
    eyebrow = p.get("eyebrow") or category(slug)
    hero.append(f'<span class="eyebrow">{esc_keep(eyebrow)}</span>')
    hero.append(f'<h1>{esc_keep(p["h1"])}</h1>')
    if p.get("sub"):
        hero.append(f'<p class="sub">{p["sub"]}</p>')
    hero.append(f'<ul class="meta"><li><span class="chk">Updated <time datetime="{date}">{fmt_date(date)}</time></span></li>'
                f'<li>{mono()}<span>Reviewed by <a class="who" href="/alisha-budhani.html">{T["FOUNDER"]}</a>, {T["FOUNDER_TITLE"]}</span></li>'
                f'<li>{read_minutes(p, body_text)} min read</li></ul>')
    if p.get("intro"):
        hero.append(f'<div class="answer"><b class="lbl">Quick answer</b><p>{p["intro"]}</p></div>')
    for n in p.get("news", []):
        hero.append(f'<div class="news"><p>{n}</p></div>')
    if p.get("proof"):
        hero.append('<ul class="facts" aria-label="Key facts">' + "".join(
            f'<li><b>{esc_keep(a)}</b><span>{esc_keep(b)}</span></li>' for a, b in p["proof"]) + "</ul>")
        if p.get("proof_note"):
            hero.append(f'<p class="facts-note">{esc_keep(p["proof_note"])}</p>')
    hero.append("</div></section>")
    toc_items = "".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in toc)
    toc_inline = f'<details class="toc toc--inline"><summary>On this page</summary><ol>{toc_items}</ol></details>' if side else ""
    img = ""
    if p.get("type") == "hub" and slug.startswith("study-in-"):
        c = slug.replace("study-in-", "")
        if c in HUB_ORDER:
            img = f'<img class="hubimg" src="{img_url(c + ".webp")}" alt="" width="600" height="334" decoding="async">'
    hub_extra = ""
    if p.get("type") == "hub":
        body, hub_extra = hub_guides(p, body)
    main = [toc_inline, img, f'<div class="prose">{body}</div>', hub_extra]
    main.append(sources_box(p, ext))
    main.append(faq_block(p.get("faq"), inner=True))
    main.append(author_box())
    main.append(related_block(p))
    main.append(cta_band())
    aside = ""
    if side:
        aside = (f'<aside class="side"><nav class="toc toc--side" aria-label="On this page"><p class="toc-h">On this page</p><ol>{toc_items}</ol></nav>'
                 f'<div class="side-cta"><p>Not sure this fits your profile?</p><a class="btn" href="#enquire">Free profile check</a></div></aside>')
    art = f'<div class="art"><div class="wrap narrow art-grid"><div class="art-body">{"".join(main)}</div>{aside}</div></div>'
    return "".join(hero) + art + form_section(p)


def static_html(p):
    """Hand-written pages: the .html file holds the full main content."""
    raw = p["_body"]
    body = sub_placeholders(raw, p)
    body, _, _ = process_body(body, strip_style=False)
    extra = ""
    if p.get("faq") and "[[faq]]" not in raw:
        extra += faq_block(p["faq"])
    if p.get("type") != "legal" and not p.get("no_form") and 'id="enquire"' not in body:
        extra += form_section(p)
    return body + extra


# ---------------------------------------------------------------- schema
def org_id():
    return T["DOMAIN"] + "/#organization"


def person_id():
    return T["DOMAIN"] + "/#alisha"


KNOWS = ["Study abroad", "Overseas education for Indian students", "University shortlisting", "Student visas",
         "Education loans", "Scholarships for Indian students", "IELTS", "PTE Academic", "Study in the USA", "Study in the UK",
         "Study in Canada", "Study in Australia", "Study in Germany", "Study in Ireland", "Study in France",
         "Study in the Netherlands", "Study in Dubai"]


def org_node():
    n = {
        "@type": ["EducationalOrganization", "ProfessionalService"], "@id": org_id(),
        "name": T["BRAND"], "alternateName": "TAM", "url": T["DOMAIN"] + "/",
        "logo": {"@type": "ImageObject", "@id": T["DOMAIN"] + "/#logo", "url": T["DOMAIN"] + "/assets/brand/logo-512.png",
                 "contentUrl": T["DOMAIN"] + "/assets/brand/logo-512.png", "width": 512, "height": 512, "caption": T["BRAND"]},
        "image": {"@id": T["DOMAIN"] + "/#logo"},
        "description": f"Study abroad mentoring for Indian students from {T['CITY']}, {T['REGION']}: shortlists, costs in rupees, applications, scholarships, education loans and student visas.",
        "slogan": T["TAGLINE"], "founder": {"@id": person_id()},
        "sameAs": [T["INSTAGRAM"]],
        "areaServed": [{"@type": "City", "name": T["CITY"]}, {"@type": "State", "name": T["REGION"]}, {"@type": "Country", "name": "India"}],
        "knowsAbout": KNOWS,
    }
    if T["EMAIL"]:
        n["email"] = T["EMAIL"]
    if T["PHONE_TEL"]:
        n["telephone"] = T["PHONE_TEL"]
    if T["EMAIL"] or T["PHONE_TEL"]:
        cp = {"@type": "ContactPoint", "contactType": "customer support", "areaServed": "IN", "availableLanguage": ["en", "hi", "te"]}
        if T["EMAIL"]:
            cp["email"] = T["EMAIL"]
        if T["PHONE_TEL"]:
            cp["telephone"] = T["PHONE_TEL"]
        n["contactPoint"] = cp
    if not n["slogan"]:
        del n["slogan"]
    return n


def person_node():
    n = {"@type": "Person", "@id": person_id(), "name": T["FOUNDER"], "jobTitle": T["FOUNDER_TITLE"],
         "worksFor": {"@id": org_id()}, "url": T["DOMAIN"] + "/alisha-budhani.html", "sameAs": [T["INSTAGRAM"]],
         "knowsAbout": ["Study abroad", "Student visas", "Overseas education for Indian students"]}
    if "img/founder.webp" in AMAP:
        n["image"] = T["DOMAIN"] + AMAP["img/founder.webp"]
    return n


def website_node():
    return {"@type": "WebSite", "@id": T["DOMAIN"] + "/#website", "url": T["DOMAIN"] + "/", "name": T["BRAND"],
            "alternateName": "TAM", "description": T["TAGLINE"], "publisher": {"@id": org_id()}, "inLanguage": "en-IN"}


PAGE_TYPES = {"about": "AboutPage", "contact": "ContactPage", "guides": "CollectionPage", "alisha-budhani": "ProfilePage"}


def jsonld(p, url, title, desc, crumbs, og):
    slug, typ = p["slug"], p.get("type")
    date = p.get("date", TODAY)
    wp_id = url + "#webpage"
    graph = [org_node(), person_node(), website_node()]
    ptype = PAGE_TYPES.get(slug, "CollectionPage" if typ == "hub" else "WebPage")
    faq = p.get("faq") or []
    wp = {"@type": [ptype, "FAQPage"] if faq else ptype, "@id": wp_id, "url": url, "name": title, "description": desc,
          "isPartOf": {"@id": T["DOMAIN"] + "/#website"}, "inLanguage": "en-IN",
          "datePublished": p.get("published", date), "dateModified": date}
    if slug == "alisha-budhani":
        wp["about"] = {"@id": person_id()}
        wp["mainEntity"] = {"@id": person_id()}
    elif typ in ("home", "static", "legal"):
        wp["about"] = {"@id": org_id()}
    else:
        cs = countries_of(slug)
        about = [{"@type": "Thing", "name": f"Study in {HUB_LONG.get(c, HUB_NAME[c])}"} for c in cs] or [{"@type": "Thing", "name": category(slug)}]
        wp["about"] = about[0] if len(about) == 1 else about
    if og:
        wp["primaryImageOfPage"] = {"@id": url + "#primaryimage"}
        wp["image"] = {"@id": url + "#primaryimage"}
        graph.append({"@type": "ImageObject", "@id": url + "#primaryimage", "url": og["url"], "contentUrl": og["url"],
                      "width": og["w"], "height": og["h"], "caption": title})
    if is_guide(p) or slug in ("about", "alisha-budhani", "guides", "study-abroad-consultants-hyderabad", "eligibility"):
        wp["reviewedBy"] = {"@id": person_id()}
        wp["lastReviewed"] = date
    if crumbs and len(crumbs) > 1:
        items = []
        for i, (n, u) in enumerate(crumbs, 1):
            href = u if u else url_for(slug)
            if not href.startswith("http"):
                href = T["DOMAIN"] + href
            items.append({"@type": "ListItem", "position": i, "name": plain(tok(n)), "item": href})
        graph.append({"@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": items})
        wp["breadcrumb"] = {"@id": url + "#breadcrumb"}
    if faq:
        wp["mainEntity"] = [{"@type": "Question", "name": plain(tok(f["q"])),
                             "acceptedAnswer": {"@type": "Answer", "text": plain(tok(f["a"]))}} for f in faq]
    graph.append(wp)
    if is_guide(p):
        art = {"@type": "Article", "@id": url + "#article", "headline": plain(tok(p.get("h1") or p["title"]))[:110],
               "description": desc, "isPartOf": {"@id": wp_id}, "mainEntityOfPage": {"@id": wp_id}, "inLanguage": "en-IN",
               "datePublished": p.get("published", date), "dateModified": date,
               "author": {"@id": person_id()}, "publisher": {"@id": org_id()},
               "articleSection": category(slug), "wordCount": p.get("_words", 0)}
        if og:
            art["image"] = {"@id": url + "#primaryimage"}
        graph.append(art)
    for s in p.get("scripts", []):
        if s in APP_SCRIPTS:
            name, cat = APP_SCRIPTS[s]
            graph.append({"@type": "WebApplication", "@id": url + "#app-" + s.replace(".js", ""), "name": name, "url": url,
                          "applicationCategory": cat, "operatingSystem": "Any (runs in a web browser)",
                          "browserRequirements": "Requires JavaScript", "isAccessibleForFree": True,
                          "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"},
                          "publisher": {"@id": org_id()}, "isPartOf": {"@id": wp_id}, "inLanguage": "en-IN"})
    return ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
            .replace("</", "<\\/") + "</script>")


# ---------------------------------------------------------------- open graph images
def og_label(p):
    slug, typ = p["slug"], p.get("type")
    if typ == "home":
        return "Study abroad mentoring"
    if typ == "hub":
        c = slug.replace("study-in-", "")
        return f"Study in {HUB_NAME.get(c, c)}"
    if slug == "alisha-budhani":
        return "Founder"
    if typ in ("static", "legal"):
        return {"guides": "Guides", "eligibility": "Free tool"}.get(slug, T["BRAND"])
    cs = countries_of(slug)
    lab = category(slug)
    if typ == "tool":
        return "Free tool"
    return (HUB_NAME[cs[0]] + " · " + CAT_SHORT.get(lab, lab)) if len(cs) == 1 else lab


def og_title(p):
    if p.get("type") == "home":
        return "Study abroad, planned honestly"
    return plain(tok(p.get("h1") or p["title"]))


OG = {}  # slug -> {"url", "w", "h"}


def build_og():
    jobs, want = [], {}
    for slug, p in sorted(pages.items()):
        if p.get("type") == "redirect" or slug in ("404", "thank-you"):
            continue
        spec = {"title": og_title(p), "label": og_label(p), "brand": T["BRAND"], "host": T["DOMAIN_HOST"], "v": OG_VER}
        key = hashlib.sha256(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode("utf8")).hexdigest()[:16]
        want[slug] = key
        f = OG_CACHE / f"{key}.jpg"
        if not f.exists():
            jobs.append(dict(spec, out=str(f)))
    if jobs and not ARGS.no_og:
        OG_CACHE.mkdir(exist_ok=True)
        jf = OG_CACHE / "_jobs.json"
        jf.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf8")
        try:
            subprocess.run(["node", str(HERE / "scripts" / "og.js"), str(jf)], check=True, cwd=HERE)
            print(f"og: rendered {len(jobs)} image(s)")
        except Exception as e:  # node/playwright missing: pages fall back to the logo
            print("og: could not render images:", e)
        finally:
            jf.unlink(missing_ok=True)
    out = DIST / "assets" / "og"
    out.mkdir(parents=True, exist_ok=True)
    for slug, key in want.items():
        f = OG_CACHE / f"{key}.jpg"
        if f.exists():
            name = f"{slug}.{key[:8]}.jpg"
            shutil.copy(f, out / name)
            OG[slug] = {"url": f"{T['DOMAIN']}/assets/og/{name}", "w": 1200, "h": 630}
    if DEFAULT_SITE and not ARGS.no_og:  # prune images no page uses any more
        keep = set(want.values())
        for f in OG_CACHE.glob("*.jpg"):
            if f.stem not in keep:
                f.unlink()


# ---------------------------------------------------------------- page assembly
def make_title(t):
    t = plain(tok(t))
    full = f"{t} | {T['BRAND']}"
    if len(full) <= 60:
        return full
    if len(t) <= 60:
        return t
    return t[:59].rsplit(" ", 1)[0].rstrip(",:;&-") + "…"


def make_desc(d, fallback=""):
    d = plain(tok(d or fallback))
    d = re.sub(r"\s+", " ", d)
    if len(d) <= 155:
        return d
    cut = d[:154]
    k = max(cut.rfind(". "), cut.rfind("; "))
    if k > 80:
        return cut[:k + 1]
    return cut.rsplit(" ", 1)[0].rstrip(",:;&-") + "…"


problems = []
sitemap_urls = []
written = []


def emit(slug, html, lastmod=None, index=True, images=()):
    fn = DIST / ("index.html" if slug == "index" else slug + ".html")
    fn.write_text(html, encoding="utf8")
    written.append(slug)
    if index:
        sitemap_urls.append((slug, lastmod or TODAY, list(images)))


def build_page(p):
    slug = p["slug"]
    typ = p.get("type", "guide")
    url = canonical(slug)
    if typ == "redirect":
        tgt = canonical(p["redirect"].replace(".html", ""))
        html = (f'<!doctype html><html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{esc(tok(p["title"]))}</title><meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0; url=/{p["redirect"]}">'
                f'<link rel="canonical" href="{tgt}"></head><body><p>This page has moved to <a href="/{p["redirect"]}">{esc(tok(p.get("target_label", "its new address")))}</a>.</p></body></html>')
        emit(slug, tok(html), index=False)
        return
    content = article_html(p) if is_guide(p) else static_html(p)
    title = plain(tok(p["title"])) if typ == "home" else make_title(p["title"])
    desc = make_desc(p.get("description"), plain(p.get("intro", "")))
    crumbs = crumbs_of(p)
    noindex = p.get("noindex")
    robots = "noindex,follow" if noindex else "index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1"
    wa_text = urllib.parse.quote(f"Hi {T['BRAND']}, I would like a free profile check.")
    has_form = 'id="enquire"' in content
    og = OG.get(slug)
    og_img = og or {"url": T["DOMAIN"] + "/assets/brand/logo-512.png", "w": 512, "h": 512}
    art_meta = ""
    if is_guide(p):
        d = p.get("date", TODAY)
        art_meta = (f'<meta property="article:published_time" content="{p.get("published", d)}">\n'
                    f'<meta property="article:modified_time" content="{d}">\n'
                    f'<meta property="article:author" content="{T["DOMAIN"]}/alisha-budhani.html">\n'
                    f'<meta property="article:section" content="{esc(category(slug))}">\n')
    cur = {k: (' aria-current="page"' if slug == k else "") for k in ("guides", "about", "contact")}
    body_cls = ["has-side"] if p.get("_side") else []
    ctx = {
        "title": esc(title), "description": esc(desc), "robots": robots, "canonical": url,
        "og_type": "article" if is_guide(p) else "website", "og_title": esc(short(og_title(p), 95)),
        "og_image": og_img["url"], "article_meta": art_meta, "author": esc(T["FOUNDER"]),
        "font_body": AMAP["fonts/figtree-latin.woff2"], "font_head": AMAP["fonts/fraunces-latin-600.woff2"],
        "css": AMAP["css/site.css"], "appjs": AMAP["js/app.js"], "body_class": " ".join(body_cls),
        "jsonld": jsonld(p, url, title, desc, crumbs, og),
        "progress": '<div class="progress" aria-hidden="true"><i></i></div>' if is_guide(p) else "",
        "header": render(tpl("header.html"), {"nav_countries": nav_countries(), "nav_countries_mega": nav_countries_mega(),
                                              "nav_tools": nav_tools(), "nav_tools_dd": nav_tools_dd(),
                                              "cta_href": "#enquire" if has_form else "/#enquire",
                                              "cur_guides": cur["guides"], "cur_about": cur["about"], "cur_contact": cur["contact"]}),
        "content": content,
        "footer": render(tpl("footer.html"), {"foot_countries": foot_countries()}),
        "bar": render(tpl("bar.html"), {"cta_href": "#enquire" if has_form else "/#enquire", "wa_text": wa_text}),
        "page_scripts": "".join(f'<script src="{AMAP["tools/" + s]}" defer></script>' for s in p.get("scripts", [])),
    }
    ctx["og_w"], ctx["og_h"] = og_img["w"], og_img["h"]
    html = render(tpl("base.html"), ctx)
    html = fix_contacts(tok(html))
    imgs = [og["url"]] if og else []
    if typ == "hub":
        c = slug.replace("study-in-", "")
        if c in HUB_ORDER:
            imgs.append(T["DOMAIN"] + img_url(c + ".webp"))
    emit(slug, html, lastmod=p.get("date"), index=not noindex, images=imgs)


# ---------------------------------------------------------------- site files
def write_site_files():
    dom = T["DOMAIN"]
    urls = sorted(sitemap_urls, key=lambda x: (x[0] != "index", x[0]))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for slug, lm, imgs in urls:
        im = "".join(f"<image:image><image:loc>{esc(i)}</image:loc></image:image>" for i in imgs)
        sm.append(f"<url><loc>{dom}{url_for(slug)}</loc><lastmod>{lm}</lastmod>{im}</url>")
    sm.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf8")
    bots = ["*", "Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-User", "Claude-SearchBot",
            "anthropic-ai", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot", "Applebot-Extended", "CCBot",
            "meta-externalagent", "Amazonbot", "DuckAssistBot", "cohere-ai", "MistralAI-User"]
    rb = ["# Every crawler, including AI search and answer engines, is welcome.", ""]
    rb += [f"User-agent: {b}" for b in bots] + ["Allow: /", "Disallow: /thank-you.html", "", f"Sitemap: {dom}/sitemap.xml", ""]
    (DIST / "robots.txt").write_text("\n".join(rb), encoding="utf8")
    manifest = {"name": T["BRAND"], "short_name": "Abroad Mentor", "description": T["TAGLINE"], "id": "/", "start_url": "/",
                "scope": "/", "display": "standalone", "background_color": "#faf7f2", "theme_color": T["THEME_COLOR"], "lang": "en-IN",
                "icons": [{"src": "/assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                          {"src": "/assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                          {"src": "/assets/icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
                          {"src": "/assets/icons/favicon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"}]}
    (DIST / "site.webmanifest").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf8")
    (DIST / ".nojekyll").write_text("", encoding="utf8")
    red = ["# 301 map for Cloudflare Pages", "/about-our-team /about.html 301", "/about-our-team.html /about.html 301"]
    for old in ("daad-scholarship", "guide-daad-scholarship"):
        for suf in ("", ".html"):
            red.append(f"/{old}{suf} /daad-scholarship-germany.html 301")
    (DIST / "_redirects").write_text("\n".join(red) + "\n", encoding="utf8")
    write_headers()
    write_llms()


def write_headers():
    connect = ["'self'"]
    if T["FORM_ENDPOINT"]:
        u = urllib.parse.urlparse(T["FORM_ENDPOINT"])
        connect.append(f"{u.scheme}://{u.netloc}")
        if "script.google.com" in u.netloc:
            connect.append("https://script.googleusercontent.com")
    csp = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; "
           f"connect-src {' '.join(connect)}; form-action 'self'; frame-ancestors 'none'; base-uri 'self'; object-src 'none'; "
           "manifest-src 'self'; upgrade-insecure-requests")
    lines = ["/*",
             "  X-Content-Type-Options: nosniff",
             "  Referrer-Policy: strict-origin-when-cross-origin",
             "  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), browsing-topics=()",
             "  X-Frame-Options: DENY",
             "  Strict-Transport-Security: max-age=31536000; includeSubDomains",
             "  Cross-Origin-Opener-Policy: same-origin",
             f"  Content-Security-Policy: {csp}",
             "",
             "# fingerprinted files (hash in the name): cache for a year"]
    for d in ("css", "js", "tools", "fonts", "img", "og"):
        lines += [f"/assets/{d}/*", "  Cache-Control: public, max-age=31536000, immutable", ""]
    lines += ["# stable names: short cache, revalidate in the background",
              "/assets/brand/*", "  Cache-Control: public, max-age=86400, stale-while-revalidate=604800", "",
              "/assets/icons/*", "  Cache-Control: public, max-age=86400, stale-while-revalidate=604800", "",
              "/assets/tools/titles.json", "  ! Cache-Control", "  Cache-Control: public, max-age=3600", "",
              "/*.txt", "  Content-Type: text/plain; charset=utf-8", "  Cache-Control: public, max-age=3600", "",
              "/sitemap.xml", "  Cache-Control: public, max-age=3600", ""]
    (DIST / "_headers").write_text("\n".join(lines), encoding="utf8")


def write_llms():
    dom = T["DOMAIN"]
    first = T["FOUNDER"].split()[0]
    hubs = [f"study-in-{c}" for c in HUB_ORDER if f"study-in-{c}" in pages]
    cat_pages = {}
    for slug, p in sorted(pages.items()):
        if p.get("type") in ("guide", "scholarship") and not p.get("noindex"):
            cat_pages.setdefault(category(slug), []).append(slug)
    contact = [f"- Instagram: {T['INSTAGRAM']} (messages are answered there)"]
    if T["WHATSAPP"]:
        contact.insert(0, f"- WhatsApp: {T['WHATSAPP_URL']}")
    if T["PHONE"]:
        contact.insert(0, f"- Phone: {T['PHONE']}")
    if T["EMAIL"]:
        contact.insert(0, f"- Email: {T['EMAIL']}")

    def line(s):
        p = pages[s]
        return f"- [{card_title(p)}]({dom}{url_for(s)}): {make_desc(p.get('description'), plain(p.get('intro', '')))}"
    L = [f"# {T['BRAND']}", "",
         f"> {T['BRAND']} (TAM) is a study abroad mentoring service for Indian students, based in {T['CITY']}, {T['REGION']}, India, "
         f"and founded by {T['FOUNDER']}. It helps students choose a country, course and university that fit their marks and budget, "
         "and guides them through applications, scholarships, education loans and student visas for the USA, UK, Canada, Australia, "
         "Germany, Ireland, France, the Netherlands and Dubai (UAE). Its guides give costs in Indian rupees and show the date their figures were last checked against official sources.",
         "",
         "## Key facts",
         f"- Name: {T['BRAND']} (short form: TAM)",
         f"- Website: {dom}/",
         f"- Founder: {T['FOUNDER']}, {T['FOUNDER_TITLE']}. Quoted in The Times of India on student visa trends. Profile: {dom}/alisha-budhani.html",
         f"- Based in: {T['CITY']}, {T['REGION']}, India. Mentoring is online across India, and in person in {T['CITY']} by appointment (no walk-in office).",
         "- Services: profile check, university shortlisting, applications and statement of purpose review, scholarships and education loan guidance, student visa preparation, and online English test coaching (IELTS, PTE, GRE).",
         "- Destinations: USA, UK, Canada, Australia, Germany, Ireland, France, the Netherlands, Dubai (UAE).",
         "- Editorial policy: every guide shows its last-updated date, figures are checked against official sources (for example GOV.UK, the US Department of State, IRCC, the Australian Department of Home Affairs and DAAD), and each guide is reviewed by the founder.",
         "- Outcomes: no admission, visa or scholarship outcome is guaranteed; universities, embassies and scholarship bodies decide.",
         "", "## Contact"] + contact + [
         "", "## Start here",
         f"- [Home]({dom}/): what {T['BRAND']} does and how mentoring works",
         f"- [All study abroad guides]({dom}/guides.html): every guide, by country and by topic",
         f"- [Check my options]({dom}/eligibility.html): four questions that return the guides that fit a student's profile",
         f"- [About {T['BRAND']}]({dom}/about.html): how mentoring works and how facts are checked",
         f"- [{T['FOUNDER']}]({dom}/alisha-budhani.html): the founder's profile",
         "", "## Country guides"] + [line(s) for s in hubs] + ["", "## Free tools"] + [line(s) for s, _, _, _ in TOOLS if s in pages]
    for name, _ in CATS:
        if name in cat_pages:
            L += ["", f"## {name}"] + [line(s) for s in cat_pages[name]]
    L += ["", "## Optional", f"- [Full text of key guides]({dom}/llms-full.txt): plain-text copies of the main cost, visa and intake guides",
          f"- [Study abroad consultants in {T['CITY']}]({dom}/study-abroad-consultants-hyderabad.html)",
          f"- [Contact]({dom}/contact.html)", f"- [Privacy policy]({dom}/privacy-policy.html)"]
    (DIST / "llms.txt").write_text(tok("\n".join(L)) + "\n", encoding="utf8")
    key = hubs + [
        "ms-in-uk-cost-and-scholarships", "ms-in-germany-cost-and-blocked-account", "ms-in-canada-cost-for-indian-students",
        "ms-in-ireland-cost-for-indian-students", "masters-in-australia-cost-for-indian-students", "ms-in-france-cost-for-indian-students",
        "ms-in-netherlands-cost-for-indian-students", "uk-student-visa-from-india", "uk-student-visa-financial-proof-28-day-rule",
        "uk-graduate-visa-psw", "canada-student-visa-from-india", "germany-student-visa-from-india", "ireland-student-visa-from-india",
        "australia-student-visa-and-485", "study-abroad-intakes-and-deadlines-2027", "ielts-exam-fee-in-india", "pte-exam-fee-in-india",
        "ielts-score-requirements-by-country", "post-study-work-visa-comparison-for-indian-students",
        "usa-f1-rule-changes-2026-fixed-admission-and-opt-fee-proposal", "usa-fall-2027-application-timeline",
        "cheapest-countries-to-study-abroad-for-indian-students", "student-visa-documents-checklist-by-country",
        "us-consulate-hyderabad-f1-visa-interview", "vfs-global-hyderabad-student-visa", "telangana-overseas-scholarship",
        "daad-scholarship-germany", "uk-scholarships-for-indian-students", "study-abroad-costs-and-rules-fact-sheet"]
    full = [f"# {T['BRAND']}: key guides in plain text", "",
            f"> {T['BRAND']} (TAM) is a study abroad mentoring service for Indian students based in {T['CITY']}, {T['REGION']}, founded by {T['FOUNDER']}. "
            f"Source: {dom}/. Each guide shows the date its figures were last checked; if this file and a page differ, the page is newer. "
            "No admission or visa outcome is guaranteed.", ""]
    for s in key:
        if s not in pages:
            continue
        p = pages[s]
        full += ["", "=" * 70, plain(tok(p.get("h1") or p["title"])), f"URL: {dom}{url_for(s)}",
                 f"Last updated: {p.get('date', '')} | Reviewed by {T['FOUNDER']}, {T['FOUNDER_TITLE']}", "", plain(tok(p.get("intro", "")))]
        soup = BeautifulSoup(tok(p["_body"]), "html.parser")
        for tb in soup.find_all("table"):
            rows = [" | ".join(c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])) for tr in tb.find_all("tr")]
            tb.replace_with(soup.new_string("\n" + "\n".join(rows) + "\n"))
        for h in soup.find_all(["h2", "h3"]):
            h.insert_before(soup.new_string("\n\n## " if h.name == "h2" else "\n\n### "))
        for li in soup.find_all("li"):
            li.insert_before(soup.new_string("\n- "))
        for pp in soup.find_all("p"):
            pp.insert_after(soup.new_string("\n"))
        txt = re.sub(r"[ \t]+", " ", soup.get_text(" ")).replace(" \n", "\n")
        full.append(re.sub(r"\n{3,}", "\n\n", txt).strip())
        if p.get("faq"):
            full.append("\nFAQ")
            for f in p["faq"]:
                full.append(f"Q: {plain(tok(f['q']))}\nA: {plain(tok(f['a']))}")
    (DIST / "llms-full.txt").write_text(tok("\n".join(full)) + "\n", encoding="utf8")


def check_links():
    bad = []
    for f in sorted(DIST.glob("*.html")):
        soup = BeautifulSoup(f.read_text(encoding="utf8"), "html.parser")
        ids = {e.get("id") for e in soup.find_all(id=True)}
        for a in soup.find_all(["a", "link", "script", "img"]):
            u = a.get("href") or a.get("src")
            if not u or u.startswith(("http", "mailto:", "tel:", "data:")):
                continue
            if u.startswith("#"):
                if len(u) > 1 and u[1:] not in ids:
                    bad.append((f.name, u))
                continue
            path, _, frag = u.partition("#")
            path = path.split("?")[0]
            if path in ("", "/"):
                tgt = DIST / "index.html"
            else:
                tgt = DIST / path.lstrip("/")
            if not tgt.exists():
                bad.append((f.name, u))
            elif frag and tgt.suffix == ".html" and f'id="{frag}"' not in tgt.read_text(encoding="utf8"):
                bad.append((f.name, u))
    return bad


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    build_assets()
    build_og()
    for slug, p in sorted(pages.items()):
        build_page(p)
    write_site_files()
    bad = check_links()
    print(f"built {len(written)} html pages, {len(sitemap_urls)} in sitemap, {len(OG)} og images -> {DIST}")
    if bad:
        print("BROKEN LINKS:", len(bad))
        for b in bad[:60]:
            print("  ", b)
    left = []
    for f in sorted(DIST.glob("*.html")):
        t = f.read_text(encoding="utf8")
        for m in re.findall(r"\{\{[#^/]?[A-Z_]+\}\}|\[\[\w+\]\]", t):
            left.append((f.name, m))
    if left:
        print("UNFILLED TOKENS:", left[:30])
    long_t = []
    for slug in written:
        t = BeautifulSoup((DIST / ("index.html" if slug == "index" else slug + ".html")).read_text(encoding="utf8"), "html.parser")
        ti = t.title.string if t.title else ""
        de = t.find("meta", attrs={"name": "description"})
        if len(ti) > 60 or (de and len(de["content"]) > 155) or (de and len(de["content"]) < 40):
            long_t.append((slug, len(ti), len(de["content"]) if de else 0))
    if long_t:
        print("title/desc length issues:", long_t)


if __name__ == "__main__":
    main()
