import test from 'node:test';
import assert from 'node:assert/strict';
import { normalizeApiBaseUrl, normalizeApiPath } from '../src/lib/apiPath.ts';

test('accepts API-relative paths and preserves query strings', () => {
  assert.equal(normalizeApiPath('/auth/me/'), '/auth/me/');
  assert.equal(normalizeApiPath('/campaigns/?category=donation'), '/campaigns/?category=donation');
});

test('rejects absolute, protocol-relative and traversal API paths', () => {
  for (const path of ['https://evil.example/path', '//evil.example/path', '/../admin', '/%2e%2e/admin', '/%252e%252e/admin', '/a\\b', '/a//b', '/bad%zz']) {
    assert.throws(() => normalizeApiPath(path), TypeError, path);
  }
});

test('accepts HTTPS API origins and normalizes trailing slash', () => {
  assert.equal(normalizeApiBaseUrl('https://api.example.com/', { production: true }), 'https://api.example.com');
});

test('rejects API base paths, credentials and insecure remote origins', () => {
  for (const url of ['https://user:pass@api.example.com', 'https://api.example.com/api/v1', 'https://api.example.com/?x=1', 'http://api.example.com']) {
    assert.throws(() => normalizeApiBaseUrl(url, { production: true }), TypeError, url);
  }
});

test('allows HTTP only for local development origins', () => {
  assert.equal(normalizeApiBaseUrl('http://localhost:8000', { production: false }), 'http://localhost:8000');
  assert.throws(() => normalizeApiBaseUrl('http://localhost:8000', { production: true }), TypeError);
});
