/**
 * Muse review signing proxy — Cloudflare Worker prototype.
 *
 * Form B of the cloud-signing feasibility report: the Worker validates a
 * protocol v1.1 review payload, then signs its canonical JSON bytes with an
 * Ed25519 key held in a Workers Secret. The caller (Muse, via a custom API
 * connector) authenticates with a Bearer API token.
 *
 * Only Workers runtime APIs are used: WebCrypto (`NODE-ED25519`), `fetch`,
 * KV bindings, `console`. No Node-specific APIs. The `handleRequest` entry
 * point takes injectable dependencies so the same logic can run under Node
 * in the isolated test harness (which passes Node's WebCrypto with the
 * standard `Ed25519` algorithm name).
 *
 * Security invariants (see CLOUDFLARE_SIGNING_PROXY_DESIGN.md):
 * - No response, error message, or log line ever contains the API token,
 *   the setup token, or any private key material. The single exception is
 *   the one-time bootstrap route POST /setup/generate-key, which returns a
 *   freshly generated private JWK once, to the holder of the setup token,
 *   and must be removed (ALLOW_KEYGEN unset) before production use.
 * - Signing is fail-closed: any failed check rejects the request and the
 *   key is never touched.
 */

export const WORKER_VERSION = '0.1.0-prototype';

// ---- Tunable limits (prototype values; see the design doc) ----------------
export const FRESHNESS_WINDOW_MS = 24 * 60 * 60 * 1000; // 24 h
export const FUTURE_TOLERANCE_MS = 5 * 60 * 1000; // 5 min
export const NONCE_TTL_SECONDS = 48 * 60 * 60; // 48 h
export const IDEMPOTENCY_TTL_SECONDS = 30 * 24 * 60 * 60; // 30 d
export const MAX_REQUEST_BODY_BYTES = 64 * 1024; // 64 KiB
export const MAX_RESULT_BYTES = 1024 * 1024; // 1 MiB
export const GITHUB_FETCH_TIMEOUT_MS = 10000; // 10 s
export const DEFAULT_RATE_LIMIT_PER_HOUR = 60;

export const VERDICTS = ['reviewed', 'returned_for_fix', 'escalated'];
export const REQUIRED_FIELDS = [
  'protocol_version',
  'kid',
  'task',
  'blob_sha',
  'result_path',
  'result_sha256',
  'review_round',
  'verdict',
  'verdict_notes',
  'review_record',
  'worker',
  'run_id',
  'issued_at',
  'nonce',
];

// Ed25519 SubjectPublicKeyInfo DER prefix (12 bytes) for PEM encoding.
const SPKI_ED25519_PREFIX = new Uint8Array([
  0x30, 0x2a, 0x30, 0x05, 0x06, 0x03, 0x2b, 0x65, 0x70, 0x03, 0x21, 0x00,
]);

// ---- Small encoding helpers (atob/btoa exist in Workers and in Node) -----
export function bytesToHex(bytes) {
  return [...new Uint8Array(bytes)]
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
}

export function hexToBytes(hex) {
  const out = new Uint8Array(hex.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(hex.slice(i * 2, i * 2 + 2), 16);
  return out;
}

export function base64UrlToBytes(s) {
  const b64 = s.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (s.length % 4)) % 4);
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

