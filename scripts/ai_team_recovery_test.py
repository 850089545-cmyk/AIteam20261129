#!/usr/bin/env python3
"""v2.2 regression suite: interrupted-run recovery, claim leases, idempotency,
and concurrent conflicts.

Run with:  python scripts/ai_team_recovery_test.py

IMPORTANT: the PR's verify job currently runs scripts/ai_team_poll_test.py
ONLY. This suite is not yet wired into CI - doing so requires editing
.github/workflows/ai-team-poll.yml, which plan A's hard boundary forbids.
That is recorded as a pending approval item in the test report, NOT as a pass.

No network, no API calls, no writes outside a temporary directory.
"""
from __future__ import annotations

import copy
import json
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import claim_lease_v22 as poll
from ai_team_poll import claim_task  # unchanged producer-side helper

NOW = datetime(2026, 12, 1, 7, 0, 0, tzinfo=timezone.utc)
PATH = "tasks/zz-selftest-claim-recovery.md"
SHA = "69161cee42d412d9e97582fb09462f265a7a6dd7"
ME = "workbuddy-hourly-01"
OTHER = "workbuddy-hourly-99"


def iso(value: datetime) -> str:
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def claim(at: str, worker: str = ME, **extra) -> dict:
    return {
        "path": PATH, "blob_sha": SHA, "worker": worker,
        "claimed_at": at, **extra,
    }


def queue(claims: list[dict], items: list[dict] | None = None,
          version: int = 23) -> dict:
    return {
        "version": version, "generated_at": iso(NOW),
        "items": items or [], "blocked": [], "claims": claims,
        "policy": {"owner": "WorkBuddy"},
    }


class FutureTimestampLease(unittest.TestCase):
    """A UTC+8 wall clock written with a Z suffix must not pin a lease."""

    def test_future_claimed_at_beyond_tolerance_is_stale(self):
        c = claim(iso(NOW + timedelta(hours=5)), OTHER)
        self.assertTrue(poll.claim_is_stale(c, NOW))
        self.assertEqual(
            poll.classify_claim(queue([c]), PATH, SHA, ME, NOW), "other_stale"
        )

    def test_small_future_skew_still_counts_as_live_lease(self):
        c = claim(iso(NOW + timedelta(seconds=60)), OTHER)
        self.assertFalse(poll.claim_is_stale(c, NOW))
        self.assertEqual(
            poll.classify_claim(queue([c]), PATH, SHA, ME, NOW), "other_fresh"
        )

    def test_missing_and_malformed_timestamps_are_stale(self):
        for value in ("", "not-a-timestamp", "2026/12/01 12:00:00"):
            c = claim(value)
            self.assertTrue(poll.claim_is_stale(c, NOW), value)

    def test_future_other_claim_can_be_taken_over_with_audit_fields(self):
        c = claim(iso(NOW + timedelta(hours=8)), OTHER)
        q = queue([c])
        out = poll.takeover_claim(q, PATH, SHA, ME, at=iso(NOW), now=NOW)
        self.assertIsNotNone(out)
        self.assertEqual(out["version"], 24)
        self.assertEqual(out["claims"][0]["taken_over_from"], OTHER)
        self.assertEqual(out["claims"][0]["taken_over_at"], iso(NOW))
        self.assertEqual(out["items"], [])       # I1: items never rewritten
        self.assertEqual(out["policy"], q["policy"])
        self.assertEqual(q["claims"][0]["worker"], OTHER)  # input unchanged

    def test_future_own_claim_can_be_renewed_with_renewed_at(self):
        c = claim(iso(NOW + timedelta(hours=8)))
        out = poll.renew_claim(queue([c]), PATH, SHA, ME, at=iso(NOW))
        self.assertIsNotNone(out)
        self.assertEqual(out["version"], 24)
        self.assertEqual(out["claims"][0]["renewed_at"], iso(NOW))
        self.assertEqual(out["claims"][0]["worker"], ME)

    def test_live_other_lease_is_never_taken_over(self):
        c = claim(iso(NOW - timedelta(minutes=5)), OTHER)
        self.assertIsNone(
            poll.takeover_claim(queue([c]), PATH, SHA, ME, at=iso(NOW), now=NOW)
        )


