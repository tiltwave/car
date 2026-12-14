import assert from "node:assert/strict";
import test from "node:test";
import type { Vehicle } from "../packages/api-client/src/vehicles.ts";
import { vehicleActionMessage, vehicleMenuChoices } from "../apps/web/lib/vehicle-menu.ts";
import { listingExplanation } from "../apps/web/lib/vehicles.ts";

const car = (status: Vehicle["status"], is_paused = false, id = "first-car") => ({ id, status, is_paused } as Vehicle);

test("each car menu targets only its car, including photo fragment and availability", () => {
  for (const id of ["first-car", "second-car"]) {
    const { pages } = vehicleMenuChoices(car("approved", false, id));
    assert.deepEqual(pages.map(item => item.href), [`/my-cars/${id}`, `/my-cars/${id}/edit`, `/my-cars/${id}#car-photos`, `/my-cars/${id}/availability`]);
  }
});

test("draft/rejected menus offer submission; pending and approved do not", () => {
  for (const status of ["draft", "rejected", "pending", "approved", "suspended"] as const) {
    assert.equal(vehicleMenuChoices(car(status)).actions.some(item => item.action === "submit"), status === "draft" || status === "rejected");
  }
});

test("pause and resume choices preserve independent approval and pause state", () => {
  assert.deepEqual(vehicleMenuChoices(car("approved")).actions.map(item => item.action), ["pause"]);
  assert.deepEqual(vehicleMenuChoices(car("approved", true)).actions.map(item => item.action), ["resume"]);
  assert.deepEqual(vehicleMenuChoices(car("pending", true)).actions, []);
  assert.deepEqual(vehicleMenuChoices(car("draft", true)).actions.map(item => item.action), ["submit"]);
});

test("suspended menus keep read-only destinations and expose no edit/lifecycle actions", () => {
  for (const paused of [true, false]) {
    const menu = vehicleMenuChoices(car("suspended", paused));
    assert.deepEqual(menu.actions, []);
    assert.deepEqual(menu.pages.map(item => item.label), ["Car details", "Photos", "Availability"]);
  }
});

test("approved but unpublished listings do not claim visibility or date availability", () => {
  assert.match(listingExplanation({ ...car("approved"), publication: { is_public: false, requirements: ["Verify your email address."] } } as Vehicle), /hidden/);
  assert.match(vehicleActionMessage("resume"), /Check Listing information/);
  assert.match(vehicleActionMessage("pause"), /hidden/);
  assert.match(vehicleActionMessage("submit"), /not public/);
});
