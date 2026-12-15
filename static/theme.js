// Runs before the stylesheet paints, so a saved light/dark choice never flashes the other theme.
(function () {
  try {
    var saved = localStorage.getItem("vitrine-theme");
    if (saved === "light" || saved === "dark") document.documentElement.setAttribute("data-theme", saved);
  } catch (e) { /* storage blocked: follow the system setting */ }
})();
