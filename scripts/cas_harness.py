#!/usr/bin/env python3
"""Strict original-snapshot-SHA CAS harness for PR #6 round-3 concurrency tests.

WHY THIS MODULE EXISTS (Muse round-2 finding, GPT round-3 directive item 1)
-------------------------------------------------------------------------
Earlier offline "concurrency" tests captured a value and then, at write time,
passed the store's *current* sha (``store.write(claimed, store.sha)``). That is
NOT a compare-and-swap on the original snapshot: a thread that starts late
reads the already-updated sha and its write is accepted too, so two consumers
can both "win" the same claim. The test could pass for the wrong reason or
become flaky under scheduling jitter.

This harness makes the correct protocol the ONLY expressible one:

  * ``read()`` returns an immutable ``Snapshot(value, sha)`` pair captured
    atomically under one lock. The sha is the git blob sha of the exact bytes
    that were read - the equivalent of GitHub's Contents API ``sha``.
  * ``cas_write(snapshot, value)`` accepts ONLY that Snapshot object. It checks
    the sha the caller actually read against the current sha. A stale sha
    raises ``StaleSnapshot`` (HTTP 409 equivalent) and writes NOTHING.
  * Passing a hand-built sha, a re-read current sha, or a sha from another
    store raises ``ForgedSha``. There is deliberately no API that accepts a
    bare sha string.
  * ``two_phase_race`` forces all threads to read the SAME original snapshot
    (read barrier) and only then submit concurrently (write barrier), so the
    race is deterministic rather than scheduler-dependent.

Negative control: ``cas_write_current_sha`` intentionally re-reads the current
sha at write time. ``test_negative_control_*`` in ai_team_round3_test.py proves
that this WRONG protocol lets two writers both succeed -> the fixed harness
genuinely detects the defect Muse reported.

Pure offline: no network, no GitHub API, no task execution, no deletions.
"""
from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from ai_team_poll import git_blob_sha


class StaleSnapshot(Exception):
    """HTTP 409 equivalent: the original snapshot sha no longer matches."""


class ForgedSha(Exception):
    """Caller did not present a snapshot issued by this store."""


def dumps(value) -> str:
    """Byte-identical to poll.write_json / the GitHub Contents API payload."""
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


@dataclass(frozen=True)
class Snapshot:
    """Immutable (value, sha) pair captured at one instant."""
    value: dict
    sha: str
    seq: int


class SnapshotStore:
    """One JSON document guarded by original-snapshot-sha CAS."""

    def __init__(self, value: dict):
        self._text = dumps(value)
        self._sha = git_blob_sha(self._text)
        self._lock = threading.RLock()
        self._issued: dict[str, int] = {self._sha: 0}
        self._seq = 0
        self.writes: list[dict] = []
        self.conflicts: list[dict] = []
        self.reads: list[Snapshot] = []

    def read(self) -> Snapshot:
        """Capture value AND its blob sha atomically. Never re-read at write time."""
        with self._lock:
            self._seq += 1
            snap = Snapshot(json.loads(self._text), self._sha, self._seq)
            self._issued.setdefault(snap.sha, snap.seq)
            self.reads.append(snap)
            return snap

    @property
    def value(self) -> dict:
        with self._lock:
            return json.loads(self._text)

    @property
    def sha(self) -> str:
        with self._lock:
            return self._sha

    def cas_write(self, snapshot: Snapshot, value: dict, *, kind: str = "write") -> str:
        """CAS on the ORIGINAL snapshot sha. Writes nothing when stale."""
        if not isinstance(snapshot, Snapshot):
            raise ForgedSha("cas_write requires a Snapshot returned by read()")
        with self._lock:
            if snapshot.sha not in self._issued:
                self.conflicts.append({"kind": kind, "reason": "forged_sha"})
                raise ForgedSha("sha was not issued by this store")
            if snapshot.sha != self._sha:
                self.conflicts.append({
                    "kind": kind, "reason": "stale_snapshot_sha",
                    "presented": snapshot.sha, "current": self._sha,
                })
                raise StaleSnapshot(
                    f"{kind}: provided SHA {snapshot.sha[:10]} is stale; "
                    f"current is {self._sha[:10]}"
                )
            text = dumps(value)
            self._text = text
            self._sha = git_blob_sha(text)
            self._issued.setdefault(self._sha, len(self._issued))
            self.writes.append({
                "kind": kind, "read_seq": snapshot.seq,
                "presented_sha": snapshot.sha, "new_sha": self._sha,
            })
            return self._sha

    def cas_write_current_sha(self, value: dict, *, kind: str = "wrong") -> str:
        """NEGATIVE CONTROL ONLY: re-reads the current sha at write time.

        This is the defective protocol. It deliberately accepts two writers,
        which is exactly what Muse asked us to fix; production tests must never
        use it except to prove the harness detects the defect.
        """
        with self._lock:
            text = dumps(value)
            self._text = text
            self._sha = git_blob_sha(text)
            self.writes.append({"kind": kind, "read_seq": None,
                                "presented_sha": "CURRENT", "new_sha": self._sha})
            return self._sha


def two_phase_race(store: SnapshotStore, workers: tuple[str, ...], action):
    """Force a deterministic race: all read the same snapshot, then all write.

    ``action(worker, snapshot, store)`` must call ``store.cas_write(snapshot, ...)``
    with the snapshot it was given - i.e. the ORIGINAL snapshot sha. Returns
    ``(outcomes, snapshots)`` so tests can assert every thread used the same
    original sha.
    """
    n = len(workers)
    read_barrier = threading.Barrier(n)
    write_barrier = threading.Barrier(n)
    snapshots: dict[str, Snapshot] = {}
    snap_lock = threading.Lock()

    def job(worker: str):
        read_barrier.wait()
        snapshot = store.read()
        with snap_lock:
            snapshots[worker] = snapshot
        write_barrier.wait()
        try:
            action(worker, snapshot, store)
            return "ok"
        except StaleSnapshot:
            return "conflict"

    with ThreadPoolExecutor(max_workers=n) as pool:
        outcomes = list(pool.map(job, workers))
    return outcomes, snapshots


def assert_single_winner(testcase, store: SnapshotStore, outcomes, snapshots,
                         original_sha: str, expected_winners: int = 1):
    """Shared assertions for every concurrent CAS test."""
    testcase.assertEqual(outcomes.count("ok"), expected_winners,
                         "exactly one writer may win on one original snapshot")
    testcase.assertEqual(outcomes.count("conflict"), len(outcomes) - expected_winners)
    testcase.assertEqual(len(store.writes), expected_winners)
    testcase.assertEqual(
        {s.sha for s in snapshots.values()}, {original_sha},
        "every thread must present the ORIGINAL snapshot sha, not a re-read sha",
    )
    for w in store.writes:
        testcase.assertEqual(w["presented_sha"], original_sha)
    testcase.assertEqual(len(store.conflicts), len(outcomes) - expected_winners)
