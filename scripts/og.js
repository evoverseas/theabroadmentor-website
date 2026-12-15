// Open Graph image renderer (1200x630 JPEG, deviceScaleFactor 1). Called by build.py with a jobs file:
//   node scripts/og.js og-cache/_jobs.json
// Each job: {title, label, brand, host, out}. Fonts are inlined as data: URIs (setContent pages cannot read file://). build.py caches results in og-cache/<content-hash>.jpg,
// so only new or changed pages are rendered. Fonts and logo are read from assets/ (no network).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..');
const A = p => 'data:font/woff2;base64,' + fs.readFileSync(path.join(ROOT, 'assets', p)).toString('base64');
const LOGO = fs.readFileSync(path.join(ROOT, 'assets', 'brand', 'logo-light.svg'), 'utf8').replace('<svg ', '<svg class="logo" ');
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

const page = j => `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:Fraunces;font-weight:600;src:url(${A('fonts/fraunces-latin-600.woff2')})}
@font-face{font-family:Figtree;font-weight:400 800;src:url(${A('fonts/figtree-latin.woff2')})}
*{box-sizing:border-box}html,body{margin:0}
body{width:1200px;height:630px;overflow:hidden;position:relative;font-family:Figtree,sans-serif;color:#fff;
 background:radial-gradient(700px 420px at 100% 0,#14707b 0,rgba(20,112,123,0) 70%),#0b4a52}
.ring{position:absolute;border-radius:50%;border:3px dashed rgba(242,169,59,.28)}
.r1{width:560px;height:560px;right:-170px;top:-230px}.r2{width:880px;height:880px;right:-330px;top:-390px;border-color:rgba(255,255,255,.08)}
.star{position:absolute;right:120px;top:92px;width:74px;height:74px}
.wrap{position:absolute;inset:64px 80px 60px 80px;display:flex;flex-direction:column}
.logo{height:46px;width:auto;align-self:flex-start}
.label{align-self:flex-start;margin-top:46px;background:#f2a93b;color:#0f2a30;font-weight:800;font-size:22px;letter-spacing:.08em;text-transform:uppercase;padding:9px 18px;border-radius:999px}
h1{font-family:Fraunces,serif;font-weight:600;font-size:72px;line-height:1.08;letter-spacing:-.015em;margin:26px 0 0;max-width:980px}
.foot{margin-top:auto;display:flex;justify-content:space-between;align-items:center;font-size:24px;color:#cfe2e3;font-weight:600}
.foot b{color:#fff;font-weight:700}
.bar{position:absolute;left:0;right:0;bottom:0;height:10px;background:linear-gradient(90deg,#0e5a63,#f2a93b)}
</style></head><body>
<div class="ring r2"></div><div class="ring r1"></div>
<svg class="star" viewBox="0 0 32 32"><path d="M16 0 19 12 32 16 19 20 16 32 13 20 0 16 13 12Z" fill="#f2a93b"/></svg>
<div class="wrap">${LOGO}<div class="label">${esc(j.label)}</div><h1 id="t">${esc(j.title)}</h1>
<div class="foot"><span><b>${esc(j.host)}</b></span><span>Costs in rupees · Dated, official sources</span></div></div>
<div class="bar"></div></body></html>`;

(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  for (const j of jobs) {
    await p.setContent(page(j), { waitUntil: 'load' });
    await p.evaluate(async () => {
      await document.fonts.ready;
      const h = document.getElementById('t');
      let s = 72;
      while (h.getBoundingClientRect().height > 250 && s > 40) { s -= 2; h.style.fontSize = s + 'px'; }
    });
    let q = 82;
    await p.screenshot({ path: j.out, type: 'jpeg', quality: q });
    while (fs.statSync(j.out).size > 115000 && q > 50) { q -= 8; await p.screenshot({ path: j.out, type: 'jpeg', quality: q }); }
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
