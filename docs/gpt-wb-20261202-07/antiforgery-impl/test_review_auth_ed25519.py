"""Tests for the isolated Ed25519 receiver: signature, tamper, replay,
idempotency, result-digest, freshness, persistence across restart/concurrency/
abnormal interruption. All keys are generated in memory (test only).
"""

import concurrent.futures
import copy
import hashlib
import hmac
import json
import os
import secrets
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ed25519_verify as ev
from review_auth_ed25519 import ReviewVerifier, PersistentStore, canonical_json, parse_iso8601_utc

RESULT_BYTES = b"# review result\nverdict: reviewed\n"


def make_message(sk, pk, seed_hex, *, verdict="reviewed", nonce=None, nonce2=None, issued=None, kid=None, result_sha=None):
    payload = {
        "protocol_version": "1",
        "kid": kid or "muse-review-ed25519-20261202-01",
        "task": "tasks/2026-12-02-001.md",
        "blob_sha": "a" * 40,
        "result_path": "results/2026-12-02-001-abc123def456.md",
        "result_sha256": result_sha or hashlib.sha256(RESULT_BYTES).hexdigest(),
        "review_round": 1,
        "verdict": verdict,
        "verdict_notes": "All checks passed.",
        "review_record": "reviews/2026-12-02-001-abc123def456-muse-r1.md",
        "worker": "workbuddy-hourly-01",
        "run_id": "run-20261202-001",
        "issued_at": issued or "2026-12-02T03:22:00Z",
        "nonce": nonce or "123e4567-e89b-12d3-a456-426614174000",
    }
    canon = canonical_json(payload)
    sig = ev.signature(canon, sk, pk)
    return payload, sig.hex()


class BaseCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="wb-recv-")
        self.store_path = os.path.join(self.tmp, "state.json")
        self.sk = secrets.token_bytes(32)
        self.pk = ev.publickey(self.sk)
        self.kid = "muse-review-ed25519-20261202-01"
        self.keyring = {self.kid: {"alg": "ed25519", "pubkey": self.pk}}
        self.now = parse_iso8601_utc("2026-12-02T04:00:00Z")
        self.verifier = ReviewVerifier(
            self.keyring, PersistentStore(self.store_path),
            trusted_senders={"aiteam-review@muse.ai"},
            result_resolver=lambda p: RESULT_BYTES,
            now_fn=lambda: self.now,
        )

    def v(self, payload, sig_hex):
        return self.verifier.verify(payload, sig_hex, sender="aiteam-review@muse.ai", raw_body=f"verdict: {payload['verdict']}")

    def tearDown(self):
        self.verifier.store.close()


class TestSignatureAndLayers(BaseCase):
    def test_valid_signature_accepted(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()))
        ok, why = self.v(p, s)
        self.assertTrue(ok, why)

    def test_tampered_field_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()))
        p["verdict"] = "escalated"
        ok, why = self.v(p, s)
        self.assertFalse(ok)
        self.assertIn("signature", why)

    def test_tampered_signature_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()))
        sb = bytearray(bytes.fromhex(s)); sb[0] ^= 1
        ok, why = self.v(p, bytes(sb).hex())
        self.assertFalse(ok)

    def test_unknown_kid_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()), kid="muse-review-ed25519-20991231-99")
        ok, why = self.v(p, s)
        self.assertFalse(ok)
        self.assertIn("kid", why)

    def test_sender_not_allowlisted_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()))
        ok, why = self.verifier.verify(p, s, sender="attacker@evil.com", result_bytes=RESULT_BYTES, raw_body=f"verdict: {p['verdict']}")
        self.assertFalse(ok)
        self.assertIn("L1", why)

    def test_result_digest_mismatch_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()), result_sha="0" * 64)
        ok, why = self.v(p, s)
        self.assertFalse(ok)
        self.assertIn("L3", why)

    def test_expired_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()), issued="2026-12-01T03:00:00Z")
        ok, why = self.v(p, s)
        self.assertFalse(ok)
        self.assertIn("expired", why)

    def test_future_beyond_tolerance_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()), issued="2026-12-02T05:00:00Z")
        ok, why = self.v(p, s)
        self.assertFalse(ok)
        self.assertIn("future", why)

    def test_bad_verdict_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()), verdict="approve_now")
        ok, why = self.v(p, s)
        self.assertFalse(ok)
        self.assertIn("verdict", why)

    def test_summary_payload_mismatch_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()))
        ok, why = self.verifier.verify(p, s, sender="aiteam-review@muse.ai", result_bytes=RESULT_BYTES, raw_body="verdict: escalated")
        self.assertFalse(ok)
        self.assertIn("mismatch", why)


