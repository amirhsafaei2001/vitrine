(function () {
  "use strict";
  var TOKEN = document.querySelector('meta[name="vitrine-token"]').content;
  var $ = function (id) { return document.getElementById(id); };
  var S = { data: { profile: {}, achievements: [] }, github: {}, repo: "", token_url: "" };
  var editing = -1, getAchLinks, getProfLinks;
  var LEVEL_FA = { Intern: "کارآموز", Junior: "جونیور", "Mid-level": "میدلول", Senior: "سنیور" };

  // ---------- helpers (DOM built with textContent only: no HTML injection)
  function h(tag, attrs) {
    var el = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") el.textContent = attrs[k]; else el.setAttribute(k, attrs[k]);
    });
    for (var i = 2; i < arguments.length; i++) if (arguments[i]) el.appendChild(arguments[i]);
    return el;
  }
  function api(path, body) {
    var opts = body === undefined ? {} : {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Vitrine-Token": TOKEN },
      body: JSON.stringify(body)
    };
    return fetch(path, opts).then(function (r) { return r.json(); });
  }
  var toastTimer;
  function toast(msg) {
    var t = $("toast"); t.textContent = msg; t.classList.add("show");
    clearTimeout(toastTimer); toastTimer = setTimeout(function () { t.classList.remove("show"); }, 2600);
  }
  function errText(res) { return (res.errors || [res.problem || "خطای نامشخص"]).join("\n"); }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function clear(el) { el.textContent = ""; return el; }

  // ---------- links editor
  function linksEditor(container, links) {
    clear(container);
    var rows = h("div");
    container.appendChild(rows);
    function addRow(l) {
      var row = h("div", { "class": "linkrow" },
        h("input", { placeholder: "عنوان", "aria-label": "عنوان لینک", value: (l && l.title) || "" }),
        h("input", { placeholder: "https://…", "aria-label": "آدرس لینک", dir: "ltr", value: (l && l.url) || "" }),
        h("button", { type: "button", text: "حذف", "aria-label": "حذف لینک" }));
      row.lastChild.addEventListener("click", function () { row.remove(); });
      rows.appendChild(row);
    }
    (links || []).forEach(addRow);
    var add = h("button", { type: "button", text: "افزودن لینک" });
    add.addEventListener("click", function () { addRow(); });
    container.appendChild(add);
    return function () {
      return Array.prototype.map.call(rows.children, function (r) {
        return { title: r.children[0].value.trim(), url: r.children[1].value.trim() };
      }).filter(function (l) { return l.title || l.url; });
    };
  }

  // ---------- list
  function renderList() {
    var ul = clear($("list"));
    var cats = S.data.achievements.map(function (a) { return a.category; }).filter(Boolean)
      .filter(function (c, i, all) { return all.indexOf(c) === i; }).sort(function (x, y) { return x.toLowerCase() < y.toLowerCase() ? -1 : 1; });
    if (!S.data.achievements.length) ul.appendChild(h("li", { "class": "empty-note", text: "هنوز دستاوردی ندارید. اولین مورد را اضافه کنید." }));
    S.data.achievements.map(function (a, i) { return i; }).sort(function (x, y) {
      var a = S.data.achievements[x].date || "", b = S.data.achievements[y].date || "";
      return a < b ? 1 : a > b ? -1 : 0;
    }).forEach(function (i) {
      var a = S.data.achievements[i];
      var sub = [a.date, a.category, LEVEL_FA[a.level], a.featured ? "ویژه" : ""].filter(Boolean).join("، ");
      var edit = h("button", { type: "button", text: "ویرایش" });
      var del = h("button", { type: "button", "class": "danger", text: "حذف" });
      edit.addEventListener("click", function () { openEdit(i); });
      del.addEventListener("click", function () {
        if (confirm("«" + a.title + "» حذف شود؟")) {
          var next = clone(S.data); next.achievements.splice(i, 1); persist(next, "حذف شد");
        }
      });
      var hue = a.category ? cats.indexOf(a.category) % 4 : -1;
      ul.appendChild(h("li", { "class": "item" },
        h("div", {}, h("div", { "class": "t" }, hue >= 0 ? h("span", { "class": "dot hue-" + hue }) : null, document.createTextNode(a.title)), h("div", { "class": "s", text: sub })),
        h("div", { "class": "btns" }, edit, del)));
    });
    var dl = clear($("cats"));
    cats.forEach(function (c) { dl.appendChild(h("option", { value: c })); });
  }
  function fillProfile() {
    var f = $("profileForm"), p = S.data.profile || {};
    ["name", "title", "tagline", "about", "location"].forEach(function (k) { f.elements[k].value = p[k] || ""; });
    f.elements.lang.value = p.lang || "fa";
    getProfLinks = linksEditor($("profileLinks"), p.links);
    showPhoto();
  }

  // ---------- profile photo: cropped to a square and shrunk in the browser, so the site stays fast
  function showPhoto() {
    var has = !!(S.data.profile && S.data.profile.photo);
    $("photoImg").hidden = !has; $("photoNone").hidden = has; $("photoRemove").hidden = !has;
    if (has) $("photoImg").src = "/site/" + S.data.profile.photo + "?t=" + Date.now();
  }
  function squareImage(file) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file), img = new Image();
      img.onload = function () {
        var side = Math.min(img.naturalWidth, img.naturalHeight), out = Math.min(480, side);
        var c = document.createElement("canvas"); c.width = c.height = out;
        c.getContext("2d").drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, out, out);
        URL.revokeObjectURL(url);
        var webp = c.toDataURL("image/webp", 0.86);
        resolve(webp.indexOf("data:image/webp") === 0 ? webp : c.toDataURL("image/jpeg", 0.88));
      };
      img.onerror = function () { URL.revokeObjectURL(url); reject(); };
      img.src = url;
    });
  }
  function sendPhoto(image) {
    return api("/api/photo", { image: image }).then(function (r) {
      if (!r.ok) { $("photoErr").textContent = errText(r); return; }
      $("photoErr").textContent = "";
      if (r.photo) S.data.profile.photo = r.photo; else delete S.data.profile.photo;
      showPhoto(); $("frame").src = "/site/?t=" + Date.now();
      toast(r.photo ? "عکس ذخیره شد" : "عکس حذف شد");
    });
  }
  $("photoInput").addEventListener("change", function (ev) {
    var file = ev.target.files[0]; ev.target.value = "";
    if (!file) return;
    squareImage(file).then(sendPhoto, function () { $("photoErr").textContent = "این فایل تصویر قابل خواندن نیست."; });
  });
  $("photoRemove").addEventListener("click", function () { sendPhoto(""); });

  // ---------- save = validate + write JSON + rebuild site
  function persist(next, okMsg) {
    $("saved").textContent = "در حال ذخیره…";
    return api("/api/data", next).then(function (res) {
      if (!res.ok) { $("saved").textContent = "ذخیره نشد"; return res; }
      S.data = next; renderList();
      $("frame").src = "/site/?t=" + Date.now();
      $("saved").textContent = "ذخیره شد. هنوز منتشر نشده است.";
      if (okMsg) toast(okMsg);
      return res;
    });
  }

  // ---------- welcome
  $("welcomeForm").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var f = ev.target;
    persist({ profile: { name: f.elements.name.value, title: f.elements.title.value, lang: f.elements.lang.value }, achievements: [] }).then(function (res) {
      if (res.ok) showApp(); else $("welcomeErr").textContent = errText(res);
    });
  });
  function showApp() { $("welcome").hidden = true; $("app").hidden = false; fillProfile(); renderList(); $("frame").src = "/site/?t=" + Date.now(); }

  // ---------- tabs
  function selectTab(which) {
    var ach = which === "ach";
    $("tabAch").setAttribute("aria-selected", ach); $("tabProf").setAttribute("aria-selected", !ach);
    $("paneAch").hidden = !ach; $("paneProf").hidden = ach;
  }
  $("tabAch").addEventListener("click", function () { selectTab("ach"); });
  $("tabProf").addEventListener("click", function () { selectTab("prof"); });

  $("profileForm").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var f = ev.target, next = clone(S.data);
    next.profile = { links: getProfLinks() };
    if (S.data.profile.photo) next.profile.photo = S.data.profile.photo;
    ["name", "title", "tagline", "about", "location", "lang"].forEach(function (k) { next.profile[k] = f.elements[k].value; });
    persist(next, "پروفایل ذخیره شد").then(function (res) { $("profileErr").textContent = res.ok ? "" : errText(res); });
  });

  // ---------- achievement dialog
  function openEdit(i) {
    editing = i;
    var a = i >= 0 ? S.data.achievements[i] : {}, f = $("achForm");
    $("editTitle").textContent = i >= 0 ? "ویرایش دستاورد" : "دستاورد جدید";
    ["title", "date", "category", "description"].forEach(function (k) { f.elements[k].value = a[k] || ""; });
    f.elements.tags.value = (a.tags || []).join(", ");
    f.elements.level.value = a.level || "";
    f.elements.featured.checked = !!a.featured;
    getAchLinks = linksEditor($("achLinks"), a.links);
    $("editErr").textContent = "";
    $("editDlg").showModal();
    f.elements.title.focus();
  }
  $("add").addEventListener("click", function () { openEdit(-1); });
  $("editCancel").addEventListener("click", function () { $("editDlg").close(); });
  $("achForm").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var f = ev.target;
    var item = {
      title: f.elements.title.value, date: f.elements.date.value, category: f.elements.category.value,
      description: f.elements.description.value, level: f.elements.level.value,
      tags: f.elements.tags.value.split(/[,،]/), featured: f.elements.featured.checked, links: getAchLinks()
    };
    var next = clone(S.data);
    if (editing >= 0) next.achievements[editing] = item; else next.achievements.push(item);
    persist(next, "دستاورد ذخیره شد").then(function (res) {
      if (res.ok) $("editDlg").close(); else $("editErr").textContent = errText(res);
    });
  });

  // ---------- device preview
  function deviceGroup(stage) {
    var group = h("div", { "class": "devices", role: "group", "aria-label": "اندازهٔ صفحه" });
    [["m", "موبایل"], ["t", "تبلت"], ["d", "دسکتاپ"]].forEach(function (d) {
      var b = h("button", { type: "button", "data-dev": d[0], "aria-pressed": d[0] === "d" ? "true" : "false", text: d[1] });
      b.addEventListener("click", function () { pickDevice(stage, group, d[0]); });
      group.appendChild(b);
    });
    return group;
  }
  function pickDevice(stage, group, dev) {
    stage.className = "stage dev-" + dev;
    Array.prototype.forEach.call(group.querySelectorAll("button"), function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-dev") === dev); });
  }
  (function () {
    var group = document.querySelector(".case-bar .devices"), stage = document.querySelector(".stage");
    Array.prototype.forEach.call(group.querySelectorAll("button"), function (b) {
      b.addEventListener("click", function () { pickDevice(stage, group, b.getAttribute("data-dev")); });
    });
  })();

  // ---------- publish: preview, connect, choose address, confirm. Every publish asks first.
  var STEPS = ["پیش‌نمایش", "اتصال به GitHub", "نشانی سایت", "تأیید و انتشار"];
  function setStep(n) {
    $("pubDlg").classList.toggle("wide", n === 0);
    var ol = clear($("steps"));
    STEPS.forEach(function (s, i) { ol.appendChild(h("li", { "class": i === n ? "now" : i < n ? "done" : "", text: s })); });
  }
  function body(nodes) { var b = clear($("pubBody")); nodes.forEach(function (n) { if (n) b.appendChild(n); }); }
  function btn(text, cls, fn) { var b = h("button", { type: "button", "class": cls || "", text: text }); b.addEventListener("click", fn); return b; }
  function closePub() { $("pubDlg").close(); }

  function openPublish() {
    $("pubDlg").showModal();
    stepPreview();
  }

  function stepPreview() {
    setStep(0);
    $("pubDlg").classList.add("wide");
    var frame = h("iframe", { src: "/site/?t=" + Date.now(), title: "پیش‌نمایش پیش از انتشار" });
    var stage = h("div", { "class": "stage" }, frame);
    var group = deviceGroup(stage);
    body([
      h("div", { "class": "row" }, h("p", { text: "این همان صفحه‌ای است که منتشر می‌شود. اول آن را بررسی کنید." }), group),
      stage,
      h("div", { "class": "row" },
        btn("درست است، ادامه", "primary", function () { if (S.github.connected) stepAddress(); else stepConnect(); }),
        btn("برمی‌گردم و ویرایش می‌کنم", "", closePub))
    ]);
  }
  $("publish").addEventListener("click", openPublish);

  function stepConnect(msg) {
    setStep(1);
    var link = h("a", { href: S.token_url, target: "_blank", rel: "noopener noreferrer", text: "صفحهٔ ساخت توکن در GitHub" });
    var input = h("input", { type: "password", dir: "ltr", autocomplete: "off", "aria-label": "توکن GitHub", placeholder: "ghp_…" });
    var err = h("p", { "class": "err", role: "alert", text: msg || "" });
    var go = btn("اتصال", "primary", function () {
      go.disabled = true;
      api("/api/github/connect", { token: input.value }).then(function (r) {
        go.disabled = false;
        if (!r.ok) { err.textContent = errText(r); return; }
        S.github = { connected: true, login: r.login }; if (!S.repo) S.repo = r.login + ".github.io";
        stepAddress();
      });
    });
    body([
      h("p", { text: "برای ساخت سایت در حساب خودتان، پنل به یک توکن دسترسی نیاز دارد. این کار فقط یک بار لازم است و به نصب Git نیازی ندارد." }),
      h("ol", { "class": "how" },
        h("li", {}, link, document.createTextNode(" را باز کنید (اگر وارد نیستید، اول وارد GitHub شوید).")),
        h("li", { text: "پایین صفحه روی Generate token بزنید." }),
        h("li", { text: "توکن را کپی کنید و اینجا بچسبانید. GitHub آن را فقط یک بار نشان می‌دهد." })),
      h("label", { text: "توکن" }, input), err,
      h("p", { "class": "s", text: "توکن فقط روی همین کامپیوتر و بیرون از پوشهٔ پروژه ذخیره می‌شود." }),
      h("div", { "class": "row" }, go, btn("انصراف", "", closePub))
    ]);
    input.focus();
  }

  function stepAddress(msg) {
    setStep(2);
    var login = S.github.login, userSite = login + ".github.io";
    var custom = S.repo && S.repo !== userSite;
    var r1 = h("input", { type: "radio", name: "addr", value: "user" }), r2 = h("input", { type: "radio", name: "addr", value: "custom" });
    (custom ? r2 : r1).checked = true;
    var name = h("input", { dir: "ltr", value: custom ? S.repo : "my-portfolio", "aria-label": "نام مخزن", maxlength: "100" });
    var err = h("p", { "class": "err", role: "alert", text: msg || "" });
    var go = btn("ادامه", "primary", function () {
      go.disabled = true;
      api("/api/publish/preview", { repo: r2.checked ? name.value : userSite }).then(function (p) {
        go.disabled = false;
        if (!p.ok) { err.textContent = errText(p); return; }
        stepConfirm(p);
      }, function () { go.disabled = false; err.textContent = "ارتباط با پنل قطع شد."; });
    });
    var off = btn("قطع اتصال", "", function () {
      api("/api/github/disconnect", {}).then(function () { S.github = {}; stepConnect(); });
    });
    body([
      h("p", {}, document.createTextNode("متصل به "), h("b", { dir: "ltr", text: login }), document.createTextNode(". سایت کجا منتشر شود؟")),
      h("label", { "class": "choice" }, r1, h("span", {}, h("b", { text: "نشانی اصلی (پیشنهادی)" }), h("span", { dir: "ltr", text: "https://" + userSite + "/" }))),
      h("label", { "class": "choice" }, r2, h("span", {}, h("b", { text: "نشانی دلخواه" }), h("span", { text: "با این نام در GitHub مخزن ساخته می‌شود:" }), name)),
      err,
      h("div", { "class": "row" }, h("span", {}, go, document.createTextNode(" "), btn("انصراف", "", closePub)), off)
    ]);
  }

  function stepConfirm(p) {
    setStep(3);
    var list = h("ul", { "class": "files" });
    p.files.forEach(function (f) { list.appendChild(h("li", { text: f.path + "  (" + f.size + " B)" })); });
    var ack = h("input", { type: "checkbox" });
    var warn = p.foreign ? h("div", { "class": "warn" },
      h("p", { text: "این مخزن از قبل محتوای دیگری دارد که ساختهٔ ویترین نیست. با انتشار، فایل‌های فعلی آن با این سایت جایگزین می‌شوند (تاریخچهٔ Git در GitHub می‌ماند)." }),
      h("label", { "class": "choice" }, ack, h("span", { text: "می‌دانم و جایگزینی را تأیید می‌کنم" }))) : null;
    var err = h("p", { "class": "err", role: "alert" });
    var go = btn("انتشار", "pin", function () {
      go.disabled = true; go.textContent = "در حال انتشار…";
      api("/api/publish/confirm", { confirm_id: p.confirm_id, overwrite: ack.checked }).then(function (r) {
        if (r.ok) { done(r); return; }
        go.disabled = false; go.textContent = "انتشار"; err.textContent = errText(r);
      }, function () { go.disabled = false; go.textContent = "انتشار"; err.textContent = "ارتباط با پنل قطع شد."; });
    });
    if (p.foreign) { go.disabled = true; ack.addEventListener("change", function () { go.disabled = !ack.checked; }); }
    body([
      h("p", {}, document.createTextNode(p.exists ? "مخزن " : "مخزن جدید "), h("b", { dir: "ltr", text: p.login + "/" + p.repo }),
        document.createTextNode(p.exists ? " به‌روزرسانی می‌شود." : " ساخته می‌شود.")),
      h("p", { "class": "url", text: p.url }),
      h("p", { text: "فایل‌هایی که منتشر می‌شوند (همان چیزی که در پیش‌نمایش می‌بینید):" }),
      list, warn, err,
      h("div", { "class": "row" }, h("span", {}, go, document.createTextNode(" "), btn("برگشت", "", function () { stepAddress(); })), btn("انصراف", "", closePub))
    ]);
  }

  function done(r) {
    S.repo = r.url.replace(/^https:\/\/[^/]+\/?/, "").replace(/\/$/, "") || S.github.login + ".github.io";
    setStep(4);
    var a = h("a", { href: r.url, target: "_blank", rel: "noopener noreferrer", dir: "ltr", text: r.url });
    body([
      h("p", { "class": "ok", text: "منتشر شد." }),
      h("p", { "class": "url" }, a),
      h("p", { text: "GitHub معمولاً بین چند ثانیه تا دو دقیقه طول می‌کشد تا تغییر را نشان دهد. اگر صفحه هنوز باز نشد، کمی صبر کنید و دوباره بارگذاری کنید." }),
      (r.warnings || []).length ? h("p", { "class": "err", text: r.warnings.join("\n") }) : null,
      h("div", { "class": "row" }, btn("بستن", "primary", closePub))
    ]);
    $("saved").textContent = "منتشر شد.";
    toast("منتشر شد");
  }

  // ---------- light / dark (shared with the preview: same key, same origin)
  var root = document.documentElement, systemDark = window.matchMedia("(prefers-color-scheme: dark)");
  function isDark() { var t = root.getAttribute("data-theme"); return t ? t === "dark" : systemDark.matches; }
  function syncTheme() { $("theme").setAttribute("aria-pressed", isDark() ? "true" : "false"); }
  $("theme").addEventListener("click", function () {
    var next = isDark() ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("vitrine-theme", next); } catch (e) { /* applied, not saved */ }
    syncTheme();
  });
  if (systemDark.addEventListener) systemDark.addEventListener("change", syncTheme);
  syncTheme();

  // ---------- init
  api("/api/state").then(function (s) {
    S.data = s.data; S.github = s.github; S.repo = s.repo; S.token_url = s.token_url;
    if (s.onboarded) showApp(); else $("welcome").hidden = false;
  });
})();
