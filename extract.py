#!/usr/bin/env python3
"""One-time (re-runnable) importer.

Reads ../website/*.html (the live Abbacy site, read-only) and writes
src/pages/<slug>.html (main content only) and src/pages/<slug>.json (metadata).
Abbacy-specific claims, addresses, reviews and promos are removed; brand,
phone, email and domain become {{TOKENS}} that build.py fills from site.json.

Pages whose JSON has "handwritten": true are never overwritten.
"""
import copy
import glob
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Comment, NavigableString

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "website"
OUT = HERE / "src" / "pages"
TOOLS = HERE / "assets" / "tools"
OUT.mkdir(parents=True, exist_ok=True)
TOOLS.mkdir(parents=True, exist_ok=True)

LOCATION = {
    "study-abroad-consultants-ameerpet", "study-abroad-consultants-dilsukhnagar",
    "study-abroad-consultants-kukatpally", "study-abroad-consultants-himayatnagar",
    "study-abroad-consultants-himayat-nagar", "study-abroad-consultants-himayathnagar",
    "himayat-nagar", "himayatnagar", "study-abroad-consultants-mahbubnagar",
    "study-abroad-consultants-telangana-districts",
}
SKIP = LOCATION | {"thank-you", "404", "contact", "index", "about-our-team", "eligibility",
                   "privacy-policy", "terms"}
REDIRECTS = {"daad-scholarship": "daad-scholarship-germany",
             "guide-daad-scholarship": "daad-scholarship-germany"}
HUBS = {"study-in-usa": "USA", "study-in-uk": "UK", "study-in-canada": "Canada",
        "study-in-australia": "Australia", "study-in-germany": "Germany",
        "study-in-ireland": "Ireland", "study-in-france": "France",
        "study-in-netherlands": "Netherlands", "study-in-dubai": "Dubai"}
LINK_REMAP = {  # old href target -> new target
    "about-our-team.html": "about.html",
    "study-abroad-consultants-himayatnagar.html": "study-abroad-consultants-hyderabad.html",
    "study-abroad-consultants-himayat-nagar.html": "study-abroad-consultants-hyderabad.html",
    "study-abroad-consultants-himayathnagar.html": "study-abroad-consultants-hyderabad.html",
    "study-abroad-consultants-ameerpet.html": "study-abroad-consultants-hyderabad.html",
    "study-abroad-consultants-dilsukhnagar.html": "study-abroad-consultants-hyderabad.html",
    "study-abroad-consultants-kukatpally.html": "study-abroad-consultants-hyderabad.html",
    "study-abroad-consultants-mahbubnagar.html": "study-abroad-consultants-hyderabad.html",
    "study-abroad-consultants-telangana-districts.html": "study-abroad-consultants-hyderabad.html",
    "himayatnagar.html": "study-abroad-consultants-hyderabad.html",
    "himayat-nagar.html": "study-abroad-consultants-hyderabad.html",
    "thank-you.html": "thank-you.html",
}

