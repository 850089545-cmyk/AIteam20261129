#!/usr/bin/env python3
"""PR #6 round-3 CORRECTION batch: official acceptance conditions C1-C5.

Why this module exists
----------------------
The first round-3 delivery was written before the owner archived Muse's audit
originals in commit f85f3be. It therefore used a *presumed* mapping of P1-P7 /
C1-C5 and left three literal acceptance requirements unmet:

  * C2 - ``automation/AUTOMATION_PROMPT_V23.md`` §3 never spelled out the
    recovered_after_failed closeout (claim / status / ledger / errors.md).
  * C3 - V23 §4 never fixed a heartbeat interval, renewal cap, timeout exit,
    unique run_id semantics, or a WORKER_ID overlap enforcement mechanism.
  * C4 - the two N6 reference errors ("第 6 节" / "Issue 仅 5 个") were not
    corrected, and production CONFIG was (deliberately) not switched.

This module asserts the OFFICIAL text in ACCEPTANCE_CONDITIONS_C1_C5.md,
AUDIT_ROUND1_MUSE.md and AUDIT_ROUND2_MUSE.md against the delivered docs and
code, and provides a machine-checkable reverse control for the C2 closeout
contract (removing any one action turns the contract RED).

Pure offline: local text fixtures, temp dirs, in-memory CAS stores. No network,
no GitHub writes, no real business tasks, no paid APIs, no secrets, and NO
changes to main / workflow / production CONFIG / automations.

Run: python scripts/ai_team_acceptance_test.py
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_team_poll as poll            # noqa: E402 (single source of truth)
import claim_lease_v22 as v22          # noqa: E402 (compatibility shim)
from cas_harness import (              # noqa: E402
    SnapshotStore, StaleSnapshot, assert_single_winner, dumps, two_phase_race,
)

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "automation"
NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
WORKER = "workbuddy-hourly-01"
PATH = "tasks/a.md"
SHA = "a" * 40
QUEUE_REL = "automation/state/queue.json"
LEDGER_REL = "automation/state/processed.json"


def doc(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8")


def section(text: str, start: str, end: str) -> str:
    lo = text.index(start)
    hi = text.index(end, lo)
    return text[lo:hi]


def c2_contract_ok(plan: dict) -> bool:
    """The six official C2 closeout actions, as one decidable contract.

    Used for the reverse control below: mutate ONE action -> contract is RED.
    """
    return all((
        plan["decision"] == "recovered_after_failed",
        plan["result_confirmation"]["create_result"] is False,
        plan["result_confirmation"]["delete_result"] is False,
        plan["ledger"]["status"] == "failed",
        plan["status"]["action"] in ("keep_failed_terminal", "set_failed_terminal"),
        plan["claim_cleanup"]["removed"] == 1,
        plan["errors"]["append"] is True,
        plan["errors"]["counts_toward_breaker"] is False,
        "reason=recovered_after_failed_closed" in plan["errors"]["line"],
        "errors.md" in [w["path"] for w in plan["writes"]],
        plan["reexecution_blocked"] is True,
        plan["gate_after"] != "execute",
        plan["never_mark_completed"] is True,
        plan["task_terminal"] == "待审核",
    ))


def make_closeout_plan() -> dict:
    tmp = tempfile.TemporaryDirectory()
    try:
        root = Path(tmp.name)
        (root / "tasks").mkdir()
        (root / "results").mkdir()
        (root / "automation" / "state").mkdir(parents=True)
        task = ("# 隔离模拟任务\n\n- 负责人：WorkBuddy\n"
                "- 状态：失败（boundary_blocked）\n\n## 内容\n纯离线模拟。\n")
        (root / PATH).write_text(task, encoding="utf-8")
        run_id = poll.new_run_id(WORKER, PATH, SHA)
        q = {"version": 7, "generated_at": "2026-12-01T08:00:00Z",
             "items": [], "blocked": [],
             "claims": [{"path": PATH, "blob_sha": SHA, "worker": WORKER,
                         "claimed_at": "2026-12-01T11:30:00Z",
                         "run_id": run_id}],
             "policy": {}}
        p = {"version": 1, "items": []}
        return poll.recovered_failed_closeout_plan(
            root, q, p, PATH, SHA, WORKER, run_id=run_id,
            at="2026-12-01T12:00:00Z", task_text=task)
    finally:
        tmp.cleanup()


# ---------------------------------------------------------------------------
# 0. The official originals are archived and are the ONLY acceptance source
# ---------------------------------------------------------------------------
class OfficialSources(unittest.TestCase):
    def test_acceptance_conditions_are_archived_with_the_official_c5(self):
        text = doc("ACCEPTANCE_CONDITIONS_C1_C5.md")
        for token in ("C1", "C2", "C3", "C4", "C5", "CI 接线",
                      "Python 3.11", "verify", "workflow", "快照读到的 sha",
                      "WORKER_ID"):
            self.assertIn(token, text, f"official conditions missing {token!r}")
        self.assertIn("101/101", text)  # the original text is preserved verbatim

    def test_muse_round1_and_round2_originals_are_archived(self):
        r1 = doc("AUDIT_ROUND1_MUSE.md")
        r2 = doc("AUDIT_ROUND2_MUSE.md")
        for token in ("P1", "P7", "审核不通过"):
            self.assertIn(token, r1)
        for token in ("N1", "N6", "C1", "C6", "有条件通过"):
            self.assertIn(token, r2)

    def test_presumed_archives_are_not_treated_as_originals(self):
        for name in ("ROUND3_REMEDIATION_REPORT.md", "ROUND3_EVIDENCE_MAP.md"):
            text = doc(name)
            self.assertIn("f85f3bed7e91af3acaedd27c0ae63cd56fadb158", text)
            self.assertIn("ACCEPTANCE_CONDITIONS_C1_C5.md", text)
            self.assertIn("事实更正", text)


# ---------------------------------------------------------------------------
# 1. Official C2 - V23 §3 spells out all four closeout actions
# ---------------------------------------------------------------------------
class OfficialC2Closeout(unittest.TestCase):
    def test_v23_section3_writes_claim_status_ledger_and_errors(self):
        s3 = section(doc("AUTOMATION_PROMPT_V23.md"), "### 3.1", "## 4.")
        for token in ("recovered_after_failed", "绝不执行任务正文",
                      "结果确认", "台账更新", "任务状态", "claim 清理",
                      "errors.md", "counts_toward_breaker=false", "不计入",
                      "熔断", "重复执行防护", "CAS", "反向对照"):
            self.assertIn(token, s3, f"V23 §3.1 missing {token!r}")

    def test_full_prompt_and_config_draft_match_v23_section3(self):
        full = section(doc("AUTOMATION_PROMPT_V23_FULL.md"), "### 3.3", "## 4.")
        draft = section(doc("CONFIG_V23_DRAFT.md"), "## 6.", "## 7.")
        for text in (full, draft):
            for token in ("errors.md", "counts_toward_breaker=false",
                          "recovered_after_failed_closed", "任务状态"):
                self.assertIn(token, text)

    def test_closeout_contract_holds_and_reverse_control_turns_red(self):
        plan = make_closeout_plan()
        self.assertTrue(c2_contract_ok(plan), "C2 contract must be GREEN")

        # Reverse controls: removing ANY single action must turn it RED.
        no_errors = copy.deepcopy(plan)
        no_errors["writes"] = [w for w in no_errors["writes"]
                               if w["path"] != "errors.md"]
        self.assertFalse(c2_contract_ok(no_errors),
                          "removing errors.md audit must break the contract")

        counted = copy.deepcopy(plan)
        counted["errors"]["counts_toward_breaker"] = True
        self.assertFalse(c2_contract_ok(counted),
                         "counting closeout toward the breaker must break it")

        no_cleanup = copy.deepcopy(plan)
        no_cleanup["claim_cleanup"]["removed"] = 0
        self.assertFalse(c2_contract_ok(no_cleanup),
                         "removing claim cleanup must break the contract")

        reexecutes = copy.deepcopy(plan)
        reexecutes["gate_after"] = "execute"
        self.assertFalse(c2_contract_ok(reexecutes),
                         "allowing re-execution must break the contract")

        second_result = copy.deepcopy(plan)
        second_result["result_confirmation"]["create_result"] = True
        self.assertFalse(c2_contract_ok(second_result),
                         "creating a second result must break the contract")

    def test_errors_line_is_an_audit_record_not_a_new_failure(self):
        plan = make_closeout_plan()
        line = plan["errors"]["line"]
        self.assertTrue(line.startswith("- "))
        self.assertIn(f"worker={WORKER}", line)
        self.assertIn("task=tasks/a.md", line)
        self.assertFalse(plan["errors"]["counts_toward_breaker"])
        self.assertEqual(plan["errors"]["reason"],
                         "audit_only_not_a_new_failure")
        self.assertEqual(plan["errors"]["content"].count(line.strip()), 1)

    def test_gate_decision_and_closeout_stay_aligned(self):
        plan = make_closeout_plan()
        self.assertEqual(plan["decision"], "recovered_after_failed")
        self.assertEqual(plan["gate_after"], "recovered_after_failed")
        self.assertTrue(poll.ledger_blocks(plan["ledger"]["value"], PATH, SHA))
        self.assertTrue(callable(poll.gate_decision))


# ---------------------------------------------------------------------------
# 2. Official C3 - V23 §4 fixes interval / cap / run_id / overlap
# ---------------------------------------------------------------------------
class OfficialC3Lease(unittest.TestCase):
    def test_v23_section4_writes_all_four_items(self):
        s4 = section(doc("AUTOMATION_PROMPT_V23.md"), "## 4.", "## 5.")
        for token in ("HEARTBEAT_INTERVAL_SECONDS", "600",
                      "MAX_LEASE_RENEWALS", "12", "MAX_TASK_RUNTIME_SECONDS",
                      "14400", "timeout_exit", "超时", "new_run_id()",
                      "scope_id", "execution_identity", "不是「每次执行唯一」",
                      "WORKER_ID", "workbuddy-hourly-01", "overlapping_run",
                      "worker_overlap_decision", "零写入退出", "PAUSED"):
            self.assertIn(token, s4, f"V23 §4 missing {token!r}")
        self.assertEqual(poll.HEARTBEAT_INTERVAL_SECONDS, 600)
        self.assertEqual(poll.MAX_LEASE_RENEWALS, 12)
        self.assertEqual(poll.MAX_TASK_RUNTIME_SECONDS, 14400)
        self.assertEqual(
            poll.CLAIM_TTL_SECONDS +
            poll.MAX_LEASE_RENEWALS * poll.HEARTBEAT_INTERVAL_SECONDS,
            poll.MAX_TASK_RUNTIME_SECONDS,
            "C3 ladder: self-exit ceiling == earliest takeover moment")
        self.assertNotIn("18000", s4, "obsolete ceiling must be gone from V23")
        self.assertEqual(poll.OVERLAP_REASON, "overlapping_run")

    def test_full_prompt_and_config_draft_write_overlap_enforcement(self):
        full = doc("AUTOMATION_PROMPT_V23_FULL.md")
        draft = doc("CONFIG_V23_DRAFT.md")
        for text in (full, draft):
            for token in ("overlapping_run", "worker_overlap_decision",
                          "零写入退出", "I14"):
                self.assertIn(token, text)
        self.assertIn("I14", full)

    def test_second_live_instance_is_detected_with_zero_writes(self):
        first = {"path": PATH, "blob_sha": SHA, "worker": WORKER,
                 "claimed_at": "2026-12-01T11:30:00Z", "run_id": "run-first"}
        second = {**first, "path": "tasks/b.md", "blob_sha": "b" * 40,
                  "run_id": "run-second"}
        q = {"version": 3, "items": [], "blocked": [],
             "claims": [first, second], "policy": {}}
        before = json.dumps(q, sort_keys=True)
        self.assertEqual(
            poll.worker_overlap_decision(q, WORKER, "run-first", now=NOW),
            poll.OVERLAP_REASON)
        self.assertEqual(json.dumps(q, sort_keys=True), before,
                         "overlap precheck must be read-only")

    def test_simultaneous_starters_are_resolved_by_original_snapshot_cas(self):
        start = {"version": 3, "items": [{"path": PATH, "blob_sha": SHA}],
                 "blocked": [], "claims": [], "policy": {}}
        store = SnapshotStore(start)
        original_sha = store.sha

        def action(worker, snapshot, s):
            claimed = poll.claim_task_with_identity(
                snapshot.value, PATH, SHA, WORKER,
                at="2026-12-01T11:30:00Z")
            if claimed is None:
                raise StaleSnapshot("held")
            s.cas_write(snapshot, claimed, kind=f"start:{worker}")

        outcomes, snaps = two_phase_race(store, ("s1", "s2"), action)
        assert_single_winner(self, store, outcomes, snaps, original_sha)
        self.assertEqual(len(store.value["claims"]), 1)
        self.assertEqual(store.value["version"], start["version"] + 1)

    def test_gpt_accepted_muse_round3_14400_recommendation(self):
        """The 14400 change is traceable to Muse's independent calculation."""
        audit = doc("AUDIT_ROUND3_MUSE.md")
        self.assertIn("MAX_TASK_RUNTIME_SECONDS", audit)
        self.assertIn("14400", audit)
        self.assertIn("重叠窗口", audit)
        self.assertEqual(poll.MAX_TASK_RUNTIME_SECONDS, 14400)
        self.assertEqual(poll.HEARTBEAT_INTERVAL_SECONDS, 600)
        self.assertEqual(poll.MAX_LEASE_RENEWALS, 12)

    def test_shim_reexports_the_overlap_helpers_unchanged(self):
        for name in ("overlapping_run_detected", "worker_overlap_decision"):
            self.assertIs(getattr(poll, name), getattr(v22, name))
        self.assertEqual(poll.OVERLAP_REASON, v22.OVERLAP_REASON)


