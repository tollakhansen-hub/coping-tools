/* The text and references remain readable if JavaScript is unavailable. */
document.querySelectorAll("[data-evidence-expand]").forEach(section => {
  const extra = section.querySelector(".evidence-extra");
  const toggle = section.querySelector(".evidence-toggle");
  if (!extra || !toggle) return;

  function setExpanded(expanded) {
    extra.hidden = !expanded;
    toggle.hidden = false;
    toggle.setAttribute("aria-expanded", String(expanded));
    toggle.textContent = expanded ? "See less" : "See more";
  }

  toggle.addEventListener("click", () => {
    setExpanded(toggle.getAttribute("aria-expanded") !== "true");
  });
  setExpanded(false);
});
