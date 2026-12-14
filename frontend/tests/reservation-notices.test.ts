import assert from "node:assert/strict";
import test from "node:test";
import { reservationNotices } from "../apps/web/lib/reservation-notices.ts";

const base = { status: "pending" as const, canceled_role: "", cancellation_reason: "", cancellation_explanation: "", actual_return_at: null, can_cancel: true };

test("reservation status banners have explicit labels and semantic tones for every status", () => {
  for (const [status, tone, title] of [
    ["pending", "warning", "Pending admin approval"],
    ["approved", "success", "Confirmed"],
    ["declined", "error", "Declined"],
    ["canceled", "error", "Canceled"],
    ["completed", "info", "Completed · Return verified"],
  ] as const) {
    const [notice] = reservationNotices({ ...base, status });
    assert.equal(notice.tone, tone);
    assert.equal(notice.title, title);
  }
  assert.match(reservationNotices(base)[0].message, /not a confirmed reservation/);
});

test("cancellation banner preserves actor, reason and optional explanation without dangling punctuation", () => {
  for (const canceled_role of ["renter", "owner", "admin"]) {
    const row = { ...base, status: "canceled" as const, canceled_role, cancellation_reason: "Car no longer needed" };
    assert.deepEqual(reservationNotices(row), [{ tone: "error", title: `Canceled by ${canceled_role}`, message: "Car no longer needed" }]);
    assert.equal(reservationNotices({ ...row, cancellation_explanation: "Plans changed" })[0].message, "Car no longer needed — Plans changed");
  }
});

test("verified return remains visible for canceled rentals and is not duplicated for completed rentals", () => {
  const actual_return_at = "2030-01-02T06:00:00Z";
  const canceled = reservationNotices({ ...base, status: "canceled", actual_return_at, can_cancel: false });
  assert.equal(canceled.length, 2);
  assert.equal(canceled[1].title, "Return verified");
  assert.match(canceled[1].message, /09:00/);
  const completed = reservationNotices({ ...base, status: "completed", actual_return_at, can_cancel: false });
  assert.equal(completed.length, 1);
  assert.match(completed[0].message, /09:00/);
});

test("office-contact message follows backend cancellation permission only for open reservations", () => {
  const blocked = reservationNotices({ ...base, status: "approved", can_cancel: false });
  assert.equal(blocked[1].title, "Contact the office for changes");
  assert.equal(blocked[1].tone, "info");
  assert.equal(reservationNotices({ ...base, status: "approved" }).length, 1);
  assert.equal(reservationNotices({ ...base, status: "declined", can_cancel: false }).length, 1);
});
