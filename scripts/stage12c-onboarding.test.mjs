import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { resolveLaunchRoute } from '../mobile/src/onboarding-flow.ts';

const read = (path) => fs.readFileSync(new URL(path, import.meta.url), 'utf8');

test('launch routing shows introduction only for first-time app installs', () => {
  assert.equal(resolveLaunchRoute(null, null), 'onboarding');
  assert.equal(resolveLaunchRoute('1', null), 'welcome');
  assert.equal(resolveLaunchRoute(null, '1'), 'app');
  assert.equal(resolveLaunchRoute('1', '1'), 'app');
});

test('first-run flow is wired through secure storage and the splash gate', () => {
  const app = read('../mobile/App.tsx');
  const storage = read('../mobile/src/storage.ts');
  assert.match(app, /KEYS\.introSeen/);
  assert.match(app, /KEYS\.onboarded/);
  assert.match(app, /<Splash onDone=\{onSplashDone\}/);
  assert.match(app, /<Onboarding onDone=\{finishOnboarding\}/);
  assert.match(app, /<Welcome onGuest=/);
  assert.match(storage, /SecureStore\.setItemAsync/);
});

test('introduction has four real slides and explicit skip/back/continue actions', () => {
  const onboarding = read('../mobile/src/screens/Onboarding.tsx');
  assert.equal((onboarding.match(/key: "(discover|trust|follow|create)"/g) || []).length, 4);
  assert.match(onboarding, /Skip introduction/);
  assert.match(onboarding, /Previous introduction slide/);
  assert.match(onboarding, /Continue/);
  assert.match(onboarding, /Let's get started/);
});

test('motion respects reduced-motion settings', () => {
  const splash = read('../mobile/src/screens/Splash.tsx');
  const onboarding = read('../mobile/src/screens/Onboarding.tsx');
  const welcome = read('../mobile/src/screens/Welcome.tsx');
  for (const source of [splash, onboarding, welcome]) assert.match(source, /useReducedMotion/);
  assert.match(onboarding, /reduceMotion \? 0/);
});

test('welcome preserves account creation, sign-in and guest entry', () => {
  const welcome = read('../mobile/src/screens/Welcome.tsx');
  assert.match(welcome, /onAuth\("register"\)/);
  assert.match(welcome, /onAuth\("login"\)/);
  assert.match(welcome, /onGuest/);
});

test('EAS preview profile creates a downloadable APK with a dedicated preview environment', () => {
  const eas = JSON.parse(read('../mobile/eas.json'));
  assert.equal(eas.build.preview.environment, 'preview');
  assert.equal(eas.build.preview.distribution, 'internal');
  assert.equal(eas.build.preview.android.buildType, 'apk');
  assert.equal(eas.build.production.environment, 'production');
});
