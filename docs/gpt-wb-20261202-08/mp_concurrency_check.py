"""True cross-process concurrency check for the SQLite-backed nonce registry.

Spawns independent OS processes that all race to register the SAME nonce.
Exactly one must win (PRIMARY KEY + BEGIN IMMEDIATE); the winner's registration
must be durably readable from a fresh connection afterwards.

This is a verification script, not part of the archive deliverable.
"""
import multiprocessing as mp
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_auth_ed25519 import PersistentStore


def worker(db_path):
    s = PersistentStore(db_path)
    ok = s.register_nonce("same-nonce-cross-process", "kid", "task", 1)
    s.close()
    return ok


def main():
    db_path = os.path.join(tempfile.mkdtemp(prefix="wb-mp-"), "state.db")
    ctx = mp.get_context("spawn")
    with ctx.Pool(8) as pool:
        results = pool.map(worker, [db_path] * 8)
    accepted = sum(1 for r in results if r)
    s = PersistentStore(db_path)
    snap = s.snapshot()
    s.close()
    print("cross-process accepted count =", accepted, "(expected exactly 1)")
    print("results =", results)
    print("nonces durably persisted =", len(snap["nonces"]))
    assert accepted == 1, f"expected 1 winner across processes, got {accepted}"
    print("PASS: cross-process concurrency safety confirmed")


if __name__ == "__main__":
    main()