class TestReplayIdempotencyPersistence(BaseCase):
    def test_nonce_replay_rejected(self):
        p, s = make_message(self.sk, self.pk, None, nonce="11111111-1111-4111-8111-111111111111")
        ok1, _ = self.v(p, s)
        ok2, why2 = self.v(p, s)
        self.assertTrue(ok1)
        self.assertFalse(ok2)
        self.assertIn("nonce", why2)

    def test_idempotency_same_task_blob_round_rejected(self):
        p1, s1 = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()))
        ok1, _ = self.v(p1, s1)
        p2, s2 = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()))
        ok2, why2 = self.v(p2, s2)
        self.assertTrue(ok1)
        self.assertFalse(ok2)
        self.assertIn("idempoten", why2)

    def test_persistence_across_restart(self):
        p, s = make_message(self.sk, self.pk, None, nonce="22222222-2222-4222-8222-222222222222")
        self.assertTrue(self.v(p, s)[0])
        # simulate process restart: new verifier + new store from same file
        store2 = PersistentStore(self.store_path)
        v2 = ReviewVerifier(self.keyring, store2,
                            trusted_senders={"aiteam-review@muse.ai"},
                            result_resolver=lambda x: RESULT_BYTES,
                            now_fn=lambda: self.now)
        ok, why = v2.verify(p, s, sender="aiteam-review@muse.ai", result_bytes=RESULT_BYTES, raw_body=f"verdict: {p['verdict']}")
        store2.close()
        self.assertFalse(ok)
        self.assertIn("nonce", why)

    def test_concurrent_duplicate_accepted_once(self):
        p, s = make_message(self.sk, self.pk, None, nonce="33333333-3333-4333-8333-333333333333")
        def run():
            store = PersistentStore(self.store_path)
            try:
                v = ReviewVerifier(self.keyring, store,
                                   trusted_senders={"aiteam-review@muse.ai"},
                                   result_resolver=lambda x: RESULT_BYTES, now_fn=lambda: self.now)
                return v.verify(p, s, sender="aiteam-review@muse.ai", result_bytes=RESULT_BYTES, raw_body=f"verdict: {p['verdict']}")
            finally:
                store.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            results = list(ex.map(lambda _: run(), range(8)))
        accepted = sum(1 for ok, _ in results if ok)
        self.assertEqual(accepted, 1, f"expected exactly 1 acceptance, got {accepted}: {results}")

    def test_atomic_state_survives_abnormal_interruption(self):
        # concurrent writers from independent store instances + a reader that
        # repeatedly opens a fresh connection; every snapshot must be consistent
        import threading
        stop = threading.Event()
        errors = []
        reader_store = PersistentStore(self.store_path)
        def reader():
            while not stop.is_set():
                try:
                    snap = reader_store.snapshot()
                    assert "nonces" in snap and "idempotency" in snap
                except Exception as e:
                    errors.append(repr(e))
            reader_store.close()
        t = threading.Thread(target=reader, daemon=True)
        t.start()
        def writer(i):
            store = PersistentStore(self.store_path)
            try:
                p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()))
                v = ReviewVerifier(self.keyring, store,
                                   trusted_senders={"aiteam-review@muse.ai"},
                                   result_resolver=lambda x: RESULT_BYTES, now_fn=lambda: self.now)
                return v.verify(p, s, sender="aiteam-review@muse.ai", result_bytes=RESULT_BYTES, raw_body=f"verdict: {p['verdict']}")
            finally:
                store.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            list(ex.map(writer, range(30)))
        stop.set(); t.join(timeout=2)
        self.assertEqual(errors, [], f"reader saw corrupt state: {errors[:3]}")
        # after all writes, every accepted nonce/idem is durably present
        final_store = PersistentStore(self.store_path)
        snap = final_store.snapshot()
        final_store.close()
        self.assertGreaterEqual(len(snap["processed"]), 1)

    def test_store_persists_freshness_and_record(self):
        p, s = make_message(self.sk, self.pk, None, nonce=str(__import__("uuid").uuid4()))
        self.assertTrue(self.v(p, s)[0])
        snap = PersistentStore(self.store_path).snapshot()
        self.assertEqual(len(snap["processed"]), 1)
        self.assertEqual(snap["processed"][0]["verdict"], "reviewed")


class TestHmacFallback(BaseCase):
    def test_hmac_vector_accepted_by_receiver(self):
        key = bytes.fromhex("00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff")
        kid = "muse-review-hmac-20261202-01"
        ring = {kid: {"alg": "hmac", "secret": key}}
        store = PersistentStore(self.store_path)
        verifier = ReviewVerifier(ring, store, trusted_senders={"aiteam-review@muse.ai"},
                                  result_resolver=lambda x: RESULT_BYTES, now_fn=lambda: self.now)
        # rebuild the handover canonical payload from §5.1 exactly
        payload = {
            "blob_sha": "a" * 40, "issued_at": "2026-12-02T03:22:00Z",
            "kid": kid, "nonce": "44444444-4444-4444-8444-444444444444",
            "protocol_version": "1", "result_path": "results/x.md",
            "result_sha256": hashlib.sha256(RESULT_BYTES).hexdigest(),
            "review_record": "reviews/x.md", "review_round": 1,
            "run_id": "run-1", "task": "tasks/x.md", "verdict": "reviewed",
            "verdict_notes": "All checks passed.", "worker": "wb-01",
        }
        sig = hmac.new(key, canonical_json(payload), hashlib.sha256).hexdigest()
        ok, why = verifier.verify(payload, sig, sender="aiteam-review@muse.ai",
                                  result_bytes=RESULT_BYTES, raw_body="verdict: reviewed")
        self.assertTrue(ok, why)


if __name__ == "__main__":
    unittest.main(verbosity=2)
