#!/usr/bin/env python3
"""PR #6 offline audit tests - 2026-12-01 (re-based on v2.2 head 4427b55).

Scope and safety
----------------
Pure offline. No network, no GitHub API, no task execution, no paid API,
no automation changes, no Secrets, no writes to ``main``. The only external
process used is local ``git`` against a temporary bare repository, which is
how ``scripts/persist_failure.py`` is replayed without contacting GitHub.

What this module adds on top of the branch's own 45 + 24 tests
-------------------------------------------------------------
1. Static contract checks on the shipped v2.2 prompt / CONFIG / workflow.
2. A differential check between the two claim-lease implementations on the
   branch (``ai_team_poll.py`` v2.1 helpers vs ``claim_lease_v22.py``).
3. An in-memory model of the v2.2 consumer preflight, candidate set and
   §4.1 gate ORDER. This is where a remaining, previously unreported
   deadlock lives: a task interrupted after §5 (status=进行中) can never
   reach ``resume_in_progress``.
4. A committed, reproducible local-git replay of the failure-persistence
   concurrency claims made in ``automation/CLOSURE_TEST_REPORT.md``
   (the original ``.prompt-v2/`` harness is NOT in the repository).

``test_GAP_*`` tests deliberately assert the CURRENT (defective) behaviour.
They are characterization tests, not endorsements: once the corresponding
issue is fixed, invert the assertion and rename the test.

Run: python scripts/pr6_offline_audit_test.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_team_poll as poll            # noqa: E402  (v2.1 producer helpers)
import claim_lease_v22 as v22          # noqa: E402  (v2.2 reference impl)
import persist_failure as pf           # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
WORKER = "workbuddy-hourly-01"


def repo_text(rel: str) -> str:
    return (REPO_ROOT / rel).read_text(encoding="utf-8")


def task_text(status: str = "待办", owner: str = "WorkBuddy") -> str:
    return (
        f"# 离线审计模拟任务\n\n- 负责人：{owner}\n- 状态：{status}\n\n"
        "## 内容\n仅用于离线审计，不是真实业务任务。\n"
    )


# ---------------------------------------------------------------------------
# 1. Static / differential contract checks
# ---------------------------------------------------------------------------

class ShippedContract(unittest.TestCase):
    """What the PR branch actually ships at head 4427b55."""

    def test_v22_prompt_declares_undeployed_and_carries_recovery_contract(self):
        text = repo_text("automation/AUTOMATION_PROMPT.md")
        for token in (
            "v2.2", "未部署 v2.2", "CLAIM_TTL_SECONDS", "CLOCK_SKEW_TOLERANCE_SECONDS",
            "I11", "I12", "I13", "2.1 候选集构造", "recovery_candidates",
            "residual_claim", "I1..I13", "确定性命名",
        ):
            self.assertIn(token, text, f"v2.2 prompt is missing {token!r}")

    def test_config_states_v2_deployed_and_v22_not_and_lists_pending_items(self):
        config = repo_text("automation/CONFIG.md")
        self.assertIn("当前执行 v2，v2.2 未部署", config)
        self.assertIn("仍是 v2.1 参考实现", config)
        self.assertIn("尚未接入 CI", config)

    def test_workflow_static_safety_contract(self):
        wf = repo_text(".github/workflows/ai-team-poll.yml")
        self.assertIn("contents: read", wf)
        self.assertIn("contents: write", wf)
        self.assertIn("group: ai-team-poll", wf)
        self.assertIn("cancel-in-progress: false", wf)
        self.assertIn("if: github.event_name == 'schedule'", wf)
        self.assertIn("python scripts/ai_team_poll_test.py", wf)
        self.assertIn("python scripts/ai_team_poll.py --root . --dry-run", wf)
        self.assertIn("git add -- automation/state/queue.json automation/state/health.json", wf)
        self.assertIn("if: failure()", wf)
        self.assertIn("python scripts/persist_failure.py --root . --branch main", wf)
        self.assertNotIn("secrets.", wf, "workflow must not reference Secrets")

    def test_GAP_new_offline_suites_are_not_wired_into_ci(self):
        """F2 in V22_TEST_REPORT: 24 + this suite run only by hand."""
        wf = repo_text(".github/workflows/ai-team-poll.yml")
        self.assertTrue((REPO_ROOT / "scripts/ai_team_recovery_test.py").exists())
        self.assertNotIn("ai_team_recovery_test.py", wf)
        self.assertNotIn("pr6_offline_audit_test.py", wf)
        self.assertIn("run: python scripts/ai_team_poll_test.py", wf)
        self.assertIn("run: python scripts/ai_team_poll.py --root . --dry-run", wf)
        self.assertNotIn("ai_team_recovery_test.py", wf)
        self.assertNotIn("pr6_offline_audit_test.py", wf)

    def test_GAP_two_claim_lease_implementations_disagree_on_future_timestamp(self):
        """F1 in V22_TEST_REPORT: ai_team_poll.py was never synced."""
        future = (NOW + timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
        claim = {"path": "tasks/x.md", "blob_sha": "a" * 40,
                 "worker": WORKER, "claimed_at": future}
        self.assertFalse(
            poll.claim_is_stale(claim, now=NOW),
            "v2.1 helper pins a future-dated lease forever",
        )
        self.assertTrue(v22.claim_is_stale(claim, now=NOW))
        self.assertFalse(hasattr(poll, "recovery_candidates"))
        self.assertTrue(hasattr(v22, "recovery_candidates"))

    def test_GAP_v22_prompt_and_config_disagree_on_requeue_of_in_progress(self):
        """v2.2 §4.1 #4 promises a re-enqueue that CONFIG §2.3 forbids."""
        prompt = repo_text("automation/AUTOMATION_PROMPT.md")
        config = repo_text("automation/CONFIG.md")
        self.assertIn("生产者下一轮用新 sha 重新入队", prompt)
        self.assertIn("它永远不是生产者的入队条件", config)

    def test_GAP_closure_report_cites_harness_files_that_are_not_in_the_repo(self):
        """The 24-payload / 4-scenario evidence cannot be reproduced by CI."""
        report = repo_text("automation/CLOSURE_TEST_REPORT.md")
        missing = []
        for rel in (
            ".prompt-v2/closure_gen.py",
            ".prompt-v2/failure_concurrency_harness.py",
        ):
            self.assertIn(rel, report)
            if not (REPO_ROOT / rel).exists():
                missing.append(rel)
        self.assertEqual(len(missing), 2, "harness unexpectedly present; update this test")

    def test_GAP_legacy_results_do_not_satisfy_the_marker_contract(self):
        results = sorted((REPO_ROOT / "results").glob("*.md"))
        legacy = [
            p for p in results
            if "task=" not in p.read_text(encoding="utf-8")
            or "blob_sha=" not in p.read_text(encoding="utf-8")
        ]
        self.assertTrue(legacy, "expected at least one legacy result without markers")
        for path in legacy:
            self.assertIsNone(
                v22.find_prior_result(REPO_ROOT, "tasks/" + path.stem + ".md",
                                      "0" * 40)
            )


