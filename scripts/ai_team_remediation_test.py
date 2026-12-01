#!/usr/bin/env python3
"""PR #6 remediation regression suite (16 cases, fully isolated).

Covers the fixes requested after the Muse review:
  * lease renewal / heartbeat, timeout takeover, unique execution identity
  * strict claim cleanup, deterministic result naming
  * self-test isolation + locked historical baseline
  * failure persistence, concurrent CAS conflict, interruption & recovery

Everything runs in TemporaryDirectory / in-memory CAS stores. No network,
no GitHub API, no real business task, no paid API, no automation changes,
no workflow changes, no deletions of repository files.

Run: python scripts/ai_team_remediation_test.py
"""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_team_poll as poll  # noqa: E402

NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
PAST = "2026-12-01T08:00:00Z"
# A LIVE, but old enough to renew, lease timestamp (1h before NOW). The v2.3
# heartbeat policy correctly refuses to renew an already-expired lease or one
# that is younger than HEARTBEAT_INTERVAL_SECONDS, so renewal tests must start
# from a fresh lease instead of the 4h-old PAST used in the v2.2 suite.
RECENT = "2026-12-01T11:00:00Z"
FUTURE = "2026-12-01T20:00:00Z"
WORKER = "workbuddy-hourly-01"
OTHER = "workbuddy-hourly-99"
PATH = "tasks/a.md"
SHA = "a" * 40


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def task_text(status: str = "待执行", extra: str = "") -> str:
    return (f"# 隔离模拟任务\n\n- 负责人：WorkBuddy\n- 状态：{status}\n\n"
            f"## 内容\n纯离线模拟，不是真实业务任务。\n{extra}")


def empty_queue(version: int = 1, items=None, claims=None) -> dict:
    return {"version": version, "generated_at": PAST,
            "items": items or [], "blocked": [], "claims": claims or [],
            "policy": {}}


def fresh_root() -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    (root / "tasks").mkdir()
    (root / "results").mkdir()
    state = root / "automation" / "state"
    state.mkdir(parents=True)
    poll.write_json(state / "baseline.json", {"files": []})
    poll.write_json(state / "processed.json", {"version": 1, "items": []})
    (state / "errors.md").write_text("# 自动化错误记录\n\n", encoding="utf-8")
    return tmp, root


class Conflict(Exception):
    """Equivalent of an HTTP 409 from create_or_update_file."""


class CasFS:
    """Minimal Contents-API model: every write must present the read blob sha."""

    def __init__(self, root: Path):
        self.root = root
        self.lock = threading.Lock()

    def read(self, rel: str) -> tuple[str, str]:
        text = (self.root / rel).read_text(encoding="utf-8")
        return text, poll.git_blob_sha(text)

    def sha(self, rel: str) -> str | None:
        path = self.root / rel
        if not path.exists():
            return None
        return poll.git_blob_sha(path.read_text(encoding="utf-8"))

    def write(self, rel: str, text: str, seen_sha: str | None) -> None:
        with self.lock:
            if self.sha(rel) != seen_sha:
                raise Conflict(f"stale sha for {rel}")
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def create(self, rel: str, text: str) -> None:
        with self.lock:
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                raise FileExistsError(rel)
            path.write_text(text, encoding="utf-8")

    def put_json(self, rel: str, value: dict) -> None:
        self.write(rel, json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                   self.sha(rel))


# ---------------------------------------------------------------------------
# 1. Lease renewal / unique execution identity
# ---------------------------------------------------------------------------

