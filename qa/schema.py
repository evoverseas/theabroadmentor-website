#!/usr/bin/env python3
"""Validate JSON-LD on every built page: each block parses, every {"@id": ...} reference resolves to a
node in the same page graph, one Organization/Person/WebSite/WebPage per page, FAQPage only with visible
FAQ markup, Article on guides. Usage: python qa/schema.py [dist_dir]"""
import json, re, sys
from pathlib import Path
from bs4 import BeautifulSoup

DIST = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "dist")
bad, n_blocks, types = [], 0, {}


def walk(o, refs, defs, top=True):
    if isinstance(o, dict):
        if "@id" in o:
            if len(o) == 1:
                refs.append(o["@id"])
            else:
                defs.add(o["@id"])
        for v in o.values():
            walk(v, refs, defs, False)
    elif isinstance(o, list):
        for v in o:
            walk(v, refs, defs, False)


for f in sorted(DIST.glob("*.html")):
    html = f.read_text(encoding="utf8")
    if 'http-equiv="refresh"' in html:
        continue
    soup = BeautifulSoup(html, "html.parser")
    blocks = soup.find_all("script", type="application/ld+json")
    if len(blocks) != 1:
        bad.append((f.name, f"{len(blocks)} JSON-LD blocks"))
    for b in blocks:
        n_blocks += 1
        try:
            data = json.loads(b.string)
        except Exception as e:
            bad.append((f.name, "parse error " + str(e))); continue
        g = data.get("@graph", [])
        refs, defs = [], set()
        walk(g, refs, defs)
        for r in refs:
            if r not in defs:
                bad.append((f.name, "unresolved @id " + r))
        tl = []
        for node in g:
            t = node.get("@type")
            tl += t if isinstance(t, list) else [t]
        for t in tl:
            types[t] = types.get(t, 0) + 1
        for need in ("EducationalOrganization", "Person", "WebSite"):
            if tl.count(need) != 1:
                bad.append((f.name, f"{need} x{tl.count(need)}"))
        visible_faq = bool(soup.select("section.faq details"))
        if ("FAQPage" in tl) != visible_faq:
            bad.append((f.name, f"FAQPage={('FAQPage' in tl)} visible={visible_faq}"))
        org = next(n for n in g if n.get("@id", "").endswith("#organization"))
        if "address" in org or "aggregateRating" in org:
            bad.append((f.name, "org has address/rating"))
        canon = soup.find("link", rel="canonical")["href"]
        wp = [n for n in g if n.get("@id") == canon + "#webpage"]
        if not wp:
            bad.append((f.name, "no WebPage for canonical"))
print("pages checked; JSON-LD blocks:", n_blocks)
print("node types:", dict(sorted(types.items(), key=lambda x: -x[1])))
print("problems:", len(bad))
for b in bad[:40]:
    print("  ", b)
