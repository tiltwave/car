/* Disclosures reveal forms; only explicit POST submit buttons mutate reservations. */
(() => {
  const editors = [...document.querySelectorAll('[data-editor]')];
  for (const editor of editors) {
    editor.addEventListener('toggle', () => {
      if (!editor.open) return;
      for (const other of editors) if (other !== editor) other.open = false;
    });
    const close = editor.querySelector('[data-close-editor]');
    close?.addEventListener('click', () => {
      editor.querySelector('form').reset();
      editor.open = false;
      editor.querySelector('summary').focus();
    });
  }
  const cancellation = document.querySelector('[data-cancellation]');
  if (!cancellation) return;
  const reason = cancellation.querySelector('select[name="reason"]');
  const explanation = cancellation.querySelector('[data-cancel-explanation]');
  const confirm = cancellation.querySelector('[data-confirm-cancellation]');
  const update = () => {
    const selected = Boolean(reason.value);
    explanation.hidden = !selected;
    confirm.hidden = !selected;
    confirm.disabled = !selected;
  };
  reason.required = true;
  reason.addEventListener('change', update);
  cancellation.addEventListener('toggle', update);
  window.addEventListener('pageshow', update);
  update();
})();
