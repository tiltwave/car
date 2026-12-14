const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');
const source = readFileSync(join(__dirname, '../static/reservations/admin-controls.js'), 'utf8');

function setup(selected = '') {
  const events = {};
  const reason = { value: selected, addEventListener: (name, fn) => { events[name] = fn; } };
  const explanation = {};
  const confirm = {};
  let resets = 0, focused = false;
  const close = { addEventListener: (name, fn) => { events.close = fn; } };
  const editorEvents = {};
  const editor = {
    open: false,
    addEventListener: (name, fn) => { (editorEvents[name] ??= []).push(fn); },
    querySelector: (selector) => ({
      '[data-close-editor]': close,
      'form': { reset: () => { resets++; reason.value = ''; } },
      'summary': { focus: () => { focused = true; } },
      'select[name="reason"]': reason,
      '[data-cancel-explanation]': explanation,
      '[data-confirm-cancellation]': confirm,
    })[selector],
  };
  const other = { open: true, addEventListener: () => {}, querySelector: () => null };
  vm.runInNewContext(source, {
    document: { querySelectorAll: () => [editor, other], querySelector: () => editor },
    window: { addEventListener: (name, fn) => { events[name] = fn; } },
  });
  return { reason, explanation, confirm, events, editor, other,
    toggle: () => editorEvents.toggle.forEach((fn) => fn()),
    resets: () => resets, focused: () => focused };
}

test('cancellation explanation and confirmation require a reason selection', () => {
  const page = setup();
  assert.equal(page.reason.required, true);
  assert.equal(page.explanation.hidden, true);
  assert.equal(page.confirm.hidden, true);
  assert.equal(page.confirm.disabled, true);
  page.reason.value = '4';
  page.events.change();
  assert.equal(page.explanation.hidden, false);
  assert.equal(page.confirm.disabled, false);
  page.reason.value = '';
  page.events.change();
  assert.equal(page.confirm.hidden, true);
});

test('a selected reason is retained after server validation errors', () => {
  const page = setup('4');
  assert.equal(page.explanation.hidden, false);
  assert.equal(page.confirm.disabled, false);
});

test('opening one editor closes the other; cancel edit resets and restores focus', () => {
  const page = setup('4');
  page.editor.open = true;
  page.toggle();
  assert.equal(page.other.open, false);
  page.events.close();
  page.toggle();
  assert.equal(page.editor.open, false);
  assert.equal(page.resets(), 1);
  assert.equal(page.focused(), true);
  assert.equal(page.explanation.hidden, true);
});
