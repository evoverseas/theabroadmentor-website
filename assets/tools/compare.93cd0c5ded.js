(function(){var b=document.getElementById('cmp-tool'),t=document.getElementById('cmp-data');if(!b||!t)return;
/* Reads the sourced table on the page (#cmp-data) and shows 2-3 chosen countries side by side, one card per question. */
function escHtml(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;')}
var H=[].map.call(t.querySelectorAll('thead th'),function(e){return e.textContent}),R=Object.create(null),N=Object.create(null);
[].forEach.call(t.querySelectorAll('tbody tr'),function(r){var k=r.getAttribute('data-c');if(!k)return;N[k]=r.querySelector('th').textContent;R[k]=[].map.call(r.querySelectorAll('td'),function(c){return c.innerHTML})});
var S=[document.getElementById('cp-a'),document.getElementById('cp-b'),document.getElementById('cp-c')],out=b.querySelector('[data-o="out"]'),wa=b.querySelector('[data-o="wa"]'),sum=b.querySelector('[data-o="sum"]');
function has(k){return Object.prototype.hasOwnProperty.call(R,k)}
function pick(){var a=[];S.forEach(function(s){var v=s.value;if(v&&has(v)&&a.indexOf(v)<0)a.push(v)});return a}
function u(){var a=pick(),h='';
for(var i=1;i<H.length;i++){h+='<div class="ab-card"><h3>'+escHtml(H[i])+'</h3><dl>';a.forEach(function(k){h+='<dt><strong>'+escHtml(N[k])+'</strong></dt><dd>'+R[k][i-1]+'</dd>'});h+='</dl></div>'}
out.innerHTML=a.length>1?h:'<p>Choose at least two different countries.</p>';
var dl=out.querySelectorAll('dl,dd');[].forEach.call(dl,function(e){e.style.margin=e.tagName==='DD'?'0 0 10px':'0'});
sum.textContent=a.length>1?'Comparing '+a.map(function(k){return N[k]}).join(', ')+'.':'';
try{if(a.length>1)history.replaceState(null,'','#'+a.join('-vs-'))}catch(e){}
wa.href='https://wa.me/918309713212?text='+encodeURIComponent('Hi The Abroad Mentor, I am comparing '+a.map(function(k){return N[k]}).join(' vs ')+' for my master\'s. Please help me choose.\nMy budget: \nMy course: ')}
function fh(){var m=(location.hash||'').slice(1).split('-vs-').filter(function(k){return has(k)});if(m.length>1)S.forEach(function(s,i){s.value=m[i]||''})}
window.addEventListener('hashchange',function(){fh();u()});S.forEach(function(s){s.addEventListener('change',u)});fh();u()})();