export function bytesToBase64Url(bytes) {
  const bin = String.fromCharCode(...new Uint8Array(bytes));
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

export function bytesToBase64(bytes) {
  const bin = String.fromCharCode(...new Uint8Array(bytes));
  return btoa(bin);
}

/** DER-encode a 32-byte raw Ed25519 public key as a PEM SubjectPublicKeyInfo. */
export function publicKeyPemFromRaw(rawBytes) {
  const raw = new Uint8Array(rawBytes);
  if (raw.length !== 32) throw new Error('public key must be 32 bytes');
  const der = new Uint8Array(SPKI_ED25519_PREFIX.length + 32);
  der.set(SPKI_ED25519_PREFIX, 0);
  der.set(raw, SPKI_ED25519_PREFIX.length);
  const b64 = bytesToBase64(der);
  const lines = b64.match(/.{1,64}/g).join('\n');
  return `-----BEGIN PUBLIC KEY-----\n${lines}\n-----END PUBLIC KEY-----`;
}

export function sha256Hex(subtle, data) {
  return subtle.digest('SHA-256', data).then((d) => bytesToHex(d));
}

/** Fingerprint of a raw public key: SHA-256 of the 32 key bytes, hex. */
export async function fingerprintOfPublicKey(subtle, rawBytes) {
  return sha256Hex(subtle, rawBytes);
}

// ---- Canonical JSON (protocol v1.1 §4) ------------------------------------
/**
 * Canonical JSON: object keys sorted (all protocol keys are ASCII, so
 * code-unit order equals UTF-8 byte order), compact separators, UTF-8,
 * non-ASCII characters not escaped (JSON.stringify already leaves them
 * unescaped, matching Python json.dumps(..., ensure_ascii=False)).
 */
export function canonicalJson(value) {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(canonicalJson).join(',')}]`;
  const keys = Object.keys(value).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalJson(value[k])}`).join(',')}}`;
}

// ---- Constant-time comparison ---------------------------------------------
function manualTimingSafeEqual(a, b) {
  const ab = new Uint8Array(a);
  const bb = new Uint8Array(b);
  if (ab.length !== bb.length) return false;
  let diff = 0;
  for (let i = 0; i < ab.length; i++) diff |= ab[i] ^ bb[i];
  return diff === 0;
}

/** Compare two buffers without leaking the comparison result by timing. */
export function timingSafeEqual(subtle, a, b) {
  if (subtle && typeof subtle.timingSafeEqual === 'function') {
    try {
      return subtle.timingSafeEqual(a, b);
    } catch {
      return false;
    }
  }
  return manualTimingSafeEqual(a, b);
}

export function timingSafeEqualHex(subtle, hexA, hexB) {
  if (typeof hexA !== 'string' || typeof hexB !== 'string') return false;
  if (hexA.length !== hexB.length) return false;
  return timingSafeEqual(subtle, new TextEncoder().encode(hexA), new TextEncoder().encode(hexB));
}

// ---- Bounded stream read ---------------------------------------------------
async function readBounded(stream, maxBytes, label) {
  const reader = stream.getReader();
  const chunks = [];
  let total = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > maxBytes) {
      try { await reader.cancel(); } catch { /* already closed */ }
      const err = new Error(`${label} exceeds ${maxBytes} bytes`);
      err.code = 'TOO_LARGE';
      throw err;
    }
    chunks.push(value);
  }
  const out = new Uint8Array(total);
  let off = 0;
  for (const c of chunks) { out.set(c, off); off += c.byteLength; }
  return out;
}

// ---- Payload validation (protocol v1.1 §2, 14 required fields) -------------
const HEX40 = /^[0-9a-f]{40}$/;
const HEX64 = /^[0-9a-f]{64}$/;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const KID_FORMAT = /^muse-review-ed25519-\d{8}-\d{2}$/;

function isPlainObject(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v);
}

function isNonEmptyString(v) {
  return typeof v === 'string' && v.length > 0;
}

function isSafeRepoPath(v, prefix) {
  return (
    isNonEmptyString(v) &&
    v.startsWith(prefix) &&
    !v.includes('..') &&
    !v.startsWith('/') &&
    !v.includes('\\')
  );
}

/**
 * Validate a decoded /sign body. Returns { ok: true, payload, ref } or
 * { ok: false, code, message, field }. `ref` is transport metadata for the
 * GitHub fetch and is NOT part of the signed payload.
 */
export function validatePayload(body, activeKid, nowMs) {
  if (!isPlainObject(body)) {
    return { ok: false, code: 'VALIDATION_FAILED', message: 'request body must be a JSON object' };
  }
  let ref = 'main';
  const payload = { ...body };
  if ('ref' in payload) {
    ref = payload.ref;
    delete payload.ref;
    if (
      typeof ref !== 'string' ||
      ref.length === 0 ||
      ref.length > 128 ||
      !/^[A-Za-z0-9._/-]+$/.test(ref) ||
      ref.includes('..')
    ) {
      return { ok: false, code: 'VALIDATION_FAILED', message: 'invalid ref', field: 'ref' };
    }
  }
  const keys = Object.keys(payload).sort();
  const expected = [...REQUIRED_FIELDS].sort();
  if (keys.length !== expected.length || keys.some((k, i) => k !== expected[i])) {
    const extra = keys.filter((k) => !expected.includes(k));
    const missing = expected.filter((k) => !keys.includes(k));
    if (missing.length > 0) {
      return { ok: false, code: 'VALIDATION_FAILED', message: `missing required field: ${missing[0]}`, field: missing[0] };
    }
    return { ok: false, code: 'VALIDATION_FAILED', message: `unknown field: ${extra[0]}`, field: extra[0] };
  }
  const fail = (field, message) => ({ ok: false, code: 'VALIDATION_FAILED', message, field });
  if (payload.protocol_version !== '1') return fail('protocol_version', 'protocol_version must be "1"');
  if (typeof payload.kid !== 'string' || !KID_FORMAT.test(payload.kid)) return fail('kid', 'kid format is invalid');
  if (payload.kid !== activeKid) return fail('kid', 'unknown or retired kid');
  if (!isNonEmptyString(payload.task)) return fail('task', 'task must be a non-empty string');
  if (typeof payload.blob_sha !== 'string' || !HEX40.test(payload.blob_sha)) return fail('blob_sha', 'blob_sha must be 40 hex characters');
  if (!isSafeRepoPath(payload.result_path, 'results/')) return fail('result_path', 'result_path must be a relative path under results/');
  if (typeof payload.result_sha256 !== 'string' || !HEX64.test(payload.result_sha256)) return fail('result_sha256', 'result_sha256 must be 64 hex characters');
  if (!Number.isInteger(payload.review_round) || (payload.review_round !== 1 && payload.review_round !== 2)) return fail('review_round', 'review_round must be 1 or 2');
  if (!VERDICTS.includes(payload.verdict)) return fail('verdict', 'verdict is not in the allowed list');
  if (typeof payload.verdict_notes !== 'string') return fail('verdict_notes', 'verdict_notes must be a string');
  if (!isSafeRepoPath(payload.review_record, 'reviews/')) return fail('review_record', 'review_record must be a relative path under reviews/');
  if (!isNonEmptyString(payload.worker)) return fail('worker', 'worker must be a non-empty string');
  if (!isNonEmptyString(payload.run_id)) return fail('run_id', 'run_id must be a non-empty string');
  if (typeof payload.issued_at !== 'string' || !payload.issued_at.endsWith('Z')) return fail('issued_at', 'issued_at must be an ISO 8601 UTC timestamp');
  const issuedMs = Date.parse(payload.issued_at);
  if (!Number.isFinite(issuedMs)) return fail('issued_at', 'issued_at is not a valid timestamp');
  if (nowMs - issuedMs > FRESHNESS_WINDOW_MS) return fail('issued_at', 'payload is expired');
  if (issuedMs - nowMs > FUTURE_TOLERANCE_MS) return fail('issued_at', 'issued_at is too far in the future');
  if (typeof payload.nonce !== 'string' || !UUID.test(payload.nonce)) return fail('nonce', 'nonce must be a UUID');
  return { ok: true, payload, ref };
}

// ---- GitHub result fetch (protocol L3, proxy-side defense in depth) -------
async function fetchResultBytes(fetchFn, repo, ref, resultPath) {
  const segments = resultPath.split('/').map((s) => encodeURIComponent(s)).join('/');
  const url = `https://raw.githubusercontent.com/${repo}/${encodeURIComponent(ref)}/${segments}`;
  let res;
  try {
    res = await fetchFn(url, { signal: AbortSignal.timeout(GITHUB_FETCH_TIMEOUT_MS) });
  } catch (err) {
    const e = new Error(`result fetch failed: ${err && err.name ? err.name : 'network error'}`);
    e.code = 'RESULT_FETCH_FAILED';
    throw e;
  }
  if (res.status === 404) {
    const e = new Error('result file not found on GitHub');
    e.code = 'RESULT_NOT_FOUND';
    throw e;
  }
  if (!res.ok) {
    const e = new Error(`result fetch failed with HTTP ${res.status}`);
    e.code = 'RESULT_FETCH_FAILED';
    throw e;
  }
  const bytes = await readBounded(res.body, MAX_RESULT_BYTES, 'result file');
  return bytes;
}

