import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { capitalBridgeTokens } from '../shared/design-system/tokens.ts';
import { C, R, S, T } from '../mobile/src/theme.ts';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const read = (relativePath) => fs.readFileSync(path.join(root, relativePath), 'utf8');

test('native palette is an adapter of the shared brand token source', () => {
  assert.equal(C.navy, capitalBridgeTokens.colors.brand.navy);
  assert.equal(C.blue, capitalBridgeTokens.colors.brand.blue);
  assert.equal(C.sage, capitalBridgeTokens.colors.brand.blueDeep);
  assert.equal(C.cyan, capitalBridgeTokens.colors.brand.cyan);
  assert.equal(C.canvas, capitalBridgeTokens.colors.background.canvas);
  assert.equal(C.ink, capitalBridgeTokens.colors.text.primary);
  assert.equal(C.white, capitalBridgeTokens.colors.surface.primary);
});

test('native typography, spacing, radii and touch dimensions match shared tokens', () => {
  assert.equal(T.body.fontSize, capitalBridgeTokens.typography.scale.body.fontSize);
  assert.equal(T.h1.lineHeight, capitalBridgeTokens.typography.scale.h1.lineHeight);
  assert.equal(S.screen, capitalBridgeTokens.layout.screenGutter);
  assert.equal(S.tapTargetMin, capitalBridgeTokens.accessibility.minimumTapTarget);
  assert.equal(R.card, capitalBridgeTokens.radius.card);
  assert.ok(S.buttonMinHeight >= 48);
  assert.ok(S.fieldMinHeight >= 48);
});

test('Expo icon and adaptive icon files are present in the merged mobile app', () => {
  const app = JSON.parse(read('mobile/app.json')).expo;
  for (const relativePath of [app.icon, app.splash.image, app.android.adaptiveIcon.foregroundImage, app.android.adaptiveIcon.backgroundImage]) {
    assert.ok(fs.existsSync(path.join(root, 'mobile', relativePath.replace(/^\.\//, ''))), `missing ${relativePath}`);
  }
  assert.equal(app.ios.bundleIdentifier, 'com.capitalbridge.app');
  assert.equal(app.android.package, 'com.capitalbridge.app');
});

test('mobile screens use endpoints that remain registered in the latest backend', () => {
  const routeFiles = [
    'backend/apps/accounts/urls.py',
    'backend/apps/campaigns/urls.py',
    'backend/apps/community/urls.py',
  ].map(read).join('\n');
  for (const required of [
    'csrf/', 'login/', 'logout/', 'me/', 'register/', 'verify-email/',
    'password/reset/request/', 'avatar/', 'stats/', 'mine/', 'devices/',
    'follows/', 'notifications/', 'campaigns/<slug:slug>/comments/',
  ]) {
    assert.ok(routeFiles.includes(required), `backend route not found: ${required}`);
  }
});

test('production app configuration refuses an insecure API endpoint', () => {
  const appConfig = read('mobile/app.config.ts');
  assert.match(appConfig, /isEasBuild && !isSecureApi/);
  assert.match(appConfig, /HTTPS URL/);
  assert.match(read('mobile/src/config.ts'), /production mobile builds require an HTTPS API URL/);
});

test('mobile folder includes the existing app entry and core feature screens', () => {
  for (const file of [
    'mobile/App.tsx', 'mobile/src/screens/Onboarding.tsx', 'mobile/src/screens/AuthScreen.tsx',
    'mobile/src/screens/Home.tsx', 'mobile/src/screens/Discover.tsx', 'mobile/src/screens/CampaignScreen.tsx',
    'mobile/src/screens/MyProjects.tsx', 'mobile/src/screens/Following.tsx', 'mobile/src/screens/Inbox.tsx',
    'mobile/src/screens/Profile.tsx', 'mobile/src/session.tsx', 'mobile/src/api.ts',
  ]) {
    assert.ok(fs.existsSync(path.join(root, file)), `missing ${file}`);
  }
});


test('private creator projects are not persisted in unencrypted AsyncStorage', () => {
  const myProjects = read('mobile/src/screens/MyProjects.tsx');
  assert.match(myProjects, /\/campaigns\/mine\//);
  assert.match(myProjects, /never persist it in AsyncStorage/);
  assert.doesNotMatch(myProjects, /,\s*\[\s*\]\s*,\s*["']mine["']/);
});
