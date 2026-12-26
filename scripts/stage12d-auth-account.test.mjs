import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const read = (relative) => fs.readFileSync(path.join(root, relative), 'utf8');

test('Stage 12D registers native account settings in the existing app stack', () => {
  const app = read('mobile/App.tsx');
  const nav = read('mobile/src/nav.ts');
  assert.match(app, /import \{ AccountSettings \} from "\.\/src\/screens\/AccountSettings"/);
  assert.match(app, /Stack\.Screen name="AccountSettings" component=\{AccountSettings as never\}/);
  assert.match(nav, /AccountSettings: undefined/);
});

test('mobile auth uses the backend registration, login, CSRF and availability contracts', () => {
  const auth = read('mobile/src/screens/AuthScreen.tsx');
  const api = read('mobile/src/api.ts');
  const views = read('backend/apps/accounts/views.py');
  const routes = read('backend/apps/accounts/urls.py');
  for (const route of ['register/', 'login/', 'availability/', 'verify-email/', 'resend-verification/', 'password/reset/request/']) {
    assert.ok(routes.includes(`path("${route}"`), `missing account route ${route}`);
  }
  assert.match(auth, /post\("\/auth\/register\//);
  assert.match(auth, /login\(email\.trim\(\)\.toLowerCase\(\), password\)/);
  assert.match(auth, /cause\.status === 403 && \/verify your email\/i\.test\(cause\.message\)/);
  assert.match(views, /Verify your email address before signing in/);
  assert.match(auth, /\/auth\/availability\//);
  assert.match(auth, /\/auth\/verify-email\//);
  assert.match(auth, /\/auth\/resend-verification\//);
  assert.match(auth, /\/auth\/password\/reset\/request\//);
  assert.match(api, /credentials: "include"/);
  assert.match(api, /X-CSRFToken/);
});

test('verification screen enforces six-digit email codes and reports resend cooldowns', () => {
  const auth = read('mobile/src/screens/AuthScreen.tsx');
  const serializers = read('backend/apps/accounts/serializers.py');
  assert.match(auth, /\^\\d\{6\}\$/);
  assert.match(auth, /retry_after/);
  assert.match(serializers, /regex=r"\^\\d\{6\}\$"/);
});

test('password reset remains a real backend-issued email link, never a simulated success', () => {
  const auth = read('mobile/src/screens/AuthScreen.tsx');
  const views = read('backend/apps/accounts/views.py');
  const tokens = read('backend/apps/accounts/tokens.py');
  const settings = read('backend/config/settings/base.py');
  assert.match(auth, /password\/reset\/request/);
  assert.match(auth, /response\.delivery\?\.message/);
  assert.match(views, /issue_password_reset\(user\)/);
  assert.match(tokens, /settings\.PASSWORD_RESET_FRONTEND_PATH/);
  assert.match(settings, /PASSWORD_RESET_FRONTEND_PATH.*\/reset-password/);
});

test('account security screens use backend password and active-session endpoints', () => {
  const screen = read('mobile/src/screens/AccountSettings.tsx');
  const routes = read('backend/apps/accounts/urls.py');
  for (const route of ['sessions/', 'password/change/']) assert.ok(routes.includes(`"${route}"`), `missing route ${route}`);
  assert.match(screen, /\/auth\/sessions\//);
  assert.match(screen, /\/auth\/password\/change\//);
  assert.match(screen, /\/auth\/sessions\/\$\{encodeURIComponent\(session\.id\)\}\//);
  assert.match(screen, /session\.is_current/);
  assert.match(screen, /The backend intentionally invalidates the current session/);
});

test('profile editor matches backend-supported profile fields and avatar size', () => {
  const profile = read('mobile/src/screens/Profile.tsx');
  const serializer = read('backend/apps/accounts/serializers.py');
  assert.match(profile, /display_name: name\.trim\(\), bio: bio\.trim\(\), location: location\.trim\(\), website: website\.trim\(\)/);
  assert.match(serializer, /fields = \("display_name", "bio", "location", "website"\)/);
  assert.match(profile, /2 \* 1024 \* 1024/);
  assert.match(profile, /del\("\/auth\/avatar\/"\)/);
  assert.match(profile, /Account & security/);
});

test('user and session contracts contain the backend public website field', () => {
  const types = read('mobile/src/types.ts');
  const session = read('mobile/src/session.tsx');
  assert.match(types, /website: string/);
  assert.match(session, /Pick<User, "display_name" \| "bio" \| "location" \| "website">/);
});

test('mobile app and lockfile versions are synchronized for Stage 12D', () => {
  const app = JSON.parse(read('mobile/app.json'));
  const pkg = JSON.parse(read('mobile/package.json'));
  const lock = JSON.parse(read('mobile/package-lock.json'));
  assert.equal(app.expo.version, pkg.version);
  assert.equal(lock.version, pkg.version);
  assert.ok(app.expo.android.versionCode >= 4, 'Android versionCode must not move backwards after Stage 12D');
});