// ---- Key handling ----------------------------------------------------------
async function importSigningKey(subtle, alg, jwkJson) {
  let jwk;
  try {
    jwk = JSON.parse(jwkJson);
  } catch {
    throw Object.assign(new Error('signing key is not valid JSON'), { code: 'KEY_UNAVAILABLE' });
  }
  if (!jwk || jwk.kty !== 'OKP' || jwk.crv !== 'Ed25519' || typeof jwk.d !== 'string') {
    throw Object.assign(new Error('signing key is not an Ed25519 private JWK'), { code: 'KEY_UNAVAILABLE' });
  }
  try {
    return await subtle.importKey('jwk', jwk, { name: alg }, false, ['sign']);
  } catch (err) {
    throw Object.assign(new Error(`signing key import failed: ${err.message}`), { code: 'KEY_UNAVAILABLE' });
  }
}

// ---- HTTP helpers ----------------------------------------------------------
function jsonResponse(status, obj, extraHeaders = {}) {
  return Response.json(obj, { status, headers: { 'content-type': 'application/json', ...extraHeaders } });
}

function errorResponse(status, code, message, requestId, extra = {}) {
  return jsonResponse(status, { error: { code, message, ...extra }, request_id: requestId });
}

// ---- Route handlers --------------------------------------------------------
async function handleSign(request, env, deps, requestId, startedAt) {
  const { subtle, alg, fetchFn, now } = deps;
  const log = deps.logger;
  const callerId = env.CALLER_ID || 'muse-001';
  const decision = { route: 'sign', caller_id: callerId, kid: env.ACTIVE_KID || null };

  const fail = (status, code, message, extra = {}) => {
    log({ ...decision, decision: 'rejected', error_code: code, duration_ms: Date.now() - startedAt, ts: new Date(now()).toISOString() });
    return errorResponse(status, code, message, requestId, extra);
  };

  // Kill switch (KV flag set by the operator; checked before auth so a
  // compromised token cannot sign while the service is stopped).
  try {
    if (env.SIGNING_KV && (await env.SIGNING_KV.get('admin:disabled', 'text')) === '1') {
      return fail(503, 'SERVICE_DISABLED', 'signing service is disabled by the operator');
    }
  } catch {
    return fail(503, 'SERVICE_DISABLED', 'signing service state could not be read');
  }

  // Authentication: Bearer token, compared by SHA-256 hash in constant time.
  const auth = request.headers.get('Authorization') || '';
  const token = auth.startsWith('Bearer ') ? auth.slice('Bearer '.length) : '';
  if (!token) return fail(401, 'UNAUTHORIZED', 'missing Bearer token');
  let tokenHash;
  try {
    tokenHash = await sha256Hex(subtle, new TextEncoder().encode(token));
  } catch {
    return fail(500, 'INTERNAL', 'authentication could not be verified');
  }
  if (!env.API_TOKEN_SHA256 || !timingSafeEqualHex(subtle, tokenHash, env.API_TOKEN_SHA256)) {
    return fail(401, 'UNAUTHORIZED', 'invalid Bearer token');
  }
  try {
    if (env.SIGNING_KV && (await env.SIGNING_KV.get(`revoked:${callerId}`, 'text')) !== null) {
      return fail(403, 'REVOKED', 'this caller token has been revoked');
    }
  } catch {
    return fail(503, 'SERVICE_DISABLED', 'signing service state could not be read');
  }

  // Rate limit (per caller, per hour). The counter increments on every
  // authenticated request, before payload validation, so a stolen token
  // cannot burn unlimited signing attempts with malformed bodies either.
  const limit = parseInt(env.RATE_LIMIT_PER_HOUR || String(DEFAULT_RATE_LIMIT_PER_HOUR), 10) || DEFAULT_RATE_LIMIT_PER_HOUR;
  const hourBucket = Math.floor(now() / 3600000);
  const rlKey = `rl:${callerId}:${hourBucket}`;
  let used = 0;
  try {
    const raw = env.SIGNING_KV ? await env.SIGNING_KV.get(rlKey, 'text') : null;
    used = raw === null ? 0 : parseInt(raw, 10) || 0;
    if (used >= limit) {
      const retryAfter = 3600 - Math.floor((now() % 3600000) / 1000);
      return jsonResponse(429, { error: { code: 'RATE_LIMITED', message: 'hourly signing limit reached' }, request_id: requestId }, { 'Retry-After': String(retryAfter) });
    }
    if (env.SIGNING_KV) {
      await env.SIGNING_KV.put(rlKey, String(used + 1), { expirationTtl: 3600 });
    }
  } catch {
    return fail(503, 'SERVICE_DISABLED', 'rate limit state could not be updated');
  }

  // Body: bounded read, JSON parse, strict validation.
  const contentType = request.headers.get('Content-Type') || '';
  if (!contentType.includes('application/json')) {
    return fail(415, 'VALIDATION_FAILED', 'Content-Type must be application/json');
  }
  let bodyBytes;
  try {
    bodyBytes = await readBounded(request.body, MAX_REQUEST_BODY_BYTES, 'request body');
  } catch (err) {
    if (err.code === 'TOO_LARGE') return fail(413, 'VALIDATION_FAILED', 'request body is too large');
    return fail(400, 'VALIDATION_FAILED', 'request body could not be read');
  }
  let body;
  try {
    body = JSON.parse(new TextDecoder().decode(bodyBytes));
  } catch {
    return fail(400, 'VALIDATION_FAILED', 'request body is not valid JSON');
  }
  const checked = validatePayload(body, env.ACTIVE_KID || '', now());
  if (!checked.ok) {
    return fail(400, checked.code, checked.message, checked.field ? { field: checked.field } : {});
  }
  const { payload, ref } = checked;
  decision.result_sha256 = payload.result_sha256;

  // Anti-replay: nonce must never have been seen.
  try {
    if (env.SIGNING_KV && (await env.SIGNING_KV.get(`nonce:${payload.nonce}`, 'text')) !== null) {
      return fail(409, 'REPLAY', 'nonce has already been used');
    }
  } catch {
    return fail(503, 'SERVICE_DISABLED', 'nonce registry could not be read');
  }

  // Idempotency: one decision per (task, blob_sha, review_round).
  const idemKey = `idem:${payload.task}|${payload.blob_sha}|${payload.review_round}`;
  try {
    const existing = env.SIGNING_KV ? await env.SIGNING_KV.get(idemKey, 'text') : null;
    if (existing !== null) {
      return fail(409, 'IDEMPOTENT_CONFLICT', 'a decision already exists for this task and round', { existing_request_id: existing });
    }
  } catch {
    return fail(503, 'SERVICE_DISABLED', 'idempotency store could not be read');
  }

  // Result digest: fetch the result file from GitHub and compare SHA-256.
  // Fail closed: any fetch problem rejects the request; nothing is signed.
  let resultBytes;
  try {
    resultBytes = await fetchResultBytes(fetchFn, env.GITHUB_REPO || '', ref, payload.result_path);
  } catch (err) {
    if (err.code === 'RESULT_NOT_FOUND') return fail(404, 'RESULT_NOT_FOUND', 'result file not found on GitHub');
    return fail(502, 'RESULT_FETCH_FAILED', 'result file could not be fetched from GitHub');
  }
  let actualDigest;
  try {
    actualDigest = await sha256Hex(subtle, resultBytes);
  } catch {
    return fail(500, 'INTERNAL', 'result digest could not be computed');
  }
  if (!timingSafeEqualHex(subtle, actualDigest, payload.result_sha256)) {
    return fail(422, 'DIGEST_MISMATCH', 'result_sha256 does not match the file on GitHub');
  }

  // Sign the canonical JSON bytes (PureEdDSA over the raw message).
  const canonical = canonicalJson(payload);
  const canonicalBytes = new TextEncoder().encode(canonical);
  let canonicalSha;
  try {
    canonicalSha = await sha256Hex(subtle, canonicalBytes);
  } catch {
    return fail(500, 'INTERNAL', 'canonical digest could not be computed');
  }
  let signatureHex;
  try {
    if (!env.SIGNING_KEY_JWK) throw Object.assign(new Error('signing key is not configured'), { code: 'KEY_UNAVAILABLE' });
    const key = await importSigningKey(subtle, alg, env.SIGNING_KEY_JWK);
    const sig = await subtle.sign({ name: alg }, key, canonicalBytes);
    signatureHex = bytesToHex(sig);
  } catch (err) {
    if (err.code === 'KEY_UNAVAILABLE') return fail(503, 'KEY_UNAVAILABLE', 'signing key is unavailable');
    return fail(500, 'INTERNAL', 'signing failed');
  }

  // Record nonce + idempotency only after a successful signature. A failure
  // to record means the signature is discarded and never delivered.
  try {
    if (env.SIGNING_KV) {
      await env.SIGNING_KV.put(`nonce:${payload.nonce}`, requestId, { expirationTtl: NONCE_TTL_SECONDS });
      await env.SIGNING_KV.put(idemKey, requestId, { expirationTtl: IDEMPOTENCY_TTL_SECONDS });
    }
  } catch {
    return fail(503, 'SERVICE_DISABLED', 'signature could not be recorded');
  }

  log({ ...decision, decision: 'signed', duration_ms: Date.now() - startedAt, ts: new Date(now()).toISOString() });
  return jsonResponse(200, {
    kid: payload.kid,
    signature: signatureHex,
    canonical_sha256: canonicalSha,
    request_id: requestId,
  });
}

