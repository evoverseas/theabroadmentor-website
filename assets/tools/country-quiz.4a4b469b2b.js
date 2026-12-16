(function(){var f=document.getElementById('cq-form');if(!f)return;
/* Transparent rules: every point comes with its reason. m = lowest first-year estimate (master's, cheapest option) from the study abroad cost calculator, ECB rates of 15 Dec 2026, in rupees lakh. */
var C={uk:['UK','study-in-uk','ms-in-uk-cost-and-scholarships',35.7],usa:['USA','study-in-usa','guide-usa',30.0],canada:['Canada','study-in-canada','ms-in-canada-cost-for-indian-students',24.1],australia:['Australia','study-in-australia','masters-in-australia-cost-for-indian-students',37.2],germany:['Germany','study-in-germany','ms-in-germany-cost-and-blocked-account',12.2],ireland:['Ireland','study-in-ireland','ms-in-ireland-cost-for-indian-students',19.1],france:['France','study-in-france','ms-in-france-cost-for-indian-students',14.3],netherlands:['the Netherlands','study-in-netherlands','ms-in-netherlands-cost-for-indian-students',25.2],dubai:['Dubai','study-in-dubai','top-universities-in-dubai-fees-for-indian-students',19.5]};
var K=Object.keys(C),WK='Very';
var RULES={
marks:{hi:{uk:[1,'Many UK merit scholarships ask for about 60–68%+'],usa:[1,'US merit scholarships of $5,000–30,000 a year go to strong GPAs'],germany:[1,'Public universities are competitive; strong marks help']},
 mid:{uk:[1,'Several UK scholarships ask about 60–65%+ (e.g. Chester 60%+, Hertfordshire about 65%+)'],germany:[-1,'Public universities are competitive, with strict deadlines']},
 lo:{germany:[-2,'Public universities are competitive, with strict deadlines'],uk:[0,'Most UK merit scholarships in our guide ask 60%+']}},
eng:{e65:{uk:[1,'Meets the usual 6.5 for a master’s'],usa:[1,'Meets the lower end of the usual 6.5–7.5'],canada:[1,'Meets the lower end of the usual 6.5–7.0'],australia:[1,'Above the visa’s 6.0'],germany:[1,'Meets the usual 6.0–6.5'],ireland:[1,'Meets the usual 6.0–6.5']},
 e60:{australia:[1,'Meets the visa’s IELTS 6.0'],germany:[1,'Universities usually ask 6.0–6.5'],ireland:[1,'Universities usually ask 6.0–6.5'],uk:[0,'Master’s courses usually ask 6.5'],usa:[-1,'Universities usually ask 6.5–7.5'],canada:[-1,'Universities usually ask 6.5–7.0 for a master’s']},
 none:{uk:[1,'Many universities accept Class 12 English marks or an MOI letter'],dubai:[1,'Several campuses accept Class 12 English marks instead of IELTS'],canada:[0,'Some universities waive the test, but the PGWP later needs CLB 7'],australia:[-1,'The student visa needs IELTS 6.0 or an equivalent score'],usa:[-1,'Universities usually ask for an English test score']}},
course:{stem:{usa:[2,'The 24-month STEM OPT extension is for STEM degrees only'],germany:[1,'English-taught data science master’s at tuition-free public universities'],netherlands:[1,'TU Delft, TU Eindhoven and Twente are strong in engineering and tech']},
 biz:{france:[1,'Grandes Écoles are known for management and finance'],uk:[1,'A 1-year master’s saves a year of fees and living costs'],dubai:[1,'Business, IT and finance are among the biggest graduate employers']},other:{}},
time:{asap:{germany:[1,'Summer semester 2027 windows open from early December at many universities, if your APS, documents and English are ready'],australia:[-1,'Sydney’s Semester 1 2027 closed on 1 Dec 2026'],uk:[-1,'January 2027 is very late now'],canada:[-1,'January 2027 is very late now']},
 sep:{uk:[1,'September 2027 is open: the best target'],usa:[1,'Fall 2027 is open'],canada:[1,'September 2027 is open: the best target'],germany:[1,'Winter semester 2027 is open'],ireland:[1,'September 2027 is open for Europe'],france:[1,'September 2027 is open for Europe'],netherlands:[1,'September 2027 is open for Europe'],australia:[1,'Semester 2 2027 is open (Sydney closes 29 May 2027)']},later:{}}};
var WORK={canada:[3,'PGWP of up to 3 years after a master’s'],australia:[2,'485 visa, usually 2–3 years'],ireland:[2,'Stamp 1G of up to 24 months'],uk:[1,'Graduate visa of 18 months from 1 Jan 2027'],germany:[1,'Up to 18 months to look for work'],netherlands:[0,'Orientation year of 1 year'],france:[0,'Job-search stay; length varies'],dubai:[-1,'No separate post-study visa in our guides']};
function v(n){var e=f.querySelector('input[name="'+n+'"]:checked');return e?e.value:''}
function run(e){e.preventDefault();var q=['budget','marks','eng','work','course','time'],miss=q.filter(function(n){return !v(n)}),out=document.getElementById('cq-out');
if(miss.length){out.innerHTML='<p>Please answer question '+(q.indexOf(miss[0])+1)+' first.</p>';var x=f.querySelector('input[name="'+miss[0]+'"]');if(x)x.focus();return}
var bud={b15:15,b25:25,b40:40,b99:1e9}[v('budget')],S={};
K.forEach(function(k){var s=0,w=[],m=C[k][3];function add(p,t){s+=p;w.push([p,t])}
 if(m<=bud)add(2,'Fits your budget: lowest first-year estimate about ₹'+m+' lakh');else if(m<=bud*1.25)add(0,'A stretch: lowest first-year estimate about ₹'+m+' lakh');else add(-3,'Above your budget: lowest first-year estimate about ₹'+m+' lakh');
 ['marks','eng','course','time'].forEach(function(n){var r=RULES[n][v(n)][k];if(r)add(r[0],r[1])});
 var wk=v('work'),r=WORK[k];if(k==='usa')r=v('course')==='stem'?[3,'OPT 12 months plus 24 months for STEM']:[1,'OPT of 12 months (the STEM extension needs a STEM degree)'];
 if(wk==='very')add(r[0],r[1]);else if(wk==='some')add(r[0]>0?Math.ceil(r[0]/2):0,r[1]);
 S[k]={s:s,w:w}});
var R=K.slice().sort(function(a,b){return S[b].s-S[a].s||C[a][3]-C[b][3]});
function pts(p){return(p>0?'+':'')+p}
var h='<h3>Your top matches</h3><ol class="ab-cards">';R.slice(0,3).forEach(function(k,i){var c=C[k];h+='<li class="ab-card"><h3>'+(i+1)+'. '+c[0].replace(/^the /,'The ')+' <small>(score '+S[k].s+')</small></h3><ul>'+S[k].w.map(function(w){return '<li><strong>'+pts(w[0])+'</strong> '+w[1]+'</li>'}).join('')+'</ul><p><a href="/theabroadmentor-website/'+c[1]+'.html">Study in '+c[0]+'</a> · <a href="/theabroadmentor-website/'+c[2]+'.html">Costs in rupees</a></p></li>'});
h+='</ol><p><strong>Also scored:</strong> '+R.slice(3).map(function(k){return C[k][0]+' ('+S[k].s+')'}).join(', ')+'. <a href="/theabroadmentor-website/compare-study-abroad-countries.html#'+R.slice(0,3).join('-vs-')+'">Compare your top three side by side</a>.</p>';
out.innerHTML=h;var hd=out.querySelector('h3');hd.setAttribute('tabindex','-1');hd.focus();
document.getElementById('cq-wa').href='https://ig.me/m/alishatheabroadmentor?text='+encodeURIComponent('Hi The Abroad Mentor, my quiz matches were '+R.slice(0,3).map(function(k){return C[k][0]}).join(', ')+'. Can you check my profile?\nMarks: \nBudget: \nCourse: ')}
f.addEventListener('submit',run)})();
