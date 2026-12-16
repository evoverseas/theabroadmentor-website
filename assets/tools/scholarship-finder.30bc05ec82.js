(function(){var b=document.getElementById('sf-tool'),t=document.getElementById('sf-data');if(!b||!t)return;
/* Filters the sourced scholarship table on the page (#sf-data) in place; nothing is sent anywhere. */
var R=[].slice.call(t.querySelectorAll('tbody tr'));function g(i){return document.getElementById(i)}function o(k){return b.querySelector('[data-o="'+k+'"]')}
function has(r,a,v){return !v||(' '+r.getAttribute(a)+' ').indexOf(' '+v+' ')>=0}
function u(){var c=g('sf-c').value,l=g('sf-l').value,k=g('sf-k').value,x=g('sf-o').checked,n=0;
R.forEach(function(r){var ok=has(r,'data-c',c)&&has(r,'data-l',l)&&has(r,'data-k',k)&&!(x&&r.getAttribute('data-s')==='closed');r.hidden=!ok;r.style.display=ok?'':'none';if(ok)n++});
o('sum').textContent=n?n+' of '+R.length+' scholarships match. They are listed in the table below.':'No scholarships match these filters. Try "All" for one of them.';
var cn=c?g('sf-c').selectedOptions[0].text:'any country',ln=l?g('sf-l').selectedOptions[0].text:'any level';
o('wa').href='https://ig.me/m/alishatheabroadmentor?text='+encodeURIComponent('Hi The Abroad Mentor, please help me find scholarships.\nCountry: '+cn+'\nLevel: '+ln+'\nMy marks: \nFrom Telangana? ')}
b.addEventListener('change',u);u()})();