# Sentences / elements matching this are removed (Abbacy-only claims, office, promos).
DROP = re.compile(
    r"himayat|narayanaguda|\bour office|at the office|our (hyderabad )?(centre|center)|office (hours|visit|is)|visit (us|our)|walk[- ]?in|"
    r"google (business|review|maps)|\b4\.9\b|\b230 (google|reviews)|10,000\+|10,000 (\w+ )?students|since 2019|\b2019\b|\b99%|99 ?percent|"
    r"testimonial|₹0 counsel|\bfree counsel|counselling is free|counseling is free|free (profile|document|assessment|demo|diagnostic|session|practice|shortlist|"
    r"cost sheet|plan|first[- ]day|checklist|ielts|mock|eligibility)|\bat no cost\b|ev overseas|evoverseas|lakshmi|laxmi|gopi|"
    r"abbacy\.com|83097|78932|83416|info@abbacy|"
    r"whatsapp ((?-i:us)\b|a counsel|our|the team)|(ask|call|message|text|dm|email|contact|send|book|talk to|speak to|chat with|reach out to) "
    r"((?-i:us)\b|our|a counsel|an? (senior|study|uk|usa|germany|canada|australia)? ?(counsel|expert|advis))|on whatsapp|"
    r"our (counsel|team|students|clients|experts|advis|coaching|online ielts|ielts coaching|batch)|"
    r"senior (counsel|manager)|\bwe (see|saw|offer|provide|handle|help|can help|will help|run|check your|turn these|do the|don't do mbbs|do not do mbbs)\b|"
    r"\bour (free|paid)\b|(?-i:\bwith us\b|\bto us\b|\bfrom us\b)|\bcontact\b.*\bcounsel|google sheet|coaching (batch|costs|fee|is|at)\b|"
    r"first day is a free|free (advice|help|guidance|mock)|\u20b950 ?(lakh|L)\b|no office you can visit|why do students choose|use the checklist on us|including us|an office you can visit|we're open|free (visa |study abroad )?counsel|we'll|we will (compare|check|send|message|help)|book a free|here is what we can show|how we answer|we give no|pay only if you like|enrolled clients|\bour (clients|students)\b",
    re.I,
)
# Promo-ish elements removed wholesale by class
DROP_CLASSES = ["ab-observe", "ab-inline-cta", "ab-herocta", "ab-side", "ab-sidecard", "ab-reviews", "ab-reviews-cta",
                "ab-review", "ab-rv", "ab-rv__note", "ab-trustline", "ab-stars", "ab-pass", "ab-vsl", "ab-map",
                "ab-photos", "ab-visit", "ab-avatar", "ab-byline", "ab-final", "ab-hq-reviews", "ab-quote"]

BRAND_RE = re.compile(r"Abbacy Global Group|Abbacy Global|Abbacy Consultancy|Abbacy Agency|Abbacy|abbacy", re.I)
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z“\"(£€₹$<])")

LOG_DROPPED = []


def text_of(x):
    return BeautifulSoup(x, "html.parser").get_text(" ", strip=True) if isinstance(x, str) else x.get_text(" ", strip=True)


REWRITES = [
    (re.compile(r"The most common reasons we see:?"), "The most common reasons:"),
    (re.compile(r"These are the universities our students apply to most often:?"), "Universities worth looking at:"),
    (re.compile(r"\bour (Study in [A-Za-z ]+|[A-Za-z]+ guide)"), r"the \1"),
    (re.compile(r"\s+for free\b(?!\s+(public|programme|master|degree|university))", re.I), ""),
    (re.compile(r",?\s+free of charge\b", re.I), ""),
    (re.compile(r"(Collateral-free education loans) up to \u20b950 lakh"), r"\1"),
]


def clean_html_fragment(html, log_ctx=""):
    """Sentence-level cleaning of an inline HTML fragment. Returns cleaned html or ''."""
    for rx, rep in REWRITES:
        html = rx.sub(rep, html)
    pieces = SENT_SPLIT.split(html)
    kept = []
    for p in pieces:
        t = text_of(p)
        if DROP.search(t):
            LOG_DROPPED.append((log_ctx, t[:200]))
            continue
        kept.append(p)
    return " ".join(kept).strip()


BLOCK = ["p", "ul", "ol", "table", "div", "section", "li", "details", "figure", "aside", "blockquote", "h2", "h3", "h4"]


def brandify(s):
    s = re.sub(r"Hi%20Abbacy%20Global%20Group|Hi%20Abbacy", "Hi%20{{BRAND_URL}}", s)
    s = re.sub(r"Abbacy(%20| )Global(%20| )Group|Abbacy%20Global", "{{BRAND_URL}}" if "%20" in s else "{{BRAND}}", s)
    s = BRAND_RE.sub("{{BRAND}}", s)
    s = s.replace("https://abbacy.in", "{{DOMAIN}}").replace("abbacy.in", "{{DOMAIN_HOST}}")
    return s


