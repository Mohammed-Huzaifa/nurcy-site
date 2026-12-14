// Nurcy website: menu, FAQ search, forms and store links. No libraries.
(function () {
  "use strict";

  // ---- Mobile menu ----
  var btn = document.querySelector("[data-menu]");
  var menu = document.getElementById("menu");
  if (btn && menu) {
    var setOpen = function (open) {
      document.body.classList.toggle("menu-open", open);
      btn.setAttribute("aria-expanded", String(open));
      document.body.style.overflow = open ? "hidden" : "";
      var h = document.querySelector(".site-header");
      if (open && h) h.classList.remove("light");
      if (!open) window.dispatchEvent(new Event("scroll"));
    };
    btn.addEventListener("click", function () { setOpen(!document.body.classList.contains("menu-open")); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") setOpen(false); });
    menu.querySelectorAll("a").forEach(function (a) { a.addEventListener("click", function () { setOpen(false); }); });
  }

  // ---- One-off moments when a block comes into view ----
  var inview = document.querySelectorAll("[data-inview]");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { rootMargin: "0px 0px -15% 0px", threshold: 0.2 });
    inview.forEach(function (el) { io.observe(el); });
  } else {
    inview.forEach(function (el) { el.classList.add("in"); });
  }

  // ---- Story line: each word lights up as it is read ----
  var story = document.querySelector("[data-words]");
  var words = [];
  if (story) {
    var split = function (node) {
      Array.prototype.slice.call(node.childNodes).forEach(function (child) {
        if (child.nodeType === 3) {
          var frag = document.createDocumentFragment();
          child.textContent.split(/(\s+)/).forEach(function (part) {
            if (!part) return;
            if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
            var w = document.createElement("span");
            w.className = "w" + (node.classList && node.classList.contains("hl") ? " hl" : "");
            w.textContent = part;
            frag.appendChild(w);
            words.push(w);
          });
          node.replaceChild(frag, child);
        } else if (child.nodeType === 1) { split(child); }
      });
    };
    split(story.querySelector(".story-text"));
  }

  // ---- App story: the phone stays while the steps change ----
  var app = document.querySelector("[data-story]");
  var chapters = app ? app.querySelectorAll(".chapter") : [];
  var screens = app ? app.querySelectorAll(".scr") : [];
  var bars = app ? app.querySelectorAll(".progress i") : [];
  var current = -1;
  var setStep = function (n) {
    if (n === current) return;
    current = n;
    [chapters, screens].forEach(function (list) {
      Array.prototype.forEach.call(list, function (el, i) { el.classList.toggle("on", i === n); el.classList.toggle("past", i < n); });
    });
  };

  // ---- Header shadow, story progress and the phone download bar, on one scroll loop ----
  var header = document.querySelector(".site-header");
  var sticky = document.querySelector("[data-sticky]");
  var heroEl = document.querySelector(".hero");
  var finalEl = document.querySelector(".final");
  var ticking = false;
  var progress = function (el) {
    var r = el.getBoundingClientRect();
    var range = r.height - window.innerHeight;
    return range > 0 ? Math.min(1, Math.max(0, -r.top / range)) : (r.top < 0 ? 1 : 0);
  };
  var update = function () {
    ticking = false;
    if (header) {
      header.classList.toggle("scrolled", window.scrollY > 8);
      if (heroEl) header.classList.toggle("light", heroEl.getBoundingClientRect().bottom < header.offsetHeight && !document.body.classList.contains("menu-open"));
    }
    if (sticky && heroEl) {
      // Shown between the hero and the closing download section, but not over the phone story.
      var vh = window.innerHeight;
      var inApp = app && app.getBoundingClientRect().top < vh && app.getBoundingClientRect().bottom > 0;
      var atEnd = finalEl && finalEl.getBoundingClientRect().top < vh;
      sticky.classList.toggle("show", heroEl.getBoundingClientRect().bottom < 80 && !inApp && !atEnd);
    }
    if (words.length) {
      var lit = Math.round(progress(story) * 1.25 * words.length);
      words.forEach(function (w, i) { w.classList.toggle("on", i < lit); });
    }
    if (app && chapters.length) {
      var p = progress(app) * chapters.length;
      setStep(Math.min(chapters.length - 1, Math.floor(p)));
      Array.prototype.forEach.call(bars, function (b, i) { b.style.setProperty("--p", Math.min(1, Math.max(0, p - i)).toFixed(3)); });
    }
  };
  window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
  window.addEventListener("resize", update);
  update();

  // ---- FAQ: search and topics ----
  var faq = document.querySelector("[data-faq]");
  if (faq) {
    var input = faq.querySelector("#faq-q");
    var topicBtns = faq.querySelectorAll("[data-topic]");
    var groups = faq.querySelectorAll("[data-group]");
    var empty = faq.querySelector("[data-empty]");
    var topic = "";
    var apply = function () {
      var q = input.value.trim().toLowerCase();
      var shown = 0;
      groups.forEach(function (g) {
        var inTopic = !topic || g.getAttribute("data-group") === topic;
        var any = false;
        g.querySelectorAll("details").forEach(function (d) {
          var hit = inTopic && (!q || d.textContent.toLowerCase().indexOf(q) > -1);
          d.hidden = !hit;
          if (hit) { any = true; shown++; }
          if (q && hit) d.open = true;
        });
        g.hidden = !any;
      });
      empty.style.display = shown ? "none" : "block";
    };
    input.addEventListener("input", apply);
    topicBtns.forEach(function (b) {
      b.addEventListener("click", function () {
        topic = b.getAttribute("data-topic");
        topicBtns.forEach(function (o) { o.setAttribute("aria-pressed", String(o === b)); });
        apply();
      });
    });
  }

  // ---- Forms: post to the form handler and show the reference ----
  document.querySelectorAll("form[data-form]").forEach(function (form) {
    var error = form.querySelector("[data-error]");
    var success = form.parentElement.querySelector("[data-success]");
    var submit = form.querySelector("button[type=submit]");
    var label = submit.textContent;

    var clear = function () {
      error.classList.remove("show");
      form.querySelectorAll(".err").forEach(function (el) { el.textContent = ""; });
      form.querySelectorAll("[aria-invalid]").forEach(function (el) { el.removeAttribute("aria-invalid"); });
    };
    var fieldError = function (name, msg) {
      var el = form.querySelector("#" + name + "-err");
      var inp = form.querySelector("[name=" + name + "]");
      if (el) el.textContent = msg;
      if (inp) inp.setAttribute("aria-invalid", "true");
    };
    var showError = function (msg) { error.textContent = msg; error.classList.add("show"); };

    // Quick checks in the browser; the server checks everything again.
    var validate = function () {
      var kind = form.getAttribute("data-form");
      var v = function (n) { var el = form.elements[n]; return el ? String(el.value || "").trim() : ""; };
      var phone = v("phone").replace(/\D/g, "").replace(/^(91|0)(?=\d{10}$)/, "");
      var errs = {};
      if (form.elements.category && !v("category")) errs.category = kind === "complaint" ? "Choose what your complaint is about." : "Choose a topic.";
      if (form.elements.organisation && !v("organisation")) errs.organisation = "Enter the hospital's name.";
      if (!v("name")) errs.name = "Please enter your name.";
      if (phone && !/^[6-9]\d{9}$/.test(phone)) errs.phone = "Enter a 10-digit Indian mobile number.";
      if (kind === "complaint" && !phone) errs.phone = "We need a mobile number to follow up on a complaint.";
      if (!phone && !v("email")) errs.phone = "Give a mobile number or email so we can reply.";
      if (v("email") && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v("email"))) errs.email = "Enter a valid email address.";
      if (v("message").length < 10) errs.message = "Tell us a little more (at least 10 characters).";
      if (!form.elements.consent.checked) errs.consent = "Please agree so we can use these details to reply.";
      return errs;
    };

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      clear();
      var errs = validate();
      var names = Object.keys(errs);
      if (names.length) {
        names.forEach(function (n) { fieldError(n, errs[n]); });
        showError("Please check the highlighted fields.");
        var first = form.querySelector("[name=" + names[0] + "]");
        if (first) first.focus();
        return;
      }
      submit.disabled = true;
      submit.textContent = "Sending…";
      fetch(form.action, { method: "POST", body: new URLSearchParams(new FormData(form)), headers: { Accept: "application/json" } })
        .then(function (r) { return r.json().catch(function () { return { error: "fail" }; }); })
        .then(function (data) {
          if (data && data.ok) {
            form.hidden = true;
            success.querySelector("[data-ref]").textContent = data.reference;
            success.classList.add("show");
            success.focus();
            success.scrollIntoView({ behavior: "smooth", block: "center" });
            return;
          }
          if (data && data.fields) Object.keys(data.fields).forEach(function (n) { fieldError(n, data.fields[n]); });
          showError(data && data.error && data.error !== "fail" ? data.error : "We couldn't send this just now. Please try again, or email grievance@nurcy.com.");
        })
        .catch(function () { showError("No connection. Please check your internet and try again, or email grievance@nurcy.com."); })
        .then(function () { submit.disabled = false; submit.textContent = label; });
    });
  });

  // ---- Download page: on a phone, open the right store straight away ----
  var stores = window.NURCY_STORES;
  if (stores) {
    var ua = navigator.userAgent || "";
    var target = /android/i.test(ua) ? stores.play : /iphone|ipad|ipod/i.test(ua) ? stores.ios : "";
    if (target && location.search.indexOf("stay") === -1) location.replace(target);
  }
})();
