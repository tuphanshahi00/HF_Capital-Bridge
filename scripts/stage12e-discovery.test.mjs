import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildCampaignSearchPath, campaignRows, countActiveCampaignFilters } from '../mobile/src/discovery.ts';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const read = (relative) => fs.readFileSync(path.join(root, relative), 'utf8');

test('campaign search builder sends only supported public-list filters', () => {
  const path = buildCampaignSearchPath({
    q: ' school library ',
    category: 'education',
    country: 'NP',
    campaign_model: 'donation',
    sort: 'ending_soon',
  });
  const url = new URL(path, 'https://capitalbridge.invalid');
  assert.equal(url.pathname, '/campaigns/');
  assert.equal(url.searchParams.get('q'), 'school library');
  assert.equal(url.searchParams.get('category'), 'education');
  assert.equal(url.searchParams.get('country'), 'NP');
  assert.equal(url.searchParams.get('campaign_model'), 'donation');
  assert.equal(url.searchParams.get('sort'), 'ending_soon');
});

test('campaign search defaults to newest and omits inactive filters', () => {
  assert.equal(buildCampaignSearchPath({}), '/campaigns/?sort=newest');
  assert.equal(buildCampaignSearchPath({ q: '   ', category: '', country: '', campaign_model: '' }), '/campaigns/?sort=newest');
});

test('campaign list normalizer supports the existing array and paginated DRF shapes', () => {
  const rows = [{ id: 'one' }, { id: 'two' }];
  assert.deepEqual(campaignRows(rows), rows);
  assert.deepEqual(campaignRows({ results: rows }), rows);
  assert.deepEqual(campaignRows({ results: 'invalid' }), []);
  assert.deepEqual(campaignRows(null), []);
});

test('active filter badge counts only category, country and live campaign model filters', () => {
  assert.equal(countActiveCampaignFilters({ category: '', country: '', campaign_model: '' }), 0);
  assert.equal(countActiveCampaignFilters({ category: 'health', country: 'NP', campaign_model: 'reward' }), 3);
});

test('Discover uses backend-supported category, country, model and sort filters', () => {
  const discover = read('mobile/src/screens/Discover.tsx');
  const backend = read('backend/apps/campaigns/views.py');
  assert.match(discover, /campaign_model: model/);
  assert.match(discover, /country,/);
  assert.match(discover, /ending_soon/);
  assert.match(backend, /for key in \("category", "country", "campaign_model"\)/);
  assert.match(backend, /if ordering == "ending_soon"/);
  assert.match(backend, /elif ordering == "goal"/);
});

test('mobile discovery exposes only donation and reward, not legally disabled models', () => {
  const discover = read('mobile/src/screens/Discover.tsx');
  const policy = read('backend/apps/campaigns/category_policy.py');
  assert.match(discover, /Chip label="Donation"/);
  assert.match(discover, /Chip label="Reward"/);
  assert.match(discover, /Equity and lending projects are not available/);
  assert.match(policy, /LIVE_CAMPAIGN_MODELS = \(Campaign\.Model\.DONATION, Campaign\.Model\.REWARD\)/);
});

test('campaign detail renders only real public updates and published reward information', () => {
  const detail = read('mobile/src/screens/CampaignScreen.tsx');
  const views = read('backend/apps/campaigns/views.py');
  assert.match(detail, /\/campaigns\/\$\{encodeURIComponent\(slug\)\}\/updates\//);
  assert.match(detail, /update\.is_public !== false/);
  assert.match(detail, /item\.reward_tiers/);
  assert.match(views, /return qs\.filter\(is_public=True, campaign__status__in=PUBLIC_CAMPAIGN_STATUSES\)/);
});

test('mobile project never presents a simulated contribution checkout', () => {
  const detail = read('mobile/src/screens/CampaignScreen.tsx');
  assert.match(detail, /Contributions unavailable/);
  assert.match(detail, /Online reward checkout is not available in this mobile app/);
  assert.doesNotMatch(detail, /post\("\/finance\/donations\//);
});

test('campaign cards avoid inventing a zero supporter count when totals are hidden', () => {
  const card = read('mobile/src/components/CampaignCard.tsx');
  const detail = read('mobile/src/screens/CampaignScreen.tsx');
  assert.match(card, /confirmed_supporter_count == null[\s\S]*Supporter count unavailable/);
  assert.match(card, /Confirmed progress not available/);
  assert.match(detail, /confirmed_supporter_count == null \? "Supporter count unavailable"/);
});

test('Android application version stays aligned and does not roll back after later stages', () => {
  const app = JSON.parse(read('mobile/app.json'));
  const pkg = JSON.parse(read('mobile/package.json'));
  const lock = JSON.parse(read('mobile/package-lock.json'));
  assert.equal(app.expo.version, pkg.version);
  assert.equal(pkg.version, lock.version);
  assert.ok(app.expo.android.versionCode >= 5);
});