def tokenise_contact(s):
    s = re.sub(r"wa\.me/\+?918309713212", "wa.me/{{WHATSAPP}}", s)
    s = s.replace("+918309713212", "{{PHONE_TEL}}").replace("918309713212", "{{WHATSAPP}}")
    s = re.sub(r"\+91[\s-]?83097[\s-]?13212", "{{PHONE}}", s)
    s = s.replace("info@abbacy.in", "{{EMAIL}}")
    return s


def fix_href(h):
    if h is None:
        return h
    if h.startswith("./"):
        h = "/" + h[2:] if h != "./" else "/"
    if h in ("", "/"):
        return "/"
    if h in ("/#destinations", "#destinations"):
        return "/#countries"
    if h in ("/#calculator", "#calculator") and False:
        return "/#tools"
    if h == "/#calculator":
        return "/#tools"
    base, _, frag = h.partition("#")
    if base in LINK_REMAP:
        base = LINK_REMAP[base]
        h = base + ("#" + frag if frag else "")
    if base.startswith("tel:"):
        return "tel:{{PHONE_TEL}}"
    if h == "#form-container":
        return "#enquire"
    return h


def clean_blocks(root, ctx):
    leaf = ["div", "p", "li", "td", "th", "h2", "h3", "h4", "summary", "blockquote", "small", "figcaption", "dd", "dt"]
    for el in list(root.find_all(leaf)):
        if el.parent is None:
            continue
        if el.find(BLOCK) or el.find(["input", "select", "button", "textarea", "label"]) or el.has_attr("data-o") or el.find(attrs={"data-o": True}) or el.find("a", id=True):
            continue
        inner = el.decode_contents()
        if not inner.strip():
            continue
        txt = el.get_text(" ", strip=True)
        if el.name in ("td", "th"):
            if DROP.search(txt):
                tr = el.find_parent("tr")
                LOG_DROPPED.append((ctx, "ROW:" + txt[:120]))
                (tr or el).decompose()
            continue
        if el.name in ("h2", "h3", "h4", "summary"):
            for rx, rep in REWRITES:
                new_inner = rx.sub(rep, inner)
                if new_inner != inner:
                    el.clear(); el.append(BeautifulSoup(new_inner, "html.parser")); inner = new_inner
                    txt = el.get_text(" ", strip=True)
            if DROP.search(txt):
                LOG_DROPPED.append((ctx, "HEAD:" + txt[:120]))
                el.decompose()
            continue
        new = clean_html_fragment(inner, ctx)
        if not new:
            el.decompose()
        elif new != inner.strip():
            el.clear()
            el.append(BeautifulSoup(new, "html.parser"))


def prune_empty(root):
    changed = True
    while changed:
        changed = False
        for el in list(root.find_all(["p", "li", "ul", "ol", "div", "section", "table", "tbody", "tr", "span", "aside", "details", "figure"])):
            if el.parent is None:
                continue
            if el.get("id") or el.has_attr("data-o") or el.has_attr("aria-live"):
                continue
            if el.name == "tr" and not el.find(["td", "th"]):
                el.decompose(); changed = True; continue
            if el.name in ("ul", "ol") and not el.find("li"):
                el.decompose(); changed = True; continue
            if el.name == "table" and el.find("tbody") is not None and not el.select("tbody tr") and not el.find(attrs={"data-o": True}):
                el.decompose(); changed = True; continue
            if el.name in ("table",) and not el.find("tr"):
                el.decompose(); changed = True; continue
            if el.find(["input", "select", "button", "textarea", "svg", "img", "a", "iframe", "table"]):
                continue
            if not el.get_text(strip=True):
                el.decompose(); changed = True
    # headings with nothing after them (until next heading / end)
    for h in list(root.find_all(["h2", "h3"])):
        if h.parent is None:
            continue
        nxt = h.find_next_sibling()
        # climb until a sibling exists
        if nxt is None or nxt.name in ("h2", "h3"):
            if h.name == "h3" and nxt is not None and nxt.name == "h2":
                h.decompose(); continue
            if nxt is None or nxt.name == "h2" or (h.name == "h3" and nxt.name in ("h2", "h3")):
                if nxt is None and h.parent is not root:
                    # last in its container: check following content in the whole root is also heading or none
                    pass
                h.decompose()


