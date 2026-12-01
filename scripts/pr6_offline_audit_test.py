#!/usr/bin/env python3
"""PR #6 offline audit - v2.3 / C6-closed edition.

Pure offline: no network, no GitHub API, no task execution, no paid API,
no automation changes, no Secrets, no writes to main. The only external
process is local git against a temporary bare repository, used to replay
scripts/persist_failure.py without contacting GitHub.

The previous edition contained test_GAP_* characterization cases asserting the
known pre-fix defects. Per the audit report ("once fixed, invert the assertion
and rename the test"), those are replaced here by assertions on the FIXED
state. Cases that are genuinely still blocked (workflow approval, missing
historical evidence) are named test_PENDING_* and stay honest.

Run: python scripts/pr6_offline_audit_test.py
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_team_poll as poll            # noqa: E402  (single source of truth)
import claim_lease_v22 as v22          # noqa: E402  (compatibility shim)
import persist_failure as pf           # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
WORKER = "workbuddy-hourly-01"


def repo_text(rel: str) -> str:
    return (REPO_ROOT / rel).read_text(encoding="utf-8")


def task_text(status: str = "待办", owner: str = "WorkBuddy", extra: str = "") -> str:
    return (
        f"# 离线审计模拟任务\n\n- 负责人：{owner}\n- 状态：{status}\n\n"
        f"## 内容\n仅用于离线审计，不是真实业务任务。\n{extra}"
    )


def fresh_root() -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    (root / "tasks").mkdir()
    (root / "results").mkdir()
    state = root / "automation" / "state"
    state.mkdir(parents=True)
    poll.write_json(state / "baseline.json", {"files": []})
    poll.write_json(state / "processed.json", {"version": 1, "items": []})
    return tmp, root


# ---------------------------------------------------------------------------
# 1. Static / differential contract checks
# ---------------------------------------------------------------------------

class ShippedContract(unittest.TestCase):
    """What the PR branch actually ships after the remediation commit."""

    def test_v23_prompt_draft_fixes_gate_order(self):
        text = repo_text("automation/AUTOMATION_PROMPT_V23.md")
        for token in (
            "v2.3", "未部署", "resume_in_progress", "content_changed",
            "heartbeat_claim", "run_id", "cleanup_own_claim", "租约续期",
            "超时接管", "唯一执行身份",
        ):
            self.assertIn(token, text, f"v2.3 draft is missing {token!r}")
        # B1 fix: 进行中 must be evaluated before content_changed.
        self.assertLess(text.index("resume_in_progress"), text.index("content_changed"))
        self.assertNotIn("生产者下一轮用新 sha 重新入队", text)

    def test_config_is_v23_on_test_branch_and_deployment_still_pending(self):
        config = repo_text("automation/CONFIG.md")
        for token in ("v2.3", "未部署", "PAUSED", "main", "f119c49", "14400"):
            self.assertIn(token, config, f"CONFIG.md missing {token!r}")
        self.assertNotIn("当前执行 v2，v2.2 未部署", config)
        self.assertNotIn("当前执行 v2.3", config)
        self.assertNotIn("18000", config)

    def test_c5_workflow_static_safety_contract_still_holds(self):
        wf = repo_text(".github/workflows/ai-team-poll.yml")
        self.assertIn("contents: read", wf)
        self.assertIn("contents: write", wf)
        self.assertIn("group: ai-team-poll", wf)
        self.assertIn("cancel-in-progress: false", wf)
        self.assertIn("if: github.event_name == 'schedule'", wf)
        self.assertIn("python-version: '3.11'", wf)
        self.assertIn("python scripts/run_all_tests.py", wf)
        self.assertNotIn("python scripts/ai_team_poll_test.py", wf)
        self.assertIn("git add -- automation/state/queue.json automation/state/health.json", wf)
        self.assertIn("if: failure()", wf)
        self.assertIn("python scripts/persist_failure.py --root . --branch main", wf)
        self.assertNotIn("secrets.", wf, "workflow must not reference Secrets")

    def test_c5_all_offline_suites_are_wired_via_the_single_entry_point(self):
        """C5 approval (2026-12-01) wired the full suite; no module is hard-coded."""
        wf = repo_text(".github/workflows/ai-team-poll.yml")
        self.assertIn("python scripts/run_all_tests.py", wf)
        for name in ("ai_team_recovery_test.py", "pr6_offline_audit_test.py",
                     "ai_team_remediation_test.py", "ai_team_round3_test.py",
                     "ai_team_acceptance_test.py"):
            self.assertNotIn(name, wf)
        runner = (REPO_ROOT / "scripts" / "run_all_tests.py").read_text(
            encoding="utf-8")
        for mod in ("ai_team_poll_test", "ai_team_recovery_test",
                    "pr6_offline_audit_test", "ai_team_remediation_test",
                    "ai_team_round3_test", "ai_team_acceptance_test"):
            self.assertIn('"' + mod + '"', runner,
                          f"{mod} must stay in the CI suite")

    def test_PENDING_closure_harness_still_absent(self):
        """Historical CLOSURE_TEST_REPORT evidence is still not reproducible."""
        report = repo_text("automation/CLOSURE_TEST_REPORT.md")
        for rel in (".prompt-v2/closure_gen.py",
                    ".prompt-v2/failure_concurrency_harness.py"):
            self.assertIn(rel, report)
            self.assertFalse((REPO_ROOT / rel).exists())

    # --- C6 (GPT pre-launch directive item 3, Muse round-3 gate condition 2)
    # The two historical results were preserved byte-for-byte as a PREFIX and
    # only an explicitly delimited provenance/status block was appended.
    def _c6_ledger(self):
        return json.loads(repo_text("automation/state/c6-legacy-results.json"))

    def test_c6_original_result_bytes_are_preserved_verbatim(self):
        ledger = self._c6_ledger()
        decision = ledger["decision"]
        self.assertTrue(decision["originals_preserved"])
        self.assertFalse(decision["fabricated_acceptance_results"])
        self.assertFalse(decision["result_files_overwritten_or_deleted"])
        self.assertEqual(len(ledger["files"]), 2)
        for entry in ledger["files"]:
            raw = (REPO_ROOT / entry["path"]).read_bytes()
            original = entry["verbatim_original"].encode("utf-8")
            self.assertTrue(raw.startswith(original),
                            "the 2026-11-30 original must be an untouched prefix")
            self.assertEqual(len(original), entry["original_bytes"])
            digest = hashlib.sha1(b"blob " + str(len(original)).encode()
                                 + b"\x00" + original).hexdigest()
            self.assertEqual(digest, entry["original_git_blob_sha"])
            self.assertEqual(hashlib.sha256(original).hexdigest(),
                             entry["original_sha256"])
            self.assertEqual(raw[len(original):].decode("utf-8"),
                             entry["appended_block"])
            self.assertEqual(len(list((REPO_ROOT / "results").glob("*.md"))), 4,
                             "C6 must NOT create any second result file")

    def test_c6_markers_come_from_true_sources_and_match_the_ledger(self):
        processed = json.loads(repo_text("automation/state/processed.json"))
        pairs = {(item["path"], item["blob_sha"]) for item in processed["items"]}
        for entry in self._c6_ledger()["files"]:
            text = (REPO_ROOT / entry["path"]).read_text(encoding="utf-8")
            self.assertIn(f"task={entry['task']}\n", text)
            self.assertIn(f"blob_sha={entry['blob_sha']}\n", text)
            # Both values already existed in the ORIGINAL prose - not invented.
            self.assertIn(entry["task"], entry["verbatim_original"])
            self.assertIn(entry["blob_sha"], entry["verbatim_original"])
            # ... and are independently corroborated by the shipped ledger.
            self.assertIn((entry["task"], entry["blob_sha"]), pairs)
            self.assertTrue(poll.ledger_blocks(processed, entry["task"],
                                              entry["blob_sha"]))
            self.assertIn(entry["generated_at"], entry["verbatim_original"])

    def test_c6_status_markers_explicitly_refuse_fabricated_acceptance(self):
        for entry in self._c6_ledger()["files"]:
            block = entry["appended_block"]
            for token in ("C6 补记", "非原始正文", "逐字节未改",
                          "status=historical_selftest_artifact",
                          "acceptance_result=not_asserted",
                          "not_a_formal_acceptance_record=true",
                          "marker_policy=append_only_provenance_not_a_new_result",
                          "marker_added_at=", "source=", "sha_source=",
                          "ledger_corroboration=",
                          "provenance_archive=automation/C6_LEGACY_RESULTS_PROVENANCE.md"):
                self.assertIn(token, block, f"C6 block missing {token!r}")
            for banned in ("验收通过", "status=passed",
                           "acceptance_result=passed", "正式验收结果"):
                self.assertNotIn(banned, block,
                                 "C6 must never fabricate a historical verdict")
        provenance = repo_text("automation/C6_LEGACY_RESULTS_PROVENANCE.md")
        for token in ("保留原始内容", "补充真实来源", "不得伪造历史验收结果",
                      "not_asserted", "08dd96b1", "57ad6474", "逐字副本"):
            self.assertIn(token, provenance)
        self.assertNotIn("验收通过", provenance)

    def test_c6_find_prior_result_now_locates_both_legacy_results(self):
        for entry in self._c6_ledger()["files"]:
            self.assertEqual(
                poll.find_prior_result(REPO_ROOT, entry["task"],
                                       entry["blob_sha"]),
                entry["path"],
                "markers must make the historical result discoverable")


# ---------------------------------------------------------------------------
# 2. Unified producer protocol
# ---------------------------------------------------------------------------

class UnifiedProducerProtocol(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = fresh_root()

    def tearDown(self):
        self.tmp.cleanup()

    def test_single_claim_implementation_has_no_divergence(self):
        future = (NOW + timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
        claim = {"path": "tasks/x.md", "blob_sha": "a" * 40,
                 "worker": WORKER, "claimed_at": future}
        self.assertIs(poll.claim_is_stale, v22.claim_is_stale)
        self.assertTrue(poll.claim_is_stale(claim, now=NOW))
        self.assertTrue(v22.claim_is_stale(claim, now=NOW))
        self.assertIs(poll.recovery_candidates, v22.recovery_candidates)
        self.assertTrue(hasattr(poll, "gate_decision"))

    def test_selftest_prefix_is_never_queued_even_with_opt_in(self):
        rel = "tasks/zz-selftest-muse-review.md"
        (self.root / rel).write_text(
            task_text("待办", extra="自动执行: 允许\n"), encoding="utf-8")
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["blocked"], [])
        self.assertEqual(
            [s["reason"] for s in result["skipped"] if s["path"] == rel],
            [poll.SELFTEST_REASON],
        )

    def test_baseline_never_queue_blocks_opt_in(self):
        rel = "tasks/legacy.md"
        (self.root / rel).write_text(
            task_text("待执行", extra="自动执行: 允许\n"), encoding="utf-8")
        poll.write_json(self.root / "automation/state/baseline.json",
                        {"files": [{"path": rel, "blob_sha": "any",
                                    "never_queue": True}]})
        result = poll.scan(self.root)
        self.assertEqual(result["items"], [])
        self.assertEqual(
            [s["reason"] for s in result["skipped"] if s["path"] == rel],
            ["historical_baseline_locked"],
        )

    def test_plain_baseline_opt_in_still_works(self):
        rel = "tasks/legacy.md"
        (self.root / rel).write_text(
            task_text("待办", extra="自动执行: 允许\n"), encoding="utf-8")
        poll.write_json(self.root / "automation/state/baseline.json",
                        {"files": [{"path": rel, "blob_sha": "any"}]})
        result = poll.scan(self.root)
        self.assertEqual([i["path"] for i in result["items"]], [rel])

    def test_shared_ledger_predicate_blocks_all_terminal_entries(self):
        key = {"path": "tasks/a.md", "blob_sha": "S"}
        for status in (None, "executed", "failed"):
            entry = dict(key)
            if status:
                entry["status"] = status
            ledger = {"items": [entry]}
            self.assertTrue(poll.ledger_blocks(ledger, "tasks/a.md", "S"))
            self.assertIs(v22.ledger_blocks, poll.ledger_blocks)
        self.assertFalse(poll.already_executed(
            {"items": [{**key, "status": "failed"}]}, "tasks/a.md", "S"))

    def test_gate_order_resumes_real_interruption(self):
        """B1 fix: crash AFTER the 进行中 write must remain recoverable."""
        original = task_text("待执行")
        path = "tasks/interrupted.md"
        (self.root / path).write_text(original, encoding="utf-8")
        claim_sha = poll.git_blob_sha(original)
        in_progress = poll.set_status(original, "进行中")
        (self.root / path).write_text(in_progress, encoding="utf-8")
        self.assertNotEqual(poll.git_blob_sha(in_progress), claim_sha)

        queue = {"version": 7, "generated_at": "2026-12-01T07:00:00Z",
                 "items": [], "blocked": [],
                 "claims": [{"path": path, "blob_sha": claim_sha,
                             "worker": WORKER,
                             "claimed_at": "2026-11-30T00:00:00Z"}],
                 "policy": {}}
        poll.write_json(self.root / "automation/state/queue.json", queue)
        candidates = poll.build_candidates(queue, WORKER, now=NOW)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["source"], "residual_claim")
        self.assertEqual(
            poll.gate_decision(candidates[0], in_progress, self.root),
            "resume_in_progress",
        )
        self.assertEqual(poll.run(self.root, dry_run=False, expect_revision=None), 0)
        after = poll.load_json(self.root / "automation/state/queue.json", {})
        self.assertEqual(len(after["claims"]), 1, "claim survives the producer tick")
        self.assertEqual(len(poll.build_candidates(after, WORKER, now=NOW)), 1)

    def test_content_changed_only_for_edited_pending_task(self):
        path = "tasks/edited.md"
        candidate = {"path": path, "blob_sha": "0" * 40,
                     "source": "residual_claim"}
        self.assertEqual(
            poll.gate_decision(candidate, task_text("待办"), self.root),
            "content_changed",
        )


# ---------------------------------------------------------------------------
# 3. Local git + bare origin replay of persist_failure.py
# ---------------------------------------------------------------------------

def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        ["git", *args], cwd=str(root), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stdout}{proc.stderr}")
    return proc


class PersistFailureLocalGit(unittest.TestCase):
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
            encoding="utf-8")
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
                    encoding="utf-8", errors="replace")

            with ThreadPoolExecutor(max_workers=count) as pool:
                results = list(pool.map(job, enumerate(clones)))
            state = self.clone(root, "verify") / "automation" / "state"
            errors = (state / "errors.md").read_text(encoding="utf-8")
            health = json.loads((state / "health.json").read_text(encoding="utf-8"))
            return {"returncodes": [r.returncode for r in results],
                    "stderr": [r.stderr.strip() for r in results],
                    "error_lines": [l for l in errors.splitlines()
                                    if l.startswith("- 2026-12-01")],
                    "health": health,
                    "state_files": sorted(p.name for p in state.iterdir())}

    def test_two_concurrent_failures_are_both_persisted(self):
        out = self.replay(2)
        self.assertEqual(out["returncodes"], [0, 0], out["stderr"])
        self.assertEqual(len(out["error_lines"]), 2)
        self.assertEqual(out["health"]["consecutive_failures"], 2)
        self.assertFalse(out["health"].get("paused", False))
        self.assertEqual(out["state_files"],
                         ["baseline.json", "errors.md", "health.json",
                          "processed.json", "queue.json"])

    def test_three_concurrent_failures_trip_the_breaker(self):
        out = self.replay(3)
        self.assertEqual(out["returncodes"], [0, 0, 0], out["stderr"])
        self.assertEqual(len(out["error_lines"]), 3)
        self.assertEqual(out["health"]["consecutive_failures"], 3)
        self.assertTrue(out["health"]["paused"])
        self.assertIn("paused_at", out["health"])


# ---------------------------------------------------------------------------
# 4. CAS single-winner guarantee
# ---------------------------------------------------------------------------

class IsolatedConcurrency(unittest.TestCase):
    def test_single_winner_for_simultaneous_claims(self):
        """FIXED (Muse round-2 / GPT round-3 item 1).

        The old harness passed ``store.sha`` - the CURRENT sha, evaluated at
        write time - so a thread starting after the winner had committed could
        present the NEW sha and also succeed. It was not a CAS on the original
        snapshot. Now every thread reads an immutable (value, sha) Snapshot at
        the read barrier and must present THAT sha at the write barrier.
        """
        from cas_harness import (  # local import keeps this module standalone
            SnapshotStore, StaleSnapshot, assert_single_winner, two_phase_race,
        )

        start = {"version": 3, "items": [{"path": "tasks/a.md", "blob_sha": "S"}],
                 "blocked": [], "claims": []}
        store = SnapshotStore(start)
        original_sha = store.sha

        def action(worker, snapshot, s):
            claimed = poll.claim_task_with_identity(
                snapshot.value, "tasks/a.md", "S", worker,
                at="2026-12-01T11:00:00Z")
            if claimed is None:
                raise StaleSnapshot("claim already held by the other worker")
            s.cas_write(snapshot, claimed, kind=f"claim:{worker}")

        outcomes, snapshots = two_phase_race(store, ("w1", "w2"), action)
        assert_single_winner(self, store, outcomes, snapshots, original_sha)
        self.assertEqual(store.value["version"], 4)
        self.assertEqual(len(store.value["claims"]), 1)
        self.assertEqual(store.value["items"], start["items"], "I1: items untouched")


if __name__ == "__main__":
    unittest.main(verbosity=2)
