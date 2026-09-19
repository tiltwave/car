import assert from "node:assert/strict";
import test from "node:test";
import { createVehicleApi, type VehicleAvailability } from "../packages/api-client/src/vehicles.ts";
import { createWebTransport } from "../apps/web/lib/accounts.ts";
import { availabilityPayload, calendarMonth, ethiopiaInput, ethiopiaDisplay } from "../apps/web/lib/availability-form.ts";

test("availability PUT sends fresh CSRF and full loaded-revision snapshot; preview is separate", async () => {
  const calls: { url: string; init: RequestInit }[] = [];
  const api = createVehicleApi(createWebTransport((async (url, init) => {
    calls.push({ url: String(url), init: init || {} });
    return Response.json(String(url).endsWith("/csrf") ? { csrf_token: "availability-csrf" } : {});
  }) as typeof fetch, "vehicles"));
  await api.availability("test-id");
  const payload = { mode: "weekends" as const, revision: 8, weekdays: [], blocked_dates: ["2030-01-06"] };
  await api.saveAvailability("test-id", payload);
  assert.equal(calls[2].init.method, "PUT");
  assert.equal(calls[2].url, "/api/v1/vehicles/mine/test-id/availability");
  assert.equal(calls[2].init.body, JSON.stringify(payload));
  assert.equal(new Headers(calls[2].init.headers).get("X-CSRFToken"), "availability-csrf");
  assert.equal(calls[2].init.credentials, "same-origin");
  assert.equal(calls[2].init.cache, "no-store");
  await api.checkAvailability("test-id", { pickup_at: "2030-01-04T18:00:00+03:00", days: 2, with_driver: true });
  assert.equal(calls[4].url, "/api/v1/vehicles/mine/test-id/availability/check");
  assert.equal(calls[4].init.method, "POST");
});

test("availability form preserves dates/revision and never sends administrative policy", () => {
  const value = { mode: "selected_days", revision: 4, weekdays: [6, 5, 6], blocked_dates: ["2030-01-06", "2030-01-05", "2030-01-06"], gap_hours: 12, timezone: "Africa/Addis_Ababa", reservation_checks_integrated: false } as VehicleAvailability;
  assert.deepEqual(availabilityPayload(value), { mode: "selected_days", revision: 4, weekdays: [5, 6], blocked_dates: ["2030-01-05", "2030-01-06"] });
  assert.deepEqual(availabilityPayload({ ...value, mode: "weekends" }).weekdays, []);
  assert.equal(value.weekdays.length, 3);
});

test("calendar handles leap years, Monday alignment and independent date strings", () => {
  assert.equal(calendarMonth(2032, 1).dates.length, 29);
  assert.equal(calendarMonth(2030, 1).dates.length, 28);
  assert.equal(calendarMonth(2030, 0).offset, 1);
  assert.equal(calendarMonth(2030, 0).dates[30], "2030-01-31");
});

test("Ethiopia input and result formatting never depend on browser timezone", () => {
  assert.equal(ethiopiaInput("2030-01-04T18:00"), "2030-01-04T18:00:00+03:00");
  assert.match(ethiopiaDisplay("2030-01-04T15:00:00Z"), /18:00/);
  assert.throws(() => ethiopiaInput(""));
});
