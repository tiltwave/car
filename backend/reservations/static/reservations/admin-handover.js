/* Reveal an actual timestamp only for physical handover. Never submit automatically. */
(() => {
  for (const form of document.querySelectorAll("[data-handover]")) {
    const status = form.querySelector("[data-handover-status]");
    const date = form.querySelector("[data-handover-date]");
    const button = form.querySelector("[data-handover-confirm]");
    const buttonText = button.textContent;
    let saving = false;
    const update = () => {
      const actual = status.value === form.dataset.handover;
      for (const section of form.querySelectorAll("[data-handover-actual]")) {
        section.hidden = !actual;
        for (const field of section.querySelectorAll("input")) field.disabled = !actual;
      }
      date.required = actual;
      button.disabled = saving || !status.value;
    };
    status.addEventListener("change", update);
    form.addEventListener("submit", (event) => {
      if (saving) { event.preventDefault(); return; }
      saving = true;
      button.textContent = "Saving…";
      form.setAttribute("aria-busy", "true");
      update();
    });
    form.addEventListener("reset", () => queueMicrotask(update));
    window.addEventListener("pageshow", () => {
      saving = false;
      button.textContent = buttonText;
      form.removeAttribute("aria-busy");
      update();
    });
    update();
  }
})();