def extract_scripts(soup, slug):
    names = []
    for sc in list(soup.find_all("script")):
        if sc.get("src") or "ld+json" in str(sc.get("type")):
            sc.decompose(); continue
        js = sc.string or ""
        if not js.strip():
            sc.decompose(); continue
        if any(k in js for k in ("dataLayer", "clarity", "gtag", "createElement('link')", "abbacy\\.in", "location.replace", "location.href")):
            sc.decompose(); continue
        key = None
        for needle, name in (("gpa-tool", "gpa-tool"), ("emi-tool", "emi-tool"), ("bandCalc", "band-calc"), ("bcL", "band-calc"),
                             (".fyc", "first-year-cost"), ("fcTest", "ielts-fee-calc"), ("tgc_go", "telangana-check")):
            if needle in js:
                key = name; break
        if not key:
            print("  !! unknown inline script in", slug, js[:80].replace("\n", " "))
            sc.decompose(); continue
        js = tokenise_contact(js)
        js = js.replace("Hi Abbacy", "Hi {{BRAND}}").replace("Abbacy", "{{BRAND}}")
        if key == "ielts-fee-calc":
            js = js.replace('k=document.getElementById("fcCoach").checked', "k=false").replace(
                '["fcTest","fcRisk","fcCoach"]', '["fcTest","fcRisk"]')
        (TOOLS / (key + ".js")).write_text(js.strip() + "\n", encoding="utf8")
        names.append(key + ".js")
        sc.decompose()
    return sorted(set(names))


def normalise_links(root):
    for a in root.find_all("a"):
        h = a.get("href")
        if h:
            a["href"] = fix_href(h)
            for attr in ("data-cta",):
                if a.has_attr(attr):
                    del a[attr]
    for a in root.find_all(attrs={"target": True}):
        if a["target"] == "_blank":
            a["rel"] = "noopener"


