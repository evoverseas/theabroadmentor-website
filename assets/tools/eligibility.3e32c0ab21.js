/* "Check my options": 4 questions -> the guides that fit. Runs in the browser; nothing is sent anywhere. */
(function () {
  var C = {
    USA: ["study-in-usa", "us-consulate-hyderabad-f1-visa-interview", "usa-fall-2027-application-timeline", "ms-in-computer-science-and-data-science-in-usa"],
    UK: ["study-in-uk", "uk-student-visa-from-india", "ms-in-uk-cost-and-scholarships", "uk-graduate-visa-psw"],
    Canada: ["study-in-canada", "canada-student-visa-from-india", "ms-in-canada-cost-for-indian-students"],
    Australia: ["study-in-australia", "australia-student-visa-and-485", "masters-in-australia-cost-for-indian-students"],
    Germany: ["study-in-germany", "germany-student-visa-from-india", "ms-in-germany-cost-and-blocked-account", "aps-certificate-germany-from-india"],
    Ireland: ["study-in-ireland", "ireland-student-visa-from-india", "ms-in-ireland-cost-for-indian-students"],
    France: ["study-in-france", "ms-in-france-cost-for-indian-students"],
    Netherlands: ["study-in-netherlands", "ms-in-netherlands-cost-for-indian-students"],
    Dubai: ["study-in-dubai", "uae-student-visa-process-hyderabad", "top-universities-in-dubai-fees-for-indian-students"],
    Unsure: ["cheapest-countries-to-study-abroad-for-indian-students", "post-study-work-visa-comparison-for-indian-students", "student-visa-documents-checklist-by-country"]
  };
  var EDU = {
    "12th": ["study-abroad-after-12th-for-indian-students", "studienkolleg-germany-for-indian-students", "study-in-dubai-after-12th"],
    bachelors: ["study-abroad-intakes-and-deadlines-2027"],
    masters: ["study-abroad-intakes-and-deadlines-2027"],
    working: ["mba-abroad-for-indian-students"]
  };
  var BUD = {
    low: ["study-in-germany-for-free", "cheapest-countries-to-study-abroad-for-indian-students"],
    medium: ["guide-scholarships", "uk-scholarships-for-indian-students"],
    high: ["guide-loans"],
    loan: ["guide-loans", "education-loan-emi-calculator"]
  };
  var ENG = {
    ready: ["ielts-score-requirements-by-country"],
    without: ["duolingo-english-test-accepted-universities"],
    coach: ["ielts-coaching-in-hyderabad", "ielts-exam-fee-in-india", "ielts-band-score-calculator"]
  };
  var WITHOUT = { UK: "study-in-uk-without-ielts", Canada: "study-in-canada-without-ielts", Germany: "study-in-germany-without-ielts", Australia: "study-in-australia-without-ielts", Dubai: "study-in-dubai-without-ielts" };
  var T = {};
  var base = location.pathname.indexOf("/theabroadmentor-website/") === 0 ? "/theabroadmentor-website/" : "/";
  function escHtml(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;"); }
  var f = document.getElementById("elig");
  var out = document.getElementById("elig-out");
  if (!f || !out) return;
  fetch(base + "assets/tools/titles.json").then(function (r) { return r.json(); }).then(function (j) { T = j && typeof j === "object" ? j : {}; }).catch(function () {});
  function label(sel) { return sel.options[sel.selectedIndex].text; }
  f.addEventListener("submit", function (e) {
    e.preventDefault();
    var edu = f.edu.value, ctry = f.country.value, bud = f.budget.value, eng = f.english.value;
    if (!edu || !ctry || !bud || !eng) { out.hidden = false; out.innerHTML = "<p><strong>Please answer all 4 questions.</strong></p>"; return; }
    var list = [].concat(C[ctry] || [], EDU[edu] || [], BUD[bud] || [], ENG[eng] || []);
    if (eng === "without" && WITHOUT[ctry]) list.unshift(WITHOUT[ctry]);
    var seen = Object.create(null), items = [];
    list.forEach(function (s) { if (/^[a-z0-9-]+$/.test(s) && !seen[s]) { seen[s] = 1; items.push(s); } });
    var sumText = label(f.edu) + "; " + label(f.country) + "; " + label(f.budget) + "; " + label(f.english);
    var html = "<h3>Start with these guides</h3><p data-o=\"sum\">" + escHtml(sumText) + "</p><ul class=\"ab-check\">";
    items.forEach(function (s) {
      var title = Object.prototype.hasOwnProperty.call(T, s) ? T[s] : s.replace(/-/g, " ");
      html += "<li><a href=\"" + base + s + ".html\">" + escHtml(title) + "</a></li>";
    });
    html += "</ul><p class=\"ab-note\">This is a reading list, not a verdict. Admission and visa decisions depend on your full profile and the rules on the day you apply.</p>";
    var msg = "Hi The Abroad Mentor, I used the options checker.\nLevel: " + label(f.edu) + "\nCountry: " + label(f.country) + "\nBudget: " + label(f.budget) + "\nEnglish test: " + label(f.english) + "\nPlease advise on next steps.";
    html += "<p><a class=\"btn btn--wa btn--block\" href=\"https://wa.me/918309713212?text=" + encodeURIComponent(msg) + "\" rel=\"noopener\">Talk it through on WhatsApp</a></p>";
    out.innerHTML = html; out.hidden = false;
    out.scrollIntoView({ behavior: "smooth", block: "nearest" });
  });
})();
