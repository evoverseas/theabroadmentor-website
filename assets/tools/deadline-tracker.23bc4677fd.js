(function(){var b=document.getElementById('dl-tool'),t=document.getElementById('dl-data');if(!b||!t)return;
/* Reads the sourced, dated table on the page (#dl-data); days left are counted from the visitor's own date. */
var I=[].map.call(t.querySelectorAll('tbody tr'),function(r,i){var c=r.querySelectorAll('td,th');return{i:i,d:r.getAttribute('data-d'),c:r.getAttribute('data-c'),k:r.getAttribute('data-k'),u:r.getAttribute('data-u'),dt:c[0].textContent,t:c[1].textContent,n:c[2].textContent,ck:c[3].textContent,src:c[4].innerHTML,srcT:c[4].textContent}});
function g(i){return document.getElementById(i)}function o(k){return b.querySelector('[data-o="'+k+'"]')}
var now=new Date(),T0=Date.UTC(now.getFullYear(),now.getMonth(),now.getDate());
function left(x){var p=x.d.split('-');return Math.round((Date.UTC(+p[0],p[1]-1,+p[2])-T0)/864e5)}
function lab(n){return n===0?'Today':n===1?'Tomorrow':n>1?n+' days left':n===-1?'Passed yesterday':'Passed '+(-n)+' days ago'}
function escHtml(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;')}
function esc(s){return String(s==null?'':s).replace(/\r\n?/g,'\n').replace(/[\\;,]/g,function(m){return '\\'+m}).replace(/\n/g,'\\n')}
function fold(l){var r='';while(l.length>60){r+=l.slice(0,60)+'\r\n ';l=l.slice(60)}return r+l}
function ics(a){var s=new Date().toISOString().replace(/[-:]/g,'').slice(0,15)+'Z',L=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//The Abroad Mentor//Deadline tracker//EN','CALSCALE:GREGORIAN'];
a.forEach(function(x){var p=x.d.split('-'),e=new Date(Date.UTC(+p[0],p[1]-1,+p[2]+1)).toISOString().slice(0,10).replace(/-/g,''),ev=['BEGIN:VEVENT','UID:'+x.d+'-'+x.i+'@theabroadmentor.in','DTSTAMP:'+s,'DTSTART;VALUE=DATE:'+x.d.replace(/-/g,''),'DTEND;VALUE=DATE:'+e,'SUMMARY:'+esc(x.t),'DESCRIPTION:'+esc(x.n+'\nConfirm on the official page: '+x.u+'\nFrom https://theabroadmentor.in/study-abroad-deadline-tracker.html')];if(/^https:\/\//i.test(x.u||''))ev.push('URL:'+String(x.u).replace(/[\r\n]/g,''));ev.push('BEGIN:VALARM','TRIGGER:-P7D','ACTION:DISPLAY','DESCRIPTION:'+esc('In 7 days: '+x.t),'END:VALARM','END:VEVENT');L.push.apply(L,ev)});
L.push('END:VCALENDAR');return L.map(fold).join('\r\n')+'\r\n'}
function save(a,name){var u=URL.createObjectURL(new Blob([ics(a)],{type:'text/calendar;charset=utf-8'})),l=document.createElement('a');l.href=u;l.download=name;document.body.appendChild(l);l.click();setTimeout(function(){URL.revokeObjectURL(u);l.remove()},1000)}
function shown(){var c=g('dl-c').value,k=g('dl-k').value,p=g('dl-p').checked;return I.filter(function(x){var n=left(x);return(!c||x.c===c)&&(!k||x.k===k)&&(p||n>=0)}).sort(function(a,z){var na=left(a),nz=left(z);return na<0&&nz<0?nz-na:na<0?1:nz<0?-1:na-nz})}
function u(){var a=shown(),h='';
a.forEach(function(x){var n=left(x),hot=n>=0&&n<=14,col=n<0?'var(--muted,#56656b)':hot?'var(--gold-d,#8a5300)':'var(--brand-d,#0a454c)';
h+='<li class="ab-card"><p><time datetime="'+escHtml(x.d)+'">'+escHtml(x.dt)+'</time> · <strong data-c="'+escHtml(col)+'">'+escHtml(lab(n))+'</strong></p><h3>'+escHtml(x.t)+'</h3><p>'+escHtml(x.n)+'</p><p class="tl__fine">'+escHtml(x.ck)+' · '+x.src+'</p>'+(n>=0?'<p><button class="tl__chip" data-i="'+x.i+'" type="button" aria-label="Add to calendar: '+escHtml(x.t)+'">Add to calendar</button></p>':'')+'</li>'});
var L=o('list');L.innerHTML=h||'<li class="ab-card"><p>No dates match. Try "All", or tick "Show dates that have passed".</p></li>';
[].forEach.call(L.querySelectorAll('[data-c]'),function(e){e.style.color=e.getAttribute('data-c')});
var up=a.filter(function(x){return left(x)>=0});o('sum').textContent=a.length+' date'+(a.length===1?'':'s')+' shown, '+up.length+' upcoming. Counted from '+now.toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric'})+'.';
var B=o('all');B.disabled=!up.length;B._a=up}
b.addEventListener('click',function(e){var x=e.target.closest('[data-i]');if(x){save([I[+x.getAttribute('data-i')]],'deadline-'+I[+x.getAttribute('data-i')].d+'.ics');return}if(e.target.closest('[data-o="all"]')&&o('all')._a)save(o('all')._a,'study-abroad-deadlines.ics')});
b.addEventListener('change',u);u()})();
