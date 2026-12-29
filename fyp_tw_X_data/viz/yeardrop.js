/* Kept so an older cached page cannot hide the year select. Do not wrap it. */
(function () {
  document.querySelectorAll("select#electionYear").forEach((sel) => {
    sel.hidden = false;
    sel.style.position = "";
    sel.style.opacity = "";
    sel.style.pointerEvents = "";
    sel.style.width = "";
    sel.style.height = "";
    sel.removeAttribute("aria-hidden");
    sel.tabIndex = 0;
  });
  document.querySelectorAll(".yeardrop-face, .yeardrop-menu").forEach((node) => node.remove());
})();
