import test from 'node:test';
import assert from 'node:assert/strict';
import { apiErrorFields, apiErrorMessage, flattenApiErrors } from '../src/lib/apiErrors.ts';

test('formats nested DRF list serializer errors with field paths', () => {
  const payload = { budget_items: [{ amount: ['Budget amount must be greater than zero.'] }] };
  assert.equal(apiErrorMessage(payload, 400), 'budget items.0.amount: Budget amount must be greater than zero.');
  assert.equal(apiErrorFields(payload).budget_items, 'budget items.0.amount: Budget amount must be greater than zero.');
});

test('formats submission requirements instead of generic HTTP 400', () => {
  const payload = { submission_requirements: { cover_image: 'Upload a campaign cover image.', beneficiary_evidence: 'Upload beneficiary evidence.' } };
  const message = apiErrorMessage(payload, 400);
  assert.match(message, /cover image/);
  assert.match(message, /beneficiary evidence/);
});

test('preserves direct backend detail messages', () => {
  assert.equal(apiErrorMessage({ detail: 'Campaign editing is locked.' }, 400), 'Campaign editing is locked.');
});

test('falls back only when response has no readable validation details', () => {
  assert.equal(apiErrorMessage({ code: 17 }, 400), 'Request failed (400)');
  assert.deepEqual(flattenApiErrors({ non_field_errors: ['Invalid request.'] }), ['non field errors: Invalid request.']);
});
