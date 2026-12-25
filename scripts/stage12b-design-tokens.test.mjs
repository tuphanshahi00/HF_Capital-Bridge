import test from 'node:test';
import assert from 'node:assert/strict';
import { capitalBridgeTokens as tokens } from '../shared/design-system/tokens.ts';

function luminance(hex) {
  const value = hex.replace('#', '');
  const channels = [0, 2, 4].map((offset) => parseInt(value.slice(offset, offset + 2), 16) / 255);
  const linear = channels.map((channel) => channel <= 0.04045
    ? channel / 12.92
    : ((channel + 0.055) / 1.055) ** 2.4);
  return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
}

function contrastRatio(foreground, background) {
  const values = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
  return (values[0] + 0.05) / (values[1] + 0.05);
}

test('official logo colors are represented without changing the artwork', () => {
  assert.equal(tokens.colors.brand.navy, '#06183F');
  assert.deepEqual(tokens.colors.brand.gradient, ['#0A7CF0', '#12B4FF']);
});

test('primary button foreground/background pair meets 4.5:1 contrast', () => {
  const ratio = contrastRatio(tokens.colors.surface.primary, tokens.colors.brand.blueDeep);
  assert.ok(ratio >= 4.5, `white on primary action contrast is ${ratio.toFixed(2)}:1`);
});

test('body and secondary text meet 4.5:1 on white', () => {
  for (const color of [tokens.colors.text.primary, tokens.colors.text.secondary, tokens.colors.text.muted]) {
    const ratio = contrastRatio(color, tokens.colors.surface.primary);
    assert.ok(ratio >= 4.5, `${color} contrast is ${ratio.toFixed(2)}:1`);
  }
});

test('interactive targets meet the 48 dp minimum', () => {
  assert.ok(tokens.layout.tapTargetMin >= 48);
  assert.ok(tokens.layout.iconTapTargetMin >= 48);
  assert.ok(tokens.accessibility.minimumTapTarget >= 48);
});

test('spacing, typography and component dimensions are internally consistent', () => {
  const spacingValues = Object.values(tokens.spacing);
  assert.deepEqual(spacingValues, [...spacingValues].sort((a, b) => a - b));
  assert.ok(tokens.typography.scale.body.lineHeight >= tokens.typography.scale.body.fontSize);
  assert.ok(tokens.layout.buttonLargeMinHeight >= tokens.layout.buttonMinHeight);
  assert.equal(tokens.motion.respectReducedMotion, true);
});

test('five proposed main navigation destinations are present in the token contract', () => {
  assert.deepEqual(tokens.navigation.mainDestinations, ['home', 'explore', 'projects', 'updates', 'profile']);
});
