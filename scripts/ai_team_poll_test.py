#!/usr/bin/env python3
"""Offline simulation tests for plan A. No network, no GitHub writes, no AI calls."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_team_poll as poll  # noqa: E402


def task(status: str, owner: str = "WorkBuddy", extra: str = "") -> str:
    return (
        f"# 测试任务\n\n- 负责人：{owner}\n- 状态：{status}\n\n"
        f"## 内容\n完成一项本地可执行的工作。\n{extra}\n"
    )


class PlanASimulation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "tasks").mkdir()
        (self.root / "automation" / "state").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def write_task(self, name: str, text: str) -> str:
        path = self.root / "tasks" / name
        path.write_text(text, encoding="utf-8")
        return f"tasks/{name}"

    def set_baseline(self, entries):
        poll.write_json(
            self.root / "automation" / "state" / "baseline.json",
            {"created_at": "2026-11-30T03:19:04Z", "files": entries},
        )

    def set_processed(self, entries):
        poll.write_json(
            self.root / "automation" / "state" / "processed.json",
            {"version": 1, "items": entries},
        )

    def test_git_blob_sha_is_stable_and_40_chars(self):
        sha = poll.git_blob_sha("hello\n")
        self.assertEqual(len(sha), 40)
        self.assertEqual(sha, poll.git_blob_sha("hello\n"))
        self.assertNotEqual(sha, poll.git_blob_sha("hello"))

    def test_field_parsing_supports_bold_and_colon_variants(self):
        text = "# t\n\n**负责人**: WorkBuddy\n- 状态: 待办\n"
        self.assertEqual(poll.read_field(text, poll.OWNER_FIELDS), "WorkBuddy")
        self.assertEqual(poll.read_field(text, poll.STATUS_FIELDS), "待办")

    def test_owner_is_strict_and_executor_field_does_not_count(self):
        self.write_task("a.md", "执行者：WorkBuddy\n状态：待办\n")
        self.write_task("b.md", "负责人：WorkBuddy 助手\n状态：待办\n")
        self.write_task("c.md", "负责人：Grok\n状态：待办\n文件整理与提交：WorkBuddy\n")
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        reasons = [item["reason"] for item in result["skipped"]]
        self.assertEqual(reasons.count("owner_not_workbuddy"), 3)

    def test_status_must_be_exactly_pending(self):
        self.write_task("a.md", task("待 Grok 执行"))
        self.write_task("b.md", task("进行中"))
        self.write_task("c.md", task("已完成"))
        self.write_task("d.md", "负责人：WorkBuddy\n")
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual(
            sorted({i["reason"] for i in result["skipped"]}),
            ["status_not_pending"],
        )

    def test_new_tasks_are_queued_for_both_pending_statuses(self):
        self.write_task("a.md", task("待办"))
        self.write_task("b.md", task("待执行"))
        result = poll.scan(self.root)
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual({i["status"] for i in result["items"]}, {"待办", "待执行"})
        self.assertTrue(all(i["owner"] == "WorkBuddy" for i in result["items"]))

    def test_readme_is_never_a_task(self):
        self.write_task("README.md", task("待办"))
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["skipped"][0]["reason"], "readme_not_a_task")

    def test_historical_baseline_files_are_excluded_even_when_edited(self):
        rel = self.write_task("old.md", task("待办"))
        self.set_baseline([{"path": rel, "blob_sha": "outdated-sha"}])
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["skipped"][0]["reason"], "historical_baseline")

    def test_historical_task_requires_explicit_opt_in(self):
        rel = self.write_task("old.md", task("待办", extra="自动执行: 允许\n"))
        self.set_baseline([{"path": rel, "blob_sha": "any"}])
        result = poll.scan(self.root)
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["path"], rel)

    def test_processed_ledger_prevents_repeat_execution(self):
        rel = self.write_task("a.md", task("待办"))
        sha = poll.git_blob_sha((self.root / "tasks" / "a.md").read_text(encoding="utf-8"))
        self.set_processed([{"path": rel, "blob_sha": sha}])
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["skipped"][0]["reason"], "already_processed")

    def test_sensitive_keywords_are_parked_for_human_approval(self):
        self.write_task("a.md", task("待办", extra="需要调用付费 API 并对外发送结果。\n"))
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["blocked"][0]["reason"], "needs_human_approval")

    def test_cas_claim_rejects_stale_sha(self):
        self.assertTrue(poll.claim("abc", "abc"))
        self.assertFalse(poll.claim("abc", "def"))
        self.assertFalse(poll.claim("", ""))

    def test_cas_revision_conflict_aborts_without_writing(self):
        self.write_task("a.md", task("待办"))
        poll.write_json(
            self.root / "automation" / "state" / "queue.json",
            {"version": 7, "generated_at": "", "items": [], "blocked": []},
        )
        code = poll.run(self.root, dry_run=False, expect_revision=3)
        self.assertEqual(code, 2)
        queue = json.loads(
            (self.root / "automation" / "state" / "queue.json").read_text(encoding="utf-8")
        )
        self.assertEqual(queue["version"], 7)

    def test_idempotent_rerun_does_not_bump_version(self):
        self.write_task("a.md", task("待办"))
        self.assertEqual(poll.run(self.root, False, None), 0)
        first = json.loads(
            (self.root / "automation" / "state" / "queue.json").read_text(encoding="utf-8")
        )
        self.assertEqual(poll.run(self.root, False, None), 0)
        second = json.loads(
            (self.root / "automation" / "state" / "queue.json").read_text(encoding="utf-8")
        )
        self.assertEqual(first["version"], second["version"])
        self.assertEqual(len(second["items"]), 1)

    def test_dry_run_writes_nothing(self):
        self.write_task("a.md", task("待办"))
        before = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*"))
        self.assertEqual(poll.run(self.root, True, None), 0)
        after = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*"))
        self.assertEqual(before, after)

    def test_failures_are_recorded_once_and_pause_after_three(self):
        with patch.object(poll, "scan", side_effect=RuntimeError("simulated failure")):
            codes = [poll.run(self.root, False, None) for _ in range(3)]
        self.assertEqual(codes, [1, 1, 1])
        health = json.loads(
            (self.root / "automation" / "state" / "health.json").read_text(encoding="utf-8")
        )
        self.assertTrue(health["paused"])
        self.assertEqual(health["consecutive_failures"], 3)
        errors = (self.root / "automation" / "state" / "errors.md").read_text(encoding="utf-8")
        self.assertEqual(len([line for line in errors.splitlines() if line.startswith("- ")]), 3)

    def test_paused_state_skips_all_scans(self):
        poll.write_json(
            self.root / "automation" / "state" / "health.json",
            {"consecutive_failures": 3, "paused": True},
        )
        self.write_task("a.md", task("待办"))
        self.assertEqual(poll.run(self.root, False, None), 0)
        self.assertFalse((self.root / "automation" / "state" / "queue.json").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
