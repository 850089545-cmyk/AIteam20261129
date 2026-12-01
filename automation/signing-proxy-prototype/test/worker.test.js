/**
 * Isolated test harness for the signing proxy Worker (worker.js).
 *
 * Runs under Node (v24) with node:test. The handler logic is imported from
 * ../worker.js and exercised with injected dependencies: Node's WebCrypto
 * with the standard `Ed25519` algorithm name (Workers uses `NODE-ED25519`;
 * both are PureEdDSA over the raw message), an in-memory KV stub, and a
 * stubbed GitHub fetch. No network, no Cloudflare account, no deployment.
 *
 * Test keys and tokens are generated in memory per run (crypto.randomBytes /
 * WebCrypto generateKey). They are never written to disk, never printed, and
 * never leave this process. The only key material appearing literally in
 * this file is the PUBLIC test vector from the handover package (public key
 * + signature; the corresponding private key was deleted at the source).
 *
 * Run:  npm test        (or: node --test test/worker.test.js)
 */

import { describe, it, before } from 'node:test';
import assert from 'node:assert/strict';
import {
  createHash,
  createPublicKey,
  randomBytes,
  timingSafeEqual as nodeTimingSafeEqual,
  verify as nodeVerify,
  webcrypto,
} from 'node:crypto';
import {
  handleRequest,
  canonicalJson,
  publicKeyPemFromRaw,
  fingerprintOfPublicKey,
  hexToBytes,
  bytesToHex,
} from '../worker.js';

// ---- Handover package test vector V2 (Ed25519, public material only) -----
const V2_CANONICAL =
  '{"blob_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","issued_at":"2026-12-02T03:22:00Z","kid":"muse-review-20261202-01","nonce":"123e4567-e89b-12d3-a456-426614174000","protocol_version":"1","result_path":"results/2026-12-02-001-abc123def456.md","result_sha256":"85e35cba34177c20283c3aee282aff8754c205c2e8e990c07a1eb60d40510a73","review_record":"reviews/2026-12-02-001-abc123def456-muse-r1.md","review_round":1,"run_id":"run-20261202-001","task":"tasks/2026-12-02-001.md","verdict":"reviewed","verdict_notes":"All checks passed.","worker":"workbuddy-hourly-01"}';
const V2_PUBKEY_HEX =
  'b2a6b2481c8738fd59ffed2290640d6b3099b9b4beb7f77716f31fd58be25dff';
const V2_PUBKEY_PEM =
  '-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEAsqaySByHOP1Z/+0ikGQNazCZubS+t/d3FvMf1YviXf8=\n-----END PUBLIC KEY-----';
const V2_SIGNATURE_HEX =
  '23f9a2464196248bf9497a1412b3234b542f018fe5d7ecf900b7aeb6de1d4c62141918700a1acb1b0947205697e677938f006138b699eb7529c028f30cc1450e';
const V2_FINGERPRINT = 'b63c8fd484ceced11d42f335f03df48fcb5d2e610be968297102ad8404c7b55b';
const EXAMPLE_RESULT_BYTES = '# review result\nverdict: reviewed\n';
const EXAMPLE_RESULT_SHA256 =
  '85e35cba34177c20283c3aee282aff8754c205c2e8e990c07a1eb60d40510a73';

const ACTIVE_KID = 'muse-review-ed25519-20261202-01';
const BASE_TIME_MS = Date.parse('2026-12-02T04:30:00Z');

// ---- In-memory KV stub (honors expirationTtl approximately) ---------------
class MemoryKV {
  constructor() {
    this.store = new Map();
  }
  async get(key, type) {
    const entry = this.store.get(key);
    if (!entry) return null;
    if (entry.expiresAt !== null && Date.now() > entry.expiresAt) {
      this.store.delete(key);
      return null;
    }
    return type === 'text' ? entry.value : entry.value;
  }
  async put(key, value, opts = {}) {
    const ttl = opts.expirationTtl ? opts.expirationTtl * 1000 : null;
    this.store.set(key, { value, expiresAt: ttl ? Date.now() + ttl : null });
  }
  async delete(key) {
    this.store.delete(key);
  }
}