async function handlePublicKey(env, deps) {
  const { subtle } = deps;
  if (!env.SIGNING_PUBLIC_JWK || !env.ACTIVE_KID) {
    return jsonResponse(503, { error: { code: 'KEY_UNAVAILABLE', message: 'public key is not configured' }, request_id: crypto.randomUUID() });
  }
  let jwk;
  try {
    jwk = JSON.parse(env.SIGNING_PUBLIC_JWK);
  } catch {
    return jsonResponse(503, { error: { code: 'KEY_UNAVAILABLE', message: 'public key is not configured' }, request_id: crypto.randomUUID() });
  }
  if (!jwk || jwk.kty !== 'OKP' || jwk.crv !== 'Ed25519' || typeof jwk.x !== 'string') {
    return jsonResponse(503, { error: { code: 'KEY_UNAVAILABLE', message: 'public key is not configured' }, request_id: crypto.randomUUID() });
  }
  const raw = base64UrlToBytes(jwk.x);
  const fingerprint = await fingerprintOfPublicKey(subtle, raw);
  return jsonResponse(200, {
    kid: env.ACTIVE_KID,
    public_key_hex: bytesToHex(raw),
    public_key_pem: publicKeyPemFromRaw(raw),
    fingerprint_sha256: fingerprint,
  });
}

