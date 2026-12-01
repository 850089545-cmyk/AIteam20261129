#!/usr/bin/env python3
"""Offline simulation tests for plan A. No network, no GitHub writes, no AI calls."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from itertools import count
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_team_poll as poll  # noqa: E402
import persist_failure as pf  # noqa: E402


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
        # run() refuses to scan without these: a missing baseline silently
        # disables the historical-task rule, a missing ledger disables dedupe.
        self.set_baseline([])
        self.set_processed([])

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

    def queue(self) -> Path:
        return self.root / "automation" / "state" / "queue.json"

    def fake_clock(self):
        """A clock that visibly advances on every call.

        The original idempotency test passed only because two scans happened
        within the same second. This fake clock makes detected_at drift, so a
        regression that re-stamps unchanged tasks is guaranteed to fail.
        """
        ticks = count(1)
        return patch.object(
            poll, "now_iso",
            side_effect=lambda: f"2026-11-30T04:{next(ticks):02d}:00Z",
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

    def test_scan_clock_drift_is_reproduced_by_fake_clock(self):
        """Guard for the regression tests below: raw scans really do differ."""
        self.write_task("a.md", task("待执行"))
        with self.fake_clock():
            first = poll.scan(self.root)["items"][0]["detected_at"]
            second = poll.scan(self.root)["items"][0]["detected_at"]
        self.assertNotEqual(first, second)

    def test_repeated_scan_of_same_pending_task_is_change_free(self):
        """The required regression: same 待执行 task scanned twice at different
        times. The second scan must be changed=false, must not bump the queue
        version, and must leave nothing for the workflow commit step to commit.
        """
        self.write_task("a.md", task("待执行"))
        queue_path = self.queue()
        output = self.root / "github_output.txt"

        with patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}), self.fake_clock():
            self.assertEqual(poll.run(self.root, False, None), 0)
            first_bytes = queue_path.read_bytes()
            first = json.loads(first_bytes.decode("utf-8"))
            self.assertEqual(first["version"], 1)
            self.assertEqual(len(first["items"]), 1)
            self.assertEqual(first["items"][0]["status"], "待执行")
            first_seen = first["items"][0]["detected_at"]

            self.assertEqual(poll.run(self.root, False, None), 0)
            second_bytes = queue_path.read_bytes()
            second = json.loads(second_bytes.decode("utf-8"))
            lines = output.read_text(encoding="utf-8").splitlines()

        self.assertEqual(second["version"], first["version"])
        self.assertEqual(second["items"], first["items"])
        self.assertEqual(second["items"][0]["detected_at"], first_seen)
        self.assertEqual(second["generated_at"], first["generated_at"])
        self.assertEqual(second_bytes, first_bytes, "queue.json must be byte-identical")
        # The workflow commit step is gated by `if: steps.poll.outputs.changed
        # == 'true'` and `git diff --cached --quiet`. changed=false plus an
        # unchanged queue.json means no staged diff and therefore no commit.
        self.assertEqual(lines, ["changed=true", "changed=false"])

    def test_blocked_tasks_also_do_not_churn_on_repeated_scan(self):
        self.write_task("a.md", task("待执行", extra="需要调用付费 API。\n"))
        queue_path = self.queue()
        output = self.root / "github_output.txt"

        with patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}), self.fake_clock():
            self.assertEqual(poll.run(self.root, False, None), 0)
            first_bytes = queue_path.read_bytes()
            first = json.loads(first_bytes.decode("utf-8"))
            self.assertEqual(first["blocked"][0]["reason"], "needs_human_approval")
            self.assertEqual(poll.run(self.root, False, None), 0)
            second_bytes = queue_path.read_bytes()
            lines = output.read_text(encoding="utf-8").splitlines()

        self.assertEqual(second_bytes, first_bytes)
        self.assertEqual(lines, ["changed=true", "changed=false"])

    def test_real_change_still_bumps_version_once(self):
        """Stabilizing timestamps must not suppress genuine task changes."""
        self.write_task("a.md", task("待执行"))
        output = self.root / "github_output.txt"

        with patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}), self.fake_clock():
            poll.run(self.root, False, None)
            poll.run(self.root, False, None)
            before = json.loads(self.queue().read_text(encoding="utf-8"))
            self.write_task("b.md", task("待办"))
            poll.run(self.root, False, None)
            after = json.loads(self.queue().read_text(encoding="utf-8"))
            lines = output.read_text(encoding="utf-8").splitlines()

        self.assertEqual(before["version"], 1)
        self.assertEqual(after["version"], 2)
        self.assertEqual(len(after["items"]), 2)
        self.assertEqual(lines, ["changed=true", "changed=false", "changed=true"])

    def test_stabilize_only_reuses_matching_path_and_sha(self):
        previous = [{"path": "tasks/a.md", "blob_sha": "s1", "detected_at": "T0"}]
        unchanged = [{"path": "tasks/a.md", "blob_sha": "s1", "detected_at": "T1"}]
        edited = [{"path": "tasks/a.md", "blob_sha": "s2", "detected_at": "T1"}]
        poll.stabilize_detected_at(unchanged, previous, "T9")
        poll.stabilize_detected_at(edited, previous, "T9")
        self.assertEqual(unchanged[0]["detected_at"], "T0")
        self.assertEqual(edited[0]["detected_at"], "T9")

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

    def test_missing_baseline_refuses_to_scan_and_is_recorded(self):
        """A deleted baseline must fail loudly, never queue everything."""
        (self.root / "automation" / "state" / "baseline.json").unlink()
        self.write_task("a.md", task("待办"))
        output = self.root / "github_output.txt"
        with patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}):
            code = poll.run(self.root, False, None)
        self.assertEqual(code, 1)
        self.assertFalse(self.queue().exists(), "no queue may be written")
        lines = output.read_text(encoding="utf-8").splitlines()
        self.assertTrue(any(line.startswith("failure_message=") and "baseline.json" in line
                            for line in lines), lines)
        self.assertIn("changed=false", lines)
        health = json.loads(
            (self.root / "automation" / "state" / "health.json").read_text(encoding="utf-8")
        )
        self.assertEqual(health["consecutive_failures"], 1)
        errors = (self.root / "automation" / "state" / "errors.md").read_text(encoding="utf-8")
        self.assertIn("baseline.json", errors)

    def test_missing_processed_ledger_refuses_to_scan(self):
        (self.root / "automation" / "state" / "processed.json").unlink()
        self.write_task("a.md", task("待办"))
        self.assertEqual(poll.run(self.root, False, None), 1)
        self.assertFalse(self.queue().exists())

    def test_reset_failures_unpauses_and_the_next_run_scans_again(self):
        with patch.object(poll, "scan", side_effect=RuntimeError("simulated failure")):
            for _ in range(3):
                self.assertEqual(poll.run(self.root, False, None), 1)
        health = json.loads(
            (self.root / "automation" / "state" / "health.json").read_text(encoding="utf-8")
        )
        self.assertTrue(health["paused"])
        self.assertIn("paused_at", health)

        reset = poll.reset_failures(self.root, "unit test")
        self.assertFalse(reset["paused"])
        self.assertEqual(reset["consecutive_failures"], 0)
        self.assertNotIn("paused_at", reset)

        self.write_task("a.md", task("待办"))
        self.assertEqual(poll.run(self.root, False, None), 0)
        queue = json.loads(self.queue().read_text(encoding="utf-8"))
        self.assertEqual(queue["version"], 1)
        self.assertEqual(len(queue["items"]), 1)


class Conflict(Exception):
    """Stand-in for GitHub Contents API HTTP 409 on a stale blob sha."""


FIXED_CLOCK = "2026-11-30T05:00:00Z"


def dumps(value) -> str:
    """Byte-identical to poll.write_json, so CAS shas match on both sides."""
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


class SharedRepo:
    """Shared working tree for producer / consumer threads.

    Models GitHub's optimistic concurrency: every write presents the blob sha
    it read; a stale sha raises Conflict and writes NOTHING. A short lock
    covers each read and each compare-and-write (the API call is atomic), but
    snapshots are taken OUTSIDE the write critical section, so threads really
    do interleave and stale-write conflicts really do occur.
    """

    QUEUE = "automation/state/queue.json"
    LEDGER = "automation/state/processed.json"

    def __init__(self, root: Path):
        self.root = root
        self.lock = threading.RLock()
        self.writes = []
        self.conflicts = []
        self.queue_transitions = []

    def read(self, rel: str):
        with self.lock:
            path = self.root / rel
            text = path.read_text(encoding="utf-8") if path.exists() else ""
            return text, poll.git_blob_sha(text)

    def snapshot(self, rel: str = QUEUE):
        raw, sha = self.read(rel)
        return (json.loads(raw) if raw else None), sha

    @staticmethod
    def _version(text: str) -> int:
        return int(json.loads(text).get("version", 0)) if text else 0

    def _record_transition(self, kind: str, before: str, after: str) -> None:
        self.queue_transitions.append(
            (kind, self._version(before), self._version(after))
        )

    def cas_write(self, rel: str, content: str, expect_sha: str, kind: str) -> str:
        with self.lock:
            before, current_sha = self.read(rel)
            if expect_sha != current_sha:
                self.conflicts.append((kind, rel))
                self.writes.append((kind, rel, False, expect_sha, current_sha))
                raise Conflict(f"{kind}: stale sha for {rel}")
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            if rel == self.QUEUE:
                self._record_transition(kind, before, content)
            new_sha = poll.git_blob_sha(content)
            self.writes.append((kind, rel, True, expect_sha, new_sha))
            return new_sha

    def producer_tick(self, expect_revision: int | None = None) -> str:
        """The real plan-A producer: calls poll.run(), guarded by revision CAS."""
        with self.lock:
            before, _ = self.read(self.QUEUE)
            code = poll.run(self.root, dry_run=False, expect_revision=expect_revision)
            after, _ = self.read(self.QUEUE)
            if after != before:
                self._record_transition("producer", before, after)
            if code == 2:
                self.conflicts.append(("producer", self.QUEUE))
            return {0: "ok", 1: "error", 2: "conflict"}[code]

    def consumer_claim(self, queue, queue_sha, path: str, worker: str, at: str):
        if queue is None:
            return None
        entry = next(
            (item for item in queue.get("items", []) if item.get("path") == path), None
        )
        if entry is None:
            return None
        blob_sha = str(entry["blob_sha"])
        updated = poll.claim_task(queue, path, blob_sha, worker, at=at)
        if updated is None:
            return None
        try:
            self.cas_write(self.QUEUE, dumps(updated), queue_sha, f"claim:{worker}")
        except Conflict:
            return None
        return blob_sha

    def consumer_mark_in_progress(self, rel: str, expect_sha: str, worker: str):
        raw, current_sha = self.read(rel)
        if not poll.claim(expect_sha, current_sha):
            self.conflicts.append((f"status:{worker}", rel))
            return False
        try:
            self.cas_write(rel, poll.set_status(raw, "进行中"), expect_sha,
                           f"status:{worker}")
        except Conflict:
            return False
        return True

    def consumer_complete(self, path: str, blob_sha: str, worker: str) -> bool:
        queue, queue_sha = self.snapshot()
        updated = poll.complete_task(queue, path, blob_sha, worker)
        if updated is None:
            return False
        try:
            self.cas_write(self.QUEUE, dumps(updated), queue_sha, f"complete:{worker}")
        except Conflict:
            return False
        return True

    def append_ledger(self, path, blob_sha, ledger_snapshot, ledger_sha, worker):
        ledger = (
            json.loads(json.dumps(ledger_snapshot))
            if ledger_snapshot else {"version": 0, "items": []}
        )
        ledger.setdefault("items", []).append({"path": path, "blob_sha": blob_sha})
        ledger["version"] = int(ledger.get("version", 0)) + 1
        try:
            self.cas_write(self.LEDGER, dumps(ledger), ledger_sha, f"ledger:{worker}")
        except Conflict:
            return False
        return True


class ProducerConsumerConcurrency(unittest.TestCase):
    """Concurrent producer (Actions poll) vs consumer (WorkBuddy hourly).

    All threads share one real temporary working tree. Every write is a CAS on
    a git blob sha, exactly like GitHub's create_or_update_file. No network,
    no GitHub writes, no AI calls, no deletions.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "tasks").mkdir()
        (self.root / "automation" / "state").mkdir(parents=True)
        poll.write_json(self.root / "automation" / "state" / "baseline.json", {"files": []})
        poll.write_json(
            self.root / "automation" / "state" / "processed.json",
            {"version": 1, "items": []},
        )
        self.repo = SharedRepo(self.root)
        self._clock = patch.object(poll, "now_iso", return_value=FIXED_CLOCK)
        self._out = patch.object(poll, "emit_output", lambda *a, **k: None)
        self._clock.start()
        self._out.start()

    def tearDown(self):
        self._out.stop()
        self._clock.stop()
        self.tmp.cleanup()

    def write_task(self, name, status="待执行", owner="WorkBuddy", extra=""):
        (self.root / "tasks" / name).write_text(
            task(status, owner, extra), encoding="utf-8"
        )
        return f"tasks/{name}"

    def queue_bytes(self):
        return (self.root / SharedRepo.QUEUE).read_bytes()

    def queue(self):
        return json.loads(self.queue_bytes().decode("utf-8"))

    def seed_steady_queue(self):
        for name in ("a.md", "b.md", "c.md"):
            self.write_task(name)
        self.assertEqual(self.repo.producer_tick(), "ok")
        queue = self.queue()
        self.assertEqual(queue["version"], 1)
        self.assertEqual(len(queue["items"]), 3)
        return queue

    def test_set_status_changes_only_the_status_line(self):
        original = task("待执行", extra="## 备注\n保留这一行。\n")
        updated = poll.set_status(original, "进行中")
        self.assertEqual(poll.read_field(updated, poll.STATUS_FIELDS), "进行中")
        self.assertIn("保留这一行。", updated)
        self.assertEqual(updated.count("\n"), original.count("\n"))
        self.assertNotEqual(poll.git_blob_sha(updated), poll.git_blob_sha(original))
        self.assertEqual(poll.set_status(original, "进行中"), updated)
        self.assertEqual(poll.set_status("无状态字段\n", "进行中"), "无状态字段\n")

    def test_claim_task_is_pure_exclusive_and_version_safe(self):
        base = self.seed_steady_queue()
        untouched = json.loads(json.dumps(base))
        entry = next(i for i in base["items"] if i["path"] == "tasks/a.md")
        first = poll.claim_task(base, "tasks/a.md", entry["blob_sha"], "w1", at="T1")
        self.assertIsNotNone(first)
        self.assertEqual(first["version"], base["version"] + 1)
        self.assertEqual(base, untouched, "the input queue must never be mutated")
        self.assertIsNone(
            poll.claim_task(first, "tasks/a.md", entry["blob_sha"], "w2", at="T2")
        )
        self.assertIsNone(poll.claim_task(base, "tasks/a.md", "stale-sha", "w3"))
        self.assertIsNone(poll.claim_task(base, "tasks/missing.md", "x", "w3"))
        self.assertIsNone(poll.complete_task(first, "tasks/a.md", entry["blob_sha"], "w2"))
        done = poll.complete_task(first, "tasks/a.md", entry["blob_sha"], "w1")
        self.assertIsNotNone(done)
        self.assertEqual(done["version"], first["version"] + 1)
        self.assertEqual(done["claims"], [])

    def test_producer_preserve_claims_keeps_new_tasks_and_inflight_claim(self):
        base = self.seed_steady_queue()
        entry = next(i for i in base["items"] if i["path"] == "tasks/a.md")
        claimed = poll.claim_task(base, "tasks/a.md", entry["blob_sha"], "w1", at="T1")
        self.write_task("d.md", status="待办")
        merged = poll.preserve_claims(claimed, poll.scan(self.root))
        self.assertEqual(merged["claims"], claimed["claims"])
        self.assertEqual(
            {i["path"] for i in merged["items"]},
            {"tasks/b.md", "tasks/c.md", "tasks/d.md"},
        )
        self.assertIn(
            {"path": "tasks/a.md", "reason": poll.CLAIM_REASON}, merged["skipped"]
        )

    def test_concurrent_consumers_only_one_wins_the_claim(self):
        """Real threads: 3 consumers read the SAME snapshot, then race to write."""
        base = self.seed_steady_queue()
        before = self.queue_bytes()
        read_barrier = threading.Barrier(3)
        write_barrier = threading.Barrier(3)
        workers = ("w1", "w2", "w3")

        def job(worker):
            read_barrier.wait()
            queue, sha = self.repo.snapshot()
            write_barrier.wait()
            return self.repo.consumer_claim(
                queue, sha, "tasks/a.md", worker, at="2026-11-30T05:01:00Z"
            )

        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(job, workers))

        winners = [w for w, ok in zip(workers, results) if ok]
        self.assertEqual(len(winners), 1, "exactly one consumer may win a claim")
        self.assertEqual(len(self.repo.conflicts), 2)
        queue = self.queue()
        self.assertEqual(queue["version"], base["version"] + 1)
        self.assertEqual(len(queue["claims"]), 1)
        self.assertEqual(queue["claims"][0]["path"], "tasks/a.md")
        self.assertEqual(queue["claims"][0]["worker"], winners[0])
        self.assertEqual(queue["items"], base["items"], "claim must not overwrite items")
        self.assertEqual(queue["generated_at"], base["generated_at"])
        self.assertNotEqual(self.queue_bytes(), before)

    def test_producer_scan_never_overwrites_an_inflight_claim(self):
        base = self.seed_steady_queue()
        snapshot, sha = self.repo.snapshot()
        blob_sha = self.repo.consumer_claim(
            snapshot, sha, "tasks/a.md", "w1", at="2026-11-30T05:01:00Z"
        )
        self.assertIsNotNone(blob_sha)
        claimed_bytes = self.queue_bytes()
        claimed = self.queue()
        self.assertEqual(claimed["version"], base["version"] + 1)

        # Stale producer revision -> abandon the round, write nothing.
        self.assertEqual(self.repo.producer_tick(expect_revision=1), "conflict")
        self.assertEqual(self.queue_bytes(), claimed_bytes)
        self.assertEqual(self.queue()["claims"], claimed["claims"])

        # Status change AND a new task land before the producer's next tick.
        self.assertTrue(self.repo.consumer_mark_in_progress("tasks/a.md", blob_sha, "w1"))
        self.write_task("d.md", status="待办")
        self.assertEqual(self.repo.producer_tick(expect_revision=2), "ok")
        merged = self.queue()
        self.assertEqual(merged["version"], 3)
        self.assertEqual(merged["claims"], claimed["claims"], "claim survived the rewrite")
        self.assertEqual(
            {i["path"] for i in merged["items"]},
            {"tasks/b.md", "tasks/c.md", "tasks/d.md"},
        )
        self.assertEqual(
            [i["reason"] for i in poll.scan(self.root)["skipped"]
             if i["path"] == "tasks/a.md"],
            ["status_not_pending"],
        )
        stable = self.queue_bytes()
        self.assertEqual(self.repo.producer_tick(expect_revision=3), "ok")
        self.assertEqual(self.queue_bytes(), stable, "next poll is still change-free")
        self.assertEqual(self.queue()["version"], 3)

    def test_stale_blob_sha_blocks_status_overwrite(self):
        base = self.seed_steady_queue()
        snapshot, sha = self.repo.snapshot()
        blob_sha = self.repo.consumer_claim(
            snapshot, sha, "tasks/a.md", "w1", at="2026-11-30T05:01:00Z"
        )
        self.assertTrue(self.repo.consumer_mark_in_progress("tasks/a.md", blob_sha, "w1"))
        first_write = (self.root / "tasks" / "a.md").read_bytes()
        others = {
            name: (self.root / "tasks" / name).read_bytes()
            for name in ("b.md", "c.md")
        }
        self.assertFalse(
            self.repo.consumer_mark_in_progress("tasks/a.md", blob_sha, "w2"),
            "a stale blob sha must behave like HTTP 409",
        )
        self.assertEqual((self.root / "tasks" / "a.md").read_bytes(), first_write)
        self.assertEqual(
            poll.read_field(first_write.decode("utf-8"), poll.STATUS_FIELDS), "进行中"
        )
        for name, data in others.items():
            self.assertEqual((self.root / "tasks" / name).read_bytes(), data)
        self.assertEqual(
            poll.scan(self.root)["items"],
            [i for i in base["items"] if i["path"] != "tasks/a.md"],
        )

    def test_mixed_concurrent_rounds_preserve_all_invariants(self):
        """Multi-round race: no lost updates, no duplicate claims, no clobber."""
        self.seed_steady_queue()
        self.write_task("d.md", status="待办")
        self.assertEqual(self.repo.producer_tick(), "ok")
        start = self.queue()
        self.assertEqual(start["version"], 2)
        self.assertEqual(len(start["items"]), 4)

        targets = {"w1": "tasks/a.md", "w2": "tasks/b.md", "w3": "tasks/c.md"}
        read_barrier = threading.Barrier(3)
        write_barrier = threading.Barrier(3)

        def first_round(worker):
            read_barrier.wait()
            queue, sha = self.repo.snapshot()
            write_barrier.wait()
            return self.repo.consumer_claim(queue, sha, targets[worker], worker, at="T1")

        with ThreadPoolExecutor(max_workers=3) as pool:
            first = dict(zip(targets, pool.map(first_round, targets)))
        self.assertEqual(len([v for v in first.values() if v]), 1)
        mid = self.queue()
        self.assertEqual(mid["version"], 3)
        self.assertEqual(len(mid["claims"]), 1)
        self.assertEqual(mid["items"], start["items"], "no producer update was lost")

        # Conflicting writers abandon THAT round; a later cycle re-reads first.
        for worker in [w for w, ok in first.items() if not ok]:
            queue, sha = self.repo.snapshot()
            self.assertIsNotNone(
                self.repo.consumer_claim(queue, sha, targets[worker], worker, at="T2")
            )
        after_claims = self.queue()
        self.assertEqual(after_claims["version"], 5)
        self.assertEqual({c["worker"] for c in after_claims["claims"]}, set(targets))
        self.assertEqual({c["path"] for c in after_claims["claims"]}, set(targets.values()))
        self.assertEqual(after_claims["items"], start["items"])

        self.assertEqual(self.repo.producer_tick(expect_revision=5), "ok")
        final = self.queue()
        self.assertEqual(final["version"], 6)
        self.assertEqual(final["claims"], after_claims["claims"])
        self.assertEqual({i["path"] for i in final["items"]}, {"tasks/d.md"})
        self.assertTrue(
            all(to == frm + 1 for _, frm, to in self.repo.queue_transitions),
            "every successful queue write must bump version by exactly one",
        )
        self.assertEqual(
            len(self.repo.queue_transitions), final["version"],
            "no lost or duplicated queue update",
        )

    def test_concurrent_processed_ledger_writes_do_not_lose_entries(self):
        base = self.seed_steady_queue()
        pairs = {
            "w1": ("tasks/a.md", base["items"][0]["blob_sha"]),
            "w2": ("tasks/b.md", base["items"][1]["blob_sha"]),
        }
        poll.write_json(self.root / SharedRepo.LEDGER, {"version": 1, "items": []})
        read_barrier = threading.Barrier(2)
        write_barrier = threading.Barrier(2)

        def job(worker):
            read_barrier.wait()
            ledger, sha = self.repo.snapshot(SharedRepo.LEDGER)
            write_barrier.wait()
            return self.repo.append_ledger(*pairs[worker], ledger, sha, worker)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(job, pairs))
        self.assertEqual(results.count(True), 1)
        ledger_path = self.root / SharedRepo.LEDGER
        first = json.loads(ledger_path.read_text(encoding="utf-8"))
        self.assertEqual(len(first["items"]), 1)
        loser = "w2" if results[0] else "w1"
        ledger, sha = self.repo.snapshot(SharedRepo.LEDGER)
        self.assertTrue(self.repo.append_ledger(*pairs[loser], ledger, sha, loser))
        final = json.loads(ledger_path.read_text(encoding="utf-8"))
        self.assertEqual({i["path"] for i in final["items"]}, set(p[0] for p in pairs.values()))
        self.assertEqual(final["version"], 3)

    def test_concurrency_never_deletes_files(self):
        self.seed_steady_queue()
        before = {
            p.relative_to(self.root).as_posix()
            for p in self.root.rglob("*") if p.is_file()
        }
        snapshot, sha = self.repo.snapshot()
        blob_sha = self.repo.consumer_claim(snapshot, sha, "tasks/a.md", "w1", at="T1")
        self.assertTrue(self.repo.consumer_mark_in_progress("tasks/a.md", blob_sha, "w1"))
        self.write_task("e.md", status="待办")
        self.assertEqual(self.repo.producer_tick(), "ok")
        after = {
            p.relative_to(self.root).as_posix()
            for p in self.root.rglob("*") if p.is_file()
        }
        self.assertTrue(before.issubset(after), "no file may be removed")
        self.assertIn("tasks/e.md", after)


