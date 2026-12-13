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
    };
    btn.addEventListener("click", function () { setOpen(!document.body.classList.contains("menu-open")); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") setOpen(false); });
    menu.querySelectorAll("a").forEach(function (a) { a.addEventListener("click", function () { setOpen(false); }); });
  }

  // ---- Reveal on scroll (content stays visible without JS) ----
  var rises = document.querySelectorAll(".rise");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    rises.forEach(function (el) { io.observe(el); });
  } else {
    rises.forEach(function (el) { el.classList.add("in"); });
  }

  // ---- Phones: show the download bar once the hero has scrolled away ----
  var sticky = document.querySelector("[data-sticky]");
  var heroEl = document.querySelector(".hero");
  if (sticky && heroEl) {
    var onScroll = function () { sticky.classList.toggle("show", heroEl.getBoundingClientRect().bottom < 80); };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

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

  // ---- Forms: post to /send.php and show the reference ----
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
