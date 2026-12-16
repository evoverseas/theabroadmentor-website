(function(){var b=document.getElementById('emi-tool');if(!b)return;function g(i){return document.getElementById(i)}function o(k){return b.querySelector('[data-o="'+k+'"]')}function R(x){return '\u20b9'+Math.round(x).toLocaleString('en-IN')}function L(x){return x>=1e5?'\u20b9'+(x/1e5).toFixed(2)+' lakh':R(x)}
function u(){var P=Math.max(0,parseFloat(g('e-p').value)||0),A=Math.max(0,parseFloat(g('e-r').value)||0),Y=Math.max(1,Math.round(parseFloat(g('e-n').value)||1)),M=Math.max(0,Math.round(parseFloat(g('e-m').value)||0)),T=g('e-t').value,r=A/1200,n=Y*12,S=P,paid=0;
if(T==='simple')S=P*(1+A/100*M/12);else if(T==='compound')S=P*Math.pow(1+r,M);else paid=P*r*M;
var E=r>0?S*r*Math.pow(1+r,n)/(Math.pow(1+r,n)-1):S/n,tot=E*n+paid;
o('emi').textContent=R(E);o('start').textContent=L(S);o('mor').textContent=L(T==='pay'?paid:S-P)+(T==='pay'?' paid':' added');o('int').textContent=L(tot-P);o('tot').textContent=L(tot);
var bal=S,h='';for(var y=1;y<=Y;y++){var pi=0,ii=0;for(var k=0;k<12;k++){var it=bal*r,pr=E-it;ii+=it;pi+=pr;bal-=pr}if(bal<1)bal=0;h+='<tr><th scope="row">'+y+'</th><td>'+L(pi+ii)+'</td><td>'+L(pi)+'</td><td>'+L(ii)+'</td><td>'+L(bal)+'</td></tr>'}o('rows').innerHTML=h;
var lab={simple:'simple interest added',compound:'compound interest added',pay:'interest paid during study'}[T];
o('wa').href='https://wa.me/918309713212?text='+encodeURIComponent('Hi The Abroad Mentor, please help me with an education loan.\nLoan: '+L(P)+'\nRate: '+A+'%\nTenure: '+Y+' years\nMoratorium: '+M+' months ('+lab+')\nEstimated EMI: '+R(E)+'\nCountry and course: ')}
b.addEventListener('input',u);b.addEventListener('change',u);b.addEventListener('click',function(e){var t=e.target.closest('[data-set]');if(!t)return;g(t.getAttribute('data-set')).value=t.getAttribute('data-v');u()});u()})();
