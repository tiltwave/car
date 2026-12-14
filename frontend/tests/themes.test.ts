import assert from "node:assert/strict";
import test from "node:test";
import { defaultThemeId, resolveThemeId, themes, themeIds } from "../packages/design/src/themes.ts";
import { themePreferenceCookie, themeStyleSheet, themeVariables } from "../apps/web/lib/theme.ts";

function luminance(hex: string) {
  const [r, g, b] = hex.slice(1).match(/../g)!.map((value) => parseInt(value, 16) / 255)
    .map((value) => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
  return r * 0.2126 + g * 0.7152 + b * 0.0722;
}

function contrast(a: string, b: string) {
  const values = [luminance(a), luminance(b)].sort((a, b) => b - a);
  return (values[0] + 0.05) / (values[1] + 0.05);
}

test("Apple Inspired is the default and the original Teal Classic remains available", () => {
  assert.equal(defaultThemeId, "apple-inspired");
  assert.equal(themes[defaultThemeId].colors.primary, "#0071E3");
  assert.equal(themes["teal-classic"].colors.primary, "#0F766E");
  assert.deepEqual(themeIds, ["apple-inspired", "teal-classic"]);
});

test("unknown, malformed, and prototype-property preferences fall back safely", () => {
  for (const value of [undefined, null, "", "purple", "__proto__", "constructor", {}, "teal-classic; Path=/evil"]) {
    assert.equal(resolveThemeId(value), defaultThemeId);
  }
  for (const id of themeIds) assert.equal(resolveThemeId(id), id);
});

test("themes expose identical complete tokens with native-compatible radii", () => {
  assert.deepEqual(Object.keys(themes["apple-inspired"].colors), Object.keys(themes["teal-classic"].colors));
  for (const theme of Object.values(themes)) {
    for (const color of Object.values(theme.colors)) assert.match(color, /^#[0-9A-F]{6}$/);
    for (const radius of Object.values(theme.radius)) assert.ok(Number.isFinite(radius) && radius > 0);
  }
  assert.equal(themes["apple-inspired"].radius.button, 980);
  assert.equal(themes["teal-classic"].radius.button, 12);
});

for (const id of themeIds) {
  test(`${id}: text, links, buttons, highlights, and feedback meet 4.5:1 contrast`, () => {
    const c = themes[id].colors;
    const pairs = [
      [c.onPrimary, c.primary], [c.onPrimary, c.primaryHover],
      [c.onAccent, c.accent], [c.onInverse, c.inverse],
      [c.success, c.successSurface], [c.error, c.errorSurface],
      [c.warning, c.warningSurface], [c.info, c.infoSurface],
      ...[c.canvas, c.band, c.card].flatMap((background) => (
        [c.text, c.muted, c.link, c.error].map((foreground) => [foreground, background])
      )),
    ];
    for (const [foreground, background] of pairs) {
      assert.ok(contrast(foreground, background) >= 4.5,
        `${foreground} on ${background}: ${contrast(foreground, background).toFixed(2)}:1`);
    }
  });

  test(`${id}: focus and input borders meet 3:1 against form surfaces`, () => {
    const c = themes[id].colors;
    for (const surface of [c.canvas, c.band, c.card]) {
      assert.ok(contrast(c.focus, surface) >= 3);
      assert.ok(contrast(c.controlBorder, surface) >= 3);
    }
  });
}

test("web adapter generates both scoped palettes from the single source of truth", () => {
  for (const id of themeIds) {
    const theme = themes[id];
    const variables = themeVariables(theme);
    assert.equal(variables["--ui-primary"], theme.colors.primary);
    assert.equal(variables["--ui-primary-hover"], theme.colors.primaryHover);
    assert.equal(variables["--ui-radius-button"], `${theme.radius.button}px`);
    assert.ok(themeStyleSheet.includes(`:root[data-theme="${id}"]`));
    for (const [key, value] of Object.entries(variables)) assert.ok(themeStyleSheet.includes(`${key}:${value}`));
  }
});

test("preference cookie persists only a whitelisted theme and uses Secure on HTTPS", () => {
  assert.equal(themePreferenceCookie("teal-classic", false),
    "carsharing-ui-theme=teal-classic; Path=/; Max-Age=31536000; SameSite=Lax");
  assert.ok(themePreferenceCookie(defaultThemeId, true).endsWith("; Secure"));
  assert.ok(themePreferenceCookie("x; Domain=evil.example", false).startsWith("carsharing-ui-theme=apple-inspired;"));
  assert.ok(!themePreferenceCookie(defaultThemeId, false).includes("Domain="));
});
