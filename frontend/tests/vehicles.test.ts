import assert from "node:assert/strict";
import test from "node:test";
import { ApiError, type Transport } from "../packages/api-client/src/accounts.ts";
import { createVehicleApi, type Vehicle } from "../packages/api-client/src/vehicles.ts";
import { createWebTransport } from "../apps/web/lib/accounts.ts";
import { carPayload, cityOptions, firstErrorStep, initialCarValues, neighborhoodChoices, selectedCity } from "../apps/web/lib/vehicle-form.ts";
import { dailyPrice, listingExplanation, vehicleError } from "../apps/web/lib/vehicles.ts";

const id = "12345678-1234-1234-1234-123456789012";
const input = {
  ...initialCarValues(), make: " Toyota ", model: " Yaris ", model_year: "2020", category: "economy",
  condition: "good", seats: "5", transmission: "automatic", fuel_type: "petrol", city: " Addis Ababa ", neighborhood: " Bole ",
};

test("owner neighborhood dropdown uses search choices without inventing or defaulting locations", () => {
  const active = [{ id: 1, name: "Bole" }, { id: 2, name: "Kazanchis" }];
  assert.deepEqual(neighborhoodChoices(active), [{ value: "Bole", label: "Bole" }, { value: "Kazanchis", label: "Kazanchis" }]);
  assert.equal(initialCarValues().neighborhood, "");
  assert.deepEqual(neighborhoodChoices([]), []);
  assert.deepEqual(neighborhoodChoices(active, "Bole"), neighborhoodChoices(active));
  const previous = "Old saved neighborhood";
  assert.deepEqual(neighborhoodChoices(active, previous)[0], { value: previous, label: `${previous} (current saved location)` });
  assert.equal(neighborhoodChoices(active, " bole ")[0].value, " bole ");
  assert.equal(carPayload({ ...input, neighborhood: active[1].name }).neighborhood, "Kazanchis");
});

test("city dropdown offers only Addis Ababa and never silently replaces a saved city", () => {
  assert.deepEqual(cityOptions, ["Addis Ababa"]);
  assert.equal(initialCarValues().city, "Addis Ababa");
  assert.equal(selectedCity("Addis Ababa"), "Addis Ababa");
  assert.equal(selectedCity("Gondar"), "");
  assert.equal(selectedCity(""), "");
  const previous = initialCarValues({ city: "Gondar", neighborhood: "Existing neighborhood" } as Vehicle);
  assert.equal(previous.city, "Gondar");
  assert.equal(previous.neighborhood, "Existing neighborhood");
  assert.equal(carPayload({ ...previous, city: "Addis Ababa" }).city, "Addis Ababa");
});

test("all three vehicle conditions round-trip through the editor and shared API", async () => {
  const calls: unknown[] = [];
  const api = createVehicleApi((async (path, method, body) => { calls.push({ path, method, body }); return {}; }) as Transport);
  for (const condition of ["excellent", "good", "fair"] as const) {
    const payload = carPayload({ ...input, condition });
    assert.equal(payload.condition, condition);
    assert.equal(initialCarValues({ ...payload, id } as Vehicle).condition, condition);
    await api.create(payload);
    await api.update(id, { condition, revision: 1 });
    await api.suggest({ category: "sedan", condition, model_year: 2020, offers_with_driver: false, offers_without_driver: true });
    assert.deepEqual(calls.at(-2), { path: `mine/${id}/`, method: "PATCH", body: { condition, revision: 1 } });
  }
});

test("shared vehicle operations use generated contracts, local pagination and mandatory revisions", async () => {
  const calls: unknown[] = [];
  const api = createVehicleApi((async (path, method, body) => { calls.push({ path, method, body }); return {}; }) as Transport);
  const payload = carPayload(input);
  await api.list(2); await api.get(id); await api.create(payload);
  await api.update(id, { revision: 7, city: "Gondar" });
  await api.action(id, "submit", 8); await api.action(id, "pause", 9); await api.action(id, "resume", 10);
  await api.options(); await api.suggest({ category: "economy", condition: "good", model_year: 2020, offers_with_driver: false, offers_without_driver: true });
  assert.deepEqual(calls[0], { path: "mine/?page=2", method: "GET", body: undefined });
  assert.deepEqual(calls[3], { path: `mine/${id}/`, method: "PATCH", body: { revision: 7, city: "Gondar" } });
  assert.deepEqual(calls[4], { path: `mine/${id}/submit/`, method: "POST", body: { revision: 8 } });
  assert.equal(calls.length, 9);
});

