// Run against a local dev/production server; this does not automate a browser.
import assert from "node:assert/strict";

const origin = new URL(process.argv[2] || "http://127.0.0.1:3000/");
assert.ok(origin.protocol === "http:" && ["127.0.0.1", "localhost"].includes(origin.hostname),
  "Only test the local theme preview");

const previewUrl = new URL("/design/themes", origin);
function assertGuestNavigation(html) {
  const navs = html.match(/<nav\b[^>]*aria-label="Main"[\s\S]*?<\/nav>/g) || [];
  assert.equal(navs.length, 1, "Exactly one shared Main navigation");
  const hrefs = [...navs[0].matchAll(/href="([^"]+)"/g)].map(match => match[1]);
  assert.deepEqual(hrefs, ["/", "/", "/sign-in"], "SSR/guest navigation contains home, Find a car and Sign in");
  assert.ok(navs[0].includes(">Find a car</a>"), "Find a car is always visible");
}
const rootResponse = await fetch(new URL("/", origin), { redirect: "manual" });
assert.equal(rootResponse.status, 200, "Root serves public car search");
const rootHtml = await rootResponse.text();
assert.ok(rootHtml.includes("Your next journey starts here."));
assert.ok(!rootHtml.includes('class="search-results-dates"'), "Landing date controls retain their original layout");
assertGuestNavigation(rootHtml);
console.log("PASS: / serves public car search without sign-in");

for (const theme of ["apple-inspired", "teal-classic"]) {
  const response = await fetch(new URL("/search", origin), { headers: { Cookie: `carsharing-ui-theme=${theme}` } });
  assert.equal(response.status, 200);
  const html = await response.text();
  assert.ok(html.includes(`data-theme="${theme}"`));
  assert.ok(html.includes("Rentals are in 24-hour periods."));
  assert.ok(html.includes('aria-label="Return time, matches pickup"'));
  assert.ok(html.includes('class="search-results-dates"'), "Results opt into compact, readable date/time controls");
  assert.match(html, /aria-label="Pickup time"[^>]*type="time"/, "Pickup retains its native time picker");
  assert.match(html, /aria-label="Return time, matches pickup"[^>]*readonly=""/i, "Return time remains read-only");
  assertGuestNavigation(html);
  assert.ok(!html.includes("Find your car"), "Results omit the old visible heading");
  assert.ok(html.includes('class="sr-only"><h1'), "Results retain an accessible heading without layout space");
}
const searchResponse = await fetch(new URL("/api/v1/vehicles/search", origin));
assert.equal(searchResponse.status, 200);
const searchData = await searchResponse.json();
assert.equal(searchData.search.pickup_time, searchData.search.return_time);
assert.ok(Array.isArray(searchData.results));
console.log("PASS: search shells and public same-origin search API");

for (const theme of ["apple-inspired", "teal-classic"]) {
  for (const path of ["/reservations", "/reservations/00000000-0000-0000-0000-000000000000", "/reserve/00000000-0000-0000-0000-000000000000"]) {
    const response = await fetch(new URL(path, origin), {headers: {Cookie: `carsharing-ui-theme=${theme}`}});
    assert.equal(response.status, 200);
    const html = await response.text();
    assertGuestNavigation(html);
    assert.ok(html.includes(`data-theme="${theme}"`));
    assert.ok(!html.includes("phone_number") && !html.includes("request_fingerprint"));
    assert.ok(html.includes('name="robots" content="noindex, nofollow"'));
    if (path.startsWith("/reservations")) {
      const main = html.match(/<main\b[^>]*>[\s\S]*?<\/main>/)?.[0];
      assert.ok(main && !main.includes("Find a car") && !main.includes("Refresh status") && !main.includes("All my reservations"), "Reservation pages omit the secondary toolbar");
      assert.ok(main.includes("py-5 sm:py-6"), "Reservation page opts into compact spacing");
    }
  }
}
assert.equal((await fetch(new URL("/api/v1/reservations", origin))).status, 401);
console.log("PASS: themed reservation shells and private API sign-in requirement");