class LeaseRenewal(unittest.TestCase):
    def setUp(self):
        self.q = empty_queue(items=[{"path": PATH, "blob_sha": SHA}])

    def test_claim_with_identity_has_unique_run_id_and_expiry(self):
        # v2.3 round-3 (GPT directive item 3): EVERY independent attempt gets
        # a UNIQUE run_id. The stable execution_identity() is now scope_id.
        out = poll.claim_task_with_identity(self.q, PATH, SHA, WORKER, at=PAST)
        self.assertIsNotNone(out)
        self.assertEqual(out["version"], 2)
        claim = out["claims"][0]
        self.assertTrue(claim["run_id"].startswith("run-"))
        self.assertEqual(claim["scope_id"], poll.execution_identity(WORKER, PATH, SHA))
        self.assertEqual(claim["started_at"], PAST)
        self.assertEqual(claim["last_heartbeat_at"], PAST)
        self.assertEqual(claim["heartbeat_interval_seconds"],
                         poll.HEARTBEAT_INTERVAL_SECONDS)
        self.assertEqual(claim["max_renewals"], poll.MAX_LEASE_RENEWALS)
        self.assertEqual(claim["lease_expires_at"], poll.lease_expiry(PAST))
        self.assertEqual(claim["renew_count"], 0)
        # A second independent attempt of the SAME task must differ (stronger
        # than the old "equals stable identity" assertion).
        again = poll.claim_task_with_identity(self.q, PATH, SHA, WORKER, at=PAST)
        self.assertNotEqual(claim["run_id"], again["claims"][0]["run_id"])
        self.assertEqual(claim["scope_id"], again["claims"][0]["scope_id"])
        self.assertEqual(self.q["version"], 1, "input is never mutated")

    def test_execution_identity_is_stable_and_worker_scoped(self):
        a = poll.execution_identity(WORKER, PATH, SHA)
        self.assertEqual(a, poll.execution_identity(WORKER, PATH, SHA))
        self.assertNotEqual(a, poll.execution_identity(OTHER, PATH, SHA))
        self.assertNotEqual(a, poll.execution_identity(WORKER, PATH, "b" * 40))

    def test_heartbeat_renews_only_with_matching_run_id(self):
        claimed = poll.claim_task_with_identity(self.q, PATH, SHA, WORKER, at=RECENT)
        run_id = claimed["claims"][0]["run_id"]
        stamp = iso(NOW)
        renewed = poll.heartbeat_claim(claimed, PATH, SHA, WORKER, run_id, at=stamp)
        self.assertIsNotNone(renewed)
        self.assertEqual(renewed["version"], 3)
        self.assertEqual(renewed["claims"][0]["last_heartbeat_at"], stamp)
        self.assertEqual(renewed["claims"][0]["renew_count"], 1)
        self.assertEqual(renewed["claims"][0]["lease_expires_at"],
                         poll.lease_expiry(stamp))
        self.assertIsNone(poll.heartbeat_claim(
            claimed, PATH, SHA, WORKER, "run-forged", at=stamp))
        self.assertIsNone(poll.heartbeat_claim(
            claimed, PATH, SHA, OTHER, run_id, at=stamp))
        self.assertFalse(poll.claim_is_stale(renewed["claims"][0], now=NOW))

    def test_heartbeat_keeps_other_claims_and_blocks_premature_takeover(self):
        claimed = poll.claim_task_with_identity(self.q, PATH, SHA, WORKER, at=RECENT)
        foreign = {"path": "tasks/b.md", "blob_sha": "b" * 40,
                   "worker": OTHER, "claimed_at": iso(NOW - timedelta(minutes=1))}
        claimed["claims"].append(foreign)
        run_id = claimed["claims"][0]["run_id"]
        renewed = poll.heartbeat_claim(claimed, PATH, SHA, WORKER, run_id,
                                       at=iso(NOW))
        self.assertIsNotNone(renewed)
        self.assertEqual(renewed["claims"][1], foreign)
        self.assertEqual(poll.classify_claim(renewed, PATH, SHA, WORKER, NOW),
                         "own_fresh")
        self.assertIsNone(poll.takeover_claim_with_identity(
            renewed, PATH, SHA, OTHER, at=iso(NOW), now=NOW))

    def test_heartbeat_policy_rejects_too_soon_and_exhausted_and_timeout(self):
        claimed = poll.claim_task_with_identity(self.q, PATH, SHA, WORKER, at=RECENT)
        entry = claimed["claims"][0]
        run_id = entry["run_id"]
        # Too soon: less than HEARTBEAT_INTERVAL_SECONDS after the last beat.
        too_soon = iso(NOW - timedelta(hours=1) + timedelta(minutes=1))
        self.assertEqual(
            poll.lease_policy_decision(entry, WORKER, run_id, too_soon),
            "heartbeat_too_soon")
        self.assertIsNone(poll.heartbeat_claim(
            claimed, PATH, SHA, WORKER, run_id, at=too_soon))
        # Renewal budget exhausted -> timeout exit, never a silent renewal.
        exhausted = {**entry, "renew_count": poll.MAX_LEASE_RENEWALS}
        self.assertEqual(
            poll.lease_policy_decision(exhausted, WORKER, run_id, iso(NOW)),
            "timeout_exit")
        self.assertIsNone(poll.heartbeat_claim(
            {**claimed, "claims": [exhausted, *claimed["claims"][1:]]},
            PATH, SHA, WORKER, run_id, at=iso(NOW)))
        # Wall-clock ceiling exceeded -> timeout exit.
        overtime = iso(NOW + timedelta(seconds=poll.MAX_TASK_RUNTIME_SECONDS + 1))
        self.assertEqual(
            poll.lease_policy_decision(entry, WORKER, run_id, overtime),
            "timeout_exit")
        # Identity and ownership guards remain strict.
        self.assertEqual(
            poll.lease_policy_decision(entry, OTHER, run_id, iso(NOW)),
            "not_owner")
        self.assertEqual(
            poll.lease_policy_decision(entry, WORKER, "run-forged", iso(NOW)),
            "run_id_mismatch")
        self.assertEqual(
            poll.lease_policy_decision(entry, WORKER, run_id, iso(NOW)),
            "renew")

    def test_timeout_exit_is_terminal_and_never_a_new_attempt(self):
        claimed = poll.claim_task_with_identity(self.q, PATH, SHA, WORKER, at=RECENT)
        old_run = claimed["claims"][0]["run_id"]
        overtime = iso(NOW + timedelta(seconds=poll.MAX_TASK_RUNTIME_SECONDS + 1))
        self.assertEqual(
            poll.lease_policy_decision(claimed["claims"][0], WORKER,
                                       old_run, overtime), "timeout_exit")
        # A takeover after the timeout is a genuinely NEW attempt: it must get
        # a different run_id, while result naming stays idempotent.
        expired = {**claimed, "claims": [
            {**claimed["claims"][0], "claimed_at": PAST}]}
        # Nobody may take over its OWN claim (that is a renew, not a takeover).
        self.assertIsNone(poll.takeover_claim_with_identity(
            expired, PATH, SHA, WORKER, at=overtime, now=NOW))
        # A DIFFERENT worker may take over an expired claim, and that is a new
        # independent attempt with a brand-new run_id.
        taken = poll.takeover_claim_with_identity(
            expired, PATH, SHA, OTHER, at=overtime, now=NOW)
        self.assertIsNotNone(taken)
        self.assertNotEqual(taken["claims"][0]["run_id"], old_run)
        self.assertEqual(taken["claims"][0]["worker"], OTHER)
        self.assertEqual(taken["claims"][0]["scope_id"],
                         poll.execution_identity(OTHER, PATH, SHA))
        self.assertEqual(taken["claims"][0]["started_at"], overtime)
        # Result idempotency is keyed on the task, NOT on the transient run id.
        self.assertEqual(poll.deterministic_result_path(PATH, SHA),
                         poll.deterministic_result_path(PATH, SHA))
        self.assertNotIn(taken["claims"][0]["run_id"],
                         poll.deterministic_result_path(PATH, SHA))