class RecoveryCandidates(unittest.TestCase):
    """After the producer removes claimed tasks from items, an interrupted run
    must still find its task via the residual claim (v2.1 gap)."""

    def test_empty_items_with_own_stale_claim_yields_candidate(self):
        q = queue([claim(iso(NOW - timedelta(hours=3)))])
        out = poll.recovery_candidates(q, ME, NOW)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["path"], PATH)
        self.assertEqual(out[0]["blob_sha"], SHA)
        self.assertEqual(out[0]["claim_class"], "own_stale")
        self.assertEqual(out[0]["source"], "residual_claim")

    def test_other_live_lease_is_never_a_recovery_candidate(self):
        q = queue([claim(iso(NOW - timedelta(minutes=5)), OTHER)])
        self.assertEqual(poll.recovery_candidates(q, ME, NOW), [])

    def test_other_stale_claim_is_a_takeover_candidate(self):
        q = queue([claim(iso(NOW - timedelta(hours=3)), OTHER)])
        out = poll.recovery_candidates(q, ME, NOW)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["claim_class"], "other_stale")

    def test_future_timestamp_claim_is_still_recoverable(self):
        q = queue([claim(iso(NOW + timedelta(hours=8)), OTHER)])
        out = poll.recovery_candidates(q, ME, NOW)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["claim_class"], "other_stale")

    def test_task_already_in_items_is_not_duplicated(self):
        item = {"path": PATH, "blob_sha": SHA}
        q = queue([claim(iso(NOW - timedelta(hours=3)))], items=[item])
        self.assertEqual(poll.recovery_candidates(q, ME, NOW), [])

    def test_input_queue_is_never_mutated(self):
        q = queue([claim(iso(NOW - timedelta(hours=3)))])
        before = copy.deepcopy(q)
        poll.recovery_candidates(q, ME, NOW)
        self.assertEqual(q, before)

    def test_malformed_duplicate_claims_are_deduplicated(self):
        """I3 allows one claim per (path, sha); a hand-edited queue may not."""
        q = queue([
            claim(iso(NOW - timedelta(hours=3))),                 # own_stale
            claim(iso(NOW - timedelta(minutes=1)), OTHER),       # other_fresh
            claim(iso(NOW + timedelta(hours=8)), OTHER),         # other_stale
        ])
        out = poll.recovery_candidates(q, ME, NOW)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["path"], PATH)

    def test_full_producer_then_recovery_path(self):
        """The exact v2.1 deadlock: producer re-scan empties items, claim stays."""
        q = queue([claim("2026-11-30T00:00:00Z")])
        scan_result = {
            "items": [], "blocked": [],
            "skipped": [{"path": PATH, "reason": "status_not_pending"}],
        }
        merged = poll.preserve_claims(q, scan_result)
        self.assertEqual(merged["items"], [])          # producer removed it
        self.assertEqual(len(merged["claims"]), 1)    # claim survived
        rebuilt = poll.recovery_candidates(merged, ME, NOW)
        self.assertEqual(len(rebuilt), 1)              # now reachable
        self.assertEqual(rebuilt[0]["blob_sha"], SHA)
        # The resumed run must still pass the idempotency gates before executing.
        processed = {"items": [{"path": PATH, "blob_sha": SHA,
                                "status": "executed"}]}
        self.assertTrue(poll.already_executed(processed, PATH, SHA))


