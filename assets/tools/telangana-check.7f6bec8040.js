(function () {
    var $ = function (id) { return document.getElementById(id); };
    var OK = ['USA', 'UK', 'Canada', 'Australia', 'New Zealand', 'Germany', 'France', 'Singapore', 'Japan', 'South Korea'];
    var SCHEME = {
      scst: { name: 'Ambedkar Overseas Vidya Nidhi (SC/ST)', href: 'ambedkar-overseas-vidya-nidhi-sc-st-telangana.html', status: 'Open on ePASS (no last date shown)' },
      bc: { name: 'Mahatma Jyotiba Phule Overseas Vidya Nidhi (BC/EBC)', href: 'mahatma-jyotiba-phule-overseas-scholarship-bc-telangana.html', status: 'Closed (last date was 31 Oct 2026); the next window is not announced yet' },
      min: { name: "CM's Overseas Scholarship (minorities)", href: 'cm-overseas-scholarship-minorities-telangana.html', status: 'Open until 31 Dec 2026, 5 PM, for students admitted between 1 Jul and 31 Dec 2026' }
    };
    function escHtml(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }
    function label(id) { var s = $(id); return s.value ? s.options[s.selectedIndex].text : ''; }
    $('tgc_go').addEventListener('click', function () {
      var ids = ['tgc_cat', 'tgc_inc', 'tgc_marks', 'tgc_adm', 'tgc_country'], out = $('tgc_out');
      for (var i = 0; i < ids.length; i++) {
        if (!$(ids[i]).value) { out.hidden = false; out.innerHTML = '<p><strong>Please answer all 5 questions.</strong></p>'; $(ids[i]).focus(); return; }
      }
      var cat = $('tgc_cat').value, inc = $('tgc_inc').value, mk = $('tgc_marks').value, adm = $('tgc_adm').value, co = $('tgc_country').value;
      var stop = [], todo = [], key = cat === 'sc' || cat === 'st' ? 'scst' : cat === 'bc' || cat === 'ebc' ? 'bc' : cat === 'min' ? 'min' : '';
      if (!key) stop.push('These schemes are only for SC, ST, BC, EBC and minority students.');
      if (inc === 'above') stop.push('Family income must be below ₹5 lakh a year from all sources.');
      if (mk === 'below') stop.push('All three schemes ask for at least 60% in graduation.');
      if (OK.indexOf(co) < 0) stop.push(co + ' is not one of the 10 approved countries.');
      if (inc === 'unsure') todo.push('Get a current income certificate to confirm the ₹5 lakh limit.');
      if (mk === 'awaited') todo.push('You will need your final graduation marks (60% or more).');
      if (key === 'bc' && adm !== 'coe') todo.push('Only students who already hold a CoE or I-20 and a visa can register for MJPOVN.');
      if (key && key !== 'bc' && adm === 'none') todo.push('You need an admission to an eligible postgraduate course before you register.');
      if (key === 'min' && adm !== 'none') todo.push('Check that your admission date falls between 1 Jul and 31 Dec 2026.');
      todo.push('Keep a GRE or GMAT score and an English test score ready, as the G.O. asks.');
      var html, summary;
      if (stop.length) {
        summary = 'Probably not a fit: ' + stop.join(' ');
        html = '<p><strong>Probably not a fit right now.</strong></p><ul><li>' + stop.map(escHtml).join('</li><li>') + '</li></ul><p>Ask us on WhatsApp about other scholarships and education loans.</p>';
      } else {
        var s = SCHEME[key];
        summary = 'May fit: ' + s.name + '. Status: ' + s.status + '.';
        html = '<p><strong>May fit: <a href="' + escHtml(s.href) + '">' + escHtml(s.name) + '</a></strong><br>Status: ' + escHtml(s.status) + '.</p><ul><li>' + todo.map(escHtml).join('</li><li>') + '</li></ul>';
      }
      out.innerHTML = html; out.hidden = false;
      var msg = 'Hi The Abroad Mentor, please check my Telangana overseas scholarship eligibility.\nCategory: ' + label('tgc_cat') +
        '\nFamily income: ' + label('tgc_inc') + '\nGraduation marks: ' + label('tgc_marks') +
        '\nAdmission: ' + label('tgc_adm') + '\nCountry: ' + label('tgc_country') + '\nChecker result: ' + summary;
      $('tgc_wa').href = 'https://wa.me/918309713212?text=' + encodeURIComponent(msg);
    });
  })();