# ---------------------------------------------------------------------------
# 2. Timeout takeover and strict cleanup
# ---------------------------------------------------------------------------

class TakeoverAndCleanup(unittest.TestCase):
    def test_expired_foreign_claim_takeover_gets_a_fresh_identity(self):
        q = empty_queue(claims=[{"path": PATH, "blob_sha": SHA,
                                 "worker": OTHER, "claimed_at": PAST}])
        out = poll.takeover_claim_with_identity(q, PATH, SHA, WORKER,
                                                at=iso(NOW), now=NOW)
        self.assertIsNotNone(out)
        claim = out["claims"][0]
        self.assertEqual(claim["worker"], WORKER)
        self.assertEqual(claim["taken_over_from"], OTHER)
        self.assertTrue(claim["run_id"].startswith("run-"))
        self.assertEqual(claim["scope_id"], poll.execution_identity(WORKER, PATH, SHA))
        self.assertEqual(out["version"], 2)

    def test_future_dated_claim_is_stale_not_an_immortal_lease(self):
        claim = {"path": PATH, "blob_sha": SHA, "worker": OTHER,
                 "claimed_at": FUTURE}
        self.assertTrue(poll.claim_is_stale(claim, now=NOW))
        q = empty_queue(claims=[claim])
        self.assertIsNotNone(poll.takeover_claim_with_identity(
            q, PATH, SHA, WORKER, at=iso(NOW), now=NOW))
        self.assertEqual(poll.recovery_candidates(q, WORKER, now=NOW)[0]["claim_class"],
                         "other_stale")

    def test_live_foreign_lease_is_never_a_recovery_candidate(self):
        q = empty_queue(claims=[{"path": PATH, "blob_sha": SHA,
                                 "worker": OTHER,
                                 "claimed_at": iso(NOW - timedelta(seconds=60))}])
        self.assertEqual(poll.recovery_candidates(q, WORKER, now=NOW), [])
        self.assertIsNone(poll.takeover_claim_with_identity(
            q, PATH, SHA, WORKER, at=iso(NOW), now=NOW))

    def test_cleanup_removes_only_my_claim_with_my_run_id(self):
        run_id = poll.execution_identity(WORKER, PATH, SHA)
        q = empty_queue(claims=[
            {"path": PATH, "blob_sha": SHA, "worker": WORKER,
             "claimed_at": PAST, "run_id": run_id},
            {"path": "tasks/b.md", "blob_sha": "b" * 40, "worker": OTHER,
             "claimed_at": PAST},
        ])
        out = poll.cleanup_own_claim(q, PATH, SHA, WORKER, run_id)
        self.assertEqual(len(out["claims"]), 1)
        self.assertEqual(out["claims"][0]["worker"], OTHER)
        self.assertEqual(out["version"], 2)
        self.assertIsNone(poll.cleanup_own_claim(q, PATH, SHA, OTHER, run_id))
        self.assertIsNone(poll.cleanup_own_claim(q, PATH, SHA, WORKER, "run-forged"))