def process_page(path):
    slug = path.stem
    soup = BeautifulSoup(path.read_text(encoding="utf8"), "html.parser")
    main = soup.find("main")
    if not main:
        return None
    meta = {"slug": slug}
    t = soup.title.string if soup.title else slug
    t = re.split(r"\s+\|\s+", t)[0].strip()
    meta["title"] = BRAND_RE.sub("{{BRAND}}", t)
    d = soup.find("meta", attrs={"name": "description"})
    desc = d["content"] if d else ""
    desc_c = clean_html_fragment(desc, slug + " desc")
    meta["description"] = desc_c
    h1 = main.find("h1")
    meta["h1"] = h1.get_text(" ", strip=True) if h1 else t
    hero = main.find(lambda x: x.name in ("section", "div") and x.find("h1") and x.parent is main)
    meta["eyebrow"] = ""
    meta["sub"] = ""
    meta["intro"] = ""
    meta["news"] = []
    if hero:
        eb = hero.find(class_="ab-eyebrow")
        meta["eyebrow"] = re.sub(r"\s*[\u00b7,]?\s*Himayat\w*,?\s*", " \u00b7 ", eb.get_text(" ", strip=True)).strip(" \u00b7") if eb else ""
        if DROP.search(meta["eyebrow"]):
            meta["eyebrow"] = ""
        sub = hero.find(class_="ab-hero__sub")
        if sub:
            meta["sub"] = clean_html_fragment(sub.decode_contents(), slug + " sub")
        ans = [a for a in hero.select(".ab-answer") if "ab-answer--news" not in a.get("class", [])]
        news = hero.select(".ab-answer--news")
        for a in news:
            c = clean_html_fragment(a.decode_contents().replace("<p>", "").replace("</p>", " "), slug + " news")
            if c:
                meta["news"].append(c)
        if ans:
            inner = ans[0].decode_contents().replace("<p>", "").replace("</p>", " ")
            meta["intro"] = clean_html_fragment(inner, slug + " intro")
        elif meta["sub"]:
            meta["intro"], meta["sub"] = meta["sub"], ""
    # byline
    bl = main.find(class_="ab-byline")
    tm = bl.find("time") if bl else None
    meta["date"] = tm.get("datetime") if tm else "2026-12-09"
    m = re.search(r"(\d+) min read", bl.get_text(" ") if bl else "")
    meta["read_min"] = int(m.group(1)) if m else 4
    # breadcrumbs
    crumbs = []
    nav = main.find(class_="ab-crumbs")
    if nav:
        for el in nav.find_all(["a", "span"]):
            if el.name == "span" and el.get("aria-hidden"):
                continue
            nm = el.get_text(" ", strip=True)
            crumbs.append([nm, fix_href(el.get("href")) if el.name == "a" else None])
    meta["crumbs"] = crumbs
    # proof / key facts
    proof = []
    pr = main.find(class_="ab-proof")
    note = ""
    if pr:
        for it in pr.select(".ab-proof__item"):
            a_, b_ = it.select_one(".ab-proof__num").get_text(" ", strip=True), it.select_one(".ab-proof__lbl").get_text(" ", strip=True)
            if DROP.search(a_ + " " + b_) or re.search(r"abbacy|\bfree\b|since|4\.9|google|approval|enrolled|\bour\b|\bwe\b", a_ + " " + b_, re.I):
                LOG_DROPPED.append((slug, "PROOF:" + a_ + " " + b_)); continue
            proof.append([a_, b_])
        pn = pr.find(class_="ab-press")
        note = pn.get_text(" ", strip=True) if pn else ""
    meta["proof"] = proof
    meta["proof_note"] = note
    # FAQ
    faqs = []
    fs = main.find(id="faq")
    if fs:
        for dt in fs.find_all("details"):
            q = dt.find("summary").get_text(" ", strip=True)
            a = dt.find(class_="ab-faq__a") or dt
            if DROP.search(q) or re.search(r"abbacy|near me|consultant (cost|fee)|your (fee|service)|how much do you|demo|really free\?|mock test for free|do you offer|are you|can you help|do you (help|also|offer)", q, re.I):
                LOG_DROPPED.append((slug, "FAQ-Q:" + q))
                continue
            inner = a.decode_contents().strip()
            for tag in ("<p>", "</p>"):
                pass
            soup_a = BeautifulSoup(inner, "html.parser")
            for aa in soup_a.find_all("a"):
                aa["href"] = fix_href(aa.get("href"))
            clean_blocks(soup_a, slug + " faq")
            ans_html = str(soup_a).strip()
            if len(soup_a.get_text(" ", strip=True).split()) < 4:
                LOG_DROPPED.append((slug, "FAQ-empty:" + q)); continue
            faqs.append({"q": brandify(q), "a": brandify(tokenise_contact(ans_html))})
    meta["faq"] = faqs
    # related
    rel = []
    rs = main.find(class_="ab-related")
    if rs:
        for a in rs.select("li a"):
            tx = a.get_text(" ", strip=True)
            h = fix_href(a.get("href"))
            if h in ("/", "") or "free counselling" in tx.lower() or h.startswith("http"):
                continue
            rel.append([tx, h])
    meta["related"] = rel

    # body: all content sections
    body = BeautifulSoup("", "html.parser")
    out = body.new_tag("div")
    body.append(out)
    scripts = []
    for c in main.find_all(recursive=False):
        cls = " ".join(c.get("class", []))
        if c is hero or "ab-pagemeta" in cls or "ab-proof" in cls or "ab-section--sand" in cls or "ab-final" in cls or "ab-related" in cls:
            continue
        if c.get("id") == "faq":
            continue
        if c.find(class_=re.compile(r"^ab-(reviews|rv)$")) or c.find(class_="ab-review"):
            continue
        cc = copy.copy(c)
        scripts += extract_scripts(cc, slug)
        # keep inner of wrapper(s)
        wrap = cc.find(class_="ab-article") or cc.find(class_="ab-wrap") or cc
        sec = body.new_tag("section")
        if cc.get("id"):
            sec["id"] = cc["id"]
        for ch in list(wrap.contents):
            sec.append(ch.extract() if hasattr(ch, "extract") else ch)
        out.append(sec)
    # clean
    for cm in out.find_all(string=lambda s: isinstance(s, Comment)):
        cm.extract()
    for st in out.find_all("style"):
        st.decompose()
    for cl in DROP_CLASSES:
        for el in out.find_all(class_=cl):
            el.decompose()
    for el in out.find_all(["iframe", "video", "picture"]):
        el.decompose()
    for img in out.find_all("img"):
        src = img.get("src", "")
        if re.search(r"office|avatar|vsl|logo|student_|favicon|team|ev-over", src) or True:
            img.decompose()
    for a in out.select("a[data-cta]"):
        if not a.get("data-o") and not a.get("id"):
            a.decompose()
    for a in out.select("a.ab-btn--wa"):
        if not a.get("data-o") and not a.get("id") and not a.find_parent(class_=re.compile("tl|fyc|ab-minicalc")):
            a.decompose()
    for form in out.find_all("form"):
        if not form.find_parent(class_=re.compile("tg-check|tl|fyc")):
            form.decompose()
    fc = out.find(id="fcCoach")
    if fc is not None:
        (fc.find_parent("label") or fc.parent).decompose()
    clean_blocks(out, slug)
    prune_empty(out)
    prune_empty(out)
    normalise_links(out)
    # duplicate ids/tables etc. fine. Serialise
    html = str(out)
    html = re.sub(r"^<div>|</div>$", "", html.strip())
    html = brandify(tokenise_contact(html))
    def _cls(m):
        toks = []
        for t in m.group(1).split():
            t = {"ab-btn": "btn", "ab-btn--wa": "btn--wa", "ab-btn--block": "btn--block", "ab-btn--ghost": "btn--ghost",
                 "ab-btn--dark": "btn--ghost", "ab-btn--primary": ""}.get(t, t)
            if t and t not in toks:
                toks.append(t)
        return 'class="' + " ".join(toks) + '"'
    html = re.sub(r'class="([^"]*)"', _cls, html)
    html = re.sub(r"\s+data-cta=\"[^\"]*\"", "", html)
    # scripts living outside <main> (e.g. the first-year-cost calculator) belong to the page if its element survived
    trig = {"first-year-cost": 'class="fyc"', "gpa-tool": 'id="gpa-tool"', "emi-tool": 'id="emi-tool"',
            "band-calc": 'id="bandCalc"', "ielts-fee-calc": 'id="fcTest"', "telangana-check": 'id="tgc_go"'}
    scripts += extract_scripts(copy.copy(soup), slug)
    scripts = sorted({s_ for s_ in scripts if trig.get(s_[:-3], "@@") in html})
    meta["scripts"] = scripts
    # type
    if slug in HUBS:
        meta["type"] = "hub"; meta["country"] = HUBS[slug]
    elif slug in ("cgpa-to-gpa-converter", "ielts-band-score-calculator", "education-loan-emi-calculator"):
        meta["type"] = "tool"
    elif "scholarship" in slug:
        meta["type"] = "scholarship"
    else:
        meta["type"] = "guide"
    # description fallback
    for k in ("intro", "sub"):
        meta[k] = brandify(tokenise_contact(meta[k]))
    meta["news"] = [brandify(tokenise_contact(n)) for n in meta["news"]]
    if not meta["description"]:
        meta["description"] = text_of(meta["intro"])
    meta["description"] = brandify(tokenise_contact(meta["description"]))
    meta["h1"] = brandify(meta["h1"])
    meta["crumbs"] = [[brandify(n), u] for n, u in crumbs]
    return meta, html


