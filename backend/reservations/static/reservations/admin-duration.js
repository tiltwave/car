/* Presentation only: Django computes duration and validates all saved changes. */
(() => {
  const output = document.getElementById("rental-duration");
  const inputs = [...document.querySelectorAll("[data-duration-input]")];
  if (!output || !inputs.length) return;
  const saved = output.textContent;
  let timer;
  let request;
  let sequence = 0;
  const stop = () => {
    clearTimeout(timer);
    request?.abort();
    return ++sequence;
  };
  const restore = () => { stop(); output.textContent = saved; };
  const active = (input) => {
    const editor = input.closest("[data-duration-editor]");
    const status = editor.querySelector?.("[data-handover-status]");
    return editor.open && (!status || status.value === "return");
  };
  const update = (input) => {
    if (!active(input)) { restore(); return; }
    const version = stop();
    if (!input.value || !input.validity.valid) {
      output.textContent = "Choose a valid return date and time.";
      return;
    }
    output.textContent = "Calculating…";
    timer = setTimeout(async () => {
      request = new AbortController();
      try {
        const url = new URL(output.dataset.previewUrl, window.location.origin);
        url.searchParams.set("return_at", input.value);
        if (input.dataset?.durationMode) url.searchParams.set("mode", input.dataset.durationMode);
        const response = await fetch(url, {
          credentials: "same-origin", cache: "no-store", signal: request.signal,
          headers: { Accept: "application/json" },
        });
        if (!response.ok && response.status !== 400) throw new Error("Preview unavailable");
        const result = await response.json();
        if (typeof result.duration !== "string") throw new Error("Invalid preview");
        if (version === sequence) output.textContent = result.duration;
      } catch (error) {
        if (version === sequence && error.name !== "AbortError") {
          output.textContent = "Unable to preview. Check the connection and change the date to retry.";
        }
      }
    }, 200);
  };
  for (const input of inputs) {
    input.addEventListener("input", () => update(input));
    input.addEventListener("change", () => update(input));
    const editor = input.closest("[data-duration-editor]");
    editor.querySelector?.("[data-handover-status]")?.addEventListener("change", () => update(input));
    editor.addEventListener("toggle", () => {
      if (active(input)) update(input);
      else {
        const remaining = inputs.find(active);
        if (remaining) update(remaining);
        else restore();
      }
    });
  }
  window.addEventListener("pageshow", () => {
    const selected = inputs.find(active);
    if (selected) update(selected);
    else restore();
  });
  window.addEventListener("pagehide", stop);
})();
