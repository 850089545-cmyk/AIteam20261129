"""Independent verification of the handover-package test vectors.

Steps:
  1. Calibrate the pure-Python Ed25519 verifier against RFC 8032 Test 1.
  2. Verify HMAC vector V1 (recompute canonical JSON from the payload fields).
  3. Verify Ed25519 vector V2 with the pure-Python verifier.
  4. Cross-check V2 with OpenSSL if available.
"""

import base64
import hashlib
import hmac
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ed25519_verify as ev

OK = 0
FAIL = 0


def check(name, cond, detail=""):
    global OK, FAIL
    if cond:
        OK += 1
        print(f"[PASS] {name}" + (f"  {detail}" if detail else ""))
    else:
        FAIL += 1
        print(f"[FAIL] {name}  {detail}")


# ---- 0. RFC 8032 Test 1 calibration ----
print("== RFC 8032 Test 1 calibration ==")
sk1 = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
pk1_expected = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
sig1_expected = (
    "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e0652249015"
    "55fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
)
pk1 = ev.publickey(sk1)
check("RFC8032 T1 public key derivation", pk1.hex() == pk1_expected, pk1.hex())
sig1 = ev.signature(b"", sk1, pk1)
check("RFC8032 T1 signature generation", sig1.hex() == sig1_expected, sig1.hex())
check("RFC8032 T1 verify (self)", ev.verify(sig1, b"", pk1))
check("RFC8032 T1 verify (expected sig)", ev.verify(bytes.fromhex(sig1_expected), b"", pk1))

# ---- shared example payload, rebuilt field-by-field ----
print("\n== Shared example payload / canonical JSON ==")
payload = {
    "protocol_version": "1",
    "kid": "muse-review-20261202-01",
    "task": "tasks/2026-12-02-001.md",
    "blob_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "result_path": "results/2026-12-02-001-abc123def456.md",
    "result_sha256": "85e35cba34177c20283c3aee282aff8754c205c2e8e990c07a1eb60d40510a73",
    "review_round": 1,
    "verdict": "reviewed",
    "verdict_notes": "All checks passed.",
    "review_record": "reviews/2026-12-02-001-abc123def456-muse-r1.md",
    "worker": "workbuddy-hourly-01",
    "run_id": "run-20261202-001",
    "issued_at": "2026-12-02T03:22:00Z",
    "nonce": "123e4567-e89b-12d3-a456-426614174000",
}
# Rebuild canonical bytes per section 4 rules (exclude signature).
canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
expected_canon = (
    b'{"blob_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","issued_at":"2026-12-02T03:22:00Z",'
    b'"kid":"muse-review-20261202-01","nonce":"123e4567-e89b-12d3-a456-426614174000",'
    b'"protocol_version":"1","result_path":"results/2026-12-02-001-abc123def456.md",'
    b'"result_sha256":"85e35cba34177c20283c3aee282aff8754c205c2e8e990c07a1eb60d40510a73",'
    b'"review_record":"reviews/2026-12-02-001-abc123def456-muse-r1.md","review_round":1,'
    b'"run_id":"run-20261202-001","task":"tasks/2026-12-02-001.md","verdict":"reviewed",'
    b'"verdict_notes":"All checks passed.","worker":"workbuddy-hourly-01"}'
)
check("canonical JSON byte-identical to handover", canon == expected_canon)
check(
    "canonical JSON SHA-256",
    hashlib.sha256(canon).hexdigest() == "0a2a4a065bc79901888620d5061666b60a33c1a583ebab17b0e48d9e99bf3045",
    hashlib.sha256(canon).hexdigest(),
)
result_bytes = b"# review result\nverdict: reviewed\n"
check(
    "result_sha256 matches example result bytes",
    hashlib.sha256(result_bytes).hexdigest() == payload["result_sha256"],
    hashlib.sha256(result_bytes).hexdigest(),
)

# ---- V1 HMAC ----
print("\n== Vector V1: HMAC-SHA256 ==")
key = bytes.fromhex("00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff")
hmac_sig = hmac.new(key, canon, hashlib.sha256).hexdigest()
check(
    "HMAC vector signature",
    hmac_sig == "24740b7599012b3917a73cb57f8565717465a0843ee76ca75b99e0e3d53d47f2",
    hmac_sig,
)
# tamper detection
tampered = payload.copy()
tampered["verdict"] = "escalated"
tampered_canon = json.dumps(tampered, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
check("HMAC tamper rejected", hmac.compare_digest(hmac.new(key, tampered_canon, hashlib.sha256).hexdigest(), hmac_sig) is False)

# ---- V2 Ed25519 (pure Python) ----
print("\n== Vector V2: Ed25519 (pure Python) ==")
pk_hex = "b2a6b2481c8738fd59ffed2290640d6b3099b9b4beb7f77716f31fd58be25dff"
sig_hex = (
    "23f9a2464196248bf9497a1412b3234b542f018fe5d7ecf900b7aeb6de1d4c6"
    "2141918700a1acb1b0947205697e677938f006138b699eb7529c028f30cc1450e"
)
pk = bytes.fromhex(pk_hex)
sig = bytes.fromhex(sig_hex)
check("V2 signature length 64 bytes", len(sig) == 64)
check("V2 valid signature verifies", ev.verify(sig, canon, pk))
check("V2 tampered message rejected", ev.verify(sig, tampered_canon, pk) is False)
# flip one bit in signature
bad_sig = bytearray(sig)
bad_sig[10] ^= 1
check("V2 tampered signature rejected", ev.verify(bytes(bad_sig), canon, pk) is False)

# Public key PEM -> raw consistency
pem_b64 = "MCowBQYDK2VwAyEAsqaySByHOP1Z/+0ikGQNazCZubS+t/d3FvMf1YviXf8="
pem_raw = base64.b64decode(pem_b64)
check("V2 PEM public key raw matches hex pubkey", pem_raw[-32:] == pk, pem_raw[-32:].hex())

# ---- V2 Ed25519 OpenSSL cross-check ----
print("\n== Vector V2: OpenSSL cross-check ==")
try:
    tmpdir = tempfile.mkdtemp(prefix="wb-ed25519-vectors-")
    msg_path = os.path.join(tmpdir, "msg.bin")
    sig_path = os.path.join(tmpdir, "sig.bin")
    pub_path = os.path.join(tmpdir, "pub.pem")
    with open(msg_path, "wb") as f:
        f.write(canon)
    with open(sig_path, "wb") as f:
        f.write(sig)
    with open(pub_path, "w") as f:
        f.write("-----BEGIN PUBLIC KEY-----\n" + pem_b64 + "\n-----END PUBLIC KEY-----\n")
    r = subprocess.run(
        ["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", pub_path, "-rawin", "-sigfile", sig_path, "-in", msg_path],
        capture_output=True, text=True,
    )
    check("OpenSSL verifies V2 signature", r.returncode == 0, (r.stdout + r.stderr).strip())
    # tampered with openssl
    with open(msg_path, "wb") as f:
        f.write(tampered_canon)
    r2 = subprocess.run(
        ["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", pub_path, "-rawin", "-sigfile", sig_path, "-in", msg_path],
        capture_output=True, text=True,
    )
    check("OpenSSL rejects tampered V2 message", r2.returncode != 0, (r2.stdout + r2.stderr).strip()[:120])
except FileNotFoundError:
    check("OpenSSL available", False, "openssl not found")

print(f"\n== RESULT: {OK} passed, {FAIL} failed ==")
sys.exit(1 if FAIL else 0)