class ClaimRecovery(unittest.TestCase):
    """Lease semantics: an interrupted claim must be resumable, never duplicated."""

    NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "results").mkdir()
        self.q = {
            "version": 3,
            "items": [{"path": "tasks/a.md", "blob_sha": "SHA_A"}],
            "blocked": [],
            "claims": [],
            "policy": {},
        }

    def tearDown(self):
        self.tmp.cleanup()

    def claim(self, worker, age_seconds, **extra):
        at = (self.NOW - timedelta(seconds=age_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
        entry = {
            "path": "tasks/a.md", "blob_sha": "SHA_A",
            "worker": worker, "claimed_at": at, **extra,
        }
        self.q["claims"] = [entry]
        return self.q

    def test_fresh_claim_is_a_live_lease_and_is_not_stale(self):
        self.claim("w1", 60)
        self.assertEqual(
            poll.classify_claim(self.q, "tasks/a.md", "SHA_A", "w1", self.NOW),
            "own_fresh",
        )
        self.assertFalse(poll.claim_is_stale(self.q["claims"][0], self.NOW))

    def test_expired_own_claim_becomes_resumable(self):
        self.claim("w1", poll.CLAIM_TTL_SECONDS + 1)
        self.assertEqual(
            poll.classify_claim(self.q, "tasks/a.md", "SHA_A", "w1", self.NOW),
            "own_stale",
        )

    def test_missing_timestamp_is_stale_not_a_permanent_lock(self):
        self.q["claims"] = [{"path": "tasks/a.md", "blob_sha": "SHA_A", "worker": "w1"}]
        self.assertTrue(poll.claim_is_stale(self.q["claims"][0], self.NOW))
        self.assertEqual(
            poll.classify_claim(self.q, "tasks/a.md", "SHA_A", "w1", self.NOW),
            "own_stale",
        )

    def test_other_worker_fresh_claim_is_never_touched(self):
        self.claim("w2", 60)
        self.assertEqual(
            poll.classify_claim(self.q, "tasks/a.md", "SHA_A", "w1", self.NOW),
            "other_fresh",
        )
        self.assertIsNone(
            poll.takeover_claim(self.q, "tasks/a.md", "SHA_A", "w1",
                                at=self.NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), now=self.NOW)
        )

    def test_renew_own_stale_claim_keeps_other_claims_and_preserves_purity(self):
        self.claim("w1", poll.CLAIM_TTL_SECONDS + 1)
        self.q["claims"].append({
            "path": "tasks/b.md", "blob_sha": "SHA_B",
            "worker": "w2", "claimed_at": "2026-12-01T11:59:00Z",
        })
        before = json.loads(json.dumps(self.q))
        stamp = self.NOW.strftime("%Y-%m-%dT%H:%M:%SZ")
        renewed = poll.renew_claim(self.q, "tasks/a.md", "SHA_A", "w1", at=stamp)
        self.assertEqual(before, self.q, "input must not be mutated")
        self.assertEqual(renewed["version"], 4)
        self.assertEqual(renewed["claims"][0]["claimed_at"], stamp)
        self.assertEqual(renewed["claims"][0]["renewed_at"], stamp)
        self.assertEqual(renewed["claims"][1], before["claims"][1])
        self.assertEqual(
            poll.classify_claim(renewed, "tasks/a.md", "SHA_A", "w1", self.NOW),
            "own_fresh",
        )

    def test_takeover_of_expired_foreign_claim_is_auditable_and_exclusive(self):
        self.claim("w2", poll.CLAIM_TTL_SECONDS + 5)
        before = json.loads(json.dumps(self.q))
        stamp = self.NOW.strftime("%Y-%m-%dT%H:%M:%SZ")
        taken = poll.takeover_claim(self.q, "tasks/a.md", "SHA_A", "w1", at=stamp, now=self.NOW)
        self.assertEqual(before, self.q)
        self.assertEqual(taken["version"], 4)
        self.assertEqual(taken["claims"][0]["taken_over_from"], "w2")
        self.assertEqual(taken["claims"][0]["worker"], "w1")
        self.assertEqual(taken["claims"][0]["claimed_at"], stamp)
        self.assertEqual(len(taken["claims"]), 1)
        self.assertIsNone(
            poll.takeover_claim(taken, "tasks/a.md", "SHA_A", "w1", at=stamp),
            "cannot take over your own claim",
        )

    def test_processed_ledger_is_an_idempotency_gate(self):
        processed = {"items": [
            {"path": "tasks/a.md", "blob_sha": "SHA_A", "status": "executed"}
        ]}
        self.assertTrue(poll.already_executed(processed, "tasks/a.md", "SHA_A"))
        self.assertFalse(poll.already_executed(processed, "tasks/a.md", "SHA_B"))
        failed = {"items": [
            {"path": "tasks/a.md", "blob_sha": "SHA_A", "status": "failed"}
        ]}
        self.assertFalse(poll.already_executed(failed, "tasks/a.md", "SHA_A"))

    def test_prior_result_detection_prevents_duplicate_execution(self):
        self.assertIsNone(poll.find_prior_result(self.root, "tasks/a.md", "SHA_A"))
        marker = self.root / "results" / "a-20261201T100000Z.md"
        marker.write_text(
            "task=tasks/a.md\nblob_sha=SHA_A\n", encoding="utf-8"
        )
        self.assertEqual(
            poll.find_prior_result(self.root, "tasks/a.md", "SHA_A"),
            "results/a-20261201T100000Z.md",
        )
        self.assertIsNone(poll.find_prior_result(self.root, "tasks/a.md", "SHA_B"))
        deterministic = self.root / "results" / "b-SHA_A1234567.md"
        deterministic.write_text("other metadata\n", encoding="utf-8")
        self.assertEqual(
            poll.find_prior_result(self.root, "tasks/b.md", "SHA_A1234567890"),
            "results/b-SHA_A1234567.md",
        )


class PersistFailureLogic(unittest.TestCase):
    """Pure helpers used by the CAS-retry failure persistence script."""

    def test_append_error_is_idempotent_and_only_appends(self):
        existing = "# log\n\n- 2026-12-01T10:00:00Z | first\n"
        once = pf.append_error(existing, "second", "2026-12-01T11:00:00Z")
        twice = pf.append_error(once, "second", "2026-12-01T11:00:00Z")
        self.assertEqual(once, twice)
        self.assertTrue(once.startswith(existing))
        self.assertIn("- 2026-12-01T11:00:00Z | second\n", once)

    def test_bump_health_counts_from_the_supplied_remote_value(self):
        remote = json.dumps({"consecutive_failures": 2, "paused": False,
                             "max_consecutive_failures": 3})
        result = json.loads(pf.bump_health(remote, "boom", "2026-12-01T12:00:00Z", 3))
        self.assertEqual(result["consecutive_failures"], 3)
        self.assertTrue(result["paused"])
        self.assertEqual(result["paused_at"], "2026-12-01T12:00:00Z")
        self.assertEqual(result["last_error"], "boom")

    def test_bump_health_keeps_an_existing_pause_timestamp(self):
        remote = json.dumps({"consecutive_failures": 3, "paused": True,
                             "paused_at": "2026-12-01T09:00:00Z"})
        result = json.loads(pf.bump_health(remote, "again", "2026-12-01T12:00:00Z", 3))
        self.assertEqual(result["paused_at"], "2026-12-01T09:00:00Z")
        self.assertEqual(result["consecutive_failures"], 4)

    def test_emit_failure_reaches_github_output_even_on_failure(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "output"
            with patch.dict(os.environ, {"GITHUB_OUTPUT": str(out)}):
                poll.emit_failure("missing state file(s): baseline.json")
            self.assertEqual(
                out.read_text(encoding="utf-8"),
                "failure_message=missing state file(s): baseline.json\n",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
