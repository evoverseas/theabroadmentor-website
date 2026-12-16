(function () {
var d = document, w = window;
[].forEach.call(d.querySelectorAll(".gfilter"), function (gf) {
var box = d.getElementById(gf.getAttribute("data-for"));
if (!box) return;
var items = [].slice.call(box.querySelectorAll("li[data-q]")), inp = gf.querySelector("input"), cnt = gf.querySelector(".gcount");
var none = box.querySelector(".gi-none"), is404 = box.id === "g404", st = { c: "", t: "" }, typed = false;
var run = function () {
var q = inp.value.toLowerCase().replace(/[^a-z0-9₹€£$ ]+/g, " ").split(/\s+/).filter(function (x) { return x.length > 1; });
var on = q.length || st.c || st.t, n = 0, loose = is404 && !typed, best = 0;
var score = function (li) { var hay = li.getAttribute("data-q"); return q.filter(function (x) { return hay.indexOf(x) > -1; }).length; };
if (loose) items.forEach(function (li) { best = Math.max(best, score(li)); });
items.forEach(function (li) {
var sc = score(li);
var ok = (!st.c || (" " + li.getAttribute("data-c") + " ").indexOf(" " + st.c + " ") > -1) &&
(!st.t || li.getAttribute("data-t") === st.t) && (loose ? sc > 0 && sc === best : sc === q.length);
if (is404 && (!on || n >= 12)) ok = false;
li.hidden = !ok; if (ok) n++;
});
[].forEach.call(box.querySelectorAll(".gi-g"), function (g) { g.hidden = !g.querySelector("li:not([hidden])"); });
if (!is404) d.body.classList.toggle("filtering", !!on);
if (none) none.hidden = !on || n > 0;
cnt.innerHTML = on ? "<b>" + n + "</b> matching " + (n === 1 ? "guide" : "guides") : "";
};
gf.addEventListener("click", function (e) {
var b = e.target.closest(".fchip"); if (!b) return;
st[b.getAttribute("data-k")] = b.getAttribute("data-v");
[].forEach.call(gf.querySelectorAll('.fchip[data-k="' + b.getAttribute("data-k") + '"]'), function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
run();
});
inp.addEventListener("input", function () { typed = true; run(); });
var u = new URLSearchParams(location.search);
inp.value = u.get("q") || (is404 ? decodeURIComponent(location.pathname).replace(/\.html$|[\/_-]+/g, " ").replace(/\b(html|www|the|and|for|in|of|to|from|study|abroad|india|indian|students?)\b/g, " ").replace(/\s+/g, " ").trim() : "");
["c", "t"].forEach(function (k) { var b = gf.querySelector('.fchip[data-k="' + k + '"][data-v="' + (u.get(k) || "") + '"]'); if (b && u.get(k)) b.click(); });
gf.hidden = false;
run();
});
})();
