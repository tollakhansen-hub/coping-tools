/* The text and references remain readable if JavaScript is unavailable. */
document.querySelectorAll("[data-evidence-expand]").forEach(section => {
  const isSpanish = document.documentElement.lang === "es";
  const moreLabel = isSpanish ? "Ver más" : "See more";
  const lessLabel = isSpanish ? "Ver menos" : "See less";
  const extra = section.querySelector(".evidence-extra");
  const toggle = section.querySelector(".evidence-toggle");
  if (!extra || !toggle) return;

  function setExpanded(expanded) {
    extra.hidden = !expanded;
    toggle.hidden = false;
    toggle.setAttribute("aria-expanded", String(expanded));
    toggle.textContent = expanded ? lessLabel : moreLabel;
  }

  toggle.addEventListener("click", () => {
    setExpanded(toggle.getAttribute("aria-expanded") !== "true");
  });
  setExpanded(false);
});
