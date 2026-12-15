(function(){var b=document.getElementById('gpa-tool');if(!b)return;function g(i){return document.getElementById(i)}function o(k){return b.querySelector('[data-o="'+k+'"]')}
function u(){var c=parseFloat(g('g-c').value),s=parseFloat(g('g-s').value)||10,p=parseFloat(g('g-p').value),a=null,q=null;
if(c>=0&&c<=s){a=c/s*4;o('a').textContent=a.toFixed(2)+' / 4.0'}else o('a').textContent='Check your CGPA';
if(p>=0&&p<=100){q=p/25;o('b').textContent=q.toFixed(2)+' / 4.0'}else o('b').textContent='Add a percentage';
var m='Hi The Abroad Mentor, which universities fit my GPA?\nCGPA: '+(c>=0?c:'')+' / '+s+(a!==null?'\nSimple x0.4 estimate: '+a.toFixed(2)+' / 4.0':'')+(q!==null?'\nPercentage: '+p+'%':'')+'\nCourse and country: \nBacklogs: \nEnglish test / GRE: ';
o('wa').href='https://ig.me/m/alishatheabroadmentor?text='+encodeURIComponent(m)}
b.addEventListener('input',u);b.addEventListener('change',u);u()})();