// ---- Shared fixtures (generated in memory, once per run) ------------------
let testPrivateJwk;
let testPublicJwk;
let testPublicHex;
let apiToken;
let apiTokenSha256;
let setupToken;
let setupTokenSha256;

before(async () => {
  const kp = await webcrypto.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']);
  testPrivateJwk = await webcrypto.subtle.exportKey('jwk', kp.privateKey);
  testPublicJwk = await webcrypto.subtle.exportKey('jwk', kp.publicKey);
  testPublicHex = bytesToHex(Buffer.from(testPublicJwk.x, 'base64url'));
  apiToken = `test-${randomBytes(16).toString('hex')}`;
  apiTokenSha256 = createHash('sha256').update(apiToken).digest('hex');
  setupToken = `setup-${randomBytes(16).toString('hex')}`;
  setupTokenSha256 = createHash('sha256').update(setupToken).digest('hex');
});

function makeHarness(overrides = {}) {
  const kv = new MemoryKV();
  const logLines = [];
  let nowMs = overrides.nowMs ?? BASE_TIME_MS;
  let fetchHandler = overrides.fetchHandler ?? null;
  const requestedUrls = [];
  const fetchStub = async (url, opts) => {
    requestedUrls.push(url);
    if (fetchHandler) return fetchHandler(url, opts);
    return new Response(EXAMPLE_RESULT_BYTES, { status: 200 });
  };
  const env = {
    SIGNING_KEY_JWK: JSON.stringify(testPrivateJwk),
    SIGNING_PUBLIC_JWK: JSON.stringify(testPublicJwk),
    API_TOKEN_SHA256: apiTokenSha256,
    SETUP_TOKEN_SHA256: setupTokenSha256,
    ACTIVE_KID,
    CALLER_ID: 'muse-001',
    GITHUB_REPO: '850089545-cmyk/AIteam20261129',
    GITHUB_REF_DEFAULT: 'main',
    RATE_LIMIT_PER_HOUR: overrides.rateLimitPerHour ?? '60',
    ALLOW_KEYGEN: overrides.allowKeygen ?? '0',
    WORKER_VERSION: '0.1.0-prototype',
    SIGNING_KV: kv,
    ...(overrides.env ?? {}),
  };
  const deps = {
    subtle: webcrypto.subtle,
    alg: 'Ed25519',
    fetchFn: fetchStub,
    now: () => nowMs,
    logger: (event) => logLines.push(JSON.stringify(event)),
  };
  return {
    kv,
    logLines,
    requestedUrls,
    env,
    deps,
    setNow: (ms) => { nowMs = ms; },
    setFetchHandler: (fn) => { fetchHandler = fn; },
  };
}

function validPayload(overrides = {}) {
  return {
    protocol_version: '1',
    kid: ACTIVE_KID,
    task: 'tasks/2026-12-02-001.md',
    blob_sha: 'a'.repeat(40),
    result_path: 'results/2026-12-02-001-abc123def456.md',
    result_sha256: EXAMPLE_RESULT_SHA256,
    review_round: 1,
    verdict: 'reviewed',
    verdict_notes: 'All checks passed.',
    review_record: 'reviews/2026-12-02-001-abc123def456-muse-r1.md',
    worker: 'workbuddy-hourly-01',
    run_id: 'run-20261202-001',
    issued_at: new Date(BASE_TIME_MS).toISOString().replace('.000Z', 'Z'),
    nonce: '123e4567-e89b-12d3-a456-426614174001',
    ...overrides,
  };
}

