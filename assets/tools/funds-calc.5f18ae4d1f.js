(function(){var b=document.getElementById('fp-tool');if(!b)return;
/* ECB euro reference rates of 15 Dec 2026, crossed via the euro (INR 98.7385 per EUR). */
var FX={EUR:98.74,GBP:117.99,USD:92.00,CAD:63.74,AUD:59.26},SY={EUR:'€',GBP:'£',USD:'$',CAD:'CAD ',AUD:'AUD '};
var CA=[23448,29192,35888,43572,49419,55736,62054];
function g(i){return document.getElementById(i)}function o(k){return b.querySelector('[data-o="'+k+'"]')}
function n(i){var x=parseFloat(g(i).value);return x>0?x:0}
function N(x,c){return SY[c]+(Math.round(x*100)/100).toLocaleString('en-US',{maximumFractionDigits:2})}
function L(x){x=Math.round(x);return x>=1e7?'₹'+(x/1e7).toFixed(2)+' crore':x>=1e5?'₹'+(x/1e5).toFixed(1)+' lakh':'₹'+x.toLocaleString('en-IN')}
/* Each rule: c currency, t tuition-field label (or ''), d dependants allowed, f(m months,t tuition,d dependants) -> lines, h holding rule, a accepted, s sources */
var R={
uk:{c:'GBP',t:'Unpaid first-year course fee on your CAS (£)',d:1,f:function(m,t,d){var L9=Math.min(9,Math.max(1,Math.round(m))),lon=g('fp-loc').value==='lon',a=lon?1570:1203,e=lon?845:680,r=[['Living costs: '+N(a,'GBP')+' a month × '+L9+' month'+(L9>1?'s':''),a*L9]];if(t)r.push(['Unpaid first-year course fee',t]);if(d&&g('fp-ok').checked)r.push(['Dependants: '+d+' × '+N(e,'GBP')+' a month × '+L9,d*e*L9]);return r},
 h:'Hold the money for at least <strong>28 consecutive days</strong>; the 28-day period must end within <strong>31 days</strong> of the day you apply. If the balance dips below the amount on any day, the count restarts.',
 a:['Savings or fixed deposits in your name or your parents’ names (parents’ funds need a consent letter and proof of relationship)','An education loan sanction letter from a regulated lender','Official financial sponsorship from a government or recognised organisation','Not accepted: shares, mutual funds, crypto and gold','Not accepted: accounts of uncles, cousins or other relatives','Not accepted: funds that dip below the amount during the 28 days'],
 s:'<a href="https://www.gov.uk/student-visa/money" rel="noopener">GOV.UK: money you need</a> and <a href="https://www.gov.uk/student-visa/family-members" rel="noopener">family members</a>, checked 15 Dec 2026 (applications from 30 Nov 2026). Guide: <a href="/theabroadmentor-website/uk-student-visa-financial-proof-28-day-rule.html">UK 28-day funds rule</a>.'},
canada:{c:'CAD',t:'First-year tuition (CAD)',d:1,f:function(m,t,d){var k=d+1,v=k<=7?CA[k-1]:CA[6]+(k-7)*6318,r=[['Living costs for '+k+' person'+(k>1?'s':'')+' (outside Quebec)',v]];if(t)r.push(['First-year tuition',t]);return r},
 h:'No fixed holding period. IRCC lists six months of bank statements showing the source of income as one kind of proof. Add the cost of travel to Canada and back.',
 a:['A Canadian GIC (Guaranteed Investment Certificate): the most common route for Indian students','A receipt for first-year tuition (and housing) already paid','An education loan from a bank, or proof of a scholarship','Six months of bank statements showing the source of income, or a letter and ID from the person supporting you'],
 s:'<a href="https://www.canada.ca/en/immigration-refugees-citizenship/services/study-canada/study-permit/get-documents/financial-support.html" rel="noopener">IRCC: proof of financial support</a> (applications from 1 Sept 2026), checked 15 Dec 2026. Guide: <a href="/theabroadmentor-website/canada-student-visa-from-india.html">Canada student visa</a>.'},
australia:{c:'AUD',t:'',d:0,f:function(){return[['Financial capacity: 12 months’ living costs',29710]]},
 h:'Our guides give no holding period. From 2 Oct 2026 most students must not bring family members unless exempt, so this is the amount for you alone.',
 a:['Our guides do not list the accepted evidence yet: check the Home Affairs financial capacity rules before you apply'],
 s:'<a href="https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/student-500" rel="noopener">Home Affairs: Student visa (500)</a>, via our <a href="/theabroadmentor-website/australia-student-visa-and-485.html">Australia student visa guide</a> (updated 9 Dec 2026).'},
germany:{c:'EUR',t:'',d:0,f:function(){return[['Blocked account for the first year: €992 a month × 12',11904]]},
 h:'Fund the blocked account before your visa appointment. After you arrive, no more than <strong>€992 a month</strong> is released to you.',
 a:['A blocked account with an approved provider','A formal obligation letter from a sponsor in Germany','An eligible scholarship','In some cases, an education loan'],
 s:'<a href="https://india.diplo.de/in-en/service/2756350" rel="noopener">German Missions in India: student visa</a>, checked 15 Dec 2026. Guide: <a href="/theabroadmentor-website/germany-student-visa-from-india.html">Germany student visa</a>.'},
usa:{c:'USD',t:'Estimated expenses on your Form I-20, first year ($)',d:0,f:function(m,t){return[['First year on your I-20 (the university’s cost of attendance)',t]]},
 h:'There is no fixed national amount. Show liquid funds or a sanctioned education loan covering at least the first year on your I-20, with a clear plan for the later years.',
 a:['An education loan sanction letter','Bank statements','Sponsor documents'],
 s:'Our <a href="/theabroadmentor-website/guide-usa.html">USA cost guide</a> and <a href="/theabroadmentor-website/us-consulate-hyderabad-f1-visa-interview.html">F-1 interview guide</a> (updated 15 and 9 Dec 2026); <a href="https://studyinthestates.dhs.gov/students/prepare/students-and-the-form-i-20" rel="noopener">DHS Study in the States: Form I-20</a>.'},
ireland:{c:'EUR',t:'First-year course fee (€)',d:0,f:function(m,t){var y=Math.max(1,Math.ceil(m/12)),r=[['Living costs: €10,000 × '+y+' year'+(y>1?'s':'')+' of study',10000*y]];if(t)r.push([t>6000?'Fees to pay before you apply (at least €6,000)':'Fees to pay before you apply (the full fee, as it is under €6,000)',Math.min(t,6000)>=6000?6000:t]);return r},
 h:'You must show access to €10,000 for each year of study. Where fees are over €6,000, pay at least €6,000 before you apply; under €6,000, pay all of it. Keep your bank statements clean and easy to verify.',
 a:['Our guides do not list the accepted evidence types yet: check the Irish Immigration Service before you apply'],
 s:'<a href="https://www.irishimmigration.ie/reminder-on-student-finance-requirements-from-30-june-2025/" rel="noopener">Irish Immigration: student finances</a>, via our <a href="/theabroadmentor-website/ms-in-ireland-cost-for-indian-students.html">MS in Ireland cost guide</a> (updated 9 Dec 2026).'},
france:{c:'EUR',t:'',d:0,f:function(m){var k=Math.max(1,Math.round(m));return[['€877.50 a month × '+k+' month'+(k>1?'s':''),877.5*k]]},
 h:'From 1 Aug 2026 the minimum is €877.50 a month (up from €615). Confirm with your consulate how many months it expects.',
 a:['Savings','A guarantor','A scholarship','Other documents Campus France accepts'],
 s:'<a href="https://www.singapour.campusfrance.org/student-visa-changes-effective-from-01-august-2026" rel="noopener">Campus France: visa changes from 1 Aug 2026</a>, checked 22 Oct 2026. Guide: <a href="/theabroadmentor-website/ms-in-france-cost-for-indian-students.html">MS in France cost</a>.'},
netherlands:{c:'EUR',t:'',d:0,f:function(){return[['12 months × €1,130.77 (2026 study norm)',13569.24]]},
 h:'You need enough for 12 months. The amount changes every 1 January, so check the 2027 figure if you apply next year. Your university asks for the proof.',
 a:['A bank statement in your name, dated within 3 months','A deposit to your university’s account','A scholarship declaration','A statement of financial support from a company or a private financier, with their ID and bank proof'],
 s:'<a href="https://ind.nl/en/income-requirements-study" rel="noopener">IND: income requirements for study</a> (page updated 15 June 2026), checked 15 Dec 2026. Guide: <a href="/theabroadmentor-website/ms-in-netherlands-cost-for-indian-students.html">MS in the Netherlands cost</a>.'},
dubai:{c:'',t:'',d:0,f:function(){return[]},h:'Our guides list no national proof-of-funds figure for a UAE student visa: your university sponsors the visa. Ask its admissions or visa office what it needs.',a:[],s:'Guide: <a href="/theabroadmentor-website/uae-student-visa-process-hyderabad.html">UAE student visa from Hyderabad</a>.'}};
function show(){var k=g('fp-c').value,r=R[k];[].forEach.call(b.querySelectorAll('[data-for]'),function(e){var f=e.getAttribute('data-for').split(' ');e.hidden=f.indexOf(k)<0&&!(f.indexOf('tui')>=0&&r.t)});if(r.t)g('fp-tl').textContent=r.t}
function u(){var k=g('fp-c').value,r=R[k],c=r.c,lines=r.f(n('fp-m')||12,n('fp-t'),Math.min(20,Math.round(n('fp-d')))),s=0,h='';
lines.forEach(function(l){s+=l[1];h+='<tr><th scope="row">'+l[0]+'</th><td data-label="Amount">'+N(l[1],c)+'</td><td data-label="In rupees">'+L(l[1]*FX[c])+'</td></tr>'});
o('rows').innerHTML=h;o('wrap').hidden=!lines.length;
o('amt').textContent=c?N(s,c):'No national figure';o('inr').textContent=c?'About '+L(s*FX[c])+' at ₹'+FX[c].toFixed(2)+' per '+SY[c]+'1 (ECB, 15 Dec 2026)':'';
o('miss').hidden=!(r.t&&!n('fp-t')&&k!=='ireland');o('hold').innerHTML=r.h;var A=r.a.filter(function(x){return !/^Not accepted: /.test(x)}),X=r.a.filter(function(x){return /^Not accepted: /.test(x)});function li(a){return a.map(function(x){return '<li>'+x.replace(/^Not accepted: /,'')+'</li>'}).join('')}o('types').innerHTML=li(A);o('no').innerHTML=li(X);o('no').hidden=!X.length;o('noh').hidden=!X.length;o('tw').hidden=!r.a.length;o('src').innerHTML=r.s;
o('wa').href='https://ig.me/m/alishatheabroadmentor?text='+encodeURIComponent('Hi The Abroad Mentor, please check my visa funds.\nCountry: '+g('fp-c').selectedOptions[0].text+'\nAmount from the calculator: '+(c?N(s,c)+' ('+L(s*FX[c])+')':'n/a')+'\nHow I plan to show it (savings / loan / sponsor): ')}
g('fp-c').addEventListener('change',function(){g('fp-t').value='';show()});b.addEventListener('input',u);b.addEventListener('change',u);show();u()})();
