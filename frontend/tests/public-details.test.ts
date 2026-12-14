import assert from "node:assert/strict";
import test from "node:test";
import { createVehicleApi } from "../packages/api-client/src/vehicles.ts";
import { createAccountApi, type Transport } from "../packages/api-client/src/accounts.ts";
import { paramsFromRecord, publicCarHref, rentalQuery, resultsHref, searchContext } from "../apps/web/lib/public-navigation.ts";

test("details navigation preserves search fields without arbitrary redirects or secrets", () => {
  const context = searchContext(new URLSearchParams("neighborhood=3&pickup_date=2030-01-02&pickup_time=09%3A00&return_date=2030-01-05&driver=with_driver&sort=price&page=2&categories=suv&max_total=5000&token=secret&return_url=https://bad.example&owner_page=4"));
  assert.ok(!context.includes("secret")); assert.ok(!context.includes("bad.example")); assert.ok(!context.includes("owner_page"));
  assert.equal(new URLSearchParams(context).get("page"), "2");
  assert.equal(new URLSearchParams(context).get("pickup_time"), "09:00");
  assert.equal(publicCarHref("car1", context), `/cars/car1?${context}`);
  assert.equal(resultsHref(context), `/search?${context}`);
  assert.equal(resultsHref(""), "/search");
  assert.equal(publicCarHref("car1", ""), "/cars/car1");
});

test("rental summary takes rental fields only, never filters or client-calculated prices", () => {
  assert.deepEqual(rentalQuery({ pickup_date: "2030-01-02", pickup_time: "09:00", return_date: "2030-01-05", driver: "any", neighborhood: 3, max_total: "5000", page: 2 }),
    { pickup_date: "2030-01-02", pickup_time: "09:00", return_date: "2030-01-05", driver: "any" });
  assert.equal(paramsFromRecord({ page: "2", token: undefined, driver: ["any", "with_driver"] }).toString(), "page=2");
});

test("public details and owner operations use GET and generated public contracts", async () => {
  const calls: unknown[] = [];
  const transport = (async (path, method) => { calls.push({ path, method }); return {}; }) as Transport;
  const api = createVehicleApi(transport);
  await api.publicGet("abc"); await api.ownerListings("owner", 2);
  await api.rentalSummary("abc", { driver: "with_driver" });
  await createAccountApi(transport).publicProfile("owner");
  assert.deepEqual(calls, [
    { path: "abc/", method: "GET" }, { path: "owners/owner/?page=2", method: "GET" },
    { path: "abc/rental-summary/?driver=with_driver", method: "GET" }, { path: "profiles/owner/", method: "GET" },
  ]);
});