# ---------------------------------------------------------------------------
# 2. Faithful (small) model of v2.2 preflight / candidate set / §4.1 gates
# ---------------------------------------------------------------------------

def v22_candidates(queue: dict, worker: str = WORKER,
                   now: datetime = NOW) -> list[dict]:
    """I13: CANDIDATES = Q_ITEMS ∪ recovery_candidates(Q_CLAIMS, WORKER_ID)."""
    items = [
        {"path": str(i.get("path")), "blob_sha": str(i.get("blob_sha")),
         "source": "queue_item"}
        for i in queue.get("items", [])
    ]
    return items + v22.recovery_candidates(queue, worker, now=now)


def v22_gates(candidate: dict, text: str, root: Path,
              processed: dict | None = None) -> str:
    """§4.1 gate outcomes, evaluated IN ORDER (order is the bug)."""
    path, claim_sha = candidate["path"], candidate["blob_sha"]
    status = poll.read_field(text, poll.STATUS_FIELDS)
    terminal = status in ("待审核", "已完成") or status.startswith("失败")

    if v22.already_executed(processed or {"items": []}, path, claim_sha):
        return "recovered_after_execute"                       # gate 1
    if v22.find_prior_result(root, path, claim_sha):
        return "recovered_after_result"                        # gate 2
    if terminal:
        return "recovered_after_terminal"                      # gate 3
    current_sha = v22.git_blob_sha(text)
    if (candidate["source"] == "residual_claim"
            and current_sha != claim_sha and not terminal):
        return "content_changed"                               # gate 4
    if status == "进行中":
        return "resume_in_progress"                            # gate 5
    return "execute"                                           # gate 6