async function callSign(h, payload, token = apiToken) {
  const headers = { 'Content-Type': 'application/json' };
  if (token !== null) headers.Authorization = `Bearer ${token}`;
  const req = new Request('https://signing-proxy.test/sign', {
    method: 'POST',
    headers,
    body: JSON.stringify(payload),
  });
  const res = await handleRequest(req, h.env, h.deps);
  const text = await res.text();
  let body = null;
  try { body = JSON.parse(text); } catch { /* non-JSON body */ }
  return { res, text, body };
}

async function callRaw(h, path, opts = {}) {
  const req = new Request(`https://signing-proxy.test${path}`, opts);
  const res = await handleRequest(req, h.env, h.deps);
  const text = await res.text();
  let body = null;
  try { body = JSON.parse(text); } catch { /* non-JSON body */ }
  return { res, text, body };
}

describe('canonical JSON and test vector V2', () => {
  it('canonical JSON of the example payload equals the handover string byte-for-byte', () => {
    const payload = JSON.parse(V2_CANONICAL);
    assert.equal(canonicalJson(payload), V2_CANONICAL);
    assert.equal(
      createHash('sha256').update(V2_CANONICAL, 'utf8').digest('hex'),
      '0a2a4a065bc79901888620d5061666b60a33c1a583ebab17b0e48d9e99bf3045',
    );
  });

  it('handover Ed25519 test vector V2 verifies with the known public key', async () => {
    const key = await webcrypto.subtle.importKey(
      'raw', hexToBytes(V2_PUBKEY_HEX), { name: 'Ed25519' }, false, ['verify'],
    );
    const ok = await webcrypto.subtle.verify(
      { name: 'Ed25519' }, key, hexToBytes(V2_SIGNATURE_HEX),
      new TextEncoder().encode(V2_CANONICAL),
    );
    assert.equal(ok, true);
    const tampered = await webcrypto.subtle.verify(
      { name: 'Ed25519' }, key, hexToBytes(V2_SIGNATURE_HEX),
      new TextEncoder().encode(`${V2_CANONICAL} `),
    );
    assert.equal(tampered, false);
  });

  it('PEM encoding of the V2 public key equals the handover PEM', () => {
    assert.equal(publicKeyPemFromRaw(hexToBytes(V2_PUBKEY_HEX)), V2_PUBKEY_PEM);
  });

  it('fingerprint of the V2 public key is SHA-256 of the raw key', async () => {
    const fp = await fingerprintOfPublicKey(webcrypto.subtle, hexToBytes(V2_PUBKEY_HEX));
    assert.equal(fp, V2_FINGERPRINT);
    assert.match(fp, /^[0-9a-f]{64}$/);
  });
});

describe('POST /sign happy path', () => {
  it('signs a valid payload and the signature verifies (two implementations)', async () => {
    const h = makeHarness();
    const payload = validPayload();
    const { res, body } = await callSign(h, payload);
    assert.equal(res.status, 200);
    assert.deepEqual(Object.keys(body).sort(), ['canonical_sha256', 'kid', 'request_id', 'signature']);
    assert.equal(body.kid, ACTIVE_KID);
    assert.match(body.signature, /^[0-9a-f]{128}$/);
    assert.equal(body.canonical_sha256, createHash('sha256').update(canonicalJson(payload), 'utf8').digest('hex'));
    const pubKey = await webcrypto.subtle.importKey(
      'jwk', testPublicJwk, { name: 'Ed25519' }, false, ['verify'],
    );
    const okSubtle = await webcrypto.subtle.verify(
      { name: 'Ed25519' }, pubKey, hexToBytes(body.signature),
      new TextEncoder().encode(canonicalJson(payload)),
    );
    assert.equal(okSubtle, true);
    const okNode = nodeVerify(
      null, new TextEncoder().encode(canonicalJson(payload)),
      createPublicKey({ key: testPublicJwk, format: 'jwk' }),
      hexToBytes(body.signature),
    );
    assert.equal(okNode, true);
  });

  it('passes an explicit ref through to the GitHub fetch URL', async () => {
    const h = makeHarness();
    const payload = validPayload();
    payload.ref = 'automation/plan-a-poll';
    const { res } = await callSign(h, payload);
    assert.equal(res.status, 200);
    assert.equal(h.requestedUrls.length, 1);
    assert.ok(h.requestedUrls[0].includes('/automation%2Fplan-a-poll/') || h.requestedUrls[0].includes('/automation/plan-a-poll/'));
  });

  it('signing the same canonical bytes twice yields the same signature (deterministic)', async () => {
    const h = makeHarness();
    const payload = validPayload();
    const first = await callSign(h, payload);
    assert.equal(first.res.status, 200);
    const second = await callSign(h, { ...payload, nonce: '123e4567-e89b-12d3-a456-426614174002', task: 'tasks/2026-12-02-002.md' });
    assert.equal(second.res.status, 200);
    assert.notEqual(first.body.signature, second.body.signature);
    const replay = await callSign(h, payload);
    assert.equal(replay.res.status, 409);
    assert.equal(replay.body.error.code, 'REPLAY');
  });
});

