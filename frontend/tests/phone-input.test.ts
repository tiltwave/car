import assert from "node:assert/strict";
import test from "node:test";
import { phoneInput } from "../apps/web/lib/phone-input.ts";
import { callingCodes } from "../apps/web/lib/calling-codes.ts";

test("country selection alone never supplies a phone number", () => {
  for (const value of ["", "   "]) assert.deepEqual(phoneInput("+251", value), { value: "" });
});

test("minimum digits apply to the phone input, not to its country prefix", () => {
  for (const value of ["1", "words", "+", "phone 1"]) {
    assert.ok(phoneInput("+251", value).error);
  }
});

test("free-form input is combined without real-number validation or normalization", () => {
  for (const value of ["12", "00", "0912345678", "09 12-34", "number 12"]) {
    assert.deepEqual(phoneInput("+251", ` ${value} `), { value: "+251" + value });
  }
  assert.deepEqual(phoneInput("+1", "12"), { value: "+112" });
  assert.deepEqual(phoneInput("+251", "٠١"), { value: "+251٠١" });
});

test("combined contact fits the existing string field", () => {
  assert.equal(phoneInput("+251", "1".repeat(60)).value.length, 64);
  assert.ok(phoneInput("+251", "1".repeat(61)).error);
});

test("dropdown includes Ethiopia by default and distinct countries sharing a code", () => {
  assert.equal(callingCodes[0].region, "ET");
  assert.equal(callingCodes[0].code, "+251");
  assert.equal(callingCodes.find((c) => c.region === "US")?.code, "+1");
  assert.equal(callingCodes.find((c) => c.region === "CA")?.code, "+1");
  assert.equal(new Set(callingCodes.map((c) => c.region)).size, callingCodes.length);
});
