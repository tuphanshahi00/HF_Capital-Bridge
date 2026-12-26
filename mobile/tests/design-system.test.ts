import assert from "node:assert/strict";
import { test } from "node:test";
import { capitalBridgeTokens } from "../../shared/design-system/tokens.ts";
import { C, R, S, T } from "../src/theme.ts";

test("native theme stays connected to the shared Capital Bridge brand", () => {
  assert.equal(C.navy, capitalBridgeTokens.colors.brand.navy);
  assert.equal(C.blue, capitalBridgeTokens.colors.brand.blue);
  assert.equal(C.sage, capitalBridgeTokens.colors.brand.blueDeep);
  assert.equal(C.cyan, capitalBridgeTokens.colors.brand.cyan);
  assert.equal(C.canvas, capitalBridgeTokens.colors.background.canvas);
  assert.equal(C.ink, capitalBridgeTokens.colors.text.primary);
  assert.equal(C.white, capitalBridgeTokens.colors.surface.primary);
});

test("native typography, spacing, radius and touch sizes match shared tokens", () => {
  assert.equal(T.body.fontSize, capitalBridgeTokens.typography.scale.body.fontSize);
  assert.equal(T.h1.lineHeight, capitalBridgeTokens.typography.scale.h1.lineHeight);
  assert.equal(S.screen, capitalBridgeTokens.layout.screenGutter);
  assert.equal(S.tapTargetMin, capitalBridgeTokens.accessibility.minimumTapTarget);
  assert.equal(R.card, capitalBridgeTokens.radius.card);
  assert.ok(S.buttonMinHeight >= 48);
  assert.ok(S.fieldMinHeight >= 48);
});