test("vehicle GET queries and PATCH requests preserve same-origin cookies and account CSRF", async () => {
  const calls: { url: string; init: RequestInit }[] = [];
  const transport = createWebTransport((async (url, init) => {
    calls.push({ url: String(url), init: init || {} });
    return Response.json(String(url).endsWith("/csrf") ? { csrf_token: "fresh" } : { detail: "ok" });
  }) as typeof fetch, "vehicles");
  await transport("mine/?page=2", "GET");
  await transport(`mine/${id}/`, "PATCH", { revision: 3 });
  assert.equal(calls[0].url, "/api/v1/vehicles/mine?page=2");
  assert.equal(calls[1].url, "/api/v1/accounts/csrf");
  assert.equal(calls[2].url, `/api/v1/vehicles/mine/${id}`);
  assert.equal(calls[2].init.method, "PATCH");
  assert.equal(calls[2].init.body, '{"revision":3}');
  assert.equal(new Headers(calls[2].init.headers).get("X-CSRFToken"), "fresh");
  for (const { init } of calls) { assert.equal(init.credentials, "same-origin"); assert.equal(init.cache, "no-store"); }
});

test("vehicle writes never retry conflicts or ambiguous network failures", async () => {
  for (const response of ["network", "conflict"]) {
    let writes = 0;
    const transport = createWebTransport((async (url) => {
      if (String(url).endsWith("/csrf")) return Response.json({ csrf_token: "fresh" });
      writes++;
      if (response === "network") throw new TypeError("lost response");
      return Response.json({ detail: "Revision changed" }, { status: 409 });
    }) as typeof fetch, "vehicles");
    await assert.rejects(transport("mine/", "POST", {}));
    assert.equal(writes, 1);
  }
});

test("photo uploads preserve multipart bytes and fresh CSRF; photo actions use loaded revisions", async () => {
  const calls: { url: string; init: RequestInit }[] = [];
  const transport = createWebTransport((async (url, init) => {
    calls.push({ url: String(url), init: init || {} });
    return Response.json(String(url).endsWith("/csrf") ? { csrf_token: "fresh-photo" } : { photos: [] });
  }) as typeof fetch, "vehicles");
  const api = createVehicleApi(transport);
  const body = new FormData(); body.set("revision", "12"); body.set("photo", new Blob(["test bytes"]), "test.jpg");
  await api.uploadPhoto(id, body);
  assert.equal(calls[1].init.body, body);
  assert.equal(new Headers(calls[1].init.headers).get("Content-Type"), null);
  assert.equal(new Headers(calls[1].init.headers).get("X-CSRFToken"), "fresh-photo");
  assert.equal(calls[1].init.credentials, "same-origin");
  await api.photoAction(id, "photo-id", "delete", 13);
  assert.equal(calls[3].url, `/api/v1/vehicles/mine/${id}/photos/photo-id/delete`);
  assert.equal(calls[3].init.body, '{"revision":13}');
});

test("blank prices stay null, disabled options clear prices, and only editable fields are sent", () => {
  const payload = carPayload(input);
  assert.equal(payload.price_without_driver, null);
  assert.equal(payload.make, "Toyota"); assert.equal(payload.model_year, 2020); assert.equal(payload.seats, 5);
  assert.equal(payload.city, "Addis Ababa"); assert.equal(payload.neighborhood, "Bole");
  const driverOnly = carPayload({ ...input, offers_without_driver: false, offers_with_driver: true, price_without_driver: "1000.00", price_with_driver: "2500.50" });
  assert.equal(driverOnly.price_without_driver, null); assert.equal(driverOnly.price_with_driver, "2500.50");
  for (const name of ["status", "owner", "currency", "revision", "review_note", "is_paused"]) assert.ok(!(name in payload));
  assert.equal(dailyPrice(null), "Admin to set price");
  assert.equal(dailyPrice("2500.50"), "2,500.5 ETB / day");
});

test("editing maps saved inputs without mutable administrative fields or floating-point money", () => {
  const car = { ...carPayload(input), price_without_driver: "3000.50", price_with_driver: null, status: "approved", revision: 6 } as Vehicle;
  const values = initialCarValues(car);
  assert.equal(values.price_without_driver, "3000.50"); assert.equal(values.model_year, "2020");
  assert.deepEqual(carPayload(values), { ...carPayload(input), price_without_driver: "3000.50" });
  assert.equal(firstErrorStep({ model_year: "Invalid" }), 0);
  assert.equal(firstErrorStep({ neighborhood: "Required" }), 1);
  assert.equal(firstErrorStep({ price_with_driver: "Invalid" }), 2);
  assert.equal(firstErrorStep({ detail: "Other" }), 3);
});

test("review and pause remain distinct and errors explain recovery without hiding backend messages", () => {
  assert.match(listingExplanation({ status: "pending", is_paused: true } as Vehicle), /hidden.*reviews/);
  assert.match(listingExplanation({ status: "approved", is_paused: true } as Vehicle), /approved but paused/);
  assert.match(listingExplanation({ status: "suspended" } as Vehicle), /administrator must restore/);
  assert.match(vehicleError(new ApiError(409, {})), /another tab/);
  assert.match(vehicleError(new ApiError(401, {})), /sign in again/);
  assert.match(vehicleError(new ApiError(404, {})), /not available in your account/);
  assert.equal(vehicleError(new ApiError(400, ["Only approved listings can be resumed."])), "Only approved listings can be resumed.");
});
