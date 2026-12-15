// Progressive enhancement: without JS every card stays visible and the theme follows the system.
(function () {
  "use strict";
  var root = document.documentElement;
  var locale = root.lang === "fa" ? "fa-IR" : "en";

  // ---- light / dark switch
  var themeBtn = document.getElementById("theme");
  var systemDark = window.matchMedia("(prefers-color-scheme: dark)");
  function isDark() {
    var t = root.getAttribute("data-theme");
    return t ? t === "dark" : systemDark.matches;
  }
  function syncThemeButton() {
    if (themeBtn) themeBtn.setAttribute("aria-pressed", isDark() ? "true" : "false");
  }
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = isDark() ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("vitrine-theme", next); } catch (e) { /* not saved; still applied */ }
      syncThemeButton();
    });
    if (systemDark.addEventListener) systemDark.addEventListener("change", syncThemeButton);
    // Another page of this site (or the editing panel) changed the theme.
    window.addEventListener("storage", function (ev) {
      if (ev.key !== "vitrine-theme") return;
      if (ev.newValue === "light" || ev.newValue === "dark") root.setAttribute("data-theme", ev.newValue);
      else root.removeAttribute("data-theme");
      syncThemeButton();
    });
    themeBtn.hidden = false;
    syncThemeButton();
  }

  // ---- filter and search
  var tools = document.getElementById("tools");
  if (!tools) return;
  var input = document.getElementById("q");
  var count = document.getElementById("count");
  var empty = document.getElementById("empty");
  var chips = Array.prototype.slice.call(tools.querySelectorAll(".chip"));
  var cards = Array.prototype.slice.call(document.querySelectorAll(".card"));
  var groups = Array.prototype.slice.call(document.querySelectorAll(".group, .shelf"));
  var category = "";

  // Keep in sync with normalize() in build.py.
  function norm(s) {
    return s.replace(/ي/g, "ی").replace(/ك/g, "ک").toLowerCase();
  }

  function apply() {
    var q = norm(input.value.trim());
    var shown = 0;
    cards.forEach(function (card) {
      var ok =
        (!category || card.getAttribute("data-category") === category) &&
        (!q || card.getAttribute("data-search").indexOf(q) !== -1);
      card.hidden = !ok;
      if (ok) shown++;
    });
    groups.forEach(function (g) {
      g.hidden = !g.querySelector(".card:not([hidden])");
    });
    empty.hidden = shown !== 0;
    count.textContent = shown.toLocaleString(locale) + " " + tools.getAttribute("data-count-label");
  }

  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      category = chip.getAttribute("data-filter");
      chips.forEach(function (c) {
        c.setAttribute("aria-pressed", c === chip ? "true" : "false");
      });
      apply();
    });
  });
  input.addEventListener("input", apply);

  tools.hidden = false;
  apply();
})();
