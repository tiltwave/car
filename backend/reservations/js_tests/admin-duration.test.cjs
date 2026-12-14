const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const vm = require("node:vm");
const source = readFileSync(join(__dirname, "../static/reservations/admin-duration.js"), "utf8");

function screen(fetch, handover = false) {
  const listeners = {};
  const status = { value: "return", addEventListener: (name, fn) => { listeners[`status-${name}`] = fn; } };
  const editor = { open: true, addEventListener: (name, fn) => { listeners[`editor-${name}`] = fn; } };
  if (handover) { editor.querySelector = () => status; }
  const input = {
    value: "2026-10-27T09:00", validity: { valid: true },
    addEventListener: (name, fn) => { listeners[name] = fn; },
    closest: () => editor,
    dataset: handover ? { durationMode: "actual" } : {},
  };
  const output = { textContent: "6 days", dataset: { previewUrl: "/admin/reservations/reservation/test/duration/" } };
  let timer;
  vm.runInNewContext(source, {
    document: { getElementById: () => output, querySelectorAll: () => [input] },
    window: { location: { origin: "http://127.0.0.1:8000" }, addEventListener: (name, fn) => { listeners[name] = fn; } },
    setTimeout: (fn) => { timer = fn; }, clearTimeout: () => { timer = null; },
    URL, AbortController, fetch,
  });
  return { input, output, listeners, editor, status, flush: () => timer() };
}

test("date edits display the server duration without submitting or calculating prices", async () => {
  let calls = 0;
  const page = screen(async (url, options) => {
    calls++;
    assert.equal(url.searchParams.get("return_at"), "2026-10-27T09:00");
    assert.equal(options.cache, "no-store");
    assert.equal(options.credentials, "same-origin");
    return { ok: true, json: async () => ({ duration: "6 days, 2 hours" }) };
  });
  page.listeners.input();
  assert.equal(page.output.textContent, "Calculating…");
  await page.flush();
  assert.equal(page.output.textContent, "6 days, 2 hours");
  assert.equal(calls, 1);
});

test("clearing an input cancels preview instead of leaving a misleading day count", () => {
  const page = screen(() => { throw new Error("Should not fetch"); });
  page.input.value = "";
  page.listeners.change();
  assert.match(page.output.textContent, /Choose a valid return/);
});

test("stale responses cannot overwrite newer dates", async () => {
  let completeFirst;
  let calls = 0;
  const page = screen(async () => {
    calls++;
    if (calls === 1) await new Promise((resolve) => { completeFirst = resolve; });
    return { ok: true, json: async () => ({ duration: calls === 1 ? "6 days" : "8 days" }) };
  });
  page.listeners.input();
  const first = page.flush();
  page.listeners.input();
  await page.flush();
  page.output.textContent = "newest result";
  completeFirst();
  await first;
  assert.equal(page.output.textContent, "newest result");
});

test("expired sessions or network failures do not retain a stale duration", async () => {
  const page = screen(async () => ({ ok: false, status: 403 }));
  page.listeners.pageshow();
  await page.flush();
  assert.match(page.output.textContent, /Unable to preview/);
});

test("closing the date editor restores the saved duration", async () => {
  const page = screen(async () => ({ ok: true, json: async () => ({ duration: "8 days" }) }));
  page.listeners.input();
  await page.flush();
  page.editor.open = false;
  page.listeners["editor-toggle"]();
  assert.equal(page.output.textContent, "6 days");
});

test("actual return preview uses server actual-duration mode and restores when deselected", async () => {
  const page = screen(async (url) => {
    assert.equal(url.searchParams.get("mode"), "actual");
    return { ok: true, json: async () => ({ duration: "3 days" }) };
  }, true);
  page.listeners["status-change"]();
  await page.flush();
  assert.equal(page.output.textContent, "3 days");
  page.status.value = "";
  page.listeners["status-change"]();
  assert.equal(page.output.textContent, "6 days");
});