// Read-only integration against existing public inventory; never create or alter cars.
if (searchData.results.length) {
  const { car } = searchData.results[0];
  const context = new URLSearchParams({ pickup_date: searchData.search.pickup_date, pickup_time: searchData.search.pickup_time, return_date: searchData.search.return_date, driver: "any", sort: "price", categories: car.category });
  const rentalContext = new URLSearchParams(context);
  rentalContext.delete("sort"); rentalContext.delete("categories");
  const summaryResponse = await fetch(new URL(`/api/v1/vehicles/${car.id}/rental-summary?${rentalContext}`, origin));
  assert.equal(summaryResponse.status, 200);
  const summary = await summaryResponse.json();
  assert.equal(summary.rental.pickup_time, summary.rental.return_time);
  assert.equal(summary.total_without_driver, searchData.results[0].total_without_driver);
  assert.equal(summary.total_with_driver, searchData.results[0].total_with_driver);
  for (const theme of ["apple-inspired", "teal-classic"]) {
    const detail = await fetch(new URL(`/cars/${car.id}?${context}`, origin), { headers: { Cookie: `carsharing-ui-theme=${theme}` } });
    assert.equal(detail.status, 200);
    const html = await detail.text();
    assertGuestNavigation(html);
    assert.ok(html.includes(`data-theme="${theme}"`));
    assert.ok(html.includes(car.make), "Public car content is server rendered");
    assert.match(html, /<button[^>]*disabled=""[^>]*>Make reservation<\/button>/);
    assert.ok(html.includes("Review your total and send a request for admin approval."));
    assert.ok(!html.includes('type="date"') && !html.includes('type="time"'), "Details has no date/time editing fields");
    assert.ok(html.includes(`/owners/${car.owner.id}`));
    const backHref = html.match(/href="(\/search\?[^\"]+)"/)?.[1]?.replaceAll("&amp;", "&");
    assert.ok(backHref);
    assert.deepEqual(Object.fromEntries(new URL(backHref, origin).searchParams), Object.fromEntries(context));
    assert.ok(!html.includes("phone_number") && !html.includes("email_verified"));
  }
  const owner = await fetch(new URL(`/owners/${car.owner.id}?${context}`, origin));
  assert.equal(owner.status, 200);
  const ownerHtml = await owner.text();
  assertGuestNavigation(ownerHtml);
  assert.ok(ownerHtml.includes("Cars from this owner") && ownerHtml.includes(`/cars/${car.id}`));
  assert.ok(!ownerHtml.includes("phone_number") && !ownerHtml.includes("email_verified"));
  console.log("PASS: public details SSR, reservation waits for live availability, read-only summary, theme and owner profile");
} else console.log("SKIP: public details inventory integration (no public cars)");
for (const path of ["/cars/not-a-uuid", "/owners/not-a-uuid", "/cars/00000000-0000-0000-0000-000000000000"]) {
  const missing = await fetch(new URL(path, origin));
  // Streaming Next routes can commit 200 before notFound; they must still render the unavailable UI.
  assert.ok([200, 404].includes(missing.status));
  assert.match(await missing.text(), /(?:Car|Owner) unavailable/);
}

for (const path of ["/register", "/sign-in", "/sign-in/email", "/verify-email", "/account", "/account/password"]) {
  const response = await fetch(new URL(path, origin));
  assert.equal(response.status, 200, path);
  assert.equal(response.headers.get("referrer-policy"), "no-referrer");
  const html = await response.text();
  assertGuestNavigation(html);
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
    assertGuestNavigation(html);
    if (path === "/my-cars") {
      const main = html.match(/<main\b[\s\S]*?<\/main>/)?.[0] || "";
      assert.ok(!main.includes('href="/my-cars/new"'), "No page-level add button before an empty collection is confirmed");
    }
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
  assertGuestNavigation(html);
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
