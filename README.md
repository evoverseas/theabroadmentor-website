# The Abroad Mentor: website source

Static, mobile-first site for **The Abroad Mentor** (https://theabroadmentor.in, founder Alisha Budhani, Hyderabad). Pure Python build plus Node/Playwright for images. Output in `dist/` deploys as-is to Cloudflare Pages (`_headers`, `_redirects` included).

## Build

```bash
pip install beautifulsoup4 pillow        # build deps (fonttools brotli uharfbuzz only for scripts/brand.py)
python newsite/build.py                   # idempotent: wipes and rewrites newsite/dist/ (two runs = identical output)
python newsite/build.py --site other.json --out /tmp/test   # build with another site.json (e.g. dummy numbers)
python newsite/build.py --no-og           # never call node; use cached OG images only
```

Open Graph images (1200x630 JPEG, ~45-80 KB) are rendered by `scripts/og.js` (Playwright, deviceScaleFactor 1) only for pages whose title/label changed; results are cached in `og-cache/<content-hash>.jpg` (commit this folder so builds without node still have images). Unused cache files are pruned on a normal build.

## site.json (single source for brand and contact values)

| key | effect |
|---|---|
| `email`, `phone`, `whatsapp` | **Empty now.** Empty values hide every call/WhatsApp/email button and line (header bar, footer, contact, legal pages, JSON-LD, llms.txt). No empty `tel:`/`mailto:`/`wa.me` link is ever output: content WhatsApp buttons become Instagram DM buttons. Fill them and rebuild: they appear everywhere automatically. `whatsapp` = digits with country code, e.g. `919876543210`. |
| `form_endpoint` | If set, the form POSTs JSON there (CSP `connect-src` follows it). If empty and `whatsapp` set, the form opens WhatsApp prefilled. If both empty (now), it copies the details to the clipboard and opens `ig.me/m/<instagram handle>` with a clear message. |
| `coaching_price` | Shown where content uses `{{COACHING_PRICE}}`; empty renders "fee on request". |
| `brand`, `domain`, `instagram`, `founder`, `founder_title`, `city`, `region`, `tagline`, `theme_color` | as named |

Tokens in any page source or tool script: `{{BRAND}} {{DOMAIN}} {{DOMAIN_HOST}} {{EMAIL}} {{PHONE}} {{PHONE_TEL}} {{WHATSAPP}} {{WHATSAPP_URL}} {{INSTAGRAM}} {{IG_HANDLE}} {{IG_DM}} {{CONTACT_URL}} {{FOUNDER}} {{FOUNDER_TITLE}} {{CITY}} {{REGION}} {{YEAR}} {{COACHING_PRICE}}`.
Conditional blocks: `{{#PHONE}}shown only when phone is set{{/PHONE}}`, `{{^PHONE}}shown only when empty{{/PHONE}}` (any token name).
Placeholders in hand-written pages: `[[country_cards]] [[tool_cards]] [[popular_guides]] [[guide_index]] [[guide_jump]] [[principles]] [[founder_card]] [[founder_photo]] [[reviewed_guides]] [[faq]] [[form]] [[form_section]] [[page_meta]] [[guide_count]]`.

## Layout

```
site.json          brand + contact values
build.py           generator (tokens, layouts, JSON-LD @graph, fingerprinted assets, OG, sitemap, robots, llms, _headers)
scripts/brand.py   regenerates logo/wordmark (outlined Fraunces), favicons, apple/android/maskable icons
scripts/og.js      OG image renderer (called by build.py)
og-cache/          rendered OG images, keyed by content hash
templates/         base, header (mega menu + mobile menu), footer, enquiry form, mobile action bar
assets/css/site.css   design tokens (custom properties at :root) + all styles; minified + hashed at build (<40 KB)
assets/js/app.js      menu, dropdowns, reading progress, TOC highlight, reveal, form (deferred, ~8 KB)
assets/tools/*.js     per-page calculators (token-filled + hashed)
assets/fonts/      Figtree (body) + Fraunces 600 (headings), self-hosted OFL woff2
assets/img/        country images (300w variants generated at build). Drop a square `founder.webp` here to replace the "AB" monogram everywhere (cards, author boxes, Person schema).
assets/brand/, assets/icons/   logo, mark, favicons (stable URLs)
src/pages/         <slug>.html + <slug>.json (title, description, h1, intro, proof, faq, related, date, type, scripts; optional "published")
qa/                qa.js (all pages, 390 + 1280: overflow, console, one h1, no tokens), axe.js, schema.py (JSON-LD graph check), tools.js (calculators + form), shots.js, shots/
```

Brand tokens: teal `#0e5a63` (primary), marigold `#f2a93b` (accent fills only; text uses `#8a5300`), warm paper `#faf7f2`, ink `#0f2a30`.

Page types: `home`, `static`, `legal`, `guide`, `scholarship`, `tool`, `hub` (country hub: every guide of that country is listed as cards, derived from slugs; an existing `h2#all-guides` list in the content is upgraded in place), `redirect`.

## Verify

```bash
cd newsite/dist && python -m http.server 8765 &
cd newsite && node qa/qa.js && node qa/tools.js && python qa/schema.py
AXE=path/to/axe.min.js node qa/axe.js        # npm i axe-core
grep -rIoE "Abbacy|abbacy|Gopi|Laxmi|Himayat|99%|EV Overseas|83097|78932|83416|script\.google|MBBS" dist   # expect nothing
```
