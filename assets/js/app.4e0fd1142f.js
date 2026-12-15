/* The Abroad Mentor: site script. Menu, dropdowns, reading progress, TOC highlight,
   reveal-on-scroll and the enquiry form. No dependencies, loaded with defer. */
(function () {
  var d = document, w = window, root = d.documentElement;
  var reduce = w.matchMedia && w.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var hdr = d.querySelector(".hdr");

  /* Header shadow + reading progress (one passive, rAF-throttled scroll handler) */
  var prog = d.querySelector(".progress i"), body = d.querySelector(".art-body"), ticking = false;
  function onScroll() {
    ticking = false;
    var y = w.scrollY || root.scrollTop;
    if (hdr) hdr.classList.toggle("scrolled", y > 8);
    if (prog && body) {
      var r = body.getBoundingClientRect(), total = r.height - w.innerHeight * 0.6;
      var p = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 0;
      prog.style.transform = "scaleX(" + p.toFixed(4) + ")";
    }
  }
  w.addEventListener("scroll", function () { if (!ticking) { ticking = true; w.requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();

  /* Mobile menu: full screen, rest of the page inert while open */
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

  /* Desktop dropdowns: one open at a time, close on outside click / Escape */
  var dds = [].slice.call(d.querySelectorAll(".ndd"));
  dds.forEach(function (x) {
    x.addEventListener("toggle", function () { if (x.open) dds.forEach(function (o) { if (o !== x) o.open = false; }); });
  });
  d.addEventListener("click", function (e) { dds.forEach(function (x) { if (x.open && !x.contains(e.target)) x.open = false; }); });
  d.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    dds.forEach(function (x) { if (x.open) { x.open = false; x.querySelector("summary").focus(); } });
  });

  /* "On this page": highlight the section being read */
  var links = [].slice.call(d.querySelectorAll(".toc a[href^='#']"));
  if (links.length && "IntersectionObserver" in w) {
    var map = {};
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

  /* Reveal cards and section heads that start below the fold */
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

  /* Hide the mobile action bar while the enquiry form is on screen */
  var bar = d.querySelector(".bar"), card = d.getElementById("enquire");
  if (bar && card && "IntersectionObserver" in w) {
    new IntersectionObserver(function (ents) { bar.classList.toggle("away", ents[0].isIntersecting); }).observe(card);
  }

  /* Enquiry form: POST to form_endpoint if set, else WhatsApp if set, else copy + Instagram DM */
  var f = d.getElementById("enquiry");
  if (!f) return;
  var msg = f.querySelector(".fmsg");
  function say(t, cls, link) {
    msg.textContent = t;
    msg.className = "fmsg " + cls;
    if (link) {
      var a = d.createElement("a");
      a.className = "btn btn--ig btn--block"; a.href = link.href; a.rel = "noopener"; a.target = "_blank";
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
  f.addEventListener("submit", function (e) {
    e.preventDefault();
    if (f.querySelector("[name=website]").value) return; // honeypot
    var v = {};
    new FormData(f).forEach(function (val, k) { if (k !== "website") v[k] = String(val).trim(); });
    if (!v.name) { say("Please enter your name.", "err"); f.name.focus(); return; }
    var digits = (v.phone || "").replace(/\D/g, "");
    if (digits.length < 10) { say("Please enter a 10-digit mobile / WhatsApp number.", "err"); f.phone.focus(); return; }
    var brand = f.getAttribute("data-brand");
    var text = "Hi " + brand + ", I would like a free profile check.\n" +
      "Name: " + v.name + "\nPhone: " + v.phone + (v.email ? "\nEmail: " + v.email : "") +
      "\nCountry of interest: " + (v.country || "Not sure yet") + "\nIntake: " + (v.intake || "Not sure yet") +
      (v.message ? "\nMessage: " + v.message : "");
    var ep = f.getAttribute("data-endpoint"), wa = f.getAttribute("data-wa"), ig = f.getAttribute("data-ig");
    if (ep) {
      var btn = f.querySelector("button[type=submit]");
      btn.disabled = true; say("Sending...", "ok");
      v.page = location.pathname;
      fetch(ep, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: JSON.stringify(v) })
        .then(function () { say("Thank you. We have your details and will get back to you soon.", "ok"); f.reset(); })
        .catch(function () { say("Could not send. Please try again, or message us on Instagram.", "err", ig ? { href: ig, text: "Message on Instagram" } : null); })
        .then(function () { btn.disabled = false; });
      return;
    }
    if (wa) {
      say("Opening WhatsApp with your details filled in...", "ok");
      w.open("https://wa.me/" + wa + "?text=" + encodeURIComponent(text), "_blank", "noopener");
      return;
    }
    var copied = copy(text);
    var handle = "@" + (f.getAttribute("data-ig-handle") || "");
    var tab = w.open(ig, "_blank");
    if (tab) { try { tab.opener = null; } catch (err) {} }
    say(copied
      ? "Your details are copied. Instagram is opening: paste them into a message to " + handle + " and send. We reply there."
      : "Instagram is opening. Please send " + handle + " your name, number, country and intake in a message.",
      "ok", { href: ig, text: tab ? "Instagram did not open? Tap here" : "Open Instagram to send" });
  });
})();