# ---------------------------------------------------------------------------
# 3. Isolation and locked baseline
# ---------------------------------------------------------------------------

class IsolationAndBaseline(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = fresh_root()

    def tearDown(self):
        self.tmp.cleanup()

    def test_all_selftest_prefix_variants_are_isolated(self):
        names = ("zz-selftest-a.md", "selftest-b.md", "_selftest-c.md",
                 "zz-mock-d.md", "mock-e.md")
        for name in names:
            (self.root / "tasks" / name).write_text(task_text(), encoding="utf-8")
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["blocked"], [])
        self.assertEqual({s["reason"] for s in result["skipped"]},
                         {poll.SELFTEST_REASON})

    def test_mock_task_reset_to_pending_with_opt_in_stays_out_of_queue(self):
        rel = "tasks/zz-selftest-reset.md"
        (self.root / rel).write_text(
            task_text("待办", extra="自动执行: 允许\n"), encoding="utf-8")
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual([s["reason"] for s in result["skipped"]],
                         [poll.SELFTEST_REASON])
        self.assertEqual(poll.run(self.root, dry_run=False, expect_revision=None), 0)
        # An unchanged (empty) payload is intentionally NOT written: no empty
        # commit every 10 minutes. "No items" is the invariant, not "file exists".
        queue = poll.load_json(self.root / "automation/state/queue.json", {})
        self.assertEqual(queue.get("items", []), [])
        self.assertEqual(queue.get("blocked", []), [])

    def test_locked_baseline_helper_blocks_even_with_opt_in(self):
        rel = "tasks/legacy.md"
        (self.root / rel).write_text(
            task_text("待执行", extra="自动执行: 允许\n"), encoding="utf-8")
        baseline = {"files": [{"path": rel, "blob_sha": "any",
                               "never_queue": True}]}
        poll.write_json(self.root / "automation/state/baseline.json", baseline)
        self.assertEqual(poll.locked_baseline_paths(baseline), {rel})
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual([s["reason"] for s in result["skipped"]],
                         ["historical_baseline_locked"])


