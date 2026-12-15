// Accessibility audit with axe-core (install separately: npm i axe-core). Usage: AXE=path/to/axe.min.js node qa/axe.js [pages...]
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const AXE = process.env.AXE || require.resolve('axe-core/axe.min.js');
(async () => {
  const DIST = process.env.QA_DIST || path.join(__dirname, '..', 'dist');
  const pages = process.argv.slice(2).length ? process.argv.slice(2) : fs.readdirSync(DIST).filter(f => f.endsWith('.html') && !fs.readFileSync(path.join(DIST, f), 'utf8').includes('http-equiv="refresh"'));
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 390, height: 844 } }); const p = await ctx.newPage();
  const agg = {};
  for (const f of pages) {
    await p.goto((process.env.BASE || 'http://localhost:8765') + '/' + f); await p.addScriptTag({ path: AXE });
    const r = await p.evaluate(async () => await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] }));
    for (const v of r.violations) { (agg[v.id] = agg[v.id] || { impact: v.impact, pages: [], sample: v.nodes[0].html.slice(0, 160) }).pages.push(f); }
  }
  for (const [id, v] of Object.entries(agg)) console.log(id, v.impact, v.pages.length, v.pages.slice(0, 3).join(','), '\n   ', v.sample);
  console.log('axe done, rules violated:', Object.keys(agg).length);
  await b.close();
})();
