(function () {
var d = document, w = window, root = d.documentElement;
var formLoadedAt = Date.now();
var reduce = w.matchMedia && w.matchMedia("(prefers-reduced-motion: reduce)").matches;
var hdr = d.querySelector(".hdr");
var prog = d.querySelector(".progress i"), body = d.querySelector(".art-body"), ticking = false;
var bar = d.querySelector(".bar"), lastY = 0;
function onScroll() {
ticking = false;
var y = w.scrollY || root.scrollTop;
if (hdr) hdr.classList.toggle("scrolled", y > 8);
if (bar && Math.abs(y - lastY) > 6) { bar.classList.toggle("hide", y > lastY && y > 480); lastY = y; }
if (prog && body) {
var r = body.getBoundingClientRect(), total = r.height - w.innerHeight * 0.6;
var p = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 0;
prog.style.transform = "scaleX(" + p.toFixed(4) + ")";
}
}
w.addEventListener("scroll", function () { if (!ticking) { ticking = true; w.requestAnimationFrame(onScroll); } }, { passive: true });
onScroll();
var b = d.getElementById("burger"), m = d.getElementById("mmenu");
if (b && m) {
var others = [d.getElementById("main"), d.querySelector(".ftr"), d.querySelector(".bar")];
var set = function (open) {
b.setAttribute("aria-expanded", open ? "true" : "false");
b.setAttribute("aria-label", open ? "Close menu" : "Open menu");
m.hidden = !open;
m.classList.toggle("open", open);
d.body.classList.toggle("menu-open", open);
others.forEach(function (el) { if (el) { if (open) el.setAttribute("inert", ""); else el.removeAttribute("inert"); } });
if (open) { var a = m.querySelector("a"); if (a) a.focus({ preventScroll: true }); }
};
b.addEventListener("click", function () { set(b.getAttribute("aria-expanded") !== "true"); });
d.addEventListener("keydown", function (e) { if (e.key === "Escape" && !m.hidden) { set(false); b.focus(); } });
m.addEventListener("click", function (e) { if (e.target.closest("a")) set(false); });
w.addEventListener("resize", function () { if (w.innerWidth >= 1024 && !m.hidden) set(false); });
}
var dds = [].slice.call(d.querySelectorAll(".ndd"));
dds.forEach(function (x) {
x.addEventListener("toggle", function () { if (x.open) dds.forEach(function (o) { if (o !== x) o.open = false; }); });
});
d.addEventListener("click", function (e) { dds.forEach(function (x) { if (x.open && !x.contains(e.target)) x.open = false; }); });
d.addEventListener("keydown", function (e) {
if (e.key !== "Escape") return;
dds.forEach(function (x) { if (x.open) { x.open = false; x.querySelector("summary").focus(); } });
});
var links = [].slice.call(d.querySelectorAll(".toc a[href^='#']"));
if (links.length && "IntersectionObserver" in w) {
var map = Object.create(null);
links.forEach(function (a) { var id = a.getAttribute("href").slice(1); (map[id] = map[id] || []).push(a); });
var heads = Object.keys(map).map(function (id) { return d.getElementById(id); }).filter(Boolean);
var current = null;
var io = new IntersectionObserver(function (ents) {
ents.forEach(function (en) { if (en.isIntersecting) current = en.target.id; });
if (!current) return;
links.forEach(function (a) { a.classList.remove("on"); a.removeAttribute("aria-current"); });
(map[current] || []).forEach(function (a) { a.classList.add("on"); a.setAttribute("aria-current", "true"); });
}, { rootMargin: "-20% 0px -70% 0px" });
heads.forEach(function (h) { io.observe(h); });
}
if (!reduce && "IntersectionObserver" in w) w.requestAnimationFrame(function () {
var items = [].slice.call(d.querySelectorAll(".sec-head,.cgrid>li,.steps>li,.tgrid>li,.ggrid>li,.prin>li,.fcard,.enq-copy"));
var vh = w.innerHeight;
var rio = new IntersectionObserver(function (ents) {
ents.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); rio.unobserve(en.target); } });
}, { rootMargin: "0px 0px -8% 0px" });
items.forEach(function (el) {
if (el.getBoundingClientRect().top < vh) return;
var i = el.parentNode ? [].indexOf.call(el.parentNode.children, el) : 0;
el.style.transitionDelay = Math.min(i % 4, 3) * 70 + "ms";
el.classList.add("rv");
rio.observe(el);
});
});
var card = d.getElementById("enquire");
if (bar && card && "IntersectionObserver" in w) {
new IntersectionObserver(function (ents) { bar.classList.toggle("away", ents[0].isIntersecting); }).observe(card);
}
var sheet = d.getElementById("tocsheet"), tb = d.querySelector(".bar-toc");
if (sheet && tb && sheet.showModal) {
var shut = function () { if (sheet.open) sheet.close(); };
tb.addEventListener("click", function (e) { e.preventDefault(); sheet.showModal(); var a = sheet.querySelector("a.on") || sheet.querySelector("a"); if (a) a.focus(); });
sheet.addEventListener("click", function (e) { if (e.target === sheet || e.target.closest(".sheet-x,a")) shut(); });
}
d.addEventListener("click", function (e) {
var trg = e.target.closest("[data-focus-enquire]");
if (!trg) return;
var target = d.getElementById("enquire");
if (!target) return;
e.preventDefault();
var more = target.querySelector(".form-more");
if (more && trg.hasAttribute("data-open-more")) more.open = true;
target.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" });
var nm = d.getElementById("f-name");
if (nm) setTimeout(function () { nm.focus({ preventScroll: true }); }, reduce ? 0 : 350);
});
d.addEventListener("click", function (e) {
var pb = e.target.closest("[data-prefill-tool]");
if (!pb) return;
var target = d.getElementById("enquire"), msgEl = d.getElementById("f-msg");
if (!target || !msgEl) return;
e.preventDefault();
var label = pb.getAttribute("data-prefill-tool") || "Tool result";
var sel = pb.getAttribute("data-prefill-from"), summary = "";
if (sel) {
var parts = [];
sel.split(",").forEach(function (q) {
try {
var el = d.querySelector(q.trim());
if (el) {
  var c = el.cloneNode(true);
  [].forEach.call(c.querySelectorAll("br,p,div,li,h1,h2,h3,h4,h5,h6,tr"), function (n) {
    if (n.parentNode) n.parentNode.insertBefore(d.createTextNode(" "), n.nextSibling);
  });
  var t = c.textContent.replace(/\s+/g, " ").trim();
  if (t) parts.push(t.slice(0, 140));
}
} catch (eSel) {}
});
summary = parts.join(" | ");
}
msgEl.value = (label + (summary ? ": " + summary : "")).slice(0, 1000);
var more = target.querySelector(".form-more");
if (more) more.open = true;
target.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" });
var nm = d.getElementById("f-name");
if (nm) setTimeout(function () { nm.focus({ preventScroll: true }); }, reduce ? 0 : 350);
});
function isSafeSameSitePath(u, rejectThankYou) {
  if (typeof u !== "string" || !u) return false;
  if (/[\x00-\x1f\x7f\\]/.test(u)) return false;
  if (!/^\/(?![\/\\])/.test(u)) return false;
  if (rejectThankYou && u.indexOf("thank-you") !== -1) return false;
  try {
    var bu = new URL(u, location.origin);
    return bu.origin === location.origin && (bu.protocol === "https:" || bu.protocol === "http:");
  } catch (eU) { return false; }
}
function cleanText(s, max, keepNewlines) {
  var out = String(s == null ? "" : s).replace(/\r\n?/g, "\n");
  out = out.replace(keepNewlines ? /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g : /[\x00-\x1f\x7f]/g, "");
  return out.trim().slice(0, max);
}
function neutralizeFormula(s) {
  var out = String(s == null ? "" : s);
  return /^[=+\-@\t\r]/.test(out) ? "'" + out : out;
}
function cleanCell(s, max, keepNewlines) {
  return neutralizeFormula(cleanText(s, max, keepNewlines));
}
function allowedSelectValue(sel, val, fallback) {
  if (!sel || sel.tagName !== "SELECT") return cleanText(val, 40, false) || fallback;
  var opts = sel.options;
  for (var i = 0; i < opts.length; i++) {
    if (opts[i].value === val) return val;
  }
  return fallback;
}
var tyRoot = d.getElementById("ty-root");
if (tyRoot) {
  try {
    var rawTy = sessionStorage.getItem("tam_thanks");
    try { sessionStorage.removeItem("tam_thanks"); } catch (eRm) {}
    var data = rawTy ? JSON.parse(rawTy) : null;
    if (data && typeof data === "object" && typeof data.ts === "number" && (Date.now() - data.ts) < 7200000) {
      var tyTitle = d.getElementById("ty-title");
      if (tyTitle && typeof data.firstName === "string" && data.firstName) {
        tyTitle.textContent = "Thank you, " + cleanText(data.firstName, 40, false) + ".";
      }
      var tySub = d.getElementById("ty-sub");
      if (tySub) {
        tySub.textContent = "We have received your details and will reply on WhatsApp soon. Want a faster reply right now?";
      }
      var sum = d.getElementById("ty-summary");
      if (sum) {
        var rows = [];
        if (typeof data.request === "string" && data.request) rows.push(["Request", cleanText(data.request, 90, false)]);
        if (typeof data.country === "string" && data.country) rows.push(["Country", cleanText(data.country, 40, false)]);
        if (typeof data.intake === "string" && data.intake && data.intake !== "Not sure yet") rows.push(["Intake", cleanText(data.intake, 40, false)]);
        if (rows.length) {
          sum.textContent = "";
          rows.forEach(function (pair) {
            var item = d.createElement("div");
            var dt = d.createElement("dt"); dt.textContent = pair[0];
            var dd = d.createElement("dd"); dd.textContent = pair[1];
            item.appendChild(dt); item.appendChild(dd); sum.appendChild(item);
          });
          sum.hidden = false;
        }
      }
      var tyWa = d.getElementById("ty-wa");
      if (tyWa) {
        var waText = "Hi The Abroad Mentor, I just submitted the profile check form" +
          (typeof data.country === "string" && data.country ? " for " + cleanText(data.country, 40, false) : "") +
          (typeof data.intake === "string" && data.intake && data.intake !== "Not sure yet" ? " (" + cleanText(data.intake, 40, false) + ")" : "") +
          ".";
        tyWa.href = "https://wa.me/918309713212?text=" + encodeURIComponent(waText);
      }
      var tyBack = d.getElementById("ty-back");
      if (tyBack && isSafeSameSitePath(data.backUrl, true)) {
        var safeBu = new URL(data.backUrl, location.origin);
        tyBack.href = safeBu.pathname + safeBu.search + safeBu.hash;
        tyBack.textContent = "Back to previous page";
      }
    }
  } catch (eTy) {
    try { sessionStorage.removeItem("tam_thanks"); } catch (eRm2) {}
  }
}
var f = d.getElementById("enquiry");
if (!f) return;
w.addEventListener("pageshow", function (ev) {
  if (!ev.persisted) return;
  var b2 = f.querySelector("button[type=submit]");
  if (b2) b2.disabled = false;
});
var msg = f.querySelector(".fmsg");
var UTM_KEYS = ["utm_source","utm_medium","utm_campaign","utm_content","utm_term","gclid","fbclid"];
function say(t, cls, link) {
msg.textContent = t;
msg.className = "fmsg " + cls;
if (link && typeof link.href === "string" && /^https:\/\//.test(link.href)) {
var a = d.createElement("a");
a.className = "btn btn--block " + (/^https:\/\/wa\.me\//.test(link.href) ? "btn--wa" : "btn--ig"); a.href = link.href; a.rel = "noopener"; a.target = "_blank";
a.textContent = link.text;
msg.appendChild(d.createElement("br"));
msg.appendChild(a);
}
}
function copy(t) {
var ok = false;
try {
var ta = d.createElement("textarea");
ta.value = t; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.top = "0"; ta.style.opacity = "0";
d.body.appendChild(ta); ta.select(); ok = d.execCommand("copy"); d.body.removeChild(ta);
} catch (e) { ok = false; }
if (navigator.clipboard && w.isSecureContext) { navigator.clipboard.writeText(t).catch(function () {}); ok = true; }
return ok;
}
function thanksPath() {
  var attr = f.getAttribute("data-thanks");
  if (attr && isSafeSameSitePath(attr, false)) {
    var tu = new URL(attr, location.origin);
    return tu.pathname + tu.search + tu.hash;
  }
  return location.pathname.indexOf("/theabroadmentor-website/") === 0
    ? "/theabroadmentor-website/thank-you.html"
    : "/thank-you.html";
}
function saveThanks(cleanName, cleanCountry, cleanIntake) {
  var h = d.getElementById("enq-h");
  var reqLabel = h ? cleanText(h.textContent.replace(/\s+/g, " "), 90, false) : "Free profile check";
  var rawBack = location.pathname + location.search;
  var backUrl = isSafeSameSitePath(rawBack, true) ? rawBack.slice(0, 300) : "";
  var payload = {
    firstName: cleanName.split(/\s+/)[0].slice(0, 40),
    country: cleanCountry || "Not sure yet",
    intake: cleanIntake || "Not sure yet",
    request: reqLabel,
    backUrl: backUrl,
    ts: Date.now()
  };
  try { sessionStorage.setItem("tam_thanks", JSON.stringify(payload)); } catch (eS) {}
}
function clearUtmStorage() {
  try {
    UTM_KEYS.forEach(function (k) { sessionStorage.removeItem("tam_" + k); });
  } catch (eCu) {}
}
f.addEventListener("submit", function (e) {
e.preventDefault();
var hp = f.querySelector("[name=website]");
if (hp && hp.value) return; // honeypot
var waitMs = 3000 - (Date.now() - formLoadedAt);
if (waitMs > 0) { /* very fast submit (bots, or autofill): hold it, never drop a real lead */
  if (!f.__held) { f.__held = true; setTimeout(function () { f.__held = false; formLoadedAt = 0; if (f.requestSubmit) f.requestSubmit(); else f.dispatchEvent(new Event("submit", { cancelable: true })); }, waitMs); }
  return;
}
var v = {};
new FormData(f).forEach(function (val, k) { if (k !== "website") v[k] = String(val).trim(); });
var cleanName = cleanText(v.name, 80, false);
if (!cleanName) { say("Please enter your name.", "err"); f.name.focus(); return; }
var rawPhone = String(v.phone || "").trim();
if (!rawPhone || !/^[\d+\s()-]+$/.test(rawPhone)) {
  say("Please enter a valid 10-digit mobile / WhatsApp number.", "err"); f.phone.focus(); return;
}
var cleanPhone = rawPhone.replace(/[^\d+\s]/g, "").replace(/\s+/g, " ").trim().slice(0, 20);
if (cleanPhone.charAt(0) === "+") cleanPhone = "+" + cleanPhone.slice(1).replace(/\+/g, "");
else cleanPhone = cleanPhone.replace(/\+/g, "");
cleanPhone = cleanPhone.replace(/\s+/g, " ").trim();
var digits = cleanPhone.replace(/\D/g, "");
if (digits.length < 10 || digits.length > 15) {
  say("Please enter a valid 10-digit mobile / WhatsApp number.", "err"); f.phone.focus(); return;
}
var rawEmail = String(v.email || "").trim();
if (rawEmail && (rawEmail.length > 120 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(rawEmail))) {
  say("Please enter a valid email address, or leave it blank.", "err"); f.email.focus(); return;
}
var cleanEmail = cleanText(rawEmail, 120, false);
var cleanCountry = allowedSelectValue(f.country, v.country || "Not sure yet", "Not sure yet");
var cleanIntake = allowedSelectValue(f.intake, v.intake || "Not sure yet", "Not sure yet");
var cleanMsg = cleanText(v.message || "", 1000, true);
var brand = cleanText(f.getAttribute("data-brand") || "The Abroad Mentor", 80, false);
var text = "Hi " + brand + ", I would like a free profile check.\n" +
"Name: " + cleanName + "\nPhone: " + cleanPhone + (cleanEmail ? "\nEmail: " + cleanEmail : "") +
"\nCountry of interest: " + cleanCountry + "\nIntake: " + cleanIntake +
(cleanMsg ? "\nMessage: " + cleanMsg : "");
var ep = f.getAttribute("data-endpoint"), wa = f.getAttribute("data-wa"), ig = f.getAttribute("data-ig");
var waUrl = wa && /^\d{8,15}$/.test(wa) ? "https://wa.me/" + wa + "?text=" + encodeURIComponent(text) : "";
var dest = thanksPath();
if (ep) {
/* Send lead to the configured endpoint; every row is tagged as The Abroad Mentor. */
var btn = f.querySelector("button[type=submit]");
if (btn) btn.disabled = true;
var lead = {
  name: neutralizeFormula(cleanName),
  phone: neutralizeFormula(cleanPhone),
  email: neutralizeFormula(cleanEmail),
  destination: neutralizeFormula(cleanCountry),
  intake: neutralizeFormula(cleanIntake),
  message: neutralizeFormula("[The Abroad Mentor] Intake: " + cleanIntake + (cleanMsg ? " | " + cleanMsg : "")),
  brand: neutralizeFormula(brand),
  source: neutralizeFormula("The Abroad Mentor"),
  form_type: cleanCell("tam_" + (f.getAttribute("data-form") || "enquiry"), 60, false),
  page: cleanCell(location.pathname, 200, false),
  source_page: cleanCell(location.origin + location.pathname, 300, false),
  page_title: cleanCell(d.title, 150, false)
};
try {
  var sp = new URLSearchParams(location.search);
  UTM_KEYS.forEach(function (k) {
    var q = sp.get(k);
    if (q) sessionStorage.setItem("tam_" + k, cleanText(q, 150, false));
    var s2 = sessionStorage.getItem("tam_" + k);
    if (s2) lead[k] = cleanCell(s2, 150, false);
  });
} catch (e2) {}
var body = JSON.stringify(lead), navigated = false;
saveThanks(cleanName, cleanCountry, cleanIntake);
try { if (w.gtag) w.gtag("event", "generate_lead", { form_type: lead.form_type, transport_type: "beacon" }); } catch (e3) {}
function go() {
  if (navigated) return;
  navigated = true;
  clearUtmStorage();
  w.location.href = dest;
}
/* Queue immediately with sendBeacon so confirmation is instant and survives page unload. */
var queued = false;
try {
  if (navigator.sendBeacon) {
    queued = navigator.sendBeacon(ep, new Blob([body], { type: "text/plain;charset=UTF-8" }));
  }
} catch (eB) { queued = false; }
if (queued) { go(); return; }
if (navigator.onLine === false) {
  say("You appear to be offline. Please try again, or message us on WhatsApp.", "err", waUrl ? { href: waUrl, text: "Message on WhatsApp" } : null);
  if (btn) btn.disabled = false;
  return;
}
try {
  fetch(ep, { method: "POST", mode: "no-cors", headers: { "Content-Type": "text/plain;charset=UTF-8" }, body: body, keepalive: true })
    .then(go, go);
  setTimeout(go, 120);
} catch (e4) {
  say("Could not send. Please try again, or message us on WhatsApp.", "err", waUrl ? { href: waUrl, text: "Message on WhatsApp" } : null);
  if (btn) btn.disabled = false;
}
return;
}
if (waUrl) {
saveThanks(cleanName, cleanCountry, cleanIntake);
w.open(waUrl, "_blank", "noopener");
w.location.href = dest;
return;
}
if (!ig || !/^https:\/\//.test(ig)) {
  say("Could not open Instagram. Please try again later.", "err");
  return;
}
var copied = copy(text);
var handle = "@" + cleanText(f.getAttribute("data-ig-handle") || "", 60, false);
w.open(ig, "_blank", "noopener");
say(copied
? "Your details are copied. Instagram is opening: paste them into a message to " + handle + " and send. We reply there."
: "Instagram is opening. Please send " + handle + " your name, number, country and intake in a message.",
"ok", { href: ig, text: "Instagram did not open? Tap here" });
});
})();