COACHING_PRICES = {
    "ielts-coaching-in-hyderabad": ["\u20b95,000"], "gre-coaching-hyderabad": ["\u20b912,000\u2013\u20b916,000"],
    "pte-academic-coaching-hyderabad": ["\u20b96,500\u2013\u20b98,500", "\u20b96,500"],
    "ielts-band-score-calculator": ["\u20b95,000"], "ielts-exam-fee-in-india": ["\u20b95,000"],
}
OVERRIDES = {
    "student-visa-consultants-in-hyderabad": {
        "title": "Student Visa Consultants in Hyderabad",
        "description": "Student visa help in Hyderabad for the USA, UK, Canada, Australia, Germany and Ireland: funds and document checks, forms and mock interviews.",
        "intro": "{{BRAND}} helps students in Hyderabad prepare a student visa file for the USA, UK, Canada, Australia, Germany or Ireland: funds and documents checked against each country's rules, forms reviewed before submission, and interview practice. No consultant can guarantee a visa; the embassy decides.",
    },
    "how-to-choose-study-abroad-consultant-hyderabad": {
        "intro": "<strong>Compare at least two consultants with the 10-point checklist below.</strong> Ask for fees in writing, ask who will handle your file, never pay tuition into a consultant's account, and walk away from anyone who guarantees admission or a visa. This page describes business models, not any one firm.",
    },
    "ielts-coaching-in-hyderabad": {"title": "IELTS Coaching in Hyderabad: Live Online Classes", "h1": "IELTS coaching in Hyderabad: live online classes",
        "description": "Live online IELTS coaching from Hyderabad: Academic and General Training, full-length mock tests, 1-on-1 speaking evaluations and essay feedback."},
    "gre-coaching-hyderabad": {"description": "Online GRE coaching from Hyderabad for the shorter 2-hour GRE: Quant shortcuts, Verbal practice, timed mocks and US admissions guidance."},
}


