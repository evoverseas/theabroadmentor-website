const { chromium } = require('playwright');
(async () => {
  const B = process.env.BASE || 'http://localhost:8765';
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, permissions: ['clipboard-read', 'clipboard-write'] }); const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  await p.goto(B + '/cgpa-to-gpa-converter.html'); console.log('gpa', await p.textContent('[data-o=a]'), await p.getAttribute('[data-o=wa]', 'href'));
  await p.goto(B + '/education-loan-emi-calculator.html'); console.log('emi', await p.textContent('[data-o=emi]'), await p.textContent('[data-o=tot]'));
  await p.goto(B + '/ielts-band-score-calculator.html'); console.log('band', await p.textContent('#bcBand'), await p.textContent('#bcAvg'));
  await p.goto(B + '/study-in-uk.html'); console.log('fyc', await p.textContent('.fyc [data-o=inr]'));
  await p.goto(B + '/ielts-exam-fee-in-india.html'); console.log('fee', await p.textContent('#fcTotal'), await p.textContent('#fcBreak'));
  await p.goto(B + '/telangana-overseas-scholarship.html'); 
  await p.selectOption('#tgc_cat', 'sc'); await p.selectOption('#tgc_inc', 'below'); await p.selectOption('#tgc_marks', await p.$eval('#tgc_marks option:nth-child(2)', o => o.value)); await p.selectOption('#tgc_adm', await p.$eval('#tgc_adm option:nth-child(2)', o => o.value)); await p.selectOption('#tgc_country', 'USA'); await p.click('#tgc_go'); console.log('tg', (await p.textContent('#tgc_out')).slice(0, 160));
  await p.goto(B + '/eligibility.html');
  await p.selectOption('#edu', 'masters'); await p.selectOption('#country', 'UK'); await p.selectOption('#budget', 'loan'); await p.selectOption('#english', 'without'); await p.click('#elig button[type=submit]'); await p.waitForTimeout(300);
  console.log('elig', (await p.textContent('#elig-out')).slice(0, 300));
  // enquiry form: endpoint -> POST, else WhatsApp, else copy details + Instagram DM (fetch/sendBeacon stubbed)
  await p.goto(B + '/contact.html'); await p.evaluate(() => { window.fetch = () => Promise.resolve({}); navigator.sendBeacon = () => true; });
  await p.click('#enquiry button[type=submit]'); console.log('empty submit msg:', await p.textContent('.fmsg'));
  await p.fill('#f-name', 'Test Student'); await p.fill('#f-phone', '9876543210'); await p.selectOption('#f-country', 'UK');
  const [pop] = await Promise.all([p.waitForEvent('popup', { timeout: 3000 }).catch(() => null), p.click('#enquiry button[type=submit]')]);
  console.log('popup', pop ? pop.url().slice(0, 140) : 'none');
  console.log('form msg:', await p.textContent('.fmsg'));
  console.log('clipboard:', JSON.stringify((await p.evaluate(() => navigator.clipboard.readText().catch(e => 'ERR ' + e))).slice(0, 160)));
  console.log('errs', errs);
  await b.close();
})();