async function handleSetupGenerateKey(request, env, deps, requestId) {
  const { subtle, alg } = deps;
  // Bootstrap-only route. Disabled unless the operator explicitly enables it.
  if (env.ALLOW_KEYGEN !== '1') {
    return jsonResponse(404, { error: { code: 'ROUTE_NOT_FOUND', message: 'route not found' }, request_id: requestId });
  }
  const auth = request.headers.get('Authorization') || '';
  const token = auth.startsWith('Bearer ') ? auth.slice('Bearer '.length) : '';
  if (!token || !env.SETUP_TOKEN_SHA256) {
    return jsonResponse(401, { error: { code: 'UNAUTHORIZED', message: 'missing or invalid setup token' }, request_id: requestId });
  }
  let tokenHash;
  try {
    tokenHash = await sha256Hex(subtle, new TextEncoder().encode(token));
  } catch {
    return jsonResponse(500, { error: { code: 'INTERNAL', message: 'authentication could not be verified' }, request_id: requestId });
  }
  if (!timingSafeEqualHex(subtle, tokenHash, env.SETUP_TOKEN_SHA256)) {
    return jsonResponse(401, { error: { code: 'UNAUTHORIZED', message: 'missing or invalid setup token' }, request_id: requestId });
  }
  let body = {};
  try {
    const bytes = await readBounded(request.body, MAX_REQUEST_BODY_BYTES, 'request body');
    if (bytes.length > 0) body = JSON.parse(new TextDecoder().decode(bytes));
  } catch {
    return jsonResponse(400, { error: { code: 'VALIDATION_FAILED', message: 'request body is not valid JSON' }, request_id: requestId });
  }
  const kid = body && body.kid;
  if (typeof kid !== 'string' || !KID_FORMAT.test(kid)) {
    return jsonResponse(400, { error: { code: 'VALIDATION_FAILED', message: 'kid format is invalid', field: 'kid' }, request_id: requestId });
  }
  const keyPair = await subtle.generateKey({ name: alg }, true, ['sign', 'verify']);
  const privateJwk = await subtle.exportKey('jwk', keyPair.privateKey);
  const publicJwk = await subtle.exportKey('jwk', keyPair.publicKey);
  const raw = base64UrlToBytes(publicJwk.x);
  const fingerprint = await fingerprintOfPublicKey(subtle, raw);
  // This is the ONLY response in the service that ever carries private key
  // material: a freshly generated key, delivered once over TLS to the holder
  // of the one-time setup token. The operator stores it as a Workers Secret
  // immediately, then removes this route (ALLOW_KEYGEN unset) and deletes
  // the setup token. The key is never logged.
  deps.logger({
    route: 'setup/generate-key', decision: 'key_generated', kid,
    fingerprint_sha256: fingerprint, request_id: requestId,
    ts: new Date(deps.now()).toISOString(),
  });
  return jsonResponse(200, {
    kid,
    public_key_hex: bytesToHex(raw),
    public_key_pem: publicKeyPemFromRaw(raw),
    public_key_jwk: publicJwk,
    fingerprint_sha256: fingerprint,
    private_key_jwk: privateJwk,
    request_id: requestId,
  });
}