# ---------------------------------------------------------------------------
# 3. Official C4 - complete prompt, N6 corrections, boundaries
# ---------------------------------------------------------------------------
class OfficialC4AndBoundaries(unittest.TestCase):
    def test_n6_reference_errors_are_corrected_in_v23(self):
        text = doc("AUTOMATION_PROMPT_V23.md")
        self.assertIn("**第 8 节**", text)
        self.assertNotIn("`automation/REMEDIATION_REPORT.md` 第 6 节", text)
        self.assertIn("Issue #5 仅 1 条评论", text)
        # The stale N6 #2 claim must not survive as an unqualified assertion.
        self.assertNotIn(
            "**仓库内没有 Muse 审核意见的书面留痕**（PR #6 评论 7 条均为 OWNER，"
            "0 条 review，0 条 review thread，Issue 仅 5 个）", text)

    def test_full_prompt_is_self_contained_and_still_not_deployed(self):
        text = doc("AUTOMATION_PROMPT_V23_FULL.md")
        for token in ("I1", "I10", "I14", "第 0 步", "第 7 步", "摘要模板",
                      "未部署", "不部署", "TARGET_BRANCH", "WORKER_ID",
                      "HEARTBEAT_INTERVAL_SECONDS", "recovered_after_failed"):
            self.assertIn(token, text)
        self.assertGreater(len(text), 8000, "a standalone prompt cannot be a delta")

    def test_config_is_v23_on_test_branch_only_and_c5_wiring_bounded(self):
        # GPT pre-launch directive item 2 AUTHORISED updating CONFIG.md to v2.3
        # on the TEST BRANCH only. Flip the pre-authorisation assertion, keep
        # and strengthen every deployment / workflow boundary.
        config = doc("CONFIG.md")
        for token in ("v2.3", "未部署", "PAUSED", "main", "f119c49",
                      "14400", "AUTOMATION_PROMPT_V23_FULL.md",
                      "C6_LEGACY_RESULTS_PROVENANCE.md", "不标记最终通过"):
            self.assertIn(token, config, f"CONFIG.md missing {token!r}")
        self.assertNotIn("当前执行 v2，v2.2 未部署", config,
                         "obsolete v2.2 production statement must be gone")
        self.assertNotIn("当前执行 v2.3", config,
                         "v2.3 is NOT deployed / executing")
        self.assertNotIn("18000", config, "obsolete C3 ceiling must be gone")
        wf = (ROOT / ".github" / "workflows" / "ai-team-poll.yml").read_text(
            encoding="utf-8")
        # C5 (authorised 2026-12-01): verify runs the FULL suite on Python 3.11.
        self.assertIn("python-version: '3.11'", wf)
        self.assertIn("python scripts/run_all_tests.py", wf)
        self.assertNotIn("python scripts/ai_team_poll_test.py", wf,
                        "the single-module verify command must be gone")
        # Every other pre-C5 safety invariant stays intact.
        for token in ("contents: read", "contents: write",
                      "group: ai-team-poll", "cancel-in-progress: false",
                      "if: github.event_name == 'schedule'",
                      "if: github.event_name != 'schedule'", "ref: main",
                      "git add -- automation/state/queue.json automation/state/health.json",
                      "if: failure()",
                      "python scripts/persist_failure.py --root . --branch main"):
            self.assertIn(token, wf, f"pre-C5 workflow contract lost: {token}")
        self.assertNotIn("secrets.", wf)

    def test_c4_consistency_check_is_archived_and_bounded(self):
        text = doc("C4_CONFIG_CONSISTENCY_CHECK.md")
        for token in ("14400", "CONFIG.md", "AUTOMATION_PROMPT_V23_FULL.md",
                      "main", "PAUSED", "不标记最终通过", "I1..I14"):
            self.assertIn(token, text, f"C4 consistency record missing {token!r}")

    def test_c6_provenance_archive_exists_for_muse_review(self):
        text = doc("C6_LEGACY_RESULTS_PROVENANCE.md")
        for token in ("保留原始内容", "补充真实来源", "不得伪造历史验收结果",
                      "not_asserted", "08dd96b1", "57ad6474"):
            self.assertIn(token, text)

    def test_c4_second_item_and_c5_are_explicitly_not_claimed_as_passed(self):
        draft = doc("CONFIG_V23_DRAFT.md")
        report = doc("ROUND3_ACCEPTANCE_REPORT_C1_C4.md")
        for text in (draft, report):
            self.assertIn("C4", text)
            self.assertIn("C5", text)
        self.assertIn("等待", report)
        self.assertIn("不得宣告", report)
        self.assertIn("禁止切换生产", draft)
        # The historical report/draft keep their pre-authorisation wording;
        # the NEW config must explicitly refuse to mark C4 as finally passed.
        self.assertIn("阶段性", doc("CONFIG.md"))
        self.assertIn("未部署", doc("CONFIG.md"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
