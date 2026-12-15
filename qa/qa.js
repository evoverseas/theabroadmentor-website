// Playwright QA on every built page at phone (390x844) and desktop (1280x800):
// horizontal overflow, console errors, failed requests, exactly one <h1>, no visible "{{" or "[[".
// Usage: (cd dist && python -m http.server 8765) &  node qa/qa.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const DIST = process.env.QA_DIST || path.join(__dirname, '..', 'dist');
const BASE = process.env.BASE || 'http://localhost:8765';
(async () => {
  const pages = fs.readdirSync(DIST).filter(f => f.endsWith('.html') && !fs.readFileSync(path.join(DIST, f), 'utf8').includes('http-equiv="refresh"'));
  const browser = await chromium.launch();
  const bad = [];
  for (const [w, h, label] of [[390, 844, 'phone'], [1280, 800, 'desktop']]) {
    const ctx = await browser.newContext({ viewport: { width: w, height: h } });
    const page = await ctx.newPage();
    const errs = [];
    page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.type() + ' ' + m.text()); });
    page.on('pageerror', e => errs.push('pageerror ' + e.message));
    page.on('requestfailed', r => errs.push('requestfailed ' + r.url()));
    page.on('response', r => { if (r.status() >= 400) errs.push('http ' + r.status() + ' ' + r.url()); });
    for (const f of pages) {
      errs.length = 0;
      await page.goto(BASE + '/' + f, { waitUntil: 'load' });
      await page.waitForTimeout(120);
      const m = await page.evaluate(() => {
        const se = document.scrollingElement, wide = [];
        document.querySelectorAll('body *').forEach(e => {
          const r = e.getBoundingClientRect();
          if (r.width && r.right > innerWidth + 1 && !e.closest('.ab-table-wrap,.mmenu,[hidden]') && getComputedStyle(e).position !== 'fixed') wide.push(e.tagName + '.' + e.className + ' ' + Math.round(r.right));
        });
        const txt = document.body.innerText;
        return { sw: se.scrollWidth, iw: innerWidth, h1: document.querySelectorAll('h1').length, wide: wide.slice(0, 3),
          tok: (txt.match(/\{\{|\[\[|\}\}|\]\]/g) || []).length };
      });
      if (m.sw > m.iw || m.wide.length || errs.length || m.h1 !== 1 || m.tok) bad.push({ label, f, m, errs: errs.slice() });
    }
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(bad, null, 1));
  console.log('checked', pages.length, 'pages x 2 viewports; problems:', bad.length);
})();
