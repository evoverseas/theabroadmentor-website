#!/usr/bin/env python3
"""One-time brand asset generator (re-runnable). Writes:

  assets/brand/mark.svg          monogram (rounded tile, flight path, guiding star)
  assets/brand/logo.svg          mark + "The Abroad Mentor" wordmark, outlined (dark text)
  assets/brand/logo-light.svg    same, light text for dark backgrounds
  assets/brand/logo-512.png      square mark for JSON-LD / social profiles
  assets/icons/favicon.svg, apple-touch-icon.png (180), icon-192.png, icon-512.png,
  maskable-512.png, favicon.ico (16+32)

Needs: pip install fonttools brotli uharfbuzz pillow; node + playwright (PNG renders).
Usage: python newsite/scripts/brand.py
"""
import io
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BRAND = HERE / "assets" / "brand"
ICONS = HERE / "assets" / "icons"
FONT = HERE / "assets" / "fonts" / "fraunces-latin-600.woff2"

TEAL, MARIGOLD, INK, WHITE = "#0e5a63", "#f2a93b", "#0f2a30", "#ffffff"

# 32x32 artwork without the tile, so it can be placed on any background
GLYPH = (f'<path d="M8 24.5C10.5 18 14.5 14.3 19 13.2" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
         f'<path d="M23.2 3.6 24.9 7.5 28.8 9.2 24.9 10.9 23.2 14.8 21.5 10.9 17.6 9.2 21.5 7.5Z" fill="{MARIGOLD}"/>')
MARK = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><title>The Abroad Mentor</title>'
        f'<rect width="32" height="32" rx="8" fill="{TEAL}"/>{GLYPH}</svg>')


def text_path(text, size):
    """Outline text with harfbuzz shaping (kerning) + fontTools glyph outlines."""
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    ft = TTFont(str(FONT))
    buf = io.BytesIO(); ft.flavor = None; ft.save(buf); data = buf.getvalue()
    face = hb.Face(data); font = hb.Font(face)
    upem = face.upem
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties()
    hb.shape(font, b, {"kern": True, "liga": True})
    gs = ft.getGlyphSet(); order = ft.getGlyphOrder()
    sc = size / upem
    x = 0; parts = []
    for info, pos in zip(b.glyph_infos, b.glyph_positions):
        name = order[info.codepoint]
        pen = SVGPathPen(gs)
        tp = TransformPen(pen, (sc, 0, 0, -sc, (x + pos.x_offset) * sc, 0))
        gs[name].draw(tp)
        d = pen.getCommands()
        if d:
            parts.append(d)
        x += pos.x_advance
    asc = ft["hhea"].ascent * sc
    return " ".join(parts), x * sc, asc


def round_path(d):
    import re
    return re.sub(r"-?\d+\.\d+", lambda m: f"{float(m.group(0)):.1f}".rstrip("0").rstrip("."), d)


def wordmark(color):
    size = 22
    d, w, asc = text_path("The Abroad Mentor", size)
    d = round_path(d)
    gap = 10
    W = 32 + gap + w
    # baseline so that cap height sits centred on the 32px mark (cap height ~ 0.7em)
    base = 16 + size * 0.35
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} 32" width="{W:.0f}" height="32">'
            f'<title>The Abroad Mentor</title>'
            f'<rect width="32" height="32" rx="8" fill="{TEAL}"/>{GLYPH}'
            f'<path transform="translate({32 + gap} {base:.2f})" fill="{color}" d="{d}"/></svg>'), W


def render_pngs(jobs):
    """jobs: list of (svg_markup, size, out_path, background_or_None)"""
    js = r"""
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const jobs=JSON.parse(fs.readFileSync(0,'utf8'));const b=await chromium.launch();
for(const j of jobs){const p=await b.newPage({viewport:{width:j.size,height:j.size},deviceScaleFactor:1});
await p.setContent(`<html><body style="margin:0;background:${j.bg||'transparent'}">${j.svg.replace('<svg ','<svg width="'+j.size+'" height="'+j.size+'" ')}</body></html>`);
await p.screenshot({path:j.out,omitBackground:!j.bg});await p.close();}
await b.close();})();"""
    payload = json.dumps([{"svg": s, "size": z, "out": str(o), "bg": bg} for s, z, o, bg in jobs])
    subprocess.run(["node", "-e", js], input=payload, text=True, check=True, cwd=HERE)


def main():
    BRAND.mkdir(parents=True, exist_ok=True); ICONS.mkdir(parents=True, exist_ok=True)
    (BRAND / "mark.svg").write_text(MARK + "\n", encoding="utf8")
    (ICONS / "favicon.svg").write_text(MARK + "\n", encoding="utf8")
    dark, w = wordmark(INK)
    light, _ = wordmark(WHITE)
    (BRAND / "logo.svg").write_text(dark + "\n", encoding="utf8")
    (BRAND / "logo-light.svg").write_text(light + "\n", encoding="utf8")
    # full-bleed square (iOS rounds corners itself; maskable keeps art inside the 80% safe zone)
    full = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" fill="{TEAL}"/><g transform="translate(3.2 3.2) scale(.8)">{GLYPH}</g></svg>'
    mask = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" fill="{TEAL}"/><g transform="translate(7.2 7.2) scale(.55)">{GLYPH}</g></svg>'
    tmp16, tmp32 = BRAND / "_16.png", BRAND / "_32.png"
    render_pngs([
        (full, 180, ICONS / "apple-touch-icon.png", TEAL),
        (MARK, 192, ICONS / "icon-192.png", None),
        (MARK, 512, ICONS / "icon-512.png", None),
        (mask, 512, ICONS / "maskable-512.png", TEAL),
        (full, 512, BRAND / "logo-512.png", TEAL),
        (MARK, 16, tmp16, None), (MARK, 32, tmp32, None),
    ])
    from PIL import Image
    im32 = Image.open(tmp32).convert("RGBA"); im16 = Image.open(tmp16).convert("RGBA")
    im32.save(ICONS / "favicon.ico", sizes=[(16, 16), (32, 32)], append_images=[im16])
    tmp16.unlink(); tmp32.unlink()
    for old in ("icon.svg",):
        if (ICONS / old).exists():
            (ICONS / old).unlink()
    print("brand assets written; wordmark width", round(w))


if __name__ == "__main__":
    sys.exit(main())
