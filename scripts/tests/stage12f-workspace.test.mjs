import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import {
  confirmedContributionRows,
  isPublicCampaignStatus,
  MOBILE_WORKSPACE_DESTINATIONS,
  normalizeApiRows,
  pendingContributionRows,
  summarizeCreatorProjects,
} from '../../mobile/src/workspace.ts';

const read = (path) => readFile(new URL(path, import.meta.url), 'utf8');

test('API collection normalizer handles arrays, paginated results and empty payloads', () => {
  const rows = [{ id: 'a' }, { id: 'b' }];
  assert.deepEqual(normalizeApiRows(rows), rows);
  assert.deepEqual(normalizeApiRows({ results: rows }), rows);
  assert.deepEqual(normalizeApiRows({ results: null }), []);
  assert.deepEqual(normalizeApiRows(null), []);
});

test('creator dashboard groups backend campaign statuses without inventing values', () => {
  const summary = summarizeCreatorProjects([
    { status: 'draft' }, { status: 'submitted' }, { status: 'under_review' },
    { status: 'approved' }, { status: 'changes_requested' }, { status: 'rejected' },
    { status: 'published' }, { status: 'active' }, { status: 'completed' },
  ]);
  assert.deepEqual(summary, { total: 9, live: 2, inReview: 3, needsAttention: 2, drafts: 1 });
});

test('creator dashboard counts only known state groups', () => {
  assert.deepEqual(summarizeCreatorProjects([{ status: 'paused' }, { status: 'cancelled' }]), {
    total: 2, live: 0, inReview: 0, needsAttention: 0, drafts: 0,
  });
});

test('confirmed backer history only includes server-confirmed successful records', () => {
  const rows = [
    { id: '1', status: 'succeeded', verified: true },
    { id: '2', status: 'pending', verified: false },
    { id: '3', status: 'succeeded', verified: false },
    { id: '4', status: 'refunded', verified: false },
    { id: '5', status: 'succeeded' },
  ];
  assert.deepEqual(confirmedContributionRows(rows).map((row) => row.id), ['1']);
});

test('pending contribution intents are separate from confirmed totals', () => {
  const rows = [{ status: 'created' }, { status: 'pending' }, { status: 'failed' }, { status: 'succeeded' }];
  assert.deepEqual(pendingContributionRows(rows).map((row) => row.status), ['created', 'pending']);
});

test('only backend-public campaign states open public campaign detail routes', () => {
  for (const status of ['published', 'active', 'completed', 'expired']) assert.equal(isPublicCampaignStatus(status), true);
  for (const status of ['draft', 'submitted', 'under_review', 'changes_requested', 'rejected', 'approved', 'paused']) assert.equal(isPublicCampaignStatus(status), false);
});

test('mobile uses the agreed five destinations with public-facing labels', async () => {
  assert.deepEqual(MOBILE_WORKSPACE_DESTINATIONS, ['Home', 'Explore', 'Projects', 'Updates', 'Profile']);
  const app = await read('../../mobile/App.tsx');
  for (const label of ['Home', 'Explore', 'Projects', 'Updates', 'Profile']) assert.ok(app.includes(`tabBarLabel: "${label}"`));
  assert.ok(app.includes('component={ProjectsHub as never}'));
});

test('workspace stays contextual and does not expose staff/admin tooling in mobile navigation', async () => {
  const hub = await read('../../mobile/src/screens/ProjectsHub.tsx');
  const app = await read('../../mobile/App.tsx');
  assert.ok(hub.includes('/campaigns/mine/'));
  assert.ok(hub.includes('/community/follows/'));
  assert.ok(hub.includes('/finance/donation-intents/'));
  assert.ok(hub.includes('Creator'));
  assert.ok(hub.includes('Backer'));
  assert.ok(!app.includes('AdminDashboard'));
  assert.ok(!app.includes('ReviewQueue'));
});

test('unverified user cannot enter creator submission from the workspace', async () => {
  const hub = await read('../../mobile/src/screens/ProjectsHub.tsx');
  assert.ok(hub.includes('disabled={!user.email_verified}'));
  assert.ok(hub.includes('Verify email address'));
});

test('workspace endpoints remain registered and protected by backend identity rules', async () => {
  const campaignsUrls = await read('../../backend/apps/campaigns/urls.py');
  const communityUrls = await read('../../backend/apps/community/urls.py');
  const financeUrls = await read('../../backend/apps/finance/urls.py');
  const communityViews = await read('../../backend/apps/community/views.py');
  const financeViews = await read('../../backend/apps/finance/views.py');
  assert.match(campaignsUrls, /path\("mine\/", views\.MyCampaignsView/);
  assert.match(communityUrls, /path\("follows\/", views\.CampaignFollowListView/);
  assert.match(financeUrls, /path\("donation-intents\/", views\.DonationIntentListCreateView/);
  assert.match(communityViews, /class CampaignFollowListView[\s\S]*?permission_classes = \[permissions\.IsAuthenticated, IsEmailVerified\]/);
  assert.match(financeViews, /class DonationIntentListCreateView[\s\S]*?permission_classes = \[IsVerifiedAccount\]/);
});

test('private workspace subtree is isolated when the active account changes', async () => {
  const hub = await read('../../mobile/src/screens/ProjectsHub.tsx');
  assert.match(hub, /AuthenticatedProjectsHub key=\{user\.id\}/);
  assert.doesNotMatch(hub, /cacheKey/);
  assert.ok(hub.includes("Key the private workspace by account ID"));
});