class ConsumerV22Reachability(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "tasks").mkdir()
        (self.root / "automation" / "state").mkdir(parents=True)
        (self.root / "results").mkdir()
        poll.write_json(self.root / "automation/state/baseline.json", {"files": []})
        poll.write_json(self.root / "automation/state/processed.json",
                        {"version": 1, "items": []})
        self._out = patch.object(poll, "emit_output", lambda *a, **k: None)
        self._out.start()

    def tearDown(self):
        self._out.stop()
        self.tmp.cleanup()

    def task_file(self, text: str, name: str = "audit.md") -> str:
        (self.root / "tasks" / name).write_text(text, encoding="utf-8")
        return f"tasks/{name}"

    def queue(self) -> dict:
        return poll.load_json(self.root / "automation/state/queue.json", {})

    def test_v22_recovers_an_empty_items_queue_with_own_stale_claim(self):
        """I13 genuinely fixes the v2.1 deadlock (V22 report §1.4)."""
        text = task_text("待办")
        path = self.task_file(text)
        sha = v22.git_blob_sha(text)
        queue = {
            "version": 5, "items": [],
            "claims": [{"path": path, "blob_sha": sha, "worker": WORKER,
                        "claimed_at": "2026-11-30T00:00:00Z"}],
        }
        candidates = v22_candidates(queue)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["claim_class"], "own_stale")
        self.assertEqual(v22_gates(candidates[0], text, self.root), "execute")

    def test_v22_producer_tick_removes_item_but_recovery_candidate_survives(self):
        path = self.task_file(task_text("待执行"))
        self.assertEqual(poll.run(self.root, dry_run=False, expect_revision=None), 0)
        item = self.queue()["items"][0]
        claimed = poll.claim_task(self.queue(), path, item["blob_sha"], WORKER,
                                  at="2026-11-30T00:00:00Z")
        poll.write_json(self.root / "automation/state/queue.json", claimed)
        self.assertEqual(poll.run(self.root, dry_run=False, expect_revision=None), 0)
        after = self.queue()
        self.assertEqual(after["items"], [])
        self.assertEqual(len(after["claims"]), 1)
        self.assertEqual(len(v22_candidates(after)), 1)

    def test_recovery_candidates_never_return_another_workers_live_lease(self):
        path = "tasks/audit.md"
        sha = v22.git_blob_sha(task_text())
        fresh = (NOW - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        queue = {
            "version": 6, "items": [],
            "claims": [{"path": path, "blob_sha": sha, "worker": "hourly-99",
                        "claimed_at": fresh}],
        }
        self.assertEqual(v22_candidates(queue), [])
        self.assertIsNone(v22.takeover_claim(queue, path, sha, WORKER, now=NOW))

    def test_GAP_v22_in_progress_resume_is_unreachable_and_task_is_orphaned(self):
        """NEW FINDING, not covered by V22_TEST_REPORT or its 24 tests.

        A real interruption happens AFTER §5 wrote 进行中, which changes the
        file's blob sha. v2.2 §2.1 correctly produces a residual-claim
        candidate and §3.7 exempts it from the stale-sha check. But §4.1
        evaluates gate #4 (content_changed) BEFORE gate #5
        (resume_in_progress), so the task is classified as content_changed:
        the claim is cleared and the round ends. Gate #4 claims the producer
        will re-enqueue the new sha, yet CONFIG §2.3 / scan() exclude 进行中
        from enqueueing. The task is then stuck in 进行中 with no claim and
        no queue item - unrecoverable without human intervention.
        """
        original = task_text("待执行")
        path = self.task_file(original)
        claim_sha = v22.git_blob_sha(original)
        in_progress = poll.set_status(original, "进行中")
        self.task_file(in_progress)
        self.assertNotEqual(v22.git_blob_sha(in_progress), claim_sha)

        queue = {
            "version": 7, "items": [],
            "claims": [{"path": path, "blob_sha": claim_sha,
                        "worker": WORKER,
                        "claimed_at": "2026-11-30T00:00:00Z"}],
        }
        candidates = v22_candidates(queue)
        self.assertEqual(len(candidates), 1)          # I13 works
        self.assertEqual(candidates[0]["source"], "residual_claim")
        self.assertEqual(
            v22_gates(candidates[0], in_progress, self.root),
            "content_changed",
            "KNOWN GAP: gate #4 fires before #5, resume_in_progress is unreachable",
        )
        prompt = repo_text("automation/AUTOMATION_PROMPT.md")
        self.assertLess(prompt.index("content_changed"),
                        prompt.index("resume_in_progress"))

        # After the claim is cleared, the producer will never re-enqueue it.
        scan = poll.scan(self.root)
        self.assertEqual(scan["items"], [])
        self.assertEqual(
            [s["reason"] for s in scan["skipped"] if s["path"] == path],
            ["status_not_pending"],
        )
        self.assertEqual(poll.run(self.root, dry_run=False, expect_revision=None), 0)
        self.assertEqual(self.queue().get("items", []), [], "task is orphaned in 进行中")

    def test_proposed_gate_reorder_would_make_resume_reachable(self):
        """Validate a fix in the model only - production code untouched.

        Move gate #5 (status=进行中) before gate #4 (content_changed), or
        exempt 进行中 from content_changed. Then a crash after §5 resumes.
        """
        original = task_text("待执行")
        path = "tasks/audit.md"
        claim_sha = v22.git_blob_sha(original)
        in_progress = poll.set_status(original, "进行中")
        candidate = {"path": path, "blob_sha": claim_sha,
                     "source": "residual_claim", "claim_class": "own_stale"}
        status = poll.read_field(in_progress, poll.STATUS_FIELDS)
        outcome = "resume_in_progress" if status == "进行中" else v22_gates(
            candidate, in_progress, self.root)
        self.assertEqual(outcome, "resume_in_progress")
        # The idempotency gates must still win when the work was already done.
        ledger = {"items": [{"path": path, "blob_sha": claim_sha,
                             "status": "executed"}]}
        self.assertEqual(
            v22_gates(candidate, in_progress, self.root, ledger),
            "recovered_after_execute",
        )

    def test_idempotency_gates_still_block_duplicate_execution(self):
        path = "tasks/audit.md"
        sha = v22.git_blob_sha(task_text())
        candidate = {"path": path, "blob_sha": sha, "source": "residual_claim"}
        self.assertTrue(v22.already_executed(
            {"items": [{"path": path, "blob_sha": sha, "status": "executed"}]},
            path, sha))
        self.assertTrue(v22.already_executed(
            {"items": [{"path": path, "blob_sha": sha}]}, path, sha))
        marker = self.root / "results" / f"audit-{sha[:12]}.md"
        marker.write_text(f"task={path}\nblob_sha={sha}\n", encoding="utf-8")
        self.assertEqual(v22.find_prior_result(self.root, path, sha),
                         f"results/audit-{sha[:12]}.md")
        self.assertEqual(v22_gates(candidate, task_text(), self.root),
                         "recovered_after_result")
        # Producer dedupes on ANY ledger entry, consumer #6 only on executed.
        self.assertFalse(v22.already_executed(
            {"items": [{"path": path, "blob_sha": sha, "status": "failed"}]},
            path, sha))


# ---------------------------------------------------------------------------
# 3. Local git + bare origin replay of persist_failure.py
# ---------------------------------------------------------------------------

def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        ["git", *args], cwd=str(root), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed: {proc.stdout}{proc.stderr}"
        )
    return proc


