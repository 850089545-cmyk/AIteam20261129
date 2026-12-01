#!/usr/bin/env python3
"""PR #6 round-3 regression suite (Muse round-2 / GPT round-3 directive).

Fully isolated, pure offline: temp dirs, in-memory CAS stores and local text
fixtures. No network, no GitHub API writes, no real business task, no paid
API, no Secrets, no workflow / CONFIG / automation changes, no deletions.

Covers the six directive items:
  1. concurrency harness MUST CAS on the ORIGINAL snapshot sha (with a negative
     control proving the old "current sha" protocol was defective)
  2. recovered_after_failed closeout: result confirmation, ledger update,
     claim cleanup, re-execution guard
  3. heartbeat interval / renewal cap / timeout exit + UNIQUE per-attempt
     run_id with idempotent (task-scoped) result naming
  4. complete standalone v2.3 prompt + CONFIG draft, both NOT deployed
  5. Muse round-1 P1-P7 + round-2 report archive + evidence map
  6. C1-C5 acceptance evidence (see ROUND3_REMEDIATION_REPORT.md)

Run: python scripts/ai_team_round3_test.py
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
import ai_team_poll as poll            # noqa: E402 (single source of truth)
import claim_lease_v22 as v22          # noqa: E402 (compatibility shim)
from cas_harness import (              # noqa: E402
    ForgedSha, SnapshotStore, StaleSnapshot, assert_single_winner,
    dumps, two_phase_race,
)

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
WORKER = "workbuddy-hourly-01"
OTHER = "workbuddy-hourly-99"
PATH = "tasks/a.md"
SHA = "a" * 40
QUEUE_REL = "automation/state/queue.json"
LEDGER_REL = "automation/state/processed.json"


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def queue(items=None, claims=None, version=3) -> dict:
    return {"version": version, "generated_at": "2026-12-01T08:00:00Z",
            "items": items if items is not None else
            [{"path": PATH, "blob_sha": SHA}],
            "blocked": [], "claims": claims or [], "policy": {}}


def fresh_root():
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    (root / "tasks").mkdir()
    (root / "results").mkdir()
    (root / "automation" / "state").mkdir(parents=True)
    return tmp, root


# ---------------------------------------------------------------------------
# 1. ORIGINAL-SNAPSHOT-SHA CAS (directive item 1)
# ---------------------------------------------------------------------------
class OriginalSnapshotCAS(unittest.TestCase):
    """Every concurrent write must present the sha it READ, not the current sha."""

    def test_two_consumers_same_snapshot_exactly_one_wins(self):
        start = queue()
        store = SnapshotStore(start)
        original_sha = store.sha

        def action(worker, snapshot, s):
            claimed = poll.claim_task_with_identity(
                snapshot.value, PATH, SHA, worker, at="2026-12-01T11:00:00Z")
            if claimed is None:
                raise StaleSnapshot("claim already held")
            s.cas_write(snapshot, claimed, kind=f"claim:{worker}")

        outcomes, snaps = two_phase_race(store, ("w1", "w2"), action)
        assert_single_winner(self, store, outcomes, snaps, original_sha)
        self.assertEqual(store.value["version"], start["version"] + 1)
        self.assertEqual(len(store.value["claims"]), 1)
        self.assertEqual(store.value["items"], start["items"], "items untouched (I1)")
        self.assertEqual(store.value["blocked"], start["blocked"])

    def test_three_consumers_same_snapshot_exactly_one_wins(self):
        start = queue()
        store = SnapshotStore(start)
        original_sha = store.sha

        def action(worker, snapshot, s):
            claimed = poll.claim_task_with_identity(
                snapshot.value, PATH, SHA, worker, at="2026-12-01T11:00:00Z")
            if claimed is None:
                raise StaleSnapshot("claim already held")
            s.cas_write(snapshot, claimed, kind=f"claim:{worker}")

        outcomes, snaps = two_phase_race(store, ("w1", "w2", "w3"), action)
        assert_single_winner(self, store, outcomes, snaps, original_sha)
        self.assertEqual(store.value["version"], 4)
        self.assertEqual(len(store.conflicts), 2)

    def test_negative_control_current_sha_protocol_is_defective(self):
        """Prove the harness catches Muse's finding: re-reading the current sha
        at write time lets BOTH writers succeed - the exact defect that was
        fixed. This test is the guard against regressing the harness."""
        store = SnapshotStore(queue())
        # BOTH threads build their write from the SAME original snapshot, but
        # use the defective "write with current sha" protocol. A correct CAS
        # would reject the second writer; the defective one lets both through.
        original = store.read()
        barrier = threading.Barrier(2)
        outcomes = []

        def wrong_consumer(worker):
            barrier.wait()
            claimed = poll.claim_task_with_identity(
                original.value, PATH, SHA, worker, at="2026-12-01T11:00:00Z")
            try:
                # WRONG: no sha is presented at all - the store just overwrites.
                store.cas_write_current_sha(claimed, kind=f"wrong:{worker}")
                outcomes.append("ok")
            except StaleSnapshot:
                outcomes.append("conflict")

        threads = [threading.Thread(target=wrong_consumer, args=(w,))
                   for w in ("w1", "w2")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(outcomes), ["ok", "ok"],
                         "negative control must expose the defect: 2 winners")
        self.assertEqual(len(store.value["claims"]), 1)
        self.assertEqual(store.value["version"], 4)
        self.assertEqual(len(store.writes), 2, "no 409 was raised - the defect")
        self.assertEqual(store.conflicts, [])

    def test_forged_or_re_read_sha_is_rejected(self):
        store = SnapshotStore(queue())
        snap = store.read()
        with self.assertRaises(ForgedSha):
            store.cas_write("not-a-snapshot", queue(), kind="forged")
        forged = type(snap)(snap.value, "0" * 40, snap.seq)
        with self.assertRaises(ForgedSha):
            store.cas_write(forged, queue(), kind="forged_sha")
        # A snapshot from an earlier generation is stale after one winner.
        old = store.read()
        self.assertIsNotNone(store.cas_write(
            old, {**old.value, "version": old.value["version"] + 1}, kind="first"))
        with self.assertRaises(StaleSnapshot):
            store.cas_write(old, {**old.value, "version": 99}, kind="second")
        self.assertEqual(store.value["version"], 4, "stale write wrote nothing")

    def test_cas_is_stable_across_100_in_process_replays(self):
        """Repeated in-process proof that original-snapshot CAS is deterministic."""
        for i in range(100):
            start = queue(version=i)
            store = SnapshotStore(start)
            original = store.sha

            def action(worker, snapshot, s):
                claimed = poll.claim_task_with_identity(
                    snapshot.value, PATH, SHA, worker, at="2026-12-01T11:00:00Z")
                if claimed is None:
                    raise StaleSnapshot("held")
                s.cas_write(snapshot, claimed, kind=worker)

            outcomes, snaps = two_phase_race(store, ("w1", "w2"), action)
            self.assertEqual(outcomes.count("ok"), 1, f"replay {i}")
            self.assertEqual({s.sha for s in snaps.values()}, {original},
                             f"replay {i} used a non-original sha")

    def test_shipped_producer_concurrency_suite_uses_read_write_barriers(self):
        """Static contract: the 45-case suite must keep its two-phase barriers."""
        text = (ROOT / "scripts" / "ai_team_poll_test.py").read_text(encoding="utf-8")
        self.assertIn("read_barrier = threading.Barrier", text)
        self.assertIn("write_barrier = threading.Barrier", text)
        self.assertIn("self.repo.snapshot()", text)
        self.assertIn("consumer_claim(", text)


# ---------------------------------------------------------------------------
# 2. recovered_after_failed closeout (directive item 2)
# ---------------------------------------------------------------------------
class RecoveredAfterFailedCloseout(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = fresh_root()

    def tearDown(self):
        self.tmp.cleanup()

    def seed(self, *, with_claim=True, with_result=False, ledger="missing",
             status="失败（boundary_blocked）"):
        task = (f"# 隔离模拟任务\n\n- 负责人：WorkBuddy\n- 状态：{status}\n\n"
                f"## 内容\n纯离线模拟，不是真实业务任务。\n")
        txt, sha = None, None
        (self.root / PATH).write_text(task, encoding="utf-8")
        run_id = poll.new_run_id(WORKER, PATH, SHA)
        claims = ([{"path": PATH, "blob_sha": SHA, "worker": WORKER,
                    "claimed_at": "2026-12-01T08:00:00Z",
                    "run_id": run_id}] if with_claim else [])
        q = queue(items=[], claims=claims, version=7)
        (self.root / QUEUE_REL).write_text(
            dumps(q), encoding="utf-8")
        if ledger == "missing":
            p = {"version": 1, "items": []}
        elif ledger == "already_failed":
            p = {"version": 2, "items": [{"path": PATH, "blob_sha": SHA,
                                          "status": "failed",
                                          "reason": "boundary_blocked"}]}
        else:
            p = {"version": 2, "items": [{"path": PATH, "blob_sha": SHA,
                                          "status": "executed"}]}
        (self.root / LEDGER_REL).write_text(dumps(p), encoding="utf-8")
        result_rel = poll.deterministic_result_path(PATH, SHA)
        if with_result:
            (self.root / result_rel).write_text(
                f"task={PATH}\nblob_sha={SHA}\n", encoding="utf-8")
        return q, p, run_id, task, result_rel

    def test_four_closeout_requirements_are_all_covered(self):
        q, p, run_id, task, result_rel = self.seed()
        plan = poll.recovered_failed_closeout_plan(
            self.root, q, p, PATH, SHA, WORKER, run_id=run_id,
            at="2026-12-01T12:00:00Z", task_text=task)
        self.assertEqual(plan["decision"], "recovered_after_failed")
        # (1) result confirmation - no creation, no deletion
        self.assertFalse(plan["result_confirmation"]["create_result"])
        self.assertFalse(plan["result_confirmation"]["delete_result"])
        self.assertIsNone(plan["result_confirmation"]["prior_result"])
        # (2) ledger update - explicit failed marker, version + 1 exactly once
        self.assertEqual(plan["ledger"]["action"], "append_failed_marker")
        self.assertTrue(plan["ledger"]["changed"])
        self.assertEqual(plan["ledger"]["status"], "failed")
        self.assertEqual(len(plan["ledger"]["value"]["items"]), 1)
        # (3) claim cleanup - exactly one, own claim only
        self.assertEqual(plan["claim_cleanup"]["removed"], 1)
        self.assertEqual(plan["claim_cleanup"]["value"]["claims"], [])
        self.assertEqual(plan["claim_cleanup"]["value"]["items"], q["items"])
        # (4) re-execution guard
        self.assertTrue(plan["reexecution_blocked"])
        self.assertNotEqual(plan["gate_after"], "execute")
        self.assertEqual(plan["gate_after"], "recovered_after_failed")
        self.assertEqual(plan["task_terminal"], "待审核")
        self.assertTrue(plan["never_mark_completed"])
        # status stays a failed terminal value
        self.assertEqual(plan["status"]["action"], "keep_failed_terminal")
        # (5) errors.md audit line - append-only, NOT counted toward the breaker
        self.assertTrue(plan["errors"]["append"])
        self.assertIn("reason=recovered_after_failed_closed",
                      plan["errors"]["line"])
        self.assertFalse(plan["errors"]["counts_toward_breaker"])
        # ordered writes: ledger, queue, errors (no result write at all)
        self.assertEqual([w["path"] for w in plan["writes"]],
                         [LEDGER_REL, QUEUE_REL, "errors.md"])
        self.assertTrue(next(w for w in plan["writes"]
                             if w["path"] == "errors.md")["append_only"])

    def test_closeout_is_idempotent_and_never_duplicates_ledger_entry(self):
        q, p, run_id, task, _ = self.seed(ledger="already_failed")
        plan = poll.recovered_failed_closeout_plan(
            self.root, q, p, PATH, SHA, WORKER, run_id=run_id, task_text=task)
        self.assertEqual(plan["ledger"]["action"], "already_recorded_failed")
        self.assertFalse(plan["ledger"]["changed"])
        self.assertEqual(len(plan["ledger"]["value"]["items"]), 1)
        self.assertEqual(plan["ledger"]["value"]["version"], 2)
        self.assertEqual([w["path"] for w in plan["writes"]],
                         [QUEUE_REL, "errors.md"])

    def test_closeout_audit_line_is_never_appended_twice(self):
        q, p, run_id, task, _ = self.seed()
        plan = poll.recovered_failed_closeout_plan(
            self.root, q, p, PATH, SHA, WORKER, run_id=run_id,
            at="2026-12-01T12:00:00Z", task_text=task)
        again = poll.recovered_failed_closeout_plan(
            self.root, plan["claim_cleanup"]["value"], plan["ledger"]["value"],
            PATH, SHA, WORKER, run_id=run_id, at="2026-12-01T12:00:00Z",
            task_text=task, errors_text=plan["errors"]["content"])
        self.assertFalse(again["errors"]["append"])
        self.assertEqual(again["errors"]["content"],
                         plan["errors"]["content"])
        self.assertNotIn("errors.md", [w["path"] for w in again["writes"]])

    def test_existing_success_ledger_is_never_overwritten_with_failure(self):
        q, p, run_id, task, _ = self.seed(ledger="executed")
        plan = poll.recovered_failed_closeout_plan(
            self.root, q, p, PATH, SHA, WORKER, run_id=run_id, task_text=task)
        self.assertEqual(plan["ledger"]["status"], "executed")
        self.assertFalse(plan["ledger"]["changed"])
        self.assertTrue(plan["reexecution_blocked"])

    def test_prior_result_is_confirmed_not_duplicated(self):
        q, p, run_id, task, result_rel = self.seed(with_result=True)
        plan = poll.recovered_failed_closeout_plan(
            self.root, q, p, PATH, SHA, WORKER, run_id=run_id, task_text=task)
        self.assertEqual(plan["result_confirmation"]["prior_result"], result_rel)
        self.assertFalse(plan["result_confirmation"]["create_result"])
        self.assertFalse(any(w["path"].startswith("results/")
                             for w in plan["writes"]))
        self.assertEqual(len(list((self.root / "results").glob("*.md"))), 1)

    def test_closeout_applies_with_original_snapshot_sha_cas(self):
        q, p, run_id, task, _ = self.seed()
        plan = poll.recovered_failed_closeout_plan(
            self.root, q, p, PATH, SHA, WORKER, run_id=run_id, task_text=task)
        q_store = SnapshotStore(q)
        p_store = SnapshotStore(p)
        # errors.md is an append-only TEXT file, not a JSON document.
        e_store = {"text": "", "sha": poll.git_blob_sha("")}
        original_q, original_p = q_store.sha, p_store.sha
        original_e = e_store["sha"]
        presented = []

        def reader(rel):
            if rel == "errors.md":
                return e_store["text"], e_store["sha"]
            store = q_store if rel == QUEUE_REL else p_store
            snap = store.read()
            return dumps(snap.value), snap.sha

        def writer(rel, content, seen_sha):
            presented.append((rel, seen_sha))
            if rel == "errors.md":
                if seen_sha != e_store["sha"]:
                    raise StaleSnapshot("errors.md CAS conflict")
                e_store["text"] = content
                e_store["sha"] = poll.git_blob_sha(content)
                return e_store["sha"]
            store = q_store if rel == QUEUE_REL else p_store
            snap = next(s for s in store.reads if s.sha == seen_sha)
            return store.cas_write(snap, json.loads(content), kind="closeout")

        evidence = poll.apply_recovered_failed_closeout(plan, reader, writer)
        self.assertEqual(len(evidence), 3)
        self.assertEqual({sha for _, sha in presented},
                         {original_q, original_p, original_e})
        self.assertIn("recovered_after_failed_closed", e_store["text"])
        self.assertEqual(p_store.value["items"][0]["status"], "failed")
        self.assertEqual(q_store.value["claims"], [])
        self.assertTrue(poll.ledger_blocks(p_store.value, PATH, SHA))
        self.assertEqual(
            poll.gate_decision({"path": PATH, "blob_sha": SHA,
                                "source": "residual_claim"}, task,
                               self.root, p_store.value),
            "recovered_after_failed")
        self.assertEqual(len(list((self.root / "results").glob("*.md"))), 0)

    def test_other_workers_claim_is_never_removed(self):
        q, p, run_id, task, _ = self.seed()
        foreign = {"path": "tasks/b.md", "blob_sha": "b" * 40,
                   "worker": OTHER, "claimed_at": "2026-12-01T08:00:00Z"}
        q["claims"].append(foreign)
        plan = poll.recovered_failed_closeout_plan(
            self.root, q, p, PATH, SHA, WORKER, run_id=run_id, task_text=task)
        self.assertEqual(plan["claim_cleanup"]["value"]["claims"], [foreign])
        self.assertEqual(plan["claim_cleanup"]["removed"], 1)

    def test_status_is_forced_to_failed_when_not_terminal(self):
        q, p, run_id, _, _ = self.seed(status="待办")
        task = (self.root / PATH).read_text(encoding="utf-8")
        plan = poll.recovered_failed_closeout_plan(
            self.root, q, p, PATH, SHA, WORKER, run_id=run_id, task_text=task)
        self.assertEqual(plan["status"]["action"], "set_failed_terminal")
        self.assertIn("失败（boundary_blocked）", plan["status"]["text"])
        self.assertEqual(plan["writes"][0]["path"], PATH)


# ---------------------------------------------------------------------------
# 3. Lease policy + unique run_id + idempotent results (directive item 3)
# ---------------------------------------------------------------------------
class LeasePolicyAndIdentity(unittest.TestCase):
    def test_every_independent_attempt_has_a_unique_run_id(self):
        q = queue()
        ids = [poll.claim_task_with_identity(q, PATH, SHA, WORKER,
                                             at="2026-12-01T11:00:00Z")
               ["claims"][0]["run_id"] for _ in range(50)]
        self.assertEqual(len(set(ids)), 50)
        self.assertTrue(all(i.startswith("run-") for i in ids))

    def test_scope_id_is_stable_while_run_id_is_unique(self):
        q = queue()
        a = poll.claim_task_with_identity(q, PATH, SHA, WORKER)["claims"][0]
        b = poll.claim_task_with_identity(q, PATH, SHA, WORKER)["claims"][0]
        self.assertEqual(a["scope_id"], b["scope_id"])
        self.assertEqual(a["scope_id"], poll.execution_identity(WORKER, PATH, SHA))
        self.assertNotEqual(a["run_id"], b["run_id"])

    def test_result_idempotency_is_task_scoped_not_run_scoped(self):
        q = queue()
        paths = set()
        for _ in range(20):
            claim = poll.claim_task_with_identity(q, PATH, SHA, WORKER)["claims"][0]
            paths.add(poll.deterministic_result_path(PATH, SHA))
            self.assertNotIn(claim["run_id"],
                             poll.deterministic_result_path(PATH, SHA))
        self.assertEqual(len(paths), 1)

    def test_takeover_is_a_new_attempt_with_fresh_identity(self):
        q = queue(items=[], claims=[{"path": PATH, "blob_sha": SHA,
                                     "worker": OTHER,
                                     "claimed_at": "2026-12-01T08:00:00Z",
                                     "run_id": "run-old"}])
        out = poll.takeover_claim_with_identity(q, PATH, SHA, WORKER,
                                                at="2026-12-01T12:00:00Z", now=NOW)
        self.assertNotEqual(out["claims"][0]["run_id"], "run-old")
        self.assertEqual(out["claims"][0]["taken_over_from"], OTHER)
        self.assertEqual(out["claims"][0]["renew_count"], 0)
        self.assertEqual(out["claims"][0]["lease_expires_at"],
                         poll.lease_expiry("2026-12-01T12:00:00Z"))

    def test_heartbeat_interval_is_enforced(self):
        q = queue()
        claimed = poll.claim_task_with_identity(q, PATH, SHA, WORKER,
                                                at="2026-12-01T11:00:00Z")
        run_id = claimed["claims"][0]["run_id"]
        early = "2026-12-01T11:01:00Z"  # 1 min < 600s interval
        self.assertFalse(poll.heartbeat_due(claimed["claims"][0], early))
        self.assertIsNone(poll.heartbeat_claim(
            claimed, PATH, SHA, WORKER, run_id, at=early))
        due = "2026-12-01T11:10:00Z"
        self.assertTrue(poll.heartbeat_due(claimed["claims"][0], due))
        self.assertIsNotNone(poll.heartbeat_claim(
            claimed, PATH, SHA, WORKER, run_id, at=due))

    def test_renewal_cap_causes_timeout_exit_not_infinite_lease(self):
        q = queue()
        claimed = poll.claim_task_with_identity(q, PATH, SHA, WORKER,
                                                at="2026-12-01T11:00:00Z")
        capped = {**claimed, "claims": [
            {**claimed["claims"][0], "renew_count": poll.MAX_LEASE_RENEWALS}]}
        self.assertTrue(poll.renewal_budget_exhausted(capped["claims"][0]))
        self.assertEqual(poll.lease_policy_decision(
            capped["claims"][0], WORKER, capped["claims"][0]["run_id"],
            "2026-12-01T12:00:00Z"), "timeout_exit")
        self.assertIsNone(poll.heartbeat_claim(
            capped, PATH, SHA, WORKER, capped["claims"][0]["run_id"],
            at="2026-12-01T12:00:00Z"))

    def test_runtime_ceiling_causes_timeout_exit(self):
        q = queue()
        claimed = poll.claim_task_with_identity(q, PATH, SHA, WORKER,
                                                at="2026-12-01T11:00:00Z")
        beyond = iso(NOW + timedelta(seconds=poll.MAX_TASK_RUNTIME_SECONDS + 1))
        self.assertTrue(poll.runtime_exceeded(claimed["claims"][0], beyond))
        self.assertEqual(poll.lease_policy_decision(
            claimed["claims"][0], WORKER, claimed["claims"][0]["run_id"],
            beyond), "timeout_exit")

    def test_heartbeat_chain_stays_within_budget_then_exits(self):
        q = queue()
        claimed = poll.claim_task_with_identity(q, PATH, SHA, WORKER,
                                                at="2026-12-01T09:00:00Z")
        run_id = claimed["claims"][0]["run_id"]
        for i in range(poll.MAX_LEASE_RENEWALS):
            at = iso(datetime(2026, 12, 1, 9, 10, 0, tzinfo=timezone.utc)
                     + timedelta(minutes=10 * i))
            nxt = poll.heartbeat_claim(claimed, PATH, SHA, WORKER, run_id, at=at)
            self.assertIsNotNone(nxt, f"renewal {i}")
            claimed = nxt
        self.assertEqual(claimed["claims"][0]["renew_count"],
                         poll.MAX_LEASE_RENEWALS)
        at = iso(datetime(2026, 12, 1, 9, 10, 0, tzinfo=timezone.utc)
                 + timedelta(minutes=10 * poll.MAX_LEASE_RENEWALS))
        self.assertIsNone(poll.heartbeat_claim(
            claimed, PATH, SHA, WORKER, run_id, at=at))
        self.assertEqual(poll.lease_policy_decision(
            claimed["claims"][0], WORKER, run_id, at), "timeout_exit")

    def test_constants_are_consistent(self):
        self.assertLess(poll.HEARTBEAT_INTERVAL_SECONDS, poll.CLAIM_TTL_SECONDS)
        self.assertGreater(poll.MAX_LEASE_RENEWALS, 0)
        self.assertGreater(poll.MAX_TASK_RUNTIME_SECONDS, poll.CLAIM_TTL_SECONDS)
        self.assertEqual(poll.TIMEOUT_REASON, "lease_timeout_exit")

    def test_worker_id_overlap_is_detected_and_blocks_second_instance(self):
        """Official C3 item 3: one live instance of workbuddy-hourly-01."""
        first = {"path": PATH, "blob_sha": SHA, "worker": WORKER,
                 "claimed_at": "2026-12-01T11:30:00Z", "run_id": "run-first"}
        q = queue(items=[], claims=[first])
        # Re-attaching to OUR OWN current attempt is recovery, not an overlap.
        self.assertEqual(poll.overlapping_run_detected(
            q, WORKER, "run-first", now=NOW), [])
        self.assertEqual(poll.worker_overlap_decision(
            q, WORKER, "run-first", now=NOW), "none")
        # A second live instance necessarily has a DIFFERENT run_id.
        second = {**first, "path": "tasks/b.md", "blob_sha": "b" * 40,
                  "run_id": "run-second"}
        q2 = queue(items=[], claims=[first, second])
        self.assertEqual(len(poll.overlapping_run_detected(
            q2, WORKER, "run-first", now=NOW)), 1)
        self.assertEqual(poll.worker_overlap_decision(
            q2, WORKER, "run-first", now=NOW), poll.OVERLAP_REASON)

    def test_overlap_check_ignores_stale_and_foreign_claims(self):
        stale = {"path": PATH, "blob_sha": SHA, "worker": WORKER,
                 "claimed_at": "2026-12-01T08:00:00Z", "run_id": "run-old"}
        foreign = {"path": "tasks/b.md", "blob_sha": "b" * 40,
                   "worker": OTHER, "claimed_at": "2026-12-01T11:30:00Z",
                   "run_id": "run-other"}
        q = queue(items=[], claims=[stale, foreign])
        self.assertEqual(poll.overlapping_run_detected(
            q, WORKER, None, now=NOW), [])
        self.assertEqual(poll.worker_overlap_decision(
            q, WORKER, None, now=NOW), "none")

    def test_overlap_precheck_is_read_only_zero_writes(self):
        claimed = poll.claim_task_with_identity(
            queue(), PATH, SHA, WORKER, at="2026-12-01T11:30:00Z")
        before = json.dumps(claimed, sort_keys=True)
        second_run_id = poll.new_run_id(WORKER, PATH, SHA)
        self.assertEqual(poll.worker_overlap_decision(
            claimed, WORKER, second_run_id, now=NOW), poll.OVERLAP_REASON)
        self.assertEqual(json.dumps(claimed, sort_keys=True), before,
                         "overlap precheck must not write anything")

    def test_shim_still_reexports_the_single_implementation(self):
        for name in ("new_run_id", "heartbeat_due", "renewal_budget_exhausted",
                     "runtime_exceeded", "lease_policy_decision",
                     "recovered_failed_closeout_plan",
                     "overlapping_run_detected", "worker_overlap_decision"):
            self.assertIs(getattr(poll, name), getattr(v22, name),
                          f"{name} must be the SAME object in both modules")


# ---------------------------------------------------------------------------
# 4. Complete standalone v2.3 prompt + CONFIG draft (directive item 4)
# ---------------------------------------------------------------------------
class StandaloneV23Documents(unittest.TestCase):
    def test_full_prompt_is_self_contained_and_not_deployed(self):
        text = (ROOT / "automation" / "AUTOMATION_PROMPT_V23_FULL.md").read_text(
            encoding="utf-8")
        for token in (
            "v2.3", "未部署", "不部署", "TARGET_BRANCH", "WORKER_ID", "MAX_TASKS",
            "I1", "I10", "第 0 步", "第 7 步", "原始快照", "CAS",
            "recovered_after_failed", "result_confirmation", "reexecution_blocked",
            "heartbeat", "HEARTBEAT_INTERVAL_SECONDS", "MAX_LEASE_RENEWALS",
            "MAX_TASK_RUNTIME_SECONDS", "run_id", "scope_id", "待审核",
            "已完成", "零写入", "摘要模板", "方案 A 消费者 v2.3",
        ):
            self.assertIn(token, text, f"full prompt missing {token!r}")
        self.assertLess(text.index("resume_in_progress"), text.index("content_changed"))
        self.assertGreater(len(text), 8000, "a standalone prompt cannot be a delta")

    def test_config_is_v23_on_test_branch_and_draft_is_historical(self):
        draft = (ROOT / "automation" / "CONFIG_V23_DRAFT.md").read_text(
            encoding="utf-8")
        for token in ("草案", "未部署", "不切换生产", "AUTOMATION_PROMPT_V23_FULL.md",
                      "HEARTBEAT_INTERVAL_SECONDS", "recovered_after_failed",
                      "原始快照", "run_id"):
            self.assertIn(token, draft, f"config draft missing {token!r}")
        config = (ROOT / "automation" / "CONFIG.md").read_text(encoding="utf-8")
        # C4 was authorised on the TEST BRANCH only; main has no CONFIG.md at
        # all and the deployed automation is still PAUSED / v2.
        for token in ("v2.3", "未部署", "PAUSED", "main", "14400",
                      "AUTOMATION_PROMPT_V23_FULL.md"):
            self.assertIn(token, config, f"CONFIG.md missing {token!r}")
        self.assertNotIn("当前执行 v2，v2.2 未部署", config)
        self.assertNotIn("当前执行 v2.3", config)
        self.assertNotIn("18000", config)

    def test_c5_wiring_is_limited_to_the_verify_step(self):
        wf = (ROOT / ".github" / "workflows" / "ai-team-poll.yml").read_text(
            encoding="utf-8")
        self.assertIn("python-version: '3.11'", wf)
        self.assertIn("python scripts/run_all_tests.py", wf)
        self.assertNotIn("python scripts/ai_team_poll_test.py", wf)
        # CI must NEVER hard-code one module: run_all_tests.MODULES is the
        # only source of truth, so newly added tests are counted honestly.
        self.assertNotIn("ai_team_round3_test.py", wf)
        self.assertIn("cron: '3,13,23,33,43,53 * * * *'", wf)
        self.assertIn("ref: main", wf)
        self.assertIn("python scripts/ai_team_poll.py --root . --dry-run", wf)


# ---------------------------------------------------------------------------
# 5. Muse archive + evidence map (directive item 5)
# ---------------------------------------------------------------------------
class ArchiveAndEvidenceMap(unittest.TestCase):
    def test_muse_round1_and_round2_are_archived_with_honest_provenance(self):
        r1 = (ROOT / "automation" / "MUSE_ROUND1_P1_P7_ARCHIVE.md").read_text(
            encoding="utf-8")
        r2 = (ROOT / "automation" / "MUSE_ROUND2_REPORT_ARCHIVE.md").read_text(
            encoding="utf-8")
        for token in ("P1", "P7", "原文", "检索", "推定", "待补正"):
            self.assertIn(token, r1, f"round-1 archive missing {token!r}")
        for token in ("C1", "C5", "第二轮", "原文", "检索", "推定", "待补正",
                      "GPT 总负责人指令"):
            self.assertIn(token, r2, f"round-2 archive missing {token!r}")

    def test_evidence_map_covers_every_p_and_c_item(self):
        text = (ROOT / "automation" / "ROUND3_EVIDENCE_MAP.md").read_text(
            encoding="utf-8")
        for i in range(1, 8):
            self.assertIn(f"P{i}", text)
        for i in range(1, 6):
            self.assertIn(f"C{i}", text)
        for token in ("代码位置", "测试", "日志", "提交 SHA", "未验证"):
            self.assertIn(token, text)

    def test_round3_report_exists_and_marks_undeployed_state(self):
        text = (ROOT / "automation" / "ROUND3_REMEDIATION_REPORT.md").read_text(
            encoding="utf-8")
        for token in ("未合并", "未部署", "PAUSED", "零失败", "100", "10",
                      "提交 SHA", "未验证"):
            self.assertIn(token, text)


# ---------------------------------------------------------------------------
# 6. C3 FINAL REMEDIATION (GPT pre-launch directive, Muse round-3 section 4)
#    Changing 18000 -> 14400 is NOT sufficient evidence on its own. These cases
#    exercise the single implementation at the boundary moments: renewal
#    exhaustion, timeout exit, lease takeover and concurrent handover.
# ---------------------------------------------------------------------------
class C3LeaseBoundaryConcurrency(unittest.TestCase):
    """Prove the closed ladder 7200 + 12*600 = 14400 under real concurrency."""

    T0 = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)

    def _expired_foreign(self, version=7):
        old = {"path": PATH, "blob_sha": SHA, "worker": OTHER,
               "claimed_at": iso(self.T0), "started_at": iso(self.T0),
               "last_heartbeat_at": iso(self.T0), "run_id": "run-old",
               "renew_count": 0}
        return queue(claims=[old], version=version)

    def test_14400_ladder_is_closed_and_no_overlap_window_remains(self):
        self.assertEqual(poll.CLAIM_TTL_SECONDS, 7200)
        self.assertEqual(poll.HEARTBEAT_INTERVAL_SECONDS, 600)
        self.assertEqual(poll.MAX_LEASE_RENEWALS, 12)
        self.assertEqual(poll.MAX_TASK_RUNTIME_SECONDS, 14400)
        earliest_takeover = (poll.CLAIM_TTL_SECONDS +
                             poll.MAX_LEASE_RENEWALS * poll.HEARTBEAT_INTERVAL_SECONDS)
        self.assertEqual(earliest_takeover, poll.MAX_TASK_RUNTIME_SECONDS,
                         "self-exit ceiling must equal earliest takeover moment")
        self.assertLess(poll.MAX_LEASE_RENEWALS * poll.HEARTBEAT_INTERVAL_SECONDS,
                        poll.MAX_TASK_RUNTIME_SECONDS,
                        "a cooperative worker still exits at ~7800s, not 4h")
        self.assertNotEqual(poll.MAX_TASK_RUNTIME_SECONDS, 18000,
                             "the old 18000 window [14400, 18000+] must be gone")

    def test_renewal_exhaustion_exits_at_the_thirteenth_heartbeat(self):
        claimed = poll.claim_task_with_identity(queue(), PATH, SHA, WORKER,
                                                 at=iso(self.T0))
        run_id = claimed["claims"][0]["run_id"]
        current = claimed
        for i in range(poll.MAX_LEASE_RENEWALS):
            at = iso(self.T0 + timedelta(seconds=600 * (i + 1)))
            nxt = poll.heartbeat_claim(current, PATH, SHA, WORKER, run_id, at=at)
            self.assertIsNotNone(nxt, f"renewal {i + 1} must succeed")
            current = nxt
        self.assertEqual(current["claims"][0]["renew_count"], 12)
        last_expiry = current["claims"][0]["lease_expires_at"]
        at13 = iso(self.T0 + timedelta(seconds=600 * 13))
        self.assertTrue(poll.renewal_budget_exhausted(current["claims"][0]))
        self.assertEqual(poll.lease_policy_decision(
            current["claims"][0], WORKER, run_id, at13), "timeout_exit")
        self.assertIsNone(poll.heartbeat_claim(
            current, PATH, SHA, WORKER, run_id, at=at13))
        # A refused heartbeat is read-only: no version bump, no new expiry.
        self.assertEqual(current["version"], claimed["version"] + 12)
        self.assertEqual(current["claims"][0]["lease_expires_at"], last_expiry)

    def test_timeout_exit_at_the_14400_boundary_and_priority_over_stale(self):
        claimed = poll.claim_task_with_identity(queue(), PATH, SHA, WORKER,
                                                 at=iso(self.T0))
        entry = claimed["claims"][0]
        run_id = entry["run_id"]
        exact = iso(self.T0 + timedelta(seconds=poll.MAX_TASK_RUNTIME_SECONDS))
        plus1 = iso(self.T0 + timedelta(seconds=poll.MAX_TASK_RUNTIME_SECONDS + 1))
        self.assertFalse(poll.runtime_exceeded(entry, exact),
                          "runtime_exceeded is strict '>' at exactly 14400")
        self.assertTrue(poll.runtime_exceeded(entry, plus1))
        # At exactly 14400 no renewal happened: the lease is stale, so a
        # takeover is legitimate and the old worker must NOT renew.
        self.assertEqual(poll.lease_policy_decision(entry, WORKER, run_id, exact),
                         "stale")
        self.assertIsNone(poll.heartbeat_claim(
            claimed, PATH, SHA, WORKER, run_id, at=exact))
        # One second later timeout takes priority over staleness (the whole
        # point of the ordering fix): no silent takeover by the same worker.
        self.assertEqual(poll.lease_policy_decision(entry, WORKER, run_id, plus1),
                         "timeout_exit")
        self.assertIsNone(poll.heartbeat_claim(
            claimed, PATH, SHA, WORKER, run_id, at=plus1))

    def test_live_foreign_lease_is_never_taken_over(self):
        q = self._expired_foreign()
        live_at = self.T0 + timedelta(seconds=7199)
        self.assertIsNone(poll.takeover_claim_with_identity(
            q, PATH, SHA, WORKER, at=iso(live_at), now=live_at))
        self.assertEqual(q["version"], 7, "refused takeover must not write")

    def test_takeover_at_exact_expiry_boundary_gets_fresh_attempt(self):
        q = self._expired_foreign()
        before = self.T0 + timedelta(seconds=7199)
        self.assertIsNone(poll.takeover_claim_with_identity(
            q, PATH, SHA, WORKER, at=iso(before), now=before))
        expiry = self.T0 + timedelta(seconds=poll.CLAIM_TTL_SECONDS)
        taken = poll.takeover_claim_with_identity(
            q, PATH, SHA, WORKER, at=iso(expiry), now=expiry)
        self.assertIsNotNone(taken, "age == TTL is stale and may be taken over")
        entry = taken["claims"][0]
        self.assertNotEqual(entry["run_id"], "run-old")
        self.assertEqual(entry["worker"], WORKER)
        self.assertEqual(entry["taken_over_from"], OTHER)
        self.assertEqual(entry["renew_count"], 0)
        self.assertEqual(entry["max_runtime_seconds"], 14400)
        self.assertEqual(entry["max_renewals"], 12)
        self.assertEqual(entry["heartbeat_interval_seconds"], 600)
        self.assertEqual(taken["version"], q["version"] + 1)

    def test_two_takers_at_boundary_resolve_to_exactly_one_winner(self):
        start = self._expired_foreign()
        store = SnapshotStore(start)
        original_sha = store.sha
        boundary_dt = self.T0 + timedelta(seconds=14400)
        boundary = iso(boundary_dt)

        def action(worker, snapshot, s):
            taken = poll.takeover_claim_with_identity(
                snapshot.value, PATH, SHA, worker, at=boundary, now=boundary_dt)
            if taken is None:
                raise StaleSnapshot("lease not stale at boundary")
            s.cas_write(snapshot, taken, kind=f"takeover:{worker}")

        outcomes, snaps = two_phase_race(store, ("w-new-1", "w-new-2"), action)
        assert_single_winner(self, store, outcomes, snaps, original_sha)
        self.assertEqual(len(store.value["claims"]), 1)
        winner = store.value["claims"][0]
        self.assertNotEqual(winner["run_id"], "run-old")
        self.assertEqual(winner["max_runtime_seconds"], 14400)
        self.assertEqual(store.value["version"], start["version"] + 1)

    def test_timed_out_worker_and_taker_racing_at_boundary_never_coexist(self):
        start = self._expired_foreign()
        race_dt = self.T0 + timedelta(seconds=14401)
        race_at = iso(race_dt)

        # The old worker's own heartbeat is refused as a terminal timeout_exit.
        old_entry = start["claims"][0]
        self.assertEqual(poll.lease_policy_decision(
            old_entry, OTHER, "run-old", race_at), "timeout_exit")
        self.assertIsNone(poll.heartbeat_claim(
            start, PATH, SHA, OTHER, "run-old", at=race_at))

        store = SnapshotStore(start)
        original_sha = store.sha

        def action(worker, snapshot, s):
            if worker == "w-old":
                renewed = poll.heartbeat_claim(
                    snapshot.value, PATH, SHA, OTHER, "run-old", at=race_at)
                if renewed is None:
                    # timeout_exit: the old attempt self-terminates with ZERO
                    # writes, so it never even presents a sha to the store.
                    raise StaleSnapshot("timeout_exit, no write")
                s.cas_write(snapshot, renewed, kind="old-heartbeat")
            else:
                taken = poll.takeover_claim_with_identity(
                    snapshot.value, PATH, SHA, WORKER, at=race_at, now=race_dt)
                if taken is None:
                    raise StaleSnapshot("not stale")
                s.cas_write(snapshot, taken, kind="new-takeover")

        outcomes, snaps = two_phase_race(store, ("w-old", "w-new"), action)
        # One abandonment + one successful CAS write; no 409 is expected here
        # because the timed-out worker never attempted a write at all.
        self.assertEqual(outcomes.count("conflict"), 1)
        self.assertEqual(outcomes.count("ok"), 1)
        self.assertEqual(len(store.writes), 1)
        self.assertEqual(store.writes[0]["kind"], "new-takeover")
        self.assertEqual(store.writes[0]["presented_sha"], original_sha)
        self.assertEqual({s.sha for s in snaps.values()}, {original_sha})
        self.assertEqual(len(store.conflicts), 0)
        self.assertEqual(len(store.value["claims"]), 1)
        self.assertEqual(store.value["claims"][0]["worker"], WORKER)
        self.assertEqual(store.value["claims"][0]["max_runtime_seconds"], 14400)
        self.assertNotEqual(store.value["claims"][0]["run_id"], "run-old")
        self.assertEqual(store.value["version"], start["version"] + 1)

    def test_overlap_precheck_blocks_a_second_live_instance_at_boundary(self):
        live = {"path": PATH, "blob_sha": SHA, "worker": WORKER,
                "claimed_at": iso(self.T0 + timedelta(seconds=14399)),
                "run_id": "run-a"}
        q = queue(claims=[live], version=9)
        before = json.dumps(q, sort_keys=True)
        now = self.T0 + timedelta(seconds=14400)
        self.assertEqual(poll.worker_overlap_decision(q, WORKER, "run-b", now=now),
                         poll.OVERLAP_REASON)
        self.assertEqual(json.dumps(q, sort_keys=True), before,
                         "overlap precheck must be strictly read-only")
        # A stale own claim is ordinary crash recovery, NOT a second instance.
        stale = {**live, "claimed_at": iso(self.T0), "run_id": "run-stale"}
        self.assertEqual(poll.worker_overlap_decision(
            queue(claims=[stale]), WORKER, "run-b", now=now), "none")

    def test_result_idempotency_survives_takeover_at_boundary(self):
        tmp, root = fresh_root()
        try:
            result_path = poll.deterministic_result_path(PATH, SHA)
            (root / result_path).write_text(
                f"task={PATH}\nblob_sha={SHA}\n", encoding="utf-8")
            expiry = self.T0 + timedelta(seconds=poll.CLAIM_TTL_SECONDS)
            taken = poll.takeover_claim_with_identity(
                self._expired_foreign(), PATH, SHA, WORKER,
                at=iso(expiry), now=expiry)
            new_run_id = taken["claims"][0]["run_id"]
            self.assertNotIn(new_run_id, result_path)
            for worker in (OTHER, WORKER):
                rid = poll.new_run_id(worker, PATH, SHA)
                self.assertNotIn(rid, poll.deterministic_result_path(PATH, SHA))
                self.assertEqual(poll.find_prior_result(root, PATH, SHA),
                                 result_path)
            self.assertEqual(len(list((root / "results").glob("*.md"))), 1,
                             "a takeover must NEVER create a second result")
        finally:
            tmp.cleanup()

    def test_no_production_caller_disables_lease_policy(self):
        import inspect
        self.assertIs(
            inspect.signature(poll.heartbeat_claim)
            .parameters["enforce_policy"].default, True,
            "enforcement must be on by default")
        scripts_dir = Path(__file__).resolve().parent
        offenders = [p.name for p in sorted(scripts_dir.glob("*.py"))
                     if p.name not in ("ai_team_poll.py", Path(__file__).name)
                     and "enforce_policy" in p.read_text(encoding="utf-8")]
        self.assertEqual(offenders, [],
                         "no caller may bypass interval / cap / timeout")

    def test_all_four_live_specs_state_14400_and_not_18000(self):
        for name in ("AUTOMATION_PROMPT_V23.md",
                     "AUTOMATION_PROMPT_V23_FULL.md",
                     "CONFIG.md", "CONFIG_V23_DRAFT.md"):
            text = (ROOT / "automation" / name).read_text(encoding="utf-8")
            self.assertIn("14400", text, f"{name} must state the C3 ceiling")
            self.assertNotIn("18000", text,
                             f"{name} must not keep the obsolete ceiling")


if __name__ == "__main__":
    unittest.main(verbosity=2)
