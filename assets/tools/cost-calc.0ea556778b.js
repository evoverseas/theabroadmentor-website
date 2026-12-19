(function(){var b=document.getElementById('cost-tool');if(!b)return;
/* Rates: ECB euro reference rates of 15 Dec 2026 crossed via the euro (INR 98.7385 per EUR); AED via USD at the 3.6725 peg. */
var FX={EUR:98.74,GBP:117.99,USD:92.00,CAD:63.74,AUD:59.26,AED:25.05},SY={EUR:'€',GBP:'£',USD:'$',CAD:'CAD ',AUD:'AUD ',AED:'AED '};
/* Per country: n name, c currency, o options [label, tuition per year {m:master's,b:bachelor's} ([lo,hi] or [lo,hi,'INR']), living per year [lo,hi]],
   r yearly extras, x one-off costs, y default years, k guide page, f funds rule, z not included */
var D={
uk:{n:'the UK',c:'GBP',o:[['Outside London',{m:[14500,18500],b:[17450,33600]},[14436,14436]],['London or top universities',{m:[18500,30000],b:[17450,33600]},[18840,18840]]],r:[['Immigration Health Surcharge',776,776]],x:[['Student visa fee',558,558]],y:{m:1,b:3},k:'ms-in-uk-cost-and-scholarships',f:'uk',z:'flights, deposits, the English test and any extra health surcharge if your visa runs past the course'},
usa:{n:'the USA',c:'USD',o:[['Public university, moderate city',{m:[18000,40000]},[12000,18000]],['Public university, NYC, SF or Boston',{m:[18000,40000]},[18000,28000]],['Private university, moderate city',{m:[35000,58000]},[12000,18000]],['Private university, NYC, SF or Boston',{m:[35000,58000]},[18000,28000]]],r:[['Health insurance',1500,3000],['Books and supplies',800,1500]],x:[['SEVIS I-901 fee',350,350]],y:{m:2,b:4},k:'study-in-usa',f:'usa',z:'the visa application fee (see the official US visa appointment site), flights, deposits and the English test'},
canada:{n:'Canada',c:'CAD',o:[['College or polytechnic',{m:[900000,1400000,'INR'],b:[41746,41746]},[23448,23448]],['Comprehensive university',{m:[1200000,2200000,'INR'],b:[41746,41746]},[23448,23448]],['Research university',{m:[2000000,3500000,'INR'],b:[41746,41746]},[23448,23448]]],r:[],x:[['Study permit + biometrics',235,235]],y:{m:2,b:4},k:'ms-in-canada-cost-for-indian-students',f:'ca',z:'health insurance (depends on the province), flights, deposits and the English test'},
australia:{n:'Australia',c:'AUD',o:[['Any city',{m:[30000,50000]},[29710,29710]]],r:[['OSHC health cover',600,900]],x:[['Student visa (subclass 500)',2500,2500]],y:{m:2,b:3},k:'masters-in-australia-cost-for-indian-students',f:'au',z:'flights, deposits and the English test'},
germany:{n:'Germany',c:'EUR',o:[['Public university (no tuition)',{m:[300,700],b:[300,700]},[11904,11904]],['Public university in Baden-Württemberg',{m:[3300,3700],b:[3300,3700]},[11904,11904]],['TU Munich (non-EU master’s)',{m:[8000,12000]},[11904,11904]],['Private university',{m:[10000,20000],b:[10000,20000]},[11904,11904]]],r:[],x:[['Visa fee',75,75],['Blocked account set-up',70,150]],y:{m:2,b:3},k:'ms-in-germany-cost-and-blocked-account',f:'de',z:'health insurance, the APS certificate, flights and, after Class 12, a Studienkolleg year'},
ireland:{n:'Ireland',c:'EUR',o:[['Any city',{m:[9000,30000]},[10000,10000]]],r:[],x:[['Immigration registration',300,300]],y:{m:1,b:3},k:'ms-in-ireland-cost-for-indian-students',f:'ie',z:'private medical insurance, the visa fee, flights and the English test; Dublin rents are higher'},
france:{n:'France',c:'EUR',o:[['Public university',{m:[3950,3950],b:[2902,2902]},[10530,10530]],['Private or business school',{m:[6000,18000]},[10530,10530]]],r:[],x:[],y:{m:2,b:3},k:'ms-in-france-cost-for-indian-students',f:'fr',z:'the visa fee (see France-Visas), insurance, flights and the English test'},
netherlands:{n:'the Netherlands',c:'EUR',o:[['Any city',{m:[12000,30000],b:[9000,20000]},[14012,14012]]],r:[],x:[],y:{m:2,b:3},k:'ms-in-netherlands-cost-for-indian-students',f:'nl',z:'the residence permit fee, application fees, insurance, flights and the English test'},
dubai:{n:'Dubai',c:'AED',o:[['Any campus',{m:[44625,174509],b:[45675,149106]},[26880,38640]]],r:[['Medical insurance (BITS Pilani Dubai example)',3250,3250]],x:[['Student visa (BITS Pilani Dubai example)',2900,2900]],y:{m:2,b:3},k:'top-universities-in-dubai-fees-for-indian-students',f:'ae',z:'application and caution deposits, flights and VAT on some items; visa and insurance differ by university'}};
function g(i){return document.getElementById(i)}function o(k){return b.querySelector('[data-o="'+k+'"]')}
function L(x){x=Math.round(x);return x>=1e7?'₹'+(x/1e7).toFixed(2)+' crore':x>=1e5?'₹'+(x/1e5).toFixed(1)+' lakh':'₹'+x.toLocaleString('en-IN')}
function R(a){var x=L(a[0]),y=L(a[1]),u=/ (lakh|crore)$/,m=x.match(u),n=y.match(u);return x===y?x:m&&n&&m[1]===n[1]?x.replace(u,'')+'–'+y.slice(1):x+' – '+y}
function N(x,c){return SY[c]+Math.round(x).toLocaleString('en-US')}function NR(a,c){return a[0]===a[1]?N(a[0],c):N(a[0],c)+'–'+N(a[1],c).replace(SY[c],'')}
var C=g('cc-c'),V=g('cc-l'),P=g('cc-o'),Y=g('cc-y'),T=g('cc-t'),last='';
function opts(){var d=D[C.value],h='';d.o.forEach(function(x,i){if(x[1][V.value])h+='<option value="'+i+'">'+x[0]+'</option>'});if(!h)h='<option value="0">'+d.o[0][0]+'</option>';P.innerHTML=h;P.disabled=P.options.length<2}
function u(){var d=D[C.value],c=d.c,fx=FX[c],lv=V.value,op=d.o[+P.value]||d.o[0],y=parseFloat(Y.value)||1,t=op[1][lv],own=parseFloat(T.value),tu,tn='';
g('cc-tc').textContent=SY[c].trim();
if(own>0){tu=[own*fx,own*fx];tn=N(own,c)+' a year (your figure)'}else if(t){tu=t[2]==='INR'?[t[0],t[1]]:[t[0]*fx,t[1]*fx];tn=t[2]==='INR'?R(t)+' a year (as given in rupees in our guide)':NR(t,c)+' a year'}else{tu=null}
var li=[op[2][0]*fx,op[2][1]*fx],rows=[],lo=0,hi=0,mid={t:0,l:0,x:0};
if(tu){rows.push(['Tuition × '+y+' yr',[tu[0]*y,tu[1]*y],tn]);mid.t=(tu[0]+tu[1])/2*y}
rows.push(['Living costs × '+y+' yr',[li[0]*y,li[1]*y],NR(op[2],c)+' a year']);mid.l=(li[0]+li[1])/2*y;
d.r.forEach(function(r){var a=[r[1]*fx*y,r[2]*fx*y];rows.push([r[0]+' × '+y+' yr',a,NR([r[1],r[2]],c)+' a year']);mid.x+=(a[0]+a[1])/2});
d.x.forEach(function(r){var a=[r[1]*fx,r[2]*fx];rows.push([r[0]+' (once)',a,NR([r[1],r[2]],c)]);mid.x+=(a[0]+a[1])/2});
rows.forEach(function(r){lo+=r[1][0];hi+=r[1][1]});
var y1lo=0,y1hi=0;/* first year: yearly items once + one-offs */
rows.forEach(function(r){var once=/\(once\)/.test(r[0]);y1lo+=once?r[1][0]:r[1][0]/y;y1hi+=once?r[1][1]:r[1][1]/y});
o('total').textContent=R([lo,hi]);o('y1').textContent=R([y1lo,y1hi]);
o('miss').hidden=!!tu;
var h='';rows.forEach(function(r){h+='<tr><th scope="row">'+r[0]+'</th><td data-label="In rupees">'+R(r[1])+'</td><td data-label="Figure used">'+r[2]+'</td></tr>'});o('rows').innerHTML=h;
var s=mid.t+mid.l+mid.x||1,bar=o('bar'),seg=[['t','Tuition','var(--brand,#0e5a63)'],['l','Living','var(--gold,#f2a93b)'],['x','Visa, insurance and other','var(--ink,#0f2a30)']],bh='',lg=[];
seg.forEach(function(q){var p=Math.round(mid[q[0]]/s*100);if(p>0){bh+='<span title="'+q[1]+' '+p+'%"></span>';lg.push([q,p])}});bar.innerHTML=bh;
var sp=bar.querySelectorAll('span');bar.style.cssText='display:flex;height:18px;border-radius:999px;overflow:hidden;background:#fff;margin:6px 0 8px';
lg.forEach(function(e,i){sp[i].style.cssText='display:block;height:100%;width:'+e[1]+'%;background:'+e[0][2]});
bar.setAttribute('aria-label','Cost split (middle of each range): '+lg.map(function(e){return e[0][1]+' '+e[1]+'%'}).join(', '));
o('leg').innerHTML=lg.map(function(e){return '<span class="pill"><i style="display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;background:'+e[0][2]+'"></i>'+e[0][1]+': '+e[1]+'%</span>'}).join('');
o('fx').textContent='Rupees at ₹'+fx.toFixed(2)+' per '+SY[c]+'1 (ECB reference rates, 15 Dec 2026'+(c==='AED'?', via the US dollar at AED 3.6725':'')+').';
o('funds').innerHTML=funds(d,op,lv,y,tu,fx,c);o('excl').textContent='Not included: '+d.z+'.';
var k=o('guide');k.href='/theabroadmentor-website/'+d.k+'.html';k.textContent='Where these figures come from: our '+d.n.replace('the ','')+' cost guide';
o('wa').href='https://wa.me/918309713212?text='+encodeURIComponent('Hi The Abroad Mentor, please check my study abroad budget.\nCountry: '+d.n+'\nLevel: '+(lv==='m'?"Master's":"Bachelor's")+'\nOption: '+op[0]+'\nLength: '+y+' years\nEstimated total: '+R([lo,hi])+'\nMy budget: ')}
function funds(d,op,lv,y,tu,fx,c){var t1=tu?' plus the first year’s tuition (about '+R(tu)+')':' plus the first year’s tuition';
switch(d.f){
case 'uk':var m=op[2][0]===18840?1570:1203,mo=Math.min(9,Math.round(y*12));return '<strong>'+N(m*mo,'GBP')+'</strong> for living costs ('+N(m,'GBP')+' a month × '+mo+' months, about '+L(m*mo*fx)+')'+t1+', held for 28 days. Applications from 30 Nov 2026 (GOV.UK).';
case 'ca':return '<strong>CAD 23,448</strong> for living costs (about '+L(23448*fx)+'), usually as a GIC,'+t1+' and travel. Applications from 1 Sept 2026 (IRCC).';
case 'au':return '<strong>AUD 29,710</strong> for a year’s living costs (about '+L(29710*fx)+'), the Home Affairs financial capacity figure.';
case 'de':return '<strong>€11,904</strong> in a blocked account for the first year (about '+L(11904*fx)+'), released at €992 a month (German Missions in India).';
case 'ie':return '<strong>€10,000</strong> a year for living costs (about '+L(10000*fx)+'), and at least €6,000 of your fees paid before you apply (all of it if fees are under €6,000) (Irish Immigration).';
case 'fr':return '<strong>€877.50 a month</strong> (€10,530 for 12 months, about '+L(10530*fx)+'), from 1 Aug 2026 (Campus France).';
case 'nl':return '<strong>€1,167.64 a month</strong> from 1 Jan 2027 (<strong>€14,011.68</strong> for 12 months, about '+L(14011.68*fx)+') (IND 2027 norm; 2026 was €1,130.77/mo).';
case 'usa':return 'No fixed figure: show liquid funds or a sanctioned loan covering at least the first year on your <strong>Form I-20</strong> (the university’s cost of attendance). Your first-year estimate here is '+o('y1').textContent+'.';
default:return 'Our guides list no national funds figure: your university sponsors the UAE student visa. Ask it what it needs.'}}
function lvl(){var d=D[C.value];Y.value=String(d.y[V.value]);if(!Y.value)Y.value='2'}
C.addEventListener('change',function(){T.value='';opts();lvl();u()});V.addEventListener('change',function(){opts();lvl();u()});
b.addEventListener('input',u);b.addEventListener('change',u);opts();lvl();u()})();
