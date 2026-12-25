import assert from "node:assert/strict";
import { test } from "node:test";
import { daysLeft, nprShort, progressOf } from "../src/format";
import type { Campaign } from "../src/types";

test("nprShort uses lakh/crore style", () => {
  assert.equal(nprShort(500), "NPR 500");
  assert.equal(nprShort(25000), "NPR 25.0k");
  assert.equal(nprShort(250000), "NPR 2.5 L");
  assert.equal(nprShort(25000000), "NPR 2.5 Cr");
});
test("progressOf caps at 100 and tolerates hidden totals", () => {
  const base = { goal_amount: "1000", confirmed_amount_raised: "2500" } as Campaign;
  assert.equal(progressOf(base).pct, 100);
  assert.equal(progressOf({ ...base, confirmed_amount_raised: null }).pct, 0);
  assert.equal(progressOf({ ...base, goal_amount: "0" }).pct, 0);
});
test("daysLeft", () => {
  assert.equal(daysLeft(null), null);
  assert.equal(daysLeft(new Date(Date.now() - 3 * 86400000).toISOString()), "Ended");
  assert.match(daysLeft(new Date(Date.now() + 5 * 86400000).toISOString()) || "", /days? left/);
});