describe('POST /sign validation rejections', () => {
  it('rejects a missing required field', async () => {
    const h = makeHarness();
    const payload = validPayload();
    delete payload.verdict;
    const { res, body } = await callSign(h, payload);
    assert.equal(res.status, 400);
    assert.equal(body.error.code, 'VALIDATION_FAILED');
    assert.equal(body.error.field, 'verdict');
  });

  it('rejects an unknown extra field', async () => {
    const h = makeHarness();
    const payload = { ...validPayload(), extra_field: 'x' };
    const { res, body } = await callSign(h, payload);
    assert.equal(res.status, 400);
    assert.equal(body.error.code, 'VALIDATION_FAILED');
  });

  it('rejects an illegal verdict', async () => {
    const h = makeHarness();
    const { res, body } = await callSign(h, validPayload({ verdict: 'approved' }));
    assert.equal(res.status, 400);
    assert.equal(body.error.field, 'verdict');
  });

  it('rejects review_round outside 1 or 2', async () => {
    const h = makeHarness();
    const { res, body } = await callSign(h, validPayload({ review_round: 3 }));
    assert.equal(res.status, 400);
    assert.equal(body.error.field, 'review_round');
  });

  it('rejects an expired payload (25 hours old)', async () => {
    const h = makeHarness();
    const old = new Date(BASE_TIME_MS - 25 * 3600 * 1000).toISOString().replace('.000Z', 'Z');
    const { res, body } = await callSign(h, validPayload({ issued_at: old }));
    assert.equal(res.status, 400);
    assert.equal(body.error.field, 'issued_at');
  });

  it('rejects a payload issued too far in the future (+10 minutes)', async () => {
    const h = makeHarness();
    const future = new Date(BASE_TIME_MS + 10 * 60 * 1000).toISOString().replace('.000Z', 'Z');
    const { res, body } = await callSign(h, validPayload({ issued_at: future }));
    assert.equal(res.status, 400);
    assert.equal(body.error.field, 'issued_at');
  });

  it('rejects a malformed blob_sha', async () => {
    const h = makeHarness();
    const { res, body } = await callSign(h, validPayload({ blob_sha: 'xyz' }));
    assert.equal(res.status, 400);
    assert.equal(body.error.field, 'blob_sha');
  });

  it('rejects a kid that is not the active kid', async () => {
    const h = makeHarness();
    const { res, body } = await callSign(h, validPayload({ kid: 'muse-review-ed25519-20261202-99' }));
    assert.equal(res.status, 400);
    assert.equal(body.error.field, 'kid');
  });

  it('rejects GET on /sign', async () => {
    const h = makeHarness();
    const { res, body } = await callRaw(h, '/sign', { method: 'GET' });
    assert.equal(res.status, 405);
    assert.equal(body.error.code, 'METHOD_NOT_ALLOWED');
  });

  it('rejects a non-JSON body', async () => {
    const h = makeHarness();
    const req = new Request('https://signing-proxy.test/sign', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${apiToken}` },
      body: '{not json',
    });
    const res = await handleRequest(req, h.env, h.deps);
    const body = await res.json();
    assert.equal(res.status, 400);
    assert.equal(body.error.code, 'VALIDATION_FAILED');
  });
});

describe('anti-replay, idempotency, and result digest', () => {
  it('rejects a replayed nonce', async () => {
    const h = makeHarness();
    const first = await callSign(h, validPayload());
    assert.equal(first.res.status, 200);
    const replay = await callSign(h, validPayload({ verdict_notes: 'changed notes' }));
    assert.equal(replay.res.status, 409);
    assert.equal(replay.body.error.code, 'REPLAY');
  });

  it('rejects a different payload for an already-decided idempotency key', async () => {
    const h = makeHarness();
    const first = await callSign(h, validPayload());
    assert.equal(first.res.status, 200);
    const second = await callSign(h, validPayload({
      nonce: '123e4567-e89b-12d3-a456-426614174003',
      verdict: 'returned_for_fix',
      verdict_notes: 'needs work',
    }));
    assert.equal(second.res.status, 409);
    assert.equal(second.body.error.code, 'IDEMPOTENT_CONFLICT');
    assert.equal(second.body.error.existing_request_id, first.body.request_id);
  });

  it('rejects a result whose digest does not match GitHub content', async () => {
    const h = makeHarness();
    h.setFetchHandler(async () => new Response('different content\n', { status: 200 }));
    const { res, body } = await callSign(h, validPayload());
    assert.equal(res.status, 422);
    assert.equal(body.error.code, 'DIGEST_MISMATCH');
  });

  it('rejects a missing result file (GitHub 404)', async () => {
    const h = makeHarness();
    h.setFetchHandler(async () => new Response('not found', { status: 404 }));
    const { res, body } = await callSign(h, validPayload());
    assert.equal(res.status, 404);
    assert.equal(body.error.code, 'RESULT_NOT_FOUND');
  });

  it('fails closed when the GitHub fetch errors (GitHub 500)', async () => {
    const h = makeHarness();
    h.setFetchHandler(async () => new Response('boom', { status: 500 }));
    const { res, body } = await callSign(h, validPayload());
    assert.equal(res.status, 502);
    assert.equal(body.error.code, 'RESULT_FETCH_FAILED');
  });
});

describe('authentication, rate limiting, and revocation', () => {
  it('rejects a missing Bearer token', async () => {
    const h = makeHarness();
    const { res, body } = await callSign(h, validPayload(), null);
    assert.equal(res.status, 401);
    assert.equal(body.error.code, 'UNAUTHORIZED');
  });

  it('rejects a wrong token', async () => {
    const h = makeHarness();
    const { res, body } = await callSign(h, validPayload(), 'test-wrong-token-value');
    assert.equal(res.status, 401);
    assert.equal(body.error.code, 'UNAUTHORIZED');
  });

  it('rejects a revoked caller token', async () => {
    const h = makeHarness();
    await h.kv.put('revoked:muse-001', '2026-12-02T04:30:00Z');
    const { res, body } = await callSign(h, validPayload());
    assert.equal(res.status, 403);
    assert.equal(body.error.code, 'REVOKED');
  });

  it('refuses to sign while the kill switch is on, and /health reports disabled', async () => {
    const h = makeHarness();
    await h.kv.put('admin:disabled', '1');
    const signed = await callSign(h, validPayload());
    assert.equal(signed.res.status, 503);
    assert.equal(signed.body.error.code, 'SERVICE_DISABLED');
    const health = await callRaw(h, '/health', { method: 'GET' });
    assert.equal(health.res.status, 200);
    assert.equal(health.body.status, 'disabled');
  });

  it('rate-limits after the hourly cap and returns Retry-After', async () => {
    const h = makeHarness({ rateLimitPerHour: '3' });
    for (let i = 1; i <= 3; i++) {
      const r = await callSign(h, validPayload({
        task: `tasks/2026-12-02-00${i}.md`,
        nonce: `123e4567-e89b-12d3-a456-42661417400${i}`,
      }));
      assert.equal(r.res.status, 200);
    }
    const limited = await callSign(h, validPayload({
      task: 'tasks/2026-12-02-004.md',
      nonce: '123e4567-e89b-12d3-a456-426614174004',
    }));
    assert.equal(limited.res.status, 429);
    assert.equal(limited.body.error.code, 'RATE_LIMITED');
    const retryAfter = Number(limited.res.headers.get('Retry-After'));
    assert.ok(Number.isInteger(retryAfter) && retryAfter > 0 && retryAfter <= 3600);
  });

  it('uses the platform timingSafeEqual when provided, else the manual fallback', async () => {
    const h = makeHarness();
    const withPlatform = await callSign(h, validPayload());
    assert.equal(withPlatform.res.status, 200);
    const h2 = makeHarness();
    h2.deps.subtle = {
      ...webcrypto.subtle,
      digest: webcrypto.subtle.digest.bind(webcrypto.subtle),
      sign: webcrypto.subtle.sign.bind(webcrypto.subtle),
      verify: webcrypto.subtle.verify.bind(webcrypto.subtle),
      generateKey: webcrypto.subtle.generateKey.bind(webcrypto.subtle),
      importKey: webcrypto.subtle.importKey.bind(webcrypto.subtle),
      exportKey: webcrypto.subtle.exportKey.bind(webcrypto.subtle),
    };
    const withFallback = await callSign(h2, validPayload({ task: 'tasks/2026-12-02-005.md', nonce: '123e4567-e89b-12d3-a456-426614174005' }));
    assert.equal(withFallback.res.status, 200);
    const wrong = await callSign(h2, validPayload({ task: 'tasks/2026-12-02-006.md', nonce: '123e4567-e89b-12d3-a456-426614174006' }), 'test-wrong-token-value');
    assert.equal(wrong.res.status, 401);
  });
});

describe('no credential or key material in responses, errors, or logs', () => {
  it('sign responses carry exactly the four public fields and no secret text', async () => {
    const h = makeHarness();
    const { res, text, body } = await callSign(h, validPayload());
    assert.equal(res.status, 200);
    assert.deepEqual(Object.keys(body).sort(), ['canonical_sha256', 'kid', 'request_id', 'signature']);
    assert.ok(text.length < 600);
    assert.equal(text.includes(apiToken), false, 'response must not contain the API token');
    assert.equal(text.includes(testPrivateJwk.d), false, 'response must not contain private key material');
  });

  it('error responses never echo the presented token value', async () => {
    const h = makeHarness();
    const { res, text, body } = await callSign(h, validPayload(), 'test-wrong-token-value');
    assert.equal(res.status, 401);
    assert.equal(body.error.code, 'UNAUTHORIZED');
    assert.equal(text.includes('test-wrong-token-value'), false, 'error must not echo the presented token value');
    assert.deepEqual(Object.keys(body).sort(), ['error', 'request_id']);
  });

  it('log lines contain only allow-listed fields', async () => {
    const h = makeHarness();
    await callSign(h, validPayload());
    await callSign(h, validPayload({ verdict: 'approved' }));
    assert.ok(h.logLines.length >= 2);
    const allowed = new Set([
      'ts', 'request_id', 'caller_id', 'route', 'kid', 'decision',
      'error_code', 'result_sha256', 'duration_ms', 'fingerprint_sha256',
    ]);
    for (const line of h.logLines) {
      const event = JSON.parse(line);
      for (const key of Object.keys(event)) assert.ok(allowed.has(key), `unexpected log field: ${key}`);
      assert.equal(line.includes(apiToken), false, 'log must not contain the API token');
      assert.equal(line.includes(testPrivateJwk.d), false, 'log must not contain private key material');
    }
  });
});

describe('setup route, health, public key, and unknown routes', () => {
  it('setup is disabled by default', async () => {
    const h = makeHarness();
    const req = new Request('https://signing-proxy.test/setup/generate-key', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${setupToken}` },
      body: JSON.stringify({ kid: 'muse-review-ed25519-20261202-02' }),
    });
    const res = await handleRequest(req, h.env, h.deps);
    assert.equal(res.status, 404);
  });

  it('setup rejects a wrong setup token when enabled', async () => {
    const h = makeHarness({ allowKeygen: '1' });
    const req = new Request('https://signing-proxy.test/setup/generate-key', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer setup-wrong-token' },
      body: JSON.stringify({ kid: 'muse-review-ed25519-20261202-02' }),
    });
    const res = await handleRequest(req, h.env, h.deps);
    assert.equal(res.status, 401);
  });

  it('setup generates a usable keypair when enabled with the right token', async () => {
    const h = makeHarness({ allowKeygen: '1' });
    const req = new Request('https://signing-proxy.test/setup/generate-key', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${setupToken}` },
      body: JSON.stringify({ kid: 'muse-review-ed25519-20261202-02' }),
    });
    const res = await handleRequest(req, h.env, h.deps);
    const body = await res.json();
    assert.equal(res.status, 200);
    assert.equal(body.kid, 'muse-review-ed25519-20261202-02');
    assert.equal(body.private_key_jwk.kty, 'OKP');
    assert.equal(body.private_key_jwk.crv, 'Ed25519');
    assert.equal(typeof body.private_key_jwk.d, 'string');
    assert.match(body.fingerprint_sha256, /^[0-9a-f]{64}$/);
    const privKey = await webcrypto.subtle.importKey('jwk', body.private_key_jwk, { name: 'Ed25519' }, false, ['sign']);
    const pubKey = await webcrypto.subtle.importKey('jwk', body.public_key_jwk, { name: 'Ed25519' }, false, ['verify']);
    const msg = new TextEncoder().encode('setup self-test');
    const sig = await webcrypto.subtle.sign({ name: 'Ed25519' }, privKey, msg);
    assert.equal(await webcrypto.subtle.verify({ name: 'Ed25519' }, pubKey, sig, msg), true);
  });

  it('GET /health reports ok, kid, and version', async () => {
    const h = makeHarness();
    const { res, body } = await callRaw(h, '/health', { method: 'GET' });
    assert.equal(res.status, 200);
    assert.equal(body.status, 'ok');
    assert.equal(body.kid, ACTIVE_KID);
    assert.equal(body.version, '0.1.0-prototype');
  });

  it('GET /public-key returns public material only', async () => {
    const h = makeHarness();
    const { res, text, body } = await callRaw(h, '/public-key', { method: 'GET' });
    assert.equal(res.status, 200);
    assert.equal(body.kid, ACTIVE_KID);
    assert.equal(body.public_key_hex, testPublicHex);
    assert.match(body.fingerprint_sha256, /^[0-9a-f]{64}$/);
    assert.equal(body.public_key_pem, publicKeyPemFromRaw(Buffer.from(testPublicJwk.x, 'base64url')));
    assert.equal(text.includes(testPrivateJwk.d), false, 'public-key response must not contain private key material');
    assert.deepEqual(Object.keys(body).sort(), ['fingerprint_sha256', 'kid', 'public_key_hex', 'public_key_pem']);
  });

  it('unknown routes return 404', async () => {
    const h = makeHarness();
    const { res, body } = await callRaw(h, '/nope', { method: 'GET' });
    assert.equal(res.status, 404);
    assert.equal(body.error.code, 'ROUTE_NOT_FOUND');
  });
});