def apply_coaching(slug, meta, html):
    prices = COACHING_PRICES.get(slug)
    if prices:
        def f(x):
            for pr in prices:
                x = x.replace(pr, "{{COACHING_PRICE}}")
            return x
        html = f(html)
        for k in ("title", "h1", "description", "sub", "intro"):
            meta[k] = f(meta.get(k, ""))
        for q in meta.get("faq", []):
            q["q"], q["a"] = f(q["q"]), f(q["a"])
    for k in ("title", "h1", "description"):
        meta[k] = re.sub(r"\s*\+\s*Free Demo|,?\s*first day free|\s*\+?\s*free demo", "", meta.get(k, ""), flags=re.I)
    meta.update(OVERRIDES.get(slug, {}))
    return meta, html


def write_redirect(slug, target):
    meta = {"slug": slug, "type": "redirect", "redirect": target + ".html", "title": "Redirecting to DAAD scholarship guide",
            "description": "This page has moved to the DAAD scholarship Germany guide.", "h1": "Redirecting...", "handwritten": False}
    (OUT / f"{slug}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf8")
    (OUT / f"{slug}.html").write_text("", encoding="utf8")


def main():
    files = sorted(SRC.glob("*.html"))
    n = 0
    for f in files:
        slug = f.stem
        jpath = OUT / f"{slug}.json"
        if jpath.exists():
            try:
                if json.loads(jpath.read_text(encoding="utf8")).get("handwritten"):
                    continue
            except Exception:
                pass
        if slug in REDIRECTS:
            write_redirect(slug, REDIRECTS[slug]); n += 1; continue
        if slug in SKIP:
            continue
        r = process_page(f)
        if not r:
            print("no main:", slug); continue
        meta, html = r
        meta, html = apply_coaching(slug, meta, html)
        jpath.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf8")
        (OUT / f"{slug}.html").write_text(html, encoding="utf8")
        n += 1
    print("pages extracted:", n)
    with open(HERE / "qa" / "extract-dropped.log", "w", encoding="utf8") as fh:
        for c, t in LOG_DROPPED:
            fh.write(f"{c}\t{t}\n")
    print("dropped fragments:", len(LOG_DROPPED), "(see qa/extract-dropped.log)")


if __name__ == "__main__":
    main()
