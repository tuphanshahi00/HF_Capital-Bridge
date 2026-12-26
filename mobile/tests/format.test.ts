import assert from "node:assert/strict";
import { test } from "node:test";
import { coverOf, daysLeft, formatMoneyShort, nprShort, progressOf } from "../src/format.ts";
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


test("formatMoneyShort preserves the campaign currency", () => {
  assert.equal(formatMoneyShort(250000, "NPR"), "NPR 2.5 L");
  assert.equal(formatMoneyShort(2500, "USD"), "USD 2.5k");
});

test("progressOf treats malformed amounts as unavailable rather than fabricated zero progress", () => {
  const base = { goal_amount: "1000", confirmed_amount_raised: "not-a-number" } as Campaign;
  assert.equal(progressOf(base).raised, null);
  assert.equal(progressOf(base).pct, 0);
});

test("coverOf prefers public image media and never treats a video as a still image", () => {
  const videoOnly = { media: [{ id: "v", kind: "video", file_url: "/video.mp4", alt_text: "" }] } as Campaign;
  const galleryOnly = { media: [{ id: "g", kind: "gallery", file_url: "/gallery.jpg", alt_text: "Gallery" }] } as Campaign;
  assert.equal(coverOf(videoOnly), undefined);
  assert.equal(coverOf(galleryOnly)?.id, "g");
});
