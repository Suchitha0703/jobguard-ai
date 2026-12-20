(function () {
  "use strict";

  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- theme toggle ---------- */
  var toggle = document.getElementById("themeToggle");
  function currentTheme() {
    return document.documentElement.getAttribute("data-bs-theme") || "light";
  }
  function paintToggle() {
    if (toggle) { toggle.textContent = currentTheme() === "dark" ? "Light mode" : "Dark mode"; }
  }
  if (toggle) {
    paintToggle();
    toggle.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-bs-theme", next);
      try { localStorage.setItem("jobguard-theme", next); } catch (e) {}
      paintToggle();
      document.dispatchEvent(new CustomEvent("themechange", { detail: next }));
    });
  }

  /* ---------- count-up numbers ---------- */
  function countUp(el) {
    var target = parseInt(el.getAttribute("data-count"), 10);
    if (isNaN(target)) { return; }
    if (reduceMotion || target === 0) { el.textContent = String(target); return; }
    var duration = 900;
    var start = null;
    el.textContent = "0";
    function step(ts) {
      if (start === null) { start = ts; }
      var p = Math.min((ts - start) / duration, 1);
      el.textContent = String(Math.round(target * (1 - Math.pow(1 - p, 3))));
      if (p < 1) { window.requestAnimationFrame(step); }
    }
    window.requestAnimationFrame(step);
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-count]"), countUp);

  /* ---------- circular gauge ---------- */
  Array.prototype.forEach.call(document.querySelectorAll(".gauge-value"), function (circle) {
    var target = circle.getAttribute("stroke-dasharray");
    if (reduceMotion || !target) { return; }
    var total = target.split(" ")[1] || "326.7";
    circle.setAttribute("stroke-dasharray", "0 " + total);
    window.requestAnimationFrame(function () {
      window.requestAnimationFrame(function () {
        circle.setAttribute("stroke-dasharray", target);
      });
    });
  });

  /* ---------- home page: examples, counter, spinner ---------- */
  var FIELDS = ["job_title", "company_name", "description", "salary",
                "recruiter_email", "company_website", "application_url"];
  var SAMPLES = {
    low: {
      job_title: "Backend Engineer",
      company_name: "Acme Technologies Pvt Ltd",
      description: "We are hiring a backend engineer with 3+ years of Python experience. Apply through our careers page. Our HR team will email you the interview schedule.",
      salary: "8-12 LPA",
      recruiter_email: "hr@acme.com",
      company_website: "https://acme.com",
      application_url: "https://acme.com/careers"
    },
    medium: {
      job_title: "Accountant",
      company_name: "Mehta Traders",
      description: "Share your PAN card details with HR after selection during onboarding for payroll.",
      recruiter_email: "hr@mehtatraders.com"
    },
    high: {
      job_title: "Data Entry Operator",
      company_name: "Global Online Services",
      description: "Work from home. Earn Rs 5000 per day. No experience required. Pay a refundable security deposit of Rs 2500 to receive your login.",
      recruiter_email: "globalonline.hr@gmail.com"
    },
    clear: {}
  };

  var desc = document.getElementById("description");
  var counter = document.getElementById("descCount");
  function updateCount() {
    if (desc && counter) { counter.textContent = String(desc.value.length); }
  }
  if (desc) {
    desc.addEventListener("input", updateCount);
    updateCount();
  }

  function fill(name) {
    var data = SAMPLES[name] || {};
    FIELDS.forEach(function (field) {
      var el = document.getElementById(field);
      if (el) { el.value = data[field] || ""; }
    });
    updateCount();
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-sample]"), function (btn) {
    btn.addEventListener("click", function () { fill(btn.getAttribute("data-sample")); });
  });

  var form = document.getElementById("analyzeForm");
  var btn = document.getElementById("analyzeBtn");
  var spinner = document.getElementById("analyzeSpinner");
  var label = document.getElementById("analyzeLabel");
  function resetButton() {
    if (btn) { btn.disabled = false; }
    if (spinner) { spinner.classList.add("d-none"); }
    if (label) { label.textContent = "Analyze posting"; }
  }
  if (form && btn) {
    form.addEventListener("submit", function () {
      btn.disabled = true;
      if (spinner) { spinner.classList.remove("d-none"); }
      if (label) { label.textContent = "Analyzing..."; }
    });
    window.addEventListener("pageshow", resetButton);
  }
})();
