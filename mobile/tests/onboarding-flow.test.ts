import assert from "node:assert/strict";
import test from "node:test";
import { resolveLaunchRoute } from "../src/onboarding-flow.ts";

test("first installation opens the introduction after splash", () => {
  assert.equal(resolveLaunchRoute(null, null), "onboarding");
});

test("completed introduction resumes at the welcome choice after an app restart", () => {
  assert.equal(resolveLaunchRoute("1", null), "welcome");
});

test("users who already entered the app bypass first-run onboarding", () => {
  assert.equal(resolveLaunchRoute("1", "1"), "app");
  assert.equal(resolveLaunchRoute(null, "1"), "app");
});
