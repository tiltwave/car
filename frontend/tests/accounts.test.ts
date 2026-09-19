import assert from "node:assert/strict";
import test from "node:test";
import { ApiError, createAccountApi, type Transport } from "../packages/api-client/src/accounts.ts";
import { createWebTransport, errorMessage } from "../apps/web/lib/accounts.ts";
import { challengeFromFragment, linkFromFragment } from "../apps/web/lib/email-proof.ts";

const id = "12345678-1234-1234-1234-123456789012";
const token = "a".repeat(43);

test("email fragments parse only well-formed proof, including quoted-printable-decoded UUIDs", () => {
  assert.equal(challengeFromFragment(`#challenge_id=${id}`), id);
  assert.equal(challengeFromFragment("#challenge_id=3D" + id), null);
  assert.equal(challengeFromFragment(`#challenge_id=${id}&challenge_id=${id}`), null);
  assert.deepEqual(linkFromFragment(`#challenge_id=${id}&purpose=verify&token=${token}`), {
    challenge_id: id, purpose: "verify", token, client: "web", confirm_reactivation: false,
  });
  for (const fragment of ["", "#token=bad", `#challenge_id=${id}&purpose=delete&token=${token}`,
    `#challenge_id=${id}&purpose=login&token=${token}&token=${token}`,
    `#challenge_id=${id}&purpose=login&token=<script>`]) assert.equal(linkFromFragment(fragment), null);
});

test("shared account operations preserve the backend contract and do not require phone or roles", async () => {
  const calls: unknown[] = [];
  const api = createAccountApi((async (path, method, body) => { calls.push({ path, method, body }); return {}; }) as Transport);
  await api.register({ name: "Test", email: "test@example.test" });
  await api.requestEmail("test@example.test");
  await api.redeem({ challenge_id: id, code: "123456", client: "web", confirm_reactivation: false });
  await api.login({ email: "test@example.test", password: "example", client: "web" });
  await api.me(); await api.setPassword({ password: "example" }); await api.logout();
  assert.deepEqual(calls[0], { path: "register/", method: "POST", body: { name: "Test", email: "test@example.test" } });
  assert.equal(calls.length, 7);
  assert.deepEqual(calls[1], { path: "email/request/", method: "POST", body: { email: "test@example.test" } });
});

test("web transport gets fresh CSRF before each write, sends cookies, and never uses mobile tokens", async () => {
  const calls: { url: string; init: RequestInit }[] = [];
  let tokens = 0;
  const request = createWebTransport((async (input, init) => {
    calls.push({ url: String(input), init: init || {} });
    return Response.json(String(input).endsWith("/csrf") ? { csrf_token: `csrf-${++tokens}` } : { detail: "ok" });
  }) as typeof fetch);
  await request("me/", "GET");
  await request("login/", "POST", { client: "web" });
  await request("logout/", "POST");
  assert.equal(calls.length, 5);
  assert.equal(calls[0].url, "/api/v1/accounts/me");
  assert.equal(new Headers(calls[2].init.headers).get("X-CSRFToken"), "csrf-1");
  assert.equal(new Headers(calls[4].init.headers).get("X-CSRFToken"), "csrf-2");
  for (const { init } of calls) {
    assert.equal(init.credentials, "same-origin"); assert.equal(init.cache, "no-store");
    assert.equal(new Headers(init.headers).has("Authorization"), false);
    assert.equal(new Headers(init.headers).has("X-Client-Type"), false);
  }
});

test("failed or malformed responses remain failures; single-use writes are never retried", async () => {
  let writes = 0;
  const request = createWebTransport((async (url) => {
    if (String(url).endsWith("/csrf")) return Response.json({ csrf_token: "csrf" });
    writes++;
    return Response.json({ detail: "invalid_challenge" }, { status: 400 });
  }) as typeof fetch);
  await assert.rejects(request("email/redeem/", "POST", {}), (error) => error instanceof ApiError && error.status === 400);
  assert.equal(writes, 1);
  const unavailable = createWebTransport((async () => new Response("Bad Gateway", { status: 502 })) as typeof fetch);
  await assert.rejects(unavailable("me/", "GET"), (e) => e instanceof ApiError && errorMessage(e).includes("temporarily unavailable"));
});

test("errors present useful field feedback, expired-code guidance, throttling and network failures", async () => {
  const error = new ApiError(400, { email: ["Enter a valid email."], name: ["Required."] });
  assert.equal(error.fields.email, "Enter a valid email.");
  assert.match(errorMessage(error), /highlighted/);
  assert.match(errorMessage(new ApiError(400, { detail: "invalid_challenge" })), /expired/);
  assert.match(errorMessage(new ApiError(429, {})), /Too many attempts/);
  const request = createWebTransport((async () => { throw new TypeError("fetch failed"); }) as typeof fetch);
  await assert.rejects(request("me/", "GET"), /Check your connection/);
});
