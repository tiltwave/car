// Run against a local dev/production server; this does not automate a browser.
import assert from "node:assert/strict";

const origin = new URL(process.argv[2] || "http://127.0.0.1:3000/");
assert.ok(origin.protocol === "http:" && ["127.0.0.1", "localhost"].includes(origin.hostname),
  "Only test the local theme preview");

const previewUrl = new URL("/design/themes", origin);
const rootResponse = await fetch(new URL("/", origin), { redirect: "manual" });
assert.equal(rootResponse.status, 307, "Root temporarily redirects without caching a permanent move");
assert.equal(new URL(rootResponse.headers.get("location"), origin).pathname, "/sign-in");
console.log("PASS: / temporarily redirects to /sign-in");

for (const path of ["/register", "/sign-in", "/sign-in/email", "/verify-email", "/account", "/account/password"]) {
  const response = await fetch(new URL(path, origin));
  assert.equal(response.status, 200, path);
  assert.equal(response.headers.get("referrer-policy"), "no-referrer");
  const html = await response.text();
  assert.ok(html.includes('id="main"'));
  assert.ok(html.includes('data-theme="apple-inspired"'));
  const cardHeading = html.indexOf("<h1");
  const heroHeading = html.indexOf("Your next journey");
  assert.ok(cardHeading >= 0 && heroHeading > cardHeading, "Card precedes hero in reading/mobile order");
  assert.ok(html.includes("lg:grid-cols-[1.05fr_1fr]"), "Wide layout puts the card in the first column");
  if (path === "/register") {
    assert.ok(html.toLowerCase().includes('autocomplete="name"'));
    assert.ok(html.toLowerCase().includes('autocomplete="email"'));
    assert.ok(html.includes("(optional)"));
    assert.ok(html.includes("Leave blank to skip."));
    assert.ok(html.includes('id="calling-code"'));
    assert.ok(html.replace(/<!--[\s\S]*?-->/g, "").includes("Ethiopia (+251)"));
    assert.ok(!html.includes('id="other-code"'));
  }
  if (path === "/sign-in") {
    assert.ok(html.toLowerCase().includes('autocomplete="current-password"'));
    assert.ok(html.includes("Sign in with email"));
  }
  console.log(`PASS: ${path} serves the themed accessible account shell`);
}

for (const path of ["/my-cars", "/my-cars/new", "/my-cars/12345678-1234-1234-1234-123456789012", "/my-cars/12345678-1234-1234-1234-123456789012/edit"]) {
  for (const theme of ["apple-inspired", "teal-classic"]) {
    const response = await fetch(new URL(path, origin), { headers: { Cookie: `carsharing-ui-theme=${theme}` } });
    assert.equal(response.status, 200, path);
    const html = await response.text();
    assert.ok(html.includes('id="main"'));
    assert.ok(html.includes(`data-theme="${theme}"`));
    assert.ok(html.includes('href="/account"'));
    assert.ok(!html.includes("Your next journey"), "Owner workspace opens on the task, not a hero");
    assert.ok(!html.includes("@example.test"), "Private account/listing data is not in initial HTML");
  }
  console.log(`PASS: ${path} serves a private-data-free owner shell in both themes`);
}
assert.equal((await fetch(new URL("/my-cars/not-a-uuid", origin))).status, 404);
console.log("PASS: malformed vehicle route returns 404");

for (const [preference, expected] of [
  [undefined, "apple-inspired"],
  ["teal-classic", "teal-classic"],
  ["apple-inspired", "apple-inspired"],
  ["__proto__", "apple-inspired"],
]) {
  const response = await fetch(previewUrl, {
    headers: preference ? { Cookie: `carsharing-ui-theme=${preference}` } : {},
  });
  assert.equal(response.status, 200);
  assert.equal(new URL(response.url).pathname, previewUrl.pathname);
  const html = await response.text();
  assert.ok(html.includes(`data-theme="${expected}"`));
  assert.ok(html.includes("--ui-primary:#0071E3"));
  assert.ok(html.includes("--ui-primary:#0F766E"));
  const selected = (html.match(/<input\b[^>]*>/g) || [])
    .find((input) => input.includes('name="theme"') && input.includes('checked=""'));
  assert.ok(selected?.includes(`value="${expected}"`), "Server and client initial selection agree");
  const cssPath = html.match(/href="([^\"]+\.css(?:\?[^\"]*)?)"/)?.[1];
  assert.ok(cssPath, "Page references a compiled stylesheet");
  const css = await fetch(new URL(cssPath.replaceAll("&amp;", "&"), origin));
  assert.equal(css.status, 200);
  assert.ok((await css.text()).includes("--ui-primary"));
  console.log(`PASS: ${preference ?? "no cookie"} → ${expected}, matching selection and compiled CSS`);
}
