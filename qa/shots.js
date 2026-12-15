// Screenshots: node qa/shots.js <width> <height> <full 0|1> slug=out.png ...  (needs the preview server on :8765)
// Full-page shots scroll through the page first so lazy images and reveal animations have run.
const { chromium } = require('playwright');
(async () => {
  const [,, w, h, full, ...pairs] = process.argv;
  const b = await chromium.launch();
  const c = await b.newContext({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 });
  const p = await c.newPage();
  for (const pair of pairs) {
    const [slug, out] = pair.split('=');
    await p.goto('http://localhost:8765/' + slug, { waitUntil: 'load' });
    if (full === '1') {
      const H = await p.evaluate(() => document.documentElement.scrollHeight);
      for (let y = 0; y < H; y += 500) { await p.evaluate(v => window.scrollTo(0, v), y); await p.waitForTimeout(60); }
      await p.evaluate(() => window.scrollTo(0, 0)); await p.waitForTimeout(700);
    } else await p.waitForTimeout(300);
    await p.screenshot({ path: out, fullPage: full === '1' });
  }
  await b.close();
})();
