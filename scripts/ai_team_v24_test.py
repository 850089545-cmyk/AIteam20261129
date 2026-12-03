#!/usr/bin/env python3
"""v2.4 review.json integration suite (GPT-WB-20261202-03, test branch ONLY).

Covers, per the authorisation:
  * SHA CAS on review.json (original-snapshot semantics, single winner)
  * idempotency + duplicate-enqueue prevention ((task, blob_sha, round))
  * duplicate lease-claim prevention + expired-lease takeover protection
  * failure recovery (conflict audit line, backfill convergence, facts-first)
  * dual-worker concurrency (executor vs reviewer, reviewer vs reviewer)
  * abnormal-interruption recovery (crash between closeout and enqueue)
  * state-of-record static contract (CONFIG / prompt V24 / state file)

IMPORTANT (kept true for this branch): the original 170-case regression in
scripts/run_all_tests.py is NOT modified and NOT re-counted here. These tests
are counted SEPARATELY by scripts/run_v24_tests.py. CI wiring is a hard
boundary (.github/workflows/) and is deliberately untouched.

Run: python scripts/ai_team_v24_test.py
No network, no API calls, no writes outside a temporary directory.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import ai_team_poll as poll
import review_queue as rq
from cas_harness import (
    ForgedSha,
    SnapshotStore,
    StaleSnapshot,
    assert_single_winner,
    two_phase_race,
)

REPO = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 2, 0, 30, 0, tzinfo=timezone.utc)
TASK = "tasks/demo-review-flow.md"
SHA = "1ba104f554b3e2fd7631a99252e60742e7100a9c"
RESULT = "results/demo-review-flow-1ba104f554b3.md"
ME = "workbuddy-hourly-01"
RUN_ID = "workbuddy-hourly-01#20261202T003000Z#unittest"


def iso(value: datetime) -> str:
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def review(items: list[dict] | None = None, version: int = 1) -> dict:
    return {
        "items": items or [],
        "lease_ttl_seconds": 3600,
        "max_review_rounds": 2,
        "version": version,
    }


def entry(status: str, round_: int = 1, **extra) -> dict:
    base = {
        "task": TASK, "blob_sha": SHA, "result_path": RESULT,
        "status": status, "review_round": round_,
        "submitted_at": iso(NOW - timedelta(minutes=30)),
        "worker": ME, "run_id": RUN_ID,
    }
    base.update(extra)
    return base


def enqueue(store: SnapshotStore, snapshot, review_doc: dict, **kw) -> str:
    plan = rq.enqueue_plan(review_doc, kw.pop("task", TASK), kw.pop("blob_sha", SHA),
                           kw.pop("result_path", RESULT), kw.pop("worker", ME),
                           kw.pop("run_id", RUN_ID), **kw)
    if not plan["changed"]:
        return store.sha
    return store.cas_write(snapshot, plan["next_review"], kind="review_enqueue")


# ---------------------------------------------------------------------------
# Static contract: single source of truth
# ---------------------------------------------------------------------------
class StateOfRecordContract(unittest.TestCase):
    """state_of_record.json is THE source for time-sensitive assertions."""

    def test_state_file_exists_and_is_valid(self):
        raw = (REPO / "automation/state/state_of_record.json").read_text(encoding="utf-8")
        sor = json.loads(raw)
        self.assertEqual(sor["authority"], "GPT-WB-20261202-03")
        self.assertEqual(sor["production"]["production_version"], "v2.3")
        self.assertIn("v24-review-integration", sor["scope"])
        # Honest recording, not asserted live truth:
        self.assertEqual(sor["production"]["automation_status"], "PAUSED")
        self.assertIn("NOT verifiable", sor["production"]["automation_status_note"])

    def test_review_defaults_match_state_of_record(self):
        sor = json.loads((REPO / "automation/state/state_of_record.json").read_text(encoding="utf-8"))
        live = json.loads((REPO / "automation/state/review.json").read_text(encoding="utf-8"))
        self.assertEqual(live.get("max_review_rounds"),
                         sor["consumer_protocol"]["max_review_rounds"])
        self.assertEqual(live.get("lease_ttl_seconds"),
                         sor["consumer_protocol"]["lease_ttl_seconds"])

    def test_config_top_block_declares_test_branch_scope(self):
        text = (REPO / "automation/CONFIG.md").read_text(encoding="utf-8")
        self.assertTrue(text.lstrip().startswith(
            "# 【测试分支口径】v2.4 review 集成"))
        self.assertIn("GPT-WB-20261202-03", text.split("# 【当前生效状态】", 1)[0])
        self.assertIn("state_of_record.json", text.split("# 【当前生效状态】", 1)[0])

    def test_prompt_v24_whitelist_includes_review_json(self):
        text = (REPO / "automation/AUTOMATION_PROMPT_V24.md").read_text(encoding="utf-8")
        self.assertIn("automation/state/review.json", text)
        self.assertIn("绝不改写 Muse 侧字段", text)
        self.assertTrue(text.lstrip().startswith(
            "# 方案 A 消费者指令 v2.4（测试分支稿｜未部署"))
        # The v2.4 doc must NOT silently replace the v2.3 deployed baseline:
        self.assertIn("§0–§14", text)

    def test_original_170_regression_modules_untouched(self):
        raw = (REPO / "scripts/run_all_tests.py").read_text(encoding="utf-8")
        self.assertEqual(raw.count('"ai_team_poll_test"'), 1)
        for module in ("ai_team_recovery_test", "pr6_offline_audit_test",
                       "ai_team_remediation_test", "ai_team_round3_test",
                       "ai_team_acceptance_test"):
            self.assertIn(module, raw)
        # The v2.4 suite is NOT merged into the 170-count runner:
        self.assertNotIn("ai_team_v24_test", raw)


# ---------------------------------------------------------------------------
# F6 contract assertions (GPT-WB-20261202-17, audited plan §3.2-§3.4)
# ---------------------------------------------------------------------------
class F6ContractAssertions(unittest.TestCase):
    """CONFIG 8-site annotations + observation freshness + refresh rules.

    NOTE (honest labeling, per audited plan §3.3): the observation-freshness
    assertion below is time-dependent BY DESIGN - it fails once
    state_of_record.json observations are older than 24h, forcing a refresh
    under GPT dispatch authorization before merge. Wiring this v2.4 suite
    into CI is a separate pending authorization (D8); until wired, it runs
    wherever the v2.4 suite is executed.
    """

    MARKER = "[F6-订正 2026-12-02]"

    def _config(self) -> str:
        return (REPO / "automation/CONFIG.md").read_text(encoding="utf-8")

    def test_config_carries_exactly_nine_f6_annotations(self):
        # 8 stale-claim sites + 1 top-block "唯一当前生效口径" downgrade = 9.
        text = self._config()
        self.assertEqual(text.count(self.MARKER), 9)

    def test_each_of_the_eight_stale_claims_is_annotated_in_place(self):
        text = self._config()
        lines = text.splitlines()
        annotated = [
            # (1)(2) meta-mentions in the v2.3 top block:
            ("此处「未部署」为元引用",
             "「测试分支 / 未部署 / 需另行授权 / f119c49」"),
            ("此处「未部署」为元引用", "部署前快照"),
            # (4) v2.3 undeployed claim in the C4 status block:
            ("此处「v2.3 未部署」表述已过期", "**v2.3 未部署**：现有每小时自动化"),
            # (5) AUTOMATION_PROMPT_V23_FULL.md undeployed claim:
            (self.MARKER, "（完整、可独立运行、未部署）"),
            # (6) §10 implementation status:
            ("此行「未部署」表述已过期", "均为**未部署**文档"),
            # (7) §11 C4 table row:
            ("此格「v2.3 未部署」表述已过期", "v2.3 未部署，**C4 不标记最终通过**"),
        ]
        for marker_snippet, anchor in annotated:
            for line in lines:
                if anchor in line:
                    self.assertIn(marker_snippet, line,
                                  f"anchor {anchor!r} lacks its F6 annotation")
                    break
            else:
                self.fail(f"anchor not found: {anchor!r}")
        # (3) the title itself cannot be edited; its annotation must be an
        # standalone comment line immediately following it:
        idx = next(i for i, l in enumerate(lines)
                   if "# 方案 A 配置说明（v2.3｜测试分支｜未部署）" in l)
        following = [l for l in lines[idx + 1:idx + 3] if l.strip()]
        self.assertTrue(following and self.MARKER in following[0]
                        and following[0].lstrip().startswith("<!--"),
                        "title annotation line missing right after the title")

    def test_conclusion_line_corrects_zero_record_claim(self):
        # Site (8): both「v2.3 未部署」and「真实运行零记录」are stale there -
        # main schedule runs happened (all zero-write) per state_of_record.
        text = self._config()
        line = next(l for l in text.splitlines()
                    if "C4 仅为阶段性交付、v2.3 未部署、真实运行零记录" in l)
        self.assertIn(self.MARKER, line)
        self.assertIn("真实运行零记录」", line)
        self.assertIn("全部零写入", line)

    def test_accurate_v24_undeployed_statement_is_left_untouched(self):
        # Plan §3.2: line 8's "v2.4 未部署" is an ACCURATE statement - no
        # annotation may be added there.
        text = self._config()
        line = next(l for l in text.splitlines() if "**v2.4 未部署**" in l)
        self.assertNotIn(self.MARKER, line)

    def test_v23_top_block_sole_source_claim_is_downgraded(self):
        # Plan §3.1: the "唯一当前生效口径" sentence is living-document text
        # and is annotated (not rewritten) down to a historical block.
        text = self._config()
        line = next(l for l in text.splitlines() if "唯一当前生效口径" in l)
        self.assertIn(self.MARKER, line)
        self.assertIn("历史口径块", line)
        self.assertIn("state_of_record.json", line)

    def test_state_of_record_observation_is_fresh_within_24h(self):
        raw = (REPO / "automation/state/state_of_record.json").read_text(
            encoding="utf-8")
        sor = json.loads(raw)
        observed = datetime.strptime(
            sor["cron"]["observed_at"], "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)
        age = datetime.now(timezone.utc) - observed
        self.assertLess(
            age, timedelta(hours=sor["cron"]["observation_freshness_max_hours"]),
            "state_of_record.json observations are STALE (>24h). "
            "Refresh required: WorkBuddy writes refreshed observations with a "
            "new observed_at under explicit GPT dispatch authorization "
            "(state_refresh_rules.tiers), then Muse is notified via patrol.")

    def test_state_of_record_declares_refresh_rules(self):
        sor = json.loads((REPO / "automation/state/state_of_record.json")
                         .read_text(encoding="utf-8"))
        rules = sor["state_refresh_rules"]
        self.assertEqual(rules["staleness_threshold_hours"], 24)
        tiers = {t["tier"] for t in rules["tiers"]}
        self.assertEqual(tiers, {"routine-monitoring", "write-refresh",
                                 "post-merge"})
        routine = next(t for t in rules["tiers"]
                       if t["tier"] == "routine-monitoring")
        self.assertIn("read-only", routine["executor"])
        write_tier = next(t for t in rules["tiers"] if t["tier"] == "write-refresh")
        self.assertIn("GPT dispatch authorization", write_tier["executor"])
        post = next(t for t in rules["tiers"] if t["tier"] == "post-merge")
        self.assertIn("NOT fully forced", post["action"])
        # Inspection record shape per audited plan §3.3:
        for key in ("observed_at", "schedule_run_count",
                    "schedule_conclusions", "queue_json_version",
                    "workflow_blob_sha"):
            self.assertIn(key, rules["inspection_record_shape"])

    def test_zero_write_observation_fields_are_consistent(self):
        sor = json.loads((REPO / "automation/state/state_of_record.json")
                         .read_text(encoding="utf-8"))
        cron = sor["cron"]
        # The zero-write conclusion needs at least the audited 3 runs:
        self.assertGreaterEqual(cron["observed_schedule_run_count"], 3)
        self.assertGreater(len(cron["observed_schedule_run_numbers"]), 0)
        self.assertIn("zero", cron["observed_zero_write_evidence"])
        sha = cron["workflow_blob_sha"]
        self.assertEqual(len(sha), 40)
        int(sha, 16)  # must be a well-formed git blob sha


# ---------------------------------------------------------------------------
# CAS on review.json
# ---------------------------------------------------------------------------
class V24ReviewEnqueueCAS(unittest.TestCase):
    def test_two_executors_same_snapshot_exactly_one_winner(self):
        store = SnapshotStore(review())
        original = store.sha
        outcomes, snaps = two_phase_race(
            store, (ME, "workbuddy-hourly-02"),
            lambda w, snap, s: enqueue(s, snap, review(), worker=w),
        )
        assert_single_winner(self, store, outcomes, snaps, original)

    def test_stale_snapshot_writes_nothing(self):
        store = SnapshotStore(review())
        snap = store.read()
        other = dict(review(), version=99)
        store.cas_write(store.read(), other)          # someone else wins first
        plan = rq.enqueue_plan(review(), TASK, SHA, RESULT, ME, RUN_ID)
        with self.assertRaises(StaleSnapshot):
            store.cas_write(snap, plan["next_review"])
        self.assertEqual(store.value["version"], 99)  # zero-write on conflict
        self.assertEqual(store.value["items"], [])

    def test_forged_sha_is_rejected(self):
        store = SnapshotStore(review())
        plan = rq.enqueue_plan(review(), TASK, SHA, RESULT, ME, RUN_ID)
        with self.assertRaises(ForgedSha):
            store.cas_write(object(), plan["next_review"])  # type: ignore[arg-type]

    def test_original_snapshot_sha_is_presented_not_reread(self):
        store = SnapshotStore(review())
        snap = store.read()
        enqueue(store, snap, review())
        self.assertEqual(store.writes[0]["presented_sha"], snap.sha)
        self.assertNotEqual(store.writes[0]["presented_sha"], store.sha)


# ---------------------------------------------------------------------------
# Idempotency / duplicate-enqueue prevention
# ---------------------------------------------------------------------------
class V24ReviewIdempotency(unittest.TestCase):
    def test_first_enqueue_appends_round_one_and_bumps_version(self):
        doc = review(version=1)
        plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME, RUN_ID)
        self.assertEqual(plan["action"], "append")
        self.assertEqual(plan["next_review"]["version"], 2)
        self.assertEqual(len(plan["next_review"]["items"]), 1)
        self.assertEqual(plan["entry"]["status"], rq.REVIEW_PENDING)
        self.assertEqual(plan["entry"]["review_round"], 1)

    def test_duplicate_enqueue_of_open_round_is_a_noop(self):
        doc = review([entry(rq.REVIEW_PENDING)], version=3)
        plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME, RUN_ID)
        self.assertEqual(plan["action"], "skip_already_enqueued")
        self.assertFalse(plan["changed"])
        self.assertEqual(plan["next_review"]["version"], 3)
        self.assertEqual(plan["next_review"]["items"], doc["items"])

    def test_claimed_round_is_still_open_so_enqueue_skips(self):
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at=iso(NOW - timedelta(minutes=5)),
                            lease_expires_at=iso(NOW + timedelta(minutes=55)))],
                     version=4)
        plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME, RUN_ID)
        self.assertEqual(plan["action"], "skip_already_enqueued")
        self.assertFalse(plan["changed"])

    def test_returned_for_fix_opens_next_round_within_cap(self):
        doc = review([entry(rq.RETURNED_FOR_FIX)], version=5)
        plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME, RUN_ID)
        self.assertEqual(plan["action"], "append_next_round")
        self.assertEqual(plan["entry"]["review_round"], 2)
        self.assertEqual(plan["next_review"]["version"], 6)

    def test_round_cap_is_respected_without_escalation_forgeries(self):
        doc = review([entry(rq.RETURNED_FOR_FIX, round_=2)], version=6)
        plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME, RUN_ID)
        self.assertEqual(plan["action"], "skip_round_exhausted")
        self.assertFalse(plan["changed"])

    def test_terminal_verdicts_are_never_reopened_by_executor(self):
        for status in (rq.REVIEWED, rq.REVIEW_ESCALATED):
            doc = review([entry(status)], version=7)
            plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME, RUN_ID)
            self.assertEqual(plan["action"], "skip_terminal_verdict", status)
            self.assertFalse(plan["changed"])

    def test_different_blob_sha_is_a_new_key(self):
        doc = review([entry(rq.REVIEWED)], version=8)
        plan = rq.enqueue_plan(doc, TASK, "f" * 40, RESULT, ME, RUN_ID)
        self.assertEqual(plan["action"], "append")
        self.assertEqual(plan["entry"]["review_round"], 1)


# ---------------------------------------------------------------------------
# Duplicate lease-claim prevention + expired-lease protection
# ---------------------------------------------------------------------------
class V24DuplicateClaimPrevention(unittest.TestCase):
    def test_two_reviewers_same_snapshot_exactly_one_winner(self):
        doc = review([entry(rq.REVIEW_PENDING)], version=2)
        store = SnapshotStore(doc)
        original = store.sha
        outcomes, snaps = two_phase_race(
            store, ("muse", "muse-shadow"),
            lambda w, snap, s: s.cas_write(
                snap,
                rq.claim_lease_plan(doc, TASK, SHA, reviewer=w, at=iso(NOW),
                                    now=NOW)["next_review"]
                if rq.claim_lease_plan(doc, TASK, SHA, reviewer=w, at=iso(NOW),
                                       now=NOW)["changed"]
                else doc,
                kind="review_claim",
            ),
        )
        assert_single_winner(self, store, outcomes, snaps, original)

    def test_fresh_lease_is_refused_for_other_reviewer(self):
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at=iso(NOW - timedelta(minutes=5)),
                            lease_expires_at=iso(NOW + timedelta(minutes=55)))])
        plan = rq.claim_lease_plan(doc, TASK, SHA, reviewer="muse-shadow",
                                   at=iso(NOW), now=NOW)
        self.assertEqual(plan["action"], "lease_fresh")
        self.assertFalse(plan["changed"])
        self.assertEqual(plan["holder"], "muse")

    def test_own_fresh_lease_is_also_refused(self):
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at=iso(NOW - timedelta(minutes=5)),
                            lease_expires_at=iso(NOW + timedelta(minutes=55)))])
        plan = rq.claim_lease_plan(doc, TASK, SHA, reviewer="muse",
                                   at=iso(NOW), now=NOW)
        self.assertEqual(plan["action"], "lease_fresh")

    def test_verdict_requires_the_held_lease(self):
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at=iso(NOW - timedelta(minutes=5)),
                            lease_expires_at=iso(NOW + timedelta(minutes=55)))])
        plan = rq.verdict_plan(doc, TASK, SHA, rq.REVIEWED, reviewer="muse-shadow",
                               at=iso(NOW))
        self.assertEqual(plan["action"], "lease_not_held")
        self.assertFalse(plan["changed"])

    def test_verdict_over_pending_without_claim_is_refused(self):
        doc = review([entry(rq.REVIEW_PENDING)])
        plan = rq.verdict_plan(doc, TASK, SHA, rq.REVIEWED, reviewer="muse",
                               at=iso(NOW))
        self.assertEqual(plan["action"], "lease_not_held")

    def test_invalid_verdict_string_is_rejected(self):
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at=iso(NOW - timedelta(minutes=5)),
                            lease_expires_at=iso(NOW + timedelta(minutes=55)))])
        plan = rq.verdict_plan(doc, TASK, SHA, "已完成", reviewer="muse",
                               at=iso(NOW))
        self.assertEqual(plan["action"], "invalid_verdict")
        self.assertFalse(plan["changed"])


class V24ExpiredLeaseProtection(unittest.TestCase):
    def test_expired_lease_can_be_taken_over_with_audit_fields(self):
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at=iso(NOW - timedelta(seconds=3600)),
                            lease_expires_at=iso(NOW - timedelta(seconds=1)))])
        plan = rq.claim_lease_plan(doc, TASK, SHA, reviewer="muse-shadow",
                                   at=iso(NOW), now=NOW)
        self.assertEqual(plan["action"], "lease_takeover")
        self.assertTrue(plan["changed"])
        taken = plan["entry"]
        self.assertEqual(taken["taken_over_from"], "muse")
        self.assertEqual(taken["taken_over_at"], iso(NOW))
        self.assertEqual(taken["lease_expires_at"], iso(NOW + timedelta(seconds=3600)))
        self.assertEqual(plan["next_review"]["version"], 2)

    def test_lease_respects_lease_expires_at_not_only_ttl(self):
        # claimed 30 min ago but TTL 3600s -> expires_at is the binding bound.
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at=iso(NOW - timedelta(minutes=30)),
                            lease_expires_at=iso(NOW + timedelta(minutes=30)))])
        plan = rq.claim_lease_plan(doc, TASK, SHA, reviewer="muse-shadow",
                                   at=iso(NOW), now=NOW)
        self.assertEqual(plan["action"], "lease_fresh")

    def test_unreadable_timestamp_is_treated_as_expired(self):
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at="not-a-timestamp",
                            lease_expires_at="also-bad")])
        plan = rq.claim_lease_plan(doc, TASK, SHA, reviewer="muse-shadow",
                                   at=iso(NOW), now=NOW)
        self.assertEqual(plan["action"], "lease_takeover")

    def test_future_stamp_beyond_clock_skew_is_expired(self):
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at=iso(NOW + timedelta(hours=5)),
                            lease_expires_at=iso(NOW + timedelta(hours=6)))])
        plan = rq.claim_lease_plan(doc, TASK, SHA, reviewer="muse-shadow",
                                   at=iso(NOW), now=NOW)
        self.assertEqual(plan["action"], "lease_takeover")

    def test_no_entry_and_verdicts_are_not_claimable(self):
        self.assertEqual(rq.claim_lease_plan(review(), TASK, SHA, at=iso(NOW),
                                             now=NOW)["action"], "no_entry")
        done = review([entry(rq.REVIEWED)])
        self.assertEqual(rq.claim_lease_plan(done, TASK, SHA, at=iso(NOW),
                                             now=NOW)["action"], "already_reviewed")


# ---------------------------------------------------------------------------
# Failure recovery
# ---------------------------------------------------------------------------
class V24FailureRecovery(unittest.TestCase):
    def test_conflict_audit_line_never_counts_toward_breaker(self):
        line = rq.audit_line(iso(NOW), TASK, ME, RUN_ID)
        self.assertIn("reason=review_enqueue_conflict", line)
        self.assertIn("counts_toward_breaker=false", line)
        self.assertNotIn("counts_toward_breaker=true", line)

    def test_backfill_predicate_matrix(self):
        # Facts complete + index missing -> backfill needed.
        self.assertTrue(rq.backfill_needed(review(), TASK, SHA, "待审核",
                                           "executed", RESULT))
        # Index already open -> not needed.
        self.assertFalse(rq.backfill_needed(review([entry(rq.REVIEW_PENDING)]),
                                            TASK, SHA, "待审核", "executed", RESULT))
        # Verdict recorded -> not needed.
        self.assertFalse(rq.backfill_needed(review([entry(rq.REVIEWED)]),
                                            TASK, SHA, "待审核", "executed", RESULT))
        # FIX F1: returned_for_fix (rework NOT done) must NOT be backfilled.
        self.assertFalse(rq.backfill_needed(review([entry(rq.RETURNED_FOR_FIX)]),
                                            TASK, SHA, "待审核", "executed", RESULT))
        # FIX F2: escalated (terminal) must NOT be backfilled.
        self.assertFalse(rq.backfill_needed(review([entry(rq.REVIEW_ESCALATED)]),
                                            TASK, SHA, "待审核", "executed", RESULT))
        # Facts incomplete -> never backfill from a half state.
        self.assertFalse(rq.backfill_needed(review(), TASK, SHA, "进行中",
                                            "executed", RESULT))
        self.assertFalse(rq.backfill_needed(review(), TASK, SHA, "待审核",
                                            "failed", None))
        self.assertFalse(rq.backfill_needed(review(), TASK, SHA, "待审核",
                                            "executed", None))

    def test_backfill_writes_once_and_is_idempotent(self):
        doc = review(version=1)
        store = SnapshotStore(doc)
        snap = store.read()
        plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME, RUN_ID)
        store.cas_write(snap, plan["next_review"], kind="review_backfill")
        # Second pass: the open entry now exists -> zero writes.
        again = rq.enqueue_plan(store.value, TASK, SHA, RESULT, ME, RUN_ID)
        self.assertFalse(again["changed"])
        self.assertEqual(store.value["version"], 2)
        self.assertEqual(len(store.value["items"]), 1)

    def test_conflict_leaves_facts_store_untouched(self):
        doc = review(version=1)
        store = SnapshotStore(doc)
        stale = store.read()
        store.cas_write(store.read(), review(version=42))  # rival write wins
        plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME, RUN_ID)
        with self.assertRaises(StaleSnapshot):
            store.cas_write(stale, plan["next_review"])
        self.assertEqual(store.value["version"], 42)
        self.assertEqual(store.value["items"], [])   # facts/index unchanged


# ---------------------------------------------------------------------------
# Dual-worker concurrency (executor vs reviewer, reviewer vs reviewer)
# ---------------------------------------------------------------------------
class V24DualWorkerConcurrency(unittest.TestCase):
    def test_enqueue_and_claim_race_on_same_snapshot_single_winner(self):
        doc = review(version=1)
        store = SnapshotStore(doc)

        def action(worker: str, snap, s: SnapshotStore):
            if worker == ME:
                enqueue(s, snap, doc, worker=worker)
            else:
                plan = rq.claim_lease_plan(doc, TASK, SHA, reviewer=worker,
                                           at=iso(NOW), now=NOW)
                if plan["changed"]:
                    s.cas_write(snap, plan["next_review"], kind="review_claim")

        original = store.sha
        outcomes, snaps = two_phase_race(store, (ME, "muse"), action)
        # The reviewer has NO entry to claim on the original snapshot, so its
        # leg is a legitimate zero-write skip; the ENQUEUE leg must still be
        # the single writer, and every leg must present the ORIGINAL sha.
        self.assertEqual(len(store.writes), 1)
        self.assertEqual(store.writes[0]["kind"], "review_enqueue")
        self.assertEqual(store.writes[0]["presented_sha"], original)
        self.assertEqual({s.sha for s in snaps.values()}, {original})
        final = store.value
        self.assertEqual(final["version"], 2)
        self.assertEqual(len(final["items"]), 1)
        self.assertEqual(final["items"][0]["status"], rq.REVIEW_PENDING)
        self.assertEqual(final["items"][0]["worker"], ME)
        self.assertNotIn("reviewer", final["items"][0])

    def test_three_way_enqueue_race_single_winner(self):
        store = SnapshotStore(review(version=1))
        workers = (ME, "workbuddy-hourly-02", "workbuddy-hourly-03")
        original = store.sha
        outcomes, snaps = two_phase_race(
            store, workers,
            lambda w, snap, s: enqueue(s, snap, review(), worker=w),
        )
        assert_single_winner(self, store, outcomes, snaps, original)

    def test_verdict_and_second_claim_race_single_winner(self):
        doc = review([entry(rq.REVIEW_CLAIMED, reviewer="muse",
                            claimed_at=iso(NOW - timedelta(seconds=3600)),
                            lease_expires_at=iso(NOW - timedelta(seconds=1)))],
                     version=5)
        store = SnapshotStore(doc)

        def action(worker: str, snap, s: SnapshotStore):
            if worker == "muse":
                plan = rq.verdict_plan(doc, TASK, SHA, rq.REVIEWED,
                                       reviewer="muse", at=iso(NOW))
            else:
                plan = rq.claim_lease_plan(doc, TASK, SHA, reviewer=worker,
                                           at=iso(NOW), now=NOW)
            if plan["changed"]:
                s.cas_write(snap, plan["next_review"], kind=worker)

        original = store.sha
        outcomes, snaps = two_phase_race(store, ("muse", "muse-shadow"), action)
        assert_single_winner(self, store, outcomes, snaps, original)
        # Either the verdict landed or the takeover landed - never both.
        final = store.value["items"][0]["status"]
        self.assertIn(final, (rq.REVIEWED, rq.REVIEW_CLAIMED))


# ---------------------------------------------------------------------------
# Abnormal-interruption recovery
# ---------------------------------------------------------------------------
class V24InterruptionRecovery(unittest.TestCase):
    def _interrupted_tree(self) -> tuple[Path, dict]:
        """Facts committed, index write lost: results/ + ledger + 待审核."""
        root = Path(tempfile.mkdtemp())
        (root / "results").mkdir()
        (root / "results" / f"{Path(TASK).stem}-{SHA[:12]}.md").write_text(
            f"task={TASK}\nblob_sha={SHA}\nrun_id={RUN_ID}\n", encoding="utf-8")
        processed = {"version": 7, "items": [
            {"path": TASK, "blob_sha": SHA, "status": "executed",
             "worker": ME, "run_id": RUN_ID, "result": RESULT}]}
        return root, processed

    def test_gate_after_interruption_is_recovered_after_execute(self):
        root, processed = self._interrupted_tree()
        text = f"# 任务\n\n任务状态: 待审核\n负责人: WorkBuddy\n"
        candidate = {"path": TASK, "blob_sha": SHA, "source": "residual_claim"}
        self.assertEqual(
            poll.gate_decision(candidate, text, root, processed),
            "recovered_after_execute",
        )
        # And it must NEVER re-execute:
        self.assertNotEqual(
            poll.gate_decision(candidate, text, root, processed), "execute")

    def test_resume_backfills_index_without_second_result(self):
        root, processed = self._interrupted_tree()
        results_before = sorted(p.name for p in (root / "results").glob("*.md"))
        review_doc = review(version=1)
        self.assertTrue(rq.backfill_needed(review_doc, TASK, SHA, "待审核",
                                           "executed", RESULT))
        store = SnapshotStore(review_doc)
        snap = store.read()
        plan = rq.enqueue_plan(review_doc, TASK, SHA, RESULT, ME, RUN_ID)
        store.cas_write(snap, plan["next_review"], kind="review_backfill")
        results_after = sorted(p.name for p in (root / "results").glob("*.md"))
        self.assertEqual(results_after, results_before)   # no second result
        self.assertEqual(store.value["items"][0]["status"], rq.REVIEW_PENDING)

    def test_second_resume_after_backfill_is_zero_write(self):
        root, processed = self._interrupted_tree()
        review_doc = review(version=1)
        store = SnapshotStore(review_doc)
        snap = store.read()
        plan = rq.enqueue_plan(review_doc, TASK, SHA, RESULT, ME, RUN_ID)
        store.cas_write(snap, plan["next_review"])
        # Next round: facts unchanged, index open -> backfill not needed.
        self.assertFalse(rq.backfill_needed(store.value, TASK, SHA, "待审核",
                                            "executed", RESULT))
        again = rq.enqueue_plan(store.value, TASK, SHA, RESULT, ME, RUN_ID)
        self.assertFalse(again["changed"])

    def test_interrupted_during_enqueue_conflict_recovers_next_round(self):
        doc = review(version=1)
        store = SnapshotStore(doc)
        stale = store.read()
        # Rival writer wins between the read barrier and the write attempt.
        store.cas_write(store.read(), review(version=2))
        plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME, RUN_ID)
        with self.assertRaises(StaleSnapshot):
            store.cas_write(stale, plan["next_review"])
        # Next round, fresh snapshot: convergence succeeds exactly once.
        fresh = store.read()
        plan2 = rq.enqueue_plan(store.value, TASK, SHA, RESULT, ME, RUN_ID)
        store.cas_write(fresh, plan2["next_review"], kind="review_backfill")
        self.assertEqual(store.value["version"], 3)
        self.assertEqual(len(store.value["items"]), 1)


# ---------------------------------------------------------------------------
# F1 regression (GPT-WB-20261202-07): returned_for_fix must NOT be re-enqueued
# ---------------------------------------------------------------------------
class V24F1BackfillRegression(unittest.TestCase):
    """F1 (P1): the backfill path treated an un-reworked `returned_for_fix`
    entry as a lost index and re-enqueued the SAME result as a fresh round,
    burning round 2 / possibly spuriously escalating to GPT. F2 (P3): the same
    predicate returned True for `escalated` (terminal) while enqueue_plan skips
    it, an inconsistency.

    Fix: `backfill_needed` returns True only when there is NO entry for the
    key. Any existing entry (any status) means the index is intact.
    """

    def test_f1_returned_for_fix_not_treated_as_missing_index(self):
        doc = review([entry(rq.RETURNED_FOR_FIX, round_=1)], version=3)
        # Facts: executed + awaiting review; index already has returned_for_fix.
        self.assertFalse(rq.backfill_needed(doc, TASK, SHA, "待审核", "executed", RESULT))

    def test_f1_backfill_path_does_not_open_round_2(self):
        """End-to-end: after a returned_for_fix, a resume pass performs NO write."""
        doc = review([entry(rq.RETURNED_FOR_FIX, round_=1)], version=3)
        store = SnapshotStore(doc)
        original = store.sha
        # The resume path first asks whether a backfill is needed.
        needs_backfill = rq.backfill_needed(store.value, TASK, SHA, "待审核",
                                            "executed", RESULT)
        self.assertFalse(needs_backfill, "F1: must not consider index lost")
        # Since no backfill is needed, the executor writes nothing at all.
        self.assertEqual(store.sha, original)
        self.assertEqual(store.value["version"], 3)
        self.assertEqual(len(store.value["items"]), 1)
        self.assertEqual(store.value["items"][0]["status"], rq.RETURNED_FOR_FIX)
        self.assertEqual(store.value["items"][0]["review_round"], 1)

    def test_f1_no_accidental_round_cap_exhaustion(self):
        """Two consecutive resumes after a returned_for_fix must never reach round 2."""
        doc = review([entry(rq.RETURNED_FOR_FIX, round_=1)], version=3)
        for _ in range(2):
            self.assertFalse(rq.backfill_needed(doc, TASK, SHA, "待审核",
                                                "executed", RESULT))
            # A guard: enqueue_plan on an unchanged returned_for_fix would open
            # a new round - the resume path must NOT call it. We assert the
            # predicate prevents that call; no state mutation happens here.
        self.assertEqual(len(doc["items"]), 1)

    def test_f2_escalated_terminal_not_backfilled(self):
        doc = review([entry(rq.REVIEW_ESCALATED, round_=2)], version=4)
        self.assertFalse(rq.backfill_needed(doc, TASK, SHA, "待审核", "executed", RESULT))

    def test_f1_legit_missing_index_still_backfills(self):
        """Guard against over-correction: a genuinely lost index still backfills."""
        doc = review(version=1)  # facts complete, index has no entry
        self.assertTrue(rq.backfill_needed(doc, TASK, SHA, "待审核", "executed", RESULT))

    def test_f1_concurrent_resume_after_returned_for_fix_is_zero_write(self):
        """Concurrent resume passes after a returned_for_fix: still zero writes."""
        from concurrent.futures import ThreadPoolExecutor

        doc = review([entry(rq.RETURNED_FOR_FIX, round_=1)], version=3)
        store = SnapshotStore(doc)
        original = store.sha

        def resume(_):
            # Each pass reads the shared snapshot and only writes if a backfill
            # is actually needed (mirror of the real resume decision).
            needs = rq.backfill_needed(store.value, TASK, SHA, "待审核",
                                       "executed", RESULT)
            if needs:
                plan = rq.enqueue_plan(store.value, TASK, SHA, RESULT, ME, RUN_ID)
                if plan["changed"]:
                    store.cas_write(store.read(), plan["next_review"], kind="review_backfill")
            return needs

        with ThreadPoolExecutor(max_workers=8) as ex:
            outcomes = list(ex.map(resume, range(8)))
        self.assertTrue(all(o is False for o in outcomes))
        self.assertEqual(store.sha, original)
        self.assertEqual(len(store.value["items"]), 1)

    def test_f1_genuine_rework_with_new_run_id_opens_next_round(self):
        """Guard: NORMAL re-enqueue (not backfill) still opens round 2 after rework."""
        doc = review([entry(rq.RETURNED_FOR_FIX, round_=1)], version=3)
        plan = rq.enqueue_plan(doc, TASK, SHA, RESULT, ME,
                               "workbuddy-hourly-01#20261202T010000Z#reworked")
        self.assertTrue(plan["changed"])
        self.assertEqual(plan["review_round"], 2)
        self.assertEqual(plan["action"], "append_next_round")


if __name__ == "__main__":
    unittest.main(verbosity=2)