# ---------------------------------------------------------------------------
# 4. Deterministic, idempotent results
# ---------------------------------------------------------------------------

class IdempotentResults(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = fresh_root()

    def tearDown(self):
        self.tmp.cleanup()

    def test_deterministic_result_path_is_stable_and_sha_scoped(self):
        first = poll.deterministic_result_path(PATH, SHA)
        self.assertEqual(first, f"results/a-{SHA[:12]}.md")
        self.assertEqual(first, poll.deterministic_result_path(PATH, SHA))
        self.assertNotEqual(first, poll.deterministic_result_path(PATH, "b" * 40))

    def test_find_prior_result_prevents_a_second_result_file(self):
        self.assertIsNone(poll.find_prior_result(self.root, PATH, SHA))
        rel = poll.deterministic_result_path(PATH, SHA)
        (self.root / rel).write_text(f"task={PATH}\nblob_sha={SHA}\n",
                                     encoding="utf-8")
        self.assertEqual(poll.find_prior_result(self.root, PATH, SHA), rel)
        self.assertEqual(poll.gate_decision(
            {"path": PATH, "blob_sha": SHA, "source": "queue_item"},
            task_text(), self.root), "recovered_after_result")


# ---------------------------------------------------------------------------
# 5. Isolated failure persistence / concurrency / interruption recovery
# ---------------------------------------------------------------------------

class IsolatedRuntimeReplay(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = fresh_root()
        self.fs = CasFS(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_failure_persistence_is_append_only_and_trips_the_breaker(self):
        state = self.root / "automation" / "state"
        for i in range(3):
            health = poll.record_failure(self.root, f"simulated failure {i}")
        errors = (state / "errors.md").read_text(encoding="utf-8")
        self.assertEqual(len([l for l in errors.splitlines()
                              if l.startswith("- ")]), 3)
        self.assertEqual(health["consecutive_failures"], 3)
        self.assertTrue(health["paused"])
        self.assertIn("paused_at", health)
        self.assertTrue((state / "baseline.json").exists())
        self.assertTrue((state / "processed.json").exists())

    def test_concurrent_claims_have_exactly_one_winner(self):
        """FIXED (Muse round-2 / GPT round-3 item 1): original-snapshot CAS.

        The old harness read the file INSIDE the racer after a single barrier,
        so a thread could read the winner's already-committed bytes and present
        that new sha (both succeed). Now both threads capture an immutable
        (value, sha) snapshot at the read barrier and present THAT sha.
        """
        from cas_harness import (  # local import keeps this module standalone
            SnapshotStore, StaleSnapshot, assert_single_winner, two_phase_race,
        )

        start = empty_queue(items=[{"path": PATH, "blob_sha": SHA}])
        store = SnapshotStore(start)
        original_sha = store.sha

        def action(worker, snapshot, s):
            claimed = poll.claim_task_with_identity(
                snapshot.value, PATH, SHA, worker, at=PAST)
            if claimed is None:
                raise StaleSnapshot("claim already held by the other worker")
            s.cas_write(snapshot, claimed, kind=f"claim:{worker}")

        outcomes, snapshots = two_phase_race(store, ("w1", "w2"), action)
        assert_single_winner(self, store, outcomes, snapshots, original_sha)
        self.assertEqual(store.value["version"], 2)
        self.assertEqual(len(store.value["claims"]), 1)
        self.assertEqual(store.value["items"], start["items"])

    def test_interruption_recovery_produces_exactly_one_result(self):
        """Crash AFTER the 进行中 write: resume, one result, clean claim."""
        task_rel, queue_rel = PATH, "automation/state/queue.json"
        original = task_text("待执行")
        self.fs.create(task_rel, original)
        sha0 = poll.git_blob_sha(original)
        self.fs.create(queue_rel, json.dumps(empty_queue(
            items=[{"path": PATH, "blob_sha": sha0}]), ensure_ascii=False, indent=2) + "\n")

        # 1) consumer claims with a unique run id (CAS)
        text, seen = self.fs.read(queue_rel)
        claimed = poll.claim_task_with_identity(json.loads(text), PATH, sha0,
                                                WORKER, at=PAST)
        self.fs.write(queue_rel, json.dumps(claimed, ensure_ascii=False, indent=2) + "\n", seen)
        run_id = claimed["claims"][0]["run_id"]

        # 2) status -> 进行中 (blob sha changes), then simulated crash
        in_progress = poll.set_status(original, "进行中")
        self.fs.write(task_rel, in_progress, self.fs.sha(task_rel))
        self.assertNotEqual(poll.git_blob_sha(in_progress), sha0)

        # 3) producer tick preserves the residual claim; 进行中 is never re-queued
        text, seen = self.fs.read(queue_rel)
        merged = poll.preserve_claims(json.loads(text), {"items": [], "blocked": [],
                                                         "skipped": []})
        self.fs.write(queue_rel, json.dumps(merged, ensure_ascii=False, indent=2) + "\n", seen)
        self.assertEqual(merged["items"], [])
        self.assertEqual(len(merged["claims"]), 1)

        # 4) recovery candidate + corrected gate order
        candidates = poll.build_candidates(merged, WORKER, now=NOW)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["source"], "residual_claim")
        self.assertEqual(poll.gate_decision(candidates[0], in_progress, self.root),
                         "resume_in_progress")

        # 5) write the deterministic result exactly once (idempotent on retry)
        result_rel = poll.deterministic_result_path(PATH, sha0)
        self.fs.create(result_rel,
                       f"task={PATH}\nblob_sha={sha0}\nworker={WORKER}\n")
        self.assertEqual(poll.find_prior_result(self.root, PATH, sha0), result_rel)
        self.assertEqual(poll.gate_decision(candidates[0], in_progress, self.root),
                         "recovered_after_result")

        # 6) terminal status, ledger, strict claim cleanup
        reviewed = poll.set_status(in_progress, "待审核")
        self.fs.write(task_rel, reviewed, self.fs.sha(task_rel))
        ledger_rel = "automation/state/processed.json"
        ledger = json.loads(self.fs.read(ledger_rel)[0])
        ledger["items"].append({"path": PATH, "blob_sha": sha0,
                                "executed_at": iso(NOW), "worker": WORKER,
                                "result": result_rel, "status": "executed"})
        ledger["version"] = ledger.get("version", 1) + 1
        self.fs.put_json(ledger_rel, ledger)
        text, seen = self.fs.read(queue_rel)
        cleaned = poll.cleanup_own_claim(json.loads(text), PATH, sha0, WORKER, run_id)
        self.fs.write(queue_rel, json.dumps(cleaned, ensure_ascii=False, indent=2) + "\n", seen)

        # 7) invariants
        self.assertEqual(len(list((self.root / "results").glob("*.md"))), 1)
        self.assertEqual(json.loads(self.fs.read(queue_rel)[0])["claims"], [])
        self.assertEqual(poll.read_field(reviewed, poll.STATUS_FIELDS), "待审核")
        self.assertTrue(poll.ledger_blocks(
            json.loads(self.fs.read(ledger_rel)[0]), PATH, sha0))
        self.assertNotEqual(reviewed, "已完成")


if __name__ == "__main__":
    unittest.main(verbosity=2)
