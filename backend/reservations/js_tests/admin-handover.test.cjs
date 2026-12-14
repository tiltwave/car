const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const vm = require("node:vm");
const source = readFileSync(join(__dirname, "../static/reservations/admin-handover.js"), "utf8");

function screen(kind, value) {
  const listeners = {};
  const status = { value, addEventListener: (event, fn) => { listeners[event] = fn; } };
  const date = { value: "2026-10-19T09:00" };
  const button = { textContent: "Confirm update" };
  const section = { querySelectorAll: () => [date] };
  const form = {
    addEventListener: (event, fn) => { listeners[`form-${event}`] = fn; },
    setAttribute: (key, value) => { form[key] = value; },
    removeAttribute: (key) => { delete form[key]; },
    dataset: { handover: kind },
    querySelector: (selector) => ({ "[data-handover-status]": status, "[data-handover-date]": date, "[data-handover-confirm]": button })[selector],
    querySelectorAll: () => [section],
  };
  vm.runInNewContext(source, {
    document: { querySelectorAll: () => [form] },
    window: { addEventListener: (event, fn) => { listeners[event] = fn; } },
    queueMicrotask,
  });
  return { status, date, button, section, listeners, form };
}

for (const kind of ["collected", "return"]) {
  test(`${kind}: selecting handover reveals and requires the editable date, without submitting`, () => {
    const page = screen(kind, "");
    assert.equal(page.section.hidden, true);
    assert.equal(page.date.disabled, true);
    assert.equal(page.button.disabled, true);
    page.status.value = kind;
    page.listeners.change();
    assert.equal(page.section.hidden, false);
    assert.equal(page.date.required, true);
    assert.equal(page.date.disabled, false);
    assert.equal(page.button.disabled, false);
    page.date.value = "2026-10-18T08:00";
    page.status.value = "";
    page.listeners.change();
    page.status.value = kind;
    page.listeners.change();
    assert.equal(page.date.value, "2026-10-18T08:00");
  });
}

test("not picked up needs no actual date; saved handover dates remain editable on reload", () => {
  const page = screen("collected", "not_collected");
  assert.equal(page.date.required, false);
  assert.equal(page.date.disabled, true);
  assert.equal(page.button.disabled, false);
  page.status.value = "collected";
  page.listeners.pageshow();
  assert.equal(page.date.disabled, false);
  assert.equal(page.section.hidden, false);
});

test("explicit submission shows Saving and blocks repeat submits until navigation", () => {
  const page = screen("collected", "collected");
  let prevented = 0;
  const event = { preventDefault: () => { prevented++; } };
  page.listeners["form-submit"](event);
  assert.equal(prevented, 0);
  assert.equal(page.button.textContent, "Saving…");
  assert.equal(page.button.disabled, true);
  assert.equal(page.form["aria-busy"], "true");
  assert.equal(page.date.disabled, false); // Still included in the submitted form.
  page.listeners["form-submit"](event);
  assert.equal(prevented, 1);
  page.listeners.pageshow();
  assert.equal(page.button.textContent, "Confirm update");
  assert.equal(page.button.disabled, false);
  assert.equal(page.form["aria-busy"], undefined);
});

test("cancel edit resets conditional date visibility after native form reset", async () => {
  const page = screen("collected", "collected");
  page.listeners["form-reset"]();
  page.status.value = "";
  await new Promise(queueMicrotask);
  assert.equal(page.section.hidden, true);
  assert.equal(page.date.required, false);
  assert.equal(page.button.disabled, true);
});
