import assert from "node:assert/strict";
import test from "node:test";
import { createReservationApi, type ReservationRequest } from "../packages/api-client/src/reservations.ts";
import type { Transport } from "../packages/api-client/src/accounts.ts";
import { createWebTransport } from "../apps/web/lib/accounts.ts";
import { safeReservationReturn } from "../apps/web/lib/auth-return.ts";

test("reservation operations preserve idempotency, totals and revisions without client pricing", async () => {
  const calls: unknown[] = [];
  const api = createReservationApi((async (path, method, body) => { calls.push({ path, method, body }); return {}; }) as Transport);
  const data = { request_key: "key", expected_total: "750.00" } as ReservationRequest;
  await api.create(data); await api.list(2); await api.get("abc");
  await api.cancel("abc", { account_id: "account", revision: 3, reason_id: 2, explanation: "" });
  assert.deepEqual(calls, [
    { path: "", method: "POST", body: data }, { path: "?page=2", method: "GET", body: undefined },
    { path: "abc/", method: "GET", body: undefined },
    { path: "abc/cancel/", method: "POST", body: { account_id: "account", revision: 3, reason_id: 2, explanation: "" } },
  ]);
});

test("reservation web writes use fresh CSRF and same-origin cookies without retries", async () => {
  const calls: { path: string; init?: RequestInit }[] = [];
  const transport = createWebTransport((async (path, init) => {
    calls.push({ path: String(path), init });
    return new Response(JSON.stringify(String(path).includes("csrf") ? { csrf_token: "fresh" } : { id: "one" }));
  }) as typeof fetch, "reservations");
  await createReservationApi(transport).create({} as ReservationRequest);
  assert.deepEqual(calls.map(call => call.path), ["/api/v1/accounts/csrf", "/api/v1/reservations"]);
  assert.equal(calls[1].init?.credentials, "same-origin");
  assert.equal(calls[1].init?.cache, "no-store");
  assert.equal(new Headers(calls[1].init?.headers).get("X-CSRFToken"), "fresh");
});

test("sign-in return allows only reservation routes and whitelisted search context", () => {
  const route = "/reserve/45759b44-fdd5-423a-beb3-c982db3f306e";
  assert.equal(safeReservationReturn(`${route}?pickup_time=09%3A00&token=secret&return_url=https://evil.example`), `${route}?pickup_time=09%3A00`);
  for (const value of ["//evil.example", "https://evil.example", "/account", `${route}#proof`, "/reserve/not-a-uuid", "javascript:alert(1)"]) assert.equal(safeReservationReturn(value), null);
});