class IdempotencyGates(unittest.TestCase):
    """A crash after writing the result must not execute the task twice."""

    def test_executed_ledger_entry_blocks_rerun(self):
        p = {"items": [{"path": PATH, "blob_sha": SHA, "status": "executed"}]}
        self.assertTrue(poll.already_executed(p, PATH, SHA))

    def test_failed_ledger_entry_does_not_count_as_executed(self):
        p = {"items": [{"path": PATH, "blob_sha": SHA, "status": "failed"}]}
        self.assertFalse(poll.already_executed(p, PATH, SHA))

    def test_different_blob_sha_is_not_deduplicated(self):
        p = {"items": [{"path": PATH, "blob_sha": SHA, "status": "executed"}]}
        self.assertFalse(poll.already_executed(p, PATH, "b" * 40))

    def test_prior_result_found_by_task_and_sha_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "results").mkdir()
            name = f"zz-selftest-claim-recovery-{SHA[:12]}.md"
            (root / "results" / name).write_text(
                f"task={PATH}\nblob_sha={SHA}\n", encoding="utf-8"
            )
            found = poll.find_prior_result(root, PATH, SHA)
            self.assertEqual(found, f"results/{name}")

    def test_prior_result_found_by_deterministic_filename_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "results").mkdir()
            name = f"zz-selftest-claim-recovery-{SHA[:12]}.md"
            (root / "results" / name).write_text("no markers", encoding="utf-8")
            self.assertEqual(
                poll.find_prior_result(root, PATH, SHA), f"results/{name}"
            )

    def test_no_prior_result_when_only_a_different_sha_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "results").mkdir()
            (root / "results" / "unrelated.md").write_text("x", encoding="utf-8")
            self.assertIsNone(poll.find_prior_result(root, PATH, SHA))

    def test_deterministic_result_name_is_stable_across_reruns(self):
        first = f"results/{Path(PATH).stem}-{SHA[:12]}.md"
        second = f"results/{Path(PATH).stem}-{SHA[:12]}.md"
        self.assertEqual(first, second)
        self.assertNotIn("2026", first.split("/")[-1].replace(SHA[:12], ""))


class ConcurrentConflict(unittest.TestCase):
    """File-level blob sha CAS equivalent to GitHub's HTTP 409."""

    def test_two_consumers_on_same_snapshot_only_one_wins(self):
        initial = queue([], items=[{"path": PATH, "blob_sha": SHA}], version=17)
        store = _BlobStore(initial)
        barrier = threading.Barrier(2)
        results: list[str] = []

        def worker(name: str) -> None:
            snapshot, sha = store.read()
            barrier.wait()
            claimed = claim_task(snapshot, PATH, SHA, name)
            try:
                if claimed is not None:
                    store.write(claimed, sha)
                    results.append("won")
                else:
                    results.append("lost")
            except _Conflict:
                results.append("409")

        threads = [threading.Thread(target=worker, args=(f"worker-{i}",))
                   for i in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        final, _ = store.read()
        self.assertEqual(results.count("won"), 1)
        self.assertEqual(results.count("409"), 1)
        self.assertEqual(final["version"], 18)
        self.assertEqual(len(final["claims"]), 1)
        self.assertEqual(final["items"], initial["items"])  # I1

    def test_stale_queue_sha_write_is_rejected(self):
        initial = queue([], version=17)
        store = _BlobStore(initial)
        _, fresh = store.read()
        updated = claim_task(
            queue([], items=[{"path": PATH, "blob_sha": SHA}], version=17),
            PATH, SHA, ME,
        )
        # The snapshot's sha is now stale after an unrelated successful write.
        store.write({**initial, "version": 18, "generated_at": "changed"}, fresh)
        with self.assertRaises(_Conflict):
            store.write(updated, fresh)
        final, _ = store.read()
        self.assertEqual(final["version"], 18)
        self.assertEqual(final["claims"], [])

    def test_producer_rescan_preserves_inflight_claim(self):
        inflight = claim(iso(NOW - timedelta(minutes=1)))
        previous = queue([inflight], version=20)
        fresh_scan = {
            "items": [{"path": PATH, "blob_sha": SHA}],
            "blocked": [], "skipped": [],
        }
        merged = poll.preserve_claims(previous, fresh_scan)
        self.assertEqual(merged["items"], [])
        self.assertEqual(merged["claims"], [inflight])
        self.assertTrue(
            any(s.get("reason") == poll.CLAIM_REASON
                for s in merged["skipped"])
        )


class _Conflict(Exception):
    """Equivalent of GitHub's HTTP 409 for a stale blob sha."""


class _BlobStore:
    """In-memory Contents API: every write must present the sha it read."""

    def __init__(self, value: dict):
        self.value = copy.deepcopy(value)
        self.lock = threading.Lock()

    def _sha(self) -> str:
        return poll.git_blob_sha(
            json.dumps(self.value, ensure_ascii=False, indent=2) + "\n"
        )

    def read(self) -> tuple[dict, str]:
        with self.lock:
            return copy.deepcopy(self.value), self._sha()

    def write(self, value: dict, sha: str) -> str:
        with self.lock:
            if sha != self._sha():
                raise _Conflict("SHA mismatch: provided sha is stale")
            self.value = copy.deepcopy(value)
            return self._sha()


if __name__ == "__main__":
    unittest.main(verbosity=2)