// ---- Main entry ------------------------------------------------------------
export async function handleRequest(request, env, deps = {}) {
  const startedAt = Date.now();
  const requestId = crypto.randomUUID();
  const fullDeps = {
    subtle: deps.subtle || globalThis.crypto.subtle,
    alg: deps.alg || 'NODE-ED25519',
    fetchFn: deps.fetchFn || globalThis.fetch,
    now: deps.now || (() => Date.now()),
    logger: deps.logger || ((event) => console.log(JSON.stringify(event))),
  };
  const url = new URL(request.url);
  try {
    if (url.pathname === '/sign' && request.method === 'POST') {
      return await handleSign(request, env, fullDeps, requestId, startedAt);
    }
    if (url.pathname === '/sign') {
      return errorResponse(405, 'METHOD_NOT_ALLOWED', 'only POST is allowed on /sign', requestId);
    }
    if (url.pathname === '/health' && request.method === 'GET') {
      let disabled = false;
      try {
        disabled = env.SIGNING_KV && (await env.SIGNING_KV.get('admin:disabled', 'text')) === '1';
      } catch { disabled = false; }
      return jsonResponse(200, {
        status: disabled ? 'disabled' : 'ok',
        kid: env.ACTIVE_KID || null,
        version: WORKER_VERSION,
      });
    }
    if (url.pathname === '/public-key' && request.method === 'GET') {
      return await handlePublicKey(env, fullDeps);
    }
    if (url.pathname === '/setup/generate-key' && request.method === 'POST') {
      return await handleSetupGenerateKey(request, env, fullDeps, requestId);
    }
    return errorResponse(404, 'ROUTE_NOT_FOUND', 'route not found', requestId);
  } catch (err) {
    // Catch-all: never leak internals, never echo request data.
    fullDeps.logger({
      route: url.pathname, decision: 'error', error_code: 'INTERNAL',
      duration_ms: Date.now() - startedAt, ts: new Date(fullDeps.now()).toISOString(),
    });
    return errorResponse(500, 'INTERNAL', 'internal error', requestId);
  }
}

export default {
  async fetch(request, env, ctx) {
    return handleRequest(request, env);
  },
};
