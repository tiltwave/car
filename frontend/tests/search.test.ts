import assert from "node:assert/strict";
import test from "node:test";
import { createVehicleApi, searchQueryString, type SearchOptions } from "../packages/api-client/src/vehicles.ts";
import type { Transport } from "../packages/api-client/src/accounts.ts";
import { clearFilters, readSearchQuery, resolvedQuery, totalPrice } from "../apps/web/lib/search-form.ts";

test("search query uses only supported URL fields, encodes options and ignores internal weights", () => {
  const query = readSearchQuery(new URLSearchParams("neighborhood=3&categories=suv,van&min_seats=6&max_total=5000&bonus=30&location_weight=99"));
  assert.deepEqual(query, { neighborhood: 3, categories: "suv,van", min_seats: 6, max_total: "5000" });
  const encoded = new URLSearchParams(searchQueryString(query));
  assert.equal(encoded.get("categories"), "suv,van");
  assert.equal(encoded.has("bonus"), false);
});

test("reset filters keeps search dates and neighborhood but resets pagination", () => {
  const query = { neighborhood: 3, pickup_date: "2030-05-02", pickup_time: "09:00", return_date: "2030-05-05", categories: "suv", max_total: "5000", min_seats: 6, page: 3 };
  assert.deepEqual(clearFilters(query), { neighborhood: 3, pickup_date: "2030-05-02", pickup_time: "09:00", return_date: "2030-05-05", page: 1 });
  assert.equal(clearFilters(query, "price").categories, "suv");
  assert.equal(clearFilters(query, "price").max_total, undefined);
});

test("backend defaults populate form without browser timezone or ranking calculations", () => {
  const defaults = { neighborhood: 2, pickup_date: "2030-05-02", pickup_time: "09:00", return_date: "2030-05-03", return_time: "09:00", days: 1, driver: "any", sort: "recommended" } as SearchOptions["defaults"];
  assert.equal(resolvedQuery({}, defaults).pickup_date, "2030-05-02");
  assert.equal(resolvedQuery({ pickup_time: "11:30" }, defaults).pickup_time, "11:30");
  assert.equal(totalPrice("5000.50"), "5,000.5 ETB");
});

test("shared public search operations are GET only with same API transport", async () => {
  const calls: unknown[] = [];
  const api = createVehicleApi((async (path, method) => { calls.push({ path, method }); return {}; }) as Transport);
  await api.searchOptions(); await api.search({ driver: "with_driver", sort: "price", page: 2 });
  assert.deepEqual(calls, [{ path: "search/options/", method: "GET" }, { path: "search/?driver=with_driver&sort=price&page=2", method: "GET" }]);
});