class PersistFailureLocalGit(unittest.TestCase):
    """Reproduce the CLOSURE_TEST_REPORT 4/4 claims with a committed harness."""

    SCRIPT = REPO_ROOT / "scripts" / "persist_failure.py"

    def make_origin(self, root: Path) -> Path:
        bare = root / "origin.git"
        git(root, "init", "--bare", "-b", "main", str(bare))
        seed = root / "seed"
        seed.mkdir()
        git(seed, "init", "-b", "main")
        git(seed, "config", "user.name", "offline-audit")
        git(seed, "config", "user.email", "offline-audit@example.invalid")
        state = seed / "automation" / "state"
        state.mkdir(parents=True)
        (state / "errors.md").write_text("# 自动化错误记录\n\n", encoding="utf-8")
        (state / "health.json").write_text(
            json.dumps({"consecutive_failures": 0, "paused": False}, indent=2) + "\n",
            encoding="utf-8",
        )
        for name in ("baseline.json", "processed.json", "queue.json"):
            (state / name).write_text('{"version": 1}\n', encoding="utf-8")
        git(seed, "add", "-A")
        git(seed, "commit", "-m", "seed state")
        git(seed, "remote", "add", "origin", str(bare))
        git(seed, "push", "-u", "origin", "main")
        return bare

    def clone(self, root: Path, name: str) -> Path:
        dest = root / name
        git(root, "clone", "-q", str(root / "origin.git"), str(dest))
        git(dest, "config", "user.name", "offline-audit")
        git(dest, "config", "user.email", "offline-audit@example.invalid")
        return dest

    def replay(self, count: int) -> dict:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.make_origin(root)
            clones = [self.clone(root, f"w{i}") for i in range(count)]

            def job(pair):
                i, clone = pair
                return subprocess.run(
                    [sys.executable, str(self.SCRIPT), "--root", str(clone),
                     "--branch", "main", "--message", f"simulated failure {i}",
                     "--at", f"2026-12-01T12:0{i}:00Z", "--max-retries", "5"],
                    cwd=str(clone), capture_output=True, text=True,
                    encoding="utf-8", errors="replace",
                )

            with ThreadPoolExecutor(max_workers=count) as pool:
                results = list(pool.map(job, enumerate(clones)))

            verify = self.clone(root, "verify")
            state = verify / "automation" / "state"
            errors = (state / "errors.md").read_text(encoding="utf-8")
            health = json.loads((state / "health.json").read_text(encoding="utf-8"))
            return {
                "returncodes": [r.returncode for r in results],
                "stdout": [r.stdout.strip() for r in results],
                "stderr": [r.stderr.strip() for r in results],
                "error_lines": [l for l in errors.splitlines()
                                if l.startswith("- 2026-12-01")],
                "health": health,
                "state_files": sorted(p.name for p in state.iterdir()),
            }

    def test_two_concurrent_failures_are_both_persisted(self):
        out = self.replay(2)
        self.assertEqual(out["returncodes"], [0, 0], out["stderr"])
        self.assertEqual(len(out["error_lines"]), 2)
        self.assertEqual(out["health"]["consecutive_failures"], 2)
        self.assertFalse(out["health"].get("paused", False))
        self.assertEqual(
            out["state_files"],
            ["baseline.json", "errors.md", "health.json", "processed.json", "queue.json"],
            "no state file may be removed or replaced",
        )

    def test_three_concurrent_failures_trip_the_breaker(self):
        out = self.replay(3)
        self.assertEqual(out["returncodes"], [0, 0, 0], out["stderr"])
        self.assertEqual(len(out["error_lines"]), 3)
        self.assertEqual(out["health"]["consecutive_failures"], 3)
        self.assertTrue(out["health"]["paused"])
        self.assertIn("paused_at", out["health"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
