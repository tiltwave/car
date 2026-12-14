import assert from "node:assert/strict";
import test from "node:test";
import { siteNavigation } from "../apps/web/lib/site-navigation.ts";
import { createWebTransport } from "../apps/web/lib/accounts.ts";

test("one renter-first configuration keeps car management under My account", () => {
  assert.equal(siteNavigation.home.href, "/");
  assert.deepEqual(siteNavigation.always, [{ href: "/", label: "Find a car" }]);
  assert.deepEqual(siteNavigation.signedOut, { href: "/sign-in", label: "Sign in" });
  assert.deepEqual(siteNavigation.signedIn.map(link => link.href), ["/reservations"]);
  assert.equal(siteNavigation.account.href, "/account");
  assert.deepEqual(siteNavigation.accountLinks.map(link => link.href), ["/account", "/my-cars", "/my-cars/new"]);
});

test("successful login, email redemption and logout invalidate header session without sending profile data", async () => {
  const notices: string[] = [];
  const transport = createWebTransport((async url => Response.json(String(url).endsWith("/csrf")
    ? { csrf_token: "csrf" } : { detail: "ok" })) as typeof fetch, "accounts", kind => notices.push(kind));
  await transport("me/", "GET");
  await transport("register/", "POST", {});
  assert.deepEqual(notices, []);
  await transport("login/", "POST", {});
  await transport("email/redeem/", "POST", {});
  await transport("logout/", "POST");
  assert.deepEqual(notices, ["changed", "changed", "changed"]);
});

test("unauthorized requests clear navigation; failed login is never reported as success or retried", async () => {
  const notices: string[] = [];
  let writes = 0;
  const transport = createWebTransport((async url => {
    if (String(url).endsWith("/csrf")) return Response.json({ csrf_token: "csrf" });
    writes++;
    return Response.json({ detail: "Invalid authentication." }, { status: 401 });
  }) as typeof fetch, "accounts", kind => notices.push(kind));
  await assert.rejects(transport("login/", "POST", {}));
  assert.equal(writes, 1);
  assert.deepEqual(notices, ["invalid"]);
});
