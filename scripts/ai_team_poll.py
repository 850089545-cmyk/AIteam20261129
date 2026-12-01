#!/usr/bin/env python3
"""AI team task poll - plan A.

CHECK ONLY. This script never executes a task, never calls any AI or paid API,
never deletes files, and never changes repository settings or permissions.
It scans tasks/*.md and writes a queue for the WorkBuddy hourly automation.

Safety rules (from issue #5 / approved plan A):
  * owner must be exactly "WorkBuddy"
  * status must be exactly "待办" or "待执行"
  * files present in the enablement baseline are historical and excluded by default
  * nothing assigned to Grok / DeepSeek / Muse is ever queued
  * sensitive keywords park the task in "blocked" for human approval
  * failures are recorded once, never retried, and pause after 3 in a row
  * unchanged tasks keep their first-seen detected_at, so a repeated poll is
    change-free: changed=false, no version bump, no commit
  * consumer claims live in the queue's "claims" list; the producer merges the
    list instead of overwriting it, so a scan can never erase an in-flight task
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

OWNER_ALLOWED = "WorkBuddy"
STATUS_ALLOWED = ("待办", "待执行")
EXCLUDED_OWNERS = ("Grok", "DeepSeek", "Muse")
OWNER_FIELDS = ("负责人", "Owner", "Assignee")
STATUS_FIELDS = ("任务状态", "状态", "Status")

SENSITIVE_RE = re.compile(
    r"付费|采购|购买|付款|支付|部署|发布|删除|权限|密钥|"
    r"API\s*Key|对外发送|发信|上架|外部操作|上传客户|商业秘密",
    re.IGNORECASE,
)
OPT_IN_RE = re.compile(
    r"^\s*(?:[-*]\s*)?(?:\*\*)?自动执行(?:\*\*)?\s*[:：]\s*允许\s*$",
    re.MULTILINE,
)

STATE_DIR = "automation/state"
MAX_CONSECUTIVE_FAILURES = 3
# A claim is a lease, not a permanent lock. An unexpired claim is a live lease;
# once older than CLAIM_TTL_SECONDS it may be resumed by its own worker or
# taken over by another worker. 7200s = two hourly automation cycles, chosen so
# a single long task cannot be stolen while its worker is still mid-execution.
CLAIM_TTL_SECONDS = 7200
# A missing baseline silently disables the "historical tasks never run" rule and
# a missing ledger silently disables dedupe. Both are refused, not defaulted.
REQUIRED_STATE = ("baseline.json", "processed.json")

# ---------------------------------------------------------------------------
# v2.3 remediation (PR #6 Muse review) - single source of truth for the
# claim protocol. scripts/claim_lease_v22.py is now a compatibility shim that
# re-exports these definitions, so there is exactly ONE implementation.
# ---------------------------------------------------------------------------
# A UTC+8 host once wrote "12:22:00Z" while real UTC was ~06:55Z. A future
# claimed_at must not pin the lease for the whole offset; anything beyond a
# small clock-skew tolerance is treated as stale so recovery stays reachable.
CLOCK_SKEW_TOLERANCE_SECONDS = 300
# Simulated / self-test artifacts are NEVER allowed into the production queue:
# not by owner, not by status, not even with an explicit opt-in line.
SELFTEST_PREFIXES = ("zz-selftest-", "selftest-", "_selftest-", "zz-mock-", "mock-")
SELFTEST_DIR_MARKERS = ("/selftest/", "/__selftest__/", "/mocks/")
SELFTEST_REASON = "selftest_isolated"

# ---------------------------------------------------------------------------
# v2.3 round-3 lease policy (Muse round-2 / GPT round-3 directive item 3)
# ---------------------------------------------------------------------------
# A long-running task MUST send a heartbeat at least this often. A heartbeat
# arriving earlier is rejected (no version bump, no renewal quota consumed),
# so a hot loop cannot churn the queue or postpone the timeout forever.
HEARTBEAT_INTERVAL_SECONDS = 600
# Hard ceiling on lease renewals for ONE execution attempt. Reaching it is a
# timeout exit, not a fresh attempt: the worker records a failure and releases
# its claim instead of living forever behind a perpetually renewed lease.
MAX_LEASE_RENEWALS = 12
# Absolute wall-clock ceiling for one attempt, measured from started_at.
# GPT accepted Muse round-3 recommendation (AUDIT_ROUND3_MUSE.md section 4):
# the ceiling MUST equal the earliest moment another worker may take the lease
# over, i.e. the last legal renewal plus one full TTL:
#   14400 = CLAIM_TTL_SECONDS + MAX_LEASE_RENEWALS * HEARTBEAT_INTERVAL_SECONDS
#         = 7200             + 12 * 600
# With the old 18000 there was a [14400, 18000+] overlap window: a stuck worker
# that never heartbeats would not self-exit, yet its lease could be taken over.
# 14400 closes that window. A cooperative worker still exits at ~7800s (12
# renewals exhausted), so NEVER describe this as "a task may run for 4 hours".
MAX_TASK_RUNTIME_SECONDS = 14400
# Timeout exits are terminal; they must never be silently retried.
TIMEOUT_REASON = "lease_timeout_exit"

# ---------------------------------------------------------------------------
# Official acceptance C3 item 3: WORKER_ID singleton enforcement.
# ``workbuddy-hourly-01`` identifies ONE live consumer instance. A second live
# instance writes a claim with a DIFFERENT run_id; detecting that claim at the
# step-0 precheck is the mandatory mechanism that prevents two instances from
# resuming / executing the same task at once. Combined with the queue blob-sha
# CAS claim (I2/I7), a simultaneous second starter either sees an overlapping
# live claim or loses the CAS with 409 - both end in a zero-write abort.
# ---------------------------------------------------------------------------
OVERLAP_REASON = "overlapping_run"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_field(content: str, names: tuple[str, ...]) -> str:
    for name in names:
        pattern = re.compile(
            r"^\s*(?:[-*]\s*)?(?:\*\*)?" + re.escape(name)
            + r"(?:\*\*)?\s*[:：]\s*(.+)$",
            re.IGNORECASE | re.MULTILINE,
        )
        match = pattern.search(content)
        if match:
            return match.group(1).replace("**", "").strip()
    return ""


def git_blob_sha(text: str) -> str:
    """Git blob SHA-1 - identical to the sha returned by the GitHub Contents API."""
    data = text.encode("utf-8")
    header = b"blob " + str(len(data)).encode("ascii") + b"\x00"
    return hashlib.sha1(header + data).hexdigest()


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def claim(expect_sha: str, current_sha: str) -> bool:
    """Compare-and-swap gate used by the WorkBuddy consumer before marking 进行中."""
    return bool(expect_sha) and expect_sha == current_sha


CLAIM_REASON = "claimed_in_progress"


def set_status(text: str, status: str) -> str:
    """Pure text transform: replace a task's status field, write nothing.

    The consumer calls this BEFORE a CAS-guarded create_or_update_file, so the
    blob sha it presents is the sha of the version it actually read. If the
    file has no status field the text is returned unchanged.
    """
    for name in STATUS_FIELDS:
        pattern = re.compile(
            r"^(\s*(?:[-*]\s*)?(?:\*\*)?" + re.escape(name)
            + r"(?:\*\*)?\s*[:：]\s*)([^\r\n]+)$",
            re.IGNORECASE | re.MULTILINE,
        )
        if pattern.search(text):
            return pattern.sub(lambda m: m.group(1) + status, text, count=1)
    return text


def active_claims(queue: dict) -> list[dict]:
    """Snapshot of consumer claims. Producers must carry these over verbatim."""
    return [dict(item) for item in queue.get("claims", []) if item.get("path")]


def claim_task(
    queue: dict, path: str, blob_sha: str, worker: str, at: str | None = None
) -> dict | None:
    """Consumer: register a claim on a queue snapshot, returning a NEW queue.

    The caller persists the result with a CAS on the queue file sha (HTTP 409
    means another writer won and this round is abandoned, never retried).
    None means the claim lost the race: the task is gone from items, its
    blob_sha changed, or another worker already claimed it. The input dict is
    never mutated, and version always increases by exactly one on success.
    """
    version = int(queue.get("version", 0))
    claims = active_claims(queue)
    key = (path, blob_sha)
    if any(
        (str(item.get("path")), str(item.get("blob_sha"))) == key
        for item in claims
    ):
        return None
    entry = next(
        (item for item in queue.get("items", []) if str(item.get("path")) == path),
        None,
    )
    if entry is None or not claim(blob_sha, str(entry.get("blob_sha", ""))):
        return None
    claims.append({
        "path": path,
        "blob_sha": blob_sha,
        "worker": worker,
        "claimed_at": at or now_iso(),
    })
    return {**queue, "version": version + 1, "claims": claims}


def complete_task(queue: dict, path: str, blob_sha: str, worker: str) -> dict | None:
    """Consumer: clear its OWN claim after a successful result commit.

    The caller also appends (path, blob_sha) to processed.json under its own
    file-sha CAS. A different worker can never clear someone else's claim.
    """
    claims = active_claims(queue)
    mine = [
        item for item in claims
        if (str(item.get("path")), str(item.get("blob_sha")), str(item.get("worker")))
        == (path, blob_sha, worker)
    ]
    if not mine:
        return None
    remaining = [
        item for item in claims
        if not (
            str(item.get("path")) == path
            and str(item.get("blob_sha")) == blob_sha
            and str(item.get("worker")) == worker
        )
    ]
    return {**queue, "version": int(queue.get("version", 0)) + 1, "claims": remaining}


def parse_ts(value: str) -> datetime | None:
    """Parse the UTC timestamp format used by claimed_at / detected_at."""
    if not value:
        return None
    try:
        return datetime.strptime(str(value), "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
    except (ValueError, TypeError):
        return None


def claim_is_stale(
    claim: dict, now: datetime | None = None, ttl: int = CLAIM_TTL_SECONDS
) -> bool:
    """A claim is stale when its lease expired or its timestamp is unreadable.

    Legacy claims written by v1/v2 had a claimed_at, but treating a missing or
    malformed timestamp as stale is deliberate: a claim without a timestamp can
    otherwise pin a task forever.
    """
    at = parse_ts(claim.get("claimed_at", ""))
    if at is None:
        return True
    now = now or datetime.now(timezone.utc)
    age = (now - at).total_seconds()
    # A future claimed_at (UTC+8 wall clock mislabelled "Z") must NOT be a
    # live lease: it used to make renewal/takeover impossible for hours.
    if age < -CLOCK_SKEW_TOLERANCE_SECONDS:
        return True
    return age >= ttl


def classify_claim(
    queue: dict,
    path: str,
    blob_sha: str,
    worker: str,
    now: datetime | None = None,
    ttl: int = CLAIM_TTL_SECONDS,
) -> str:
    """Return one of: none / own_fresh / own_stale / other_fresh / other_stale.

    Candidate selection must NOT skip a stale claim: skipping is exactly what
    made an interrupted task permanently unrecoverable in v2.
    """
    found = next(
        (
            item for item in active_claims(queue)
            if (str(item.get("path")), str(item.get("blob_sha"))) == (path, blob_sha)
        ),
        None,
    )
    if found is None:
        return "none"
    prefix = "own" if str(found.get("worker", "")) == worker else "other"
    return prefix + ("_stale" if claim_is_stale(found, now, ttl) else "_fresh")


def overlapping_run_detected(
    queue: dict, worker: str, run_id: str | None = None,
    now: datetime | None = None,
) -> list[dict]:
    """Return OTHER *live* claims held by the SAME ``WORKER_ID``.

    Official acceptance condition C3 item 3 requires a concrete enforcement
    mechanism for "at most one instance uses workbuddy-hourly-01". A second
    live instance necessarily holds a claim whose ``run_id`` differs from our
    current attempt, so any such claim is proof of an overlap. The consumer
    must then stop with ZERO writes (no claim, no status, no result, no
    ledger, no errors.md) and leave the running instance untouched.

    Stale / malformed / future-stamped claims are NOT live instances: they are
    the ordinary crash-recovery input and must stay resumable. A claim belonging
    to a different worker is somebody else's task, not our identity collision.
    """
    now = now or datetime.now(timezone.utc)
    others = []
    for item in active_claims(queue):
        if str(item.get("worker", "")) != worker:
            continue
        if claim_is_stale(item, now):
            continue
        if run_id is not None and str(item.get("run_id", "")) == run_id:
            continue  # our own current attempt, not another instance
        others.append(item)
    return others


def worker_overlap_decision(
    queue: dict, worker: str, run_id: str | None = None,
    now: datetime | None = None,
) -> str:
    """Strict step-0 precheck gate: ``"none"`` or ``"overlapping_run"``."""
    return (OVERLAP_REASON if overlapping_run_detected(queue, worker, run_id, now)
            else "none")


def renew_claim(
    queue: dict, path: str, blob_sha: str, worker: str, at: str | None = None
) -> dict | None:
    """Same worker resumes its own stale claim: refresh the lease, version+1.

    Only that one claim entry is touched; every other claim is copied verbatim.
    An expired lease is renewed with a fresh claimed_at and a renewed_at marker
    so the audit trail shows the task was resumed, not silently re-claimed.
    """
    claims = active_claims(queue)
    index = next(
        (
            i for i, item in enumerate(claims)
            if (str(item.get("path")), str(item.get("blob_sha"))) == (path, blob_sha)
        ),
        None,
    )
    if index is None or str(claims[index].get("worker", "")) != worker:
        return None
    stamp = at or now_iso()
    claims[index] = {
        **claims[index],
        "worker": worker,
        "claimed_at": stamp,
        "renewed_at": stamp,
    }
    return {**queue, "version": int(queue.get("version", 0)) + 1, "claims": claims}


def takeover_claim(
    queue: dict, path: str, blob_sha: str, worker: str, at: str | None = None,
    now: datetime | None = None, ttl: int = CLAIM_TTL_SECONDS,
) -> dict | None:
    """Take over ONLY an expired claim held by a different worker.

    A fresh claim from another worker is never touched. The old worker, path,
    blob_sha and takeover time are recorded so the handover is auditable. The
    staleness check lives here (not only in the caller) so the guard cannot be
    bypassed by a caller that forgets to classify the claim first.
    """
    claims = active_claims(queue)
    index = next(
        (
            i for i, item in enumerate(claims)
            if (str(item.get("path")), str(item.get("blob_sha"))) == (path, blob_sha)
        ),
        None,
    )
    if index is None or str(claims[index].get("worker", "")) == worker:
        return None
    # A live lease from another worker is untouchable - this is the core
    # no-duplicate-execution guarantee under concurrency.
    if not claim_is_stale(claims[index], now, ttl):
        return None
    stamp = at or now_iso()
    claims[index] = {
        "path": path,
        "blob_sha": blob_sha,
        "worker": worker,
        "claimed_at": stamp,
        "taken_over_from": str(claims[index].get("worker", "")),
        "taken_over_at": stamp,
    }
    return {**queue, "version": int(queue.get("version", 0)) + 1, "claims": claims}


def already_executed(processed: dict, path: str, blob_sha: str) -> bool:
    """True when a successful execution was already recorded for this pair."""
    return any(
        (str(item.get("path")), str(item.get("blob_sha"))) == (path, blob_sha)
        and str(item.get("status", "executed")) == "executed"
        for item in processed.get("items", [])
    )


def find_prior_result(root: Path, path: str, blob_sha: str) -> str | None:
    """Locate a result file written for this exact (path, blob_sha).

    This is the second idempotency gate: a crash between writing the result and
    clearing the claim must not produce a second result with a new timestamp.
    Looks for the explicit `task=`/`blob_sha=` markers first, then a deterministic
    filename of the form <stem>-<sha12>.md.
    """
    results = root / "results"
    if not results.is_dir():
        return None
    markers = (f"task={path}", f"blob_sha={blob_sha}")
    for candidate in sorted(results.glob("*.md")):
        text = candidate.read_text(encoding="utf-8", errors="replace")
        if all(marker in text for marker in markers):
            return candidate.relative_to(root).as_posix()
    deterministic = results / f"{Path(path).stem}-{blob_sha[:12]}.md"
    if deterministic.exists():
        return deterministic.relative_to(root).as_posix()
    return None


def preserve_claims(previous: dict, result: dict) -> dict:
    """Producer merge: carry consumer claims into a freshly scanned payload.

    There is a short window in which a claimed task is still 待办 in its file
    (between the claim write and the 进行中 status write). Re-queuing it in
    that window would let a second consumer claim the same task. The producer
    therefore removes claimed entries from items/blocked, records the skip
    reason, and keeps the claims list untouched. This is a merge, never a
    blind overwrite of the queue.
    """
    claims = active_claims(previous)
    claimed = {
        (str(item.get("path")), str(item.get("blob_sha"))) for item in claims
    }
    if not claimed:
        return {**result, "claims": claims}

    items, blocked = [], []
    skipped = list(result.get("skipped", []))
    for entry in result.get("items", []):
        key = (str(entry.get("path")), str(entry.get("blob_sha")))
        if key in claimed:
            skipped.append({"path": entry["path"], "reason": CLAIM_REASON})
        else:
            items.append(entry)
    for entry in result.get("blocked", []):
        key = (str(entry.get("path")), str(entry.get("blob_sha")))
        if key in claimed:
            skipped.append({"path": entry["path"], "reason": CLAIM_REASON})
        else:
            blocked.append(entry)
    return {"items": items, "blocked": blocked, "skipped": skipped, "claims": claims}


def scan(root: Path) -> dict:
    tasks_dir = root / "tasks"
    state_dir = root / STATE_DIR
    baseline = load_json(state_dir / "baseline.json", {"files": []})
    processed = load_json(state_dir / "processed.json", {"items": []})

    historical = {
        str(item.get("path")): str(item.get("blob_sha", ""))
        for item in baseline.get("files", [])
    }
    # Defense in depth: entries marked never_queue stay historical even if a
    # human edits the status back to 待办 or adds an opt-in line.
    locked = {
        str(item.get("path"))
        for item in baseline.get("files", [])
        if item.get("never_queue") is True
    }
    done = {
        (str(item.get("path")), str(item.get("blob_sha")))
        for item in processed.get("items", [])
    }

    items, blocked, skipped = [], [], []

    if not tasks_dir.is_dir():
        raise FileNotFoundError("tasks/ directory is missing")

    for path in sorted(tasks_dir.glob("*.md")):
        rel = path.relative_to(root).as_posix()
        if path.name.lower() == "readme.md":
            skipped.append({"path": rel, "reason": "readme_not_a_task"})
            continue

        # Isolation runs BEFORE owner/status/baseline checks: an isolation
        # breach must never depend on how the mock task was edited.
        if is_selftest_path(rel):
            skipped.append({"path": rel, "reason": SELFTEST_REASON})
            continue
        if rel in locked:
            skipped.append({"path": rel, "reason": "historical_baseline_locked"})
            continue

        text = path.read_text(encoding="utf-8")
        sha = git_blob_sha(text)
        owner = read_field(text, OWNER_FIELDS)
        status = read_field(text, STATUS_FIELDS)

        if owner != OWNER_ALLOWED:
            skipped.append({"path": rel, "reason": "owner_not_workbuddy", "owner": owner})
            continue
        if any(name.lower() in owner.lower() for name in EXCLUDED_OWNERS):
            skipped.append({"path": rel, "reason": "excluded_owner"})
            continue
        if status not in STATUS_ALLOWED:
            skipped.append({"path": rel, "reason": "status_not_pending", "status": status})
            continue
        if rel in historical and not OPT_IN_RE.search(text):
            skipped.append({"path": rel, "reason": "historical_baseline"})
            continue
        if (rel, sha) in done:
            skipped.append({"path": rel, "reason": "already_processed"})
            continue

        entry = {
            "path": rel,
            "blob_sha": sha,
            "owner": owner,
            "status": status,
            # Default only. run() replaces this with the first-seen timestamp
            # for tasks already in the queue, so an unchanged task never looks new.
            "detected_at": now_iso(),
        }
        if SENSITIVE_RE.search(text):
            blocked.append({**entry, "reason": "needs_human_approval"})
        else:
            items.append(entry)

    return {"items": items, "blocked": blocked, "skipped": skipped}


def stabilize_detected_at(
    entries: list[dict], previous: list[dict], fallback: str
) -> None:
    """Keep detected_at meaning "first seen", not "last scanned".

    scan() fills detected_at with the current clock. Without carrying the old
    value over, every poll would produce a different payload for an unchanged
    task, bump the queue version and trigger an unnecessary commit every 10
    minutes. A task is identified by (path, blob_sha): editing the task file
    changes the sha, so it correctly gets a fresh first-seen timestamp.
    """
    known = {
        (str(item.get("path")), str(item.get("blob_sha"))): str(
            item.get("detected_at", "")
        )
        for item in previous
    }
    for entry in entries:
        key = (str(entry.get("path")), str(entry.get("blob_sha")))
        entry["detected_at"] = known.get(key) or fallback


def record_failure(root: Path, message: str) -> dict:
    state_dir = root / STATE_DIR
    state_dir.mkdir(parents=True, exist_ok=True)
    errors = state_dir / "errors.md"
    with errors.open("a", encoding="utf-8") as handle:
        handle.write(f"- {now_iso()} | {message}\n")

    health = load_json(
        state_dir / "health.json",
        {"consecutive_failures": 0, "paused": False,
         "max_consecutive_failures": MAX_CONSECUTIVE_FAILURES},
    )
    count = int(health.get("consecutive_failures", 0)) + 1
    health["consecutive_failures"] = count
    health["last_failure_at"] = now_iso()
    health["last_error"] = message
    if count >= MAX_CONSECUTIVE_FAILURES:
        health["paused"] = True
        health.setdefault("paused_at", now_iso())
    write_json(state_dir / "health.json", health)
    return health


def reset_failures(root: Path, reason: str = "manual reset") -> dict | None:
    """Human recovery path for the breaker.

    Without this, a paused repository can only be unblocked by hand-editing
    health.json. Resetting is always explicit and always leaves a trace in
    errors.md, so a silent auto-recovery can never happen.
    """
    state_dir = root / STATE_DIR
    health_path = state_dir / "health.json"
    if not health_path.exists():
        return None
    health = load_json(health_path, {})
    health["consecutive_failures"] = 0
    health["paused"] = False
    health["reset_at"] = now_iso()
    health["reset_reason"] = reason
    health.pop("paused_at", None)
    write_json(health_path, health)
    return health


def clear_failures(root: Path) -> bool:
    state_dir = root / STATE_DIR
    health_path = state_dir / "health.json"
    if not health_path.exists():
        return False
    health = load_json(health_path, {})
    if int(health.get("consecutive_failures", 0)) == 0:
        return False
    health["consecutive_failures"] = 0
    health["recovered_at"] = now_iso()
    write_json(health_path, health)
    return True


def emit_output(changed: bool) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(f"changed={'true' if changed else 'false'}\n")


def emit_failure(message: str) -> None:
    """Expose the failure reason to the workflow's `if: failure()` step.

    Outputs written to GITHUB_OUTPUT survive a failing step, so the persistence
    step can receive the exact reason without re-deriving it from a possibly
    stale local errors.md. Newlines are collapsed: GitHub step outputs are
    single-line in our failure paths.
    """
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write("failure_message=" + message.replace("\n", " ") + "\n")


def run(root: Path, dry_run: bool, expect_revision: int | None) -> int:
    state_dir = root / STATE_DIR
    health = load_json(state_dir / "health.json", {"paused": False})
    if health.get("paused"):
        print("PAUSED: consecutive failure limit reached; no scan performed.")
        print(
            "Recover with: python scripts/ai_team_poll.py --reset-failures "
            "(a human must confirm first)."
        )
        emit_output(False)
        return 0

    missing = [name for name in REQUIRED_STATE if not (state_dir / name).exists()]
    if missing:
        message = (
            "missing state file(s): " + ", ".join(missing)
            + "; refusing to scan because historical-task and dedupe guards would be off"
        )
        state = record_failure(root, message)
        print(f"FAILED: {message}", file=sys.stderr)
        print(f"consecutive_failures={state['consecutive_failures']} paused={state['paused']}")
        emit_failure(message)
        emit_output(False)
        return 1

    try:
        result = scan(root)
    except Exception as exc:  # no retry: record once and stop
        message = f"scan failed: {type(exc).__name__}: {exc}"
        state = record_failure(root, message)
        print(f"FAILED: {exc}", file=sys.stderr)
        print(f"consecutive_failures={state['consecutive_failures']} paused={state['paused']}")
        emit_failure(message)
        emit_output(False)
        return 1

    queue_path = state_dir / "queue.json"
    old = load_json(
        queue_path,
        {"version": 0, "generated_at": "", "items": [], "blocked": []},
    )
    revision = int(old.get("version", 0))
    if expect_revision is not None and expect_revision != revision:
        print(
            f"CONFLICT: queue revision {revision} != expected {expect_revision}; "
            "another writer won, giving up this round (no retry)."
        )
        emit_output(False)
        return 2

    # Only real task changes (path / blob_sha / status / owner / blocked /
    # claims) may change the payload. detected_at is first-seen metadata, not
    # a change.
    previously = list(old.get("items", [])) + list(old.get("blocked", []))
    fallback = now_iso()
    stabilize_detected_at(result["items"], previously, fallback)
    stabilize_detected_at(result["blocked"], previously, fallback)

    # A consumer may have claimed a task since the last scan. Merge the claim
    # list in instead of replacing the queue with a plain scan result, so an
    # in-flight task is never erased by the producer.
    result = preserve_claims(old, result)
    claims = result["claims"]

    same_payload = (
        old.get("items", []) == result["items"]
        and old.get("blocked", []) == result["blocked"]
        and active_claims(old) == claims
    )

    if dry_run:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print(f"\nDRY-RUN: no files written. payload_unchanged={same_payload}")
        emit_output(False)
        return 0

    changed = False
    if not same_payload:
        write_json(queue_path, {
            "version": revision + 1,
            "generated_at": now_iso(),
            "items": result["items"],
            "blocked": result["blocked"],
            "claims": claims,
            "policy": {
                "owner": OWNER_ALLOWED,
                "status": list(STATUS_ALLOWED),
                "historical_default": "excluded",
                "consumer": "WorkBuddy hourly automation",
                "terminal_status": "待审核",
            },
        })
        changed = True
    if clear_failures(root):
        changed = True

    print(
        f"scan: queued={len(result['items'])} blocked={len(result['blocked'])} "
        f"skipped={len(result['skipped'])} changed={changed}"
    )
    for item in result["skipped"]:
        print(f"  skip {item['path']}: {item['reason']}")
    emit_output(changed)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--dry-run", action="store_true", help="scan only, write nothing")
    parser.add_argument(
        "--expect-revision", type=int, default=None,
        help="CAS guard: abort if the queue revision changed",
    )
    parser.add_argument(
        "--reset-failures", action="store_true",
        help="human recovery: clear consecutive_failures and unpause health.json",
    )
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if args.reset_failures:
        state = reset_failures(root, reason="cli --reset-failures")
        print("reset: " + json.dumps(state, ensure_ascii=False) if state else "reset: no health.json")
        return 0
    return run(root, args.dry_run, args.expect_revision)


# ===========================================================================
# v2.3 unified claim protocol - single source of truth
# scripts/claim_lease_v22.py re-exports these names; no second implementation.
# ===========================================================================

def is_selftest_path(rel: str) -> bool:
    """True for simulated task artifacts that must never enter the queue."""
    normalized = "/" + str(rel).replace("\\", "/").lower()
    name = Path(rel).name.lower()
    return name.startswith(SELFTEST_PREFIXES) or any(
        marker in normalized for marker in SELFTEST_DIR_MARKERS
    )


def locked_baseline_paths(baseline: dict) -> set[str]:
    return {
        str(item.get("path"))
        for item in baseline.get("files", [])
        if item.get("never_queue") is True
    }


def ledger_status(processed: dict, path: str, blob_sha: str) -> str | None:
    """One ledger predicate shared by producer and consumer.

    A missing status means an old-format successful entry (backwards
    compatible); status=failed also blocks, because a failed task must never
    be re-triggered automatically.
    """
    for item in processed.get("items", []):
        if (str(item.get("path")), str(item.get("blob_sha"))) == (path, blob_sha):
            return str(item.get("status", "executed"))
    return None


def ledger_blocks(processed: dict, path: str, blob_sha: str) -> bool:
    return ledger_status(processed, path, blob_sha) is not None


def recovery_candidates(
    queue: dict, worker: str,
    now: datetime | None = None, ttl: int = CLAIM_TTL_SECONDS,
) -> list[dict]:
    """Rebuild candidates from residual claims when a run was interrupted.

    The producer's preserve_claims() removes claimed tasks from items, so the
    queue after a crash is items=[] + a claim. Never returns another worker's
    LIVE lease; de-duplicates by (path, blob_sha) so a malformed queue cannot
    produce two candidates for one task (I3).
    """
    queued = {
        (str(i.get("path")), str(i.get("blob_sha"))) for i in queue.get("items", [])
    }
    out: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for item in active_claims(queue):
        path, blob_sha = str(item.get("path")), str(item.get("blob_sha"))
        key = (path, blob_sha)
        if key in queued or key in seen:
            continue
        seen.add(key)
        kind = classify_claim(queue, path, blob_sha, worker, now, ttl)
        if kind in ("none", "other_fresh"):
            continue
        out.append({"path": path, "blob_sha": blob_sha,
                    "source": "residual_claim", "claim_class": kind})
    return out


def build_candidates(
    queue: dict, worker: str,
    now: datetime | None = None, ttl: int = CLAIM_TTL_SECONDS,
) -> list[dict]:
    """CANDIDATES = Q_ITEMS ∪ recovery_candidates(Q_CLAIMS) (v2.2 §2.1)."""
    items = [
        {"path": str(i.get("path")), "blob_sha": str(i.get("blob_sha")),
         "source": "queue_item"}
        for i in queue.get("items", [])
    ]
    return items + recovery_candidates(queue, worker, now, ttl)


def execution_identity(worker: str, path: str, blob_sha: str) -> str:
    """Stable TASK SCOPE id (not an attempt id).

    v2.3 round-3: this id is deliberately stable for a (worker, path,
    blob_sha) triple, and is used as ``scope_id`` in claims so result
    idempotency can be keyed on the task, not on a transient attempt. The
    per-attempt identity is ``new_run_id()``.
    """
    raw = f"{worker}|{path}|{blob_sha}".encode("utf-8")
    return "run-" + hashlib.sha256(raw).hexdigest()[:16]


def new_run_id(worker: str = "", path: str = "", blob_sha: str = "",
               at: str | None = None) -> str:
    """A UNIQUE id for EVERY independent execution attempt.

    GPT round-3 directive item 3: two consecutive attempts of the same task
    must never share a run_id, even for the same worker and blob_sha. UUID4
    guarantees uniqueness without a shared counter (workers run in different
    processes/hosts). Result idempotency does NOT depend on this id: it is
    keyed on deterministic_result_path(path, blob_sha).
    """
    stamp = at or now_iso()
    raw = f"{worker}|{path}|{blob_sha}|{stamp}|{uuid.uuid4().hex}".encode("utf-8")
    return "run-" + hashlib.sha256(raw).hexdigest()[:24]


def lease_expiry(stamp: str, ttl: int = CLAIM_TTL_SECONDS) -> str:
    parsed = parse_ts(stamp)
    if parsed is None:
        return stamp
    return (parsed + timedelta(seconds=ttl)).strftime("%Y-%m-%dT%H:%M:%SZ")


def deterministic_result_path(path: str, blob_sha: str) -> str:
    """Idempotent result name: no second result file for the same task sha."""
    return f"results/{Path(path).stem}-{blob_sha[:12]}.md"


def find_claim_index(claims: list[dict], path: str, blob_sha: str) -> int | None:
    return next(
        (i for i, c in enumerate(claims)
         if (str(c.get("path")), str(c.get("blob_sha"))) == (path, blob_sha)),
        None,
    )


def claim_task_with_identity(
    queue: dict, path: str, blob_sha: str, worker: str, at: str | None = None,
    run_id: str | None = None,
) -> dict | None:
    """Claim + UNIQUE per-attempt run id + lease policy, CAS-persisted by caller.

    ``run_id`` may be supplied only when re-attaching to an existing attempt
    (never for a new one). A fresh independent attempt always gets a new id.
    ``scope_id`` stays stable for the task so result idempotency is unaffected.
    """
    out = claim_task(queue, path, blob_sha, worker, at)
    if out is None:
        return None
    stamp = at or now_iso()
    claims = active_claims(out)
    idx = find_claim_index(claims, path, blob_sha)
    if idx is None:
        return None
    claims[idx] = {**claims[idx],
                   "run_id": run_id or new_run_id(worker, path, blob_sha, stamp),
                   "scope_id": execution_identity(worker, path, blob_sha),
                   "started_at": stamp,
                   "last_heartbeat_at": stamp,
                   "lease_expires_at": lease_expiry(stamp),
                   "renew_count": 0,
                   "heartbeat_interval_seconds": HEARTBEAT_INTERVAL_SECONDS,
                   "max_renewals": MAX_LEASE_RENEWALS,
                   "max_runtime_seconds": MAX_TASK_RUNTIME_SECONDS}
    return {**out, "claims": claims}


def heartbeat_due(claim: dict, at: str | None = None,
                  interval: int = HEARTBEAT_INTERVAL_SECONDS) -> bool:
    """Whether enough time has passed since the last heartbeat/claim."""
    stamp = parse_ts(at or now_iso())
    last = parse_ts(claim.get("last_heartbeat_at") or claim.get("claimed_at") or "")
    if stamp is None or last is None:
        return True  # malformed timestamps must not skip the policy checks
    return (stamp - last).total_seconds() >= interval


def renewal_budget_exhausted(
    claim: dict, max_renewals: int = MAX_LEASE_RENEWALS
) -> bool:
    return int(claim.get("renew_count", 0)) >= max_renewals


def runtime_exceeded(claim: dict, at: str | None = None,
                     max_runtime: int = MAX_TASK_RUNTIME_SECONDS) -> bool:
    """Hard wall-clock ceiling measured from the attempt's started_at."""
    stamp = parse_ts(at or now_iso())
    started = parse_ts(claim.get("started_at") or claim.get("claimed_at") or "")
    if stamp is None or started is None:
        return False
    return (stamp - started).total_seconds() > max_runtime


def lease_policy_decision(
    claim: dict, worker: str, run_id: str, at: str | None = None,
    interval: int = HEARTBEAT_INTERVAL_SECONDS,
    max_renewals: int = MAX_LEASE_RENEWALS,
    max_runtime: int = MAX_TASK_RUNTIME_SECONDS,
) -> str:
    """One of: renew / heartbeat_too_soon / renewal_limit / timeout_exit /
    not_owner / run_id_mismatch / stale."""
    if str(claim.get("worker", "")) != worker:
        return "not_owner"
    expected = claim.get("run_id") or execution_identity(
        worker, str(claim.get("path", "")), str(claim.get("blob_sha", "")))
    if expected != run_id:
        return "run_id_mismatch"
    # Timeout exit is checked BEFORE staleness: an over-budget / over-runtime
    # attempt must terminate as a FAILURE (not be silently taken over), which
    # is the whole point of the round-3 timeout mechanism. If stale came first
    # it would always win for long-running tasks and mask the timeout.
    if runtime_exceeded(claim, at, max_runtime):
        return "timeout_exit"
    if renewal_budget_exhausted(claim, max_renewals):
        return "timeout_exit"
    if claim_is_stale(claim, parse_ts(at or now_iso())):
        return "stale"
    if not heartbeat_due(claim, at, interval):
        return "heartbeat_too_soon"
    return "renew"


def heartbeat_claim(
    queue: dict, path: str, blob_sha: str, worker: str, run_id: str,
    at: str | None = None, ttl: int = CLAIM_TTL_SECONDS,
    enforce_policy: bool = True,
) -> dict | None:
    """Long task renews its OWN lease; prevents premature takeover.

    v2.3 round-3: renewals are now bounded. A heartbeat that arrives too
    early, exceeds MAX_LEASE_RENEWALS, or passes MAX_TASK_RUNTIME_SECONDS is
    refused (None) instead of extending the lease. The caller MUST treat a
    ``timeout_exit`` policy decision as a terminal failure, never as a fresh
    attempt.
    ``enforce_policy=False`` exists ONLY for offline legacy replay fixtures.
    A production caller MUST NOT pass it: doing so bypasses the heartbeat
    interval, the renewal cap and the 14400s timeout, recreating an unbounded
    lease. No caller in this repository passes False (verified by contract
    test ``test_no_production_caller_disables_lease_policy``).
    """
    claims = active_claims(queue)
    idx = find_claim_index(claims, path, blob_sha)
    if idx is None:
        return None
    entry = claims[idx]
    if str(entry.get("worker", "")) != worker:
        return None
    expected = entry.get("run_id") or execution_identity(worker, path, blob_sha)
    if expected != run_id:
        return None
    stamp = at or now_iso()
    if enforce_policy:
        decision = lease_policy_decision(entry, worker, run_id, stamp)
        if decision != "renew":
            return None
    claims[idx] = {**entry,
                   "claimed_at": stamp,
                   "last_heartbeat_at": stamp,
                   "lease_expires_at": lease_expiry(stamp, ttl),
                   "renew_count": int(entry.get("renew_count", 0)) + 1}
    return {**queue, "version": int(queue.get("version", 0)) + 1, "claims": claims}


def takeover_claim_with_identity(
    queue: dict, path: str, blob_sha: str, worker: str, at: str | None = None,
    now: datetime | None = None, ttl: int = CLAIM_TTL_SECONDS,
    run_id: str | None = None,
) -> dict | None:
    """Take over an EXPIRED foreign claim and start a NEW unique attempt."""
    out = takeover_claim(queue, path, blob_sha, worker, at, now, ttl)
    if out is None:
        return None
    stamp = at or now_iso()
    claims = active_claims(out)
    idx = find_claim_index(claims, path, blob_sha)
    if idx is None:
        return None
    claims[idx] = {**claims[idx],
                   "run_id": run_id or new_run_id(worker, path, blob_sha, stamp),
                   "scope_id": execution_identity(worker, path, blob_sha),
                   "started_at": stamp,
                   "last_heartbeat_at": stamp,
                   "lease_expires_at": lease_expiry(stamp, ttl),
                   "renew_count": 0,
                   "heartbeat_interval_seconds": HEARTBEAT_INTERVAL_SECONDS,
                   "max_renewals": MAX_LEASE_RENEWALS,
                   "max_runtime_seconds": MAX_TASK_RUNTIME_SECONDS}
    return {**out, "claims": claims}


def cleanup_own_claim(
    queue: dict, path: str, blob_sha: str, worker: str, run_id: str | None = None
) -> dict | None:
    """Remove exactly ONE claim: mine, with my run id; never another worker's.

    Legacy claims without run_id are still removable by their own worker so a
    pre-v2.3 residual claim can always be converged.
    """
    claims = active_claims(queue)
    idx = find_claim_index(claims, path, blob_sha)
    if idx is None or str(claims[idx].get("worker", "")) != worker:
        return None
    if run_id is not None and claims[idx].get("run_id") not in (None, run_id):
        return None
    remaining = [c for i, c in enumerate(claims) if i != idx]
    return {**queue, "version": int(queue.get("version", 0)) + 1,
            "claims": remaining}


def gate_decision(
    candidate: dict, text: str, root: Path, processed: dict | None = None
) -> str:
    """v2.3 §3 / §3.1 idempotency gates, CORRECTED ORDER.

    v2.2 evaluated content_changed (#4) before resume_in_progress (#5). A
    crash after the status write always changes the file sha, so gate #4 won
    and the task was orphaned in 进行中 with no claim and no queue item.
    Here 进行中 is checked FIRST, so an interrupted run resumes; the
    content_changed branch is only reachable for a genuinely edited 待办 file,
    which the producer CAN re-enqueue with the new sha.
    """
    path, claim_sha = candidate["path"], candidate["blob_sha"]
    status = read_field(text, STATUS_FIELDS)
    terminal = status in ("待审核", "已完成") or status.startswith("失败")
    state = ledger_status(processed or {"items": []}, path, claim_sha)
    if state is not None:
        return "recovered_after_failed" if state == "failed" else "recovered_after_execute"
    if find_prior_result(root, path, claim_sha):
        return "recovered_after_result"
    if terminal:
        return "recovered_after_terminal"
    if status == "进行中":
        return "resume_in_progress"
    if (candidate.get("source") == "residual_claim"
            and git_blob_sha(text) != claim_sha):
        return "content_changed"
    if status in STATUS_ALLOWED:
        return "execute"
    return "skip_unknown_status"


# ---------------------------------------------------------------------------
# v2.3 round-3: recovered_after_failed closeout (GPT directive item 2)
# ---------------------------------------------------------------------------
def recovered_failed_closeout_plan(
    root: Path, queue: dict, processed: dict,
    path: str, blob_sha: str, worker: str,
    run_id: str | None = None, at: str | None = None,
    reason: str = "boundary_blocked", task_text: str | None = None,
    errors_text: str | None = None,
) -> dict:
    """PURE planner for the recovered_after_failed terminal branch.

    The v2.3 gate returns ``recovered_after_failed`` but previously had NO
    closeout: no result confirmation, no ledger check, no claim cleanup and
    therefore no proof that a second round could not re-execute the task.
    This planner produces an ordered, CAS-ready write list covering the full
    official C2 closeout. It writes NOTHING by itself.

    Official C2 / V23 §3.3 - six guarantees (documentation and code aligned):
      1. Result confirmation  - find_prior_result() is consulted; a second
         result file is NEVER created (results/ stays append-only, I5).
      2. Ledger update        - a (path, blob_sha) entry is ensured with an
         explicit status=failed; an existing entry is never duplicated.
      3. Task status          - stays a 失败（...）terminal; never flipped back
         to 待办 / 进行中 / 待审核, and NEVER written as 已完成 (I6).
      4. Claim cleanup        - only this worker's matching claim is removed;
         items / blocked / policy are copied verbatim (I1).
      5. errors.md            - ONE append-only audit line, explicitly NOT a
         new failure: counts_toward_breaker=False, never increments
         consecutive_failures, never triggers the 3-strike circuit breaker (I9).
      6. Re-execution guard   - ledger_blocks() stays True and gate_decision()
         still returns recovered_after_failed, never "execute".
    """
    stamp = at or now_iso()
    candidate = {"path": path, "blob_sha": blob_sha, "source": "residual_claim"}

    # (1) Result confirmation - read only, never create / overwrite / delete.
    prior = find_prior_result(root, path, blob_sha)
    result_confirmation = {
        "prior_result": prior,
        "create_result": False,
        "delete_result": False,
        "note": ("prior result found; confirmed, no second file"
                 if prior else
                 "failed task has no success result; none is fabricated"),
    }

    # (2) Ledger update - idempotent, append-only, version + 1 only on change.
    state = ledger_status(processed, path, blob_sha)
    ledger = {
        **processed,
        "items": [dict(i) for i in processed.get("items", [])],
    }
    if state == "failed":
        ledger_action, ledger_changed = "already_recorded_failed", False
    elif state is not None:
        # Never overwrite a successful/legacy entry with a failure marker.
        ledger_action, ledger_changed = "preserved_existing_" + state, False
    else:
        ledger["items"].append({
            "path": path, "blob_sha": blob_sha,
            "executed_at": stamp, "worker": worker,
            "run_id": run_id, "result": prior,
            "status": "failed", "reason": reason,
        })
        ledger["version"] = int(ledger.get("version", 0)) + 1
        ledger_action, ledger_changed = "append_failed_marker", True

    # (3) Claim cleanup - strictly own, (path, blob_sha, run_id) matched.
    cleaned = cleanup_own_claim(queue, path, blob_sha, worker, run_id)
    if cleaned is None:
        queue_after, claim_action, claim_removed = queue, "no_own_claim", 0
    else:
        queue_after = cleaned
        claim_action = "removed_own_claim"
        claim_removed = len(active_claims(queue)) - len(active_claims(cleaned))

    # (4) Terminal status must stay failed; never flip back to a pending state.
    status = read_field(task_text or "", STATUS_FIELDS)
    if status.startswith("失败"):
        status_action, status_text = "keep_failed_terminal", task_text
    elif task_text is not None and status:
        status_action = "set_failed_terminal"
        status_text = set_status(task_text, f"失败（{reason}）")
    else:
        status_action, status_text = "not_applicable", task_text

    # (5) errors.md - ONE append-only audit line, deduplicated by exact line.
    # It records the CLOSEOUT, not a new task failure: I9 says a failure is
    # recorded once and never retried, so this must not increment
    # consecutive_failures or trip the 3-strike circuit breaker.
    existing_errors = errors_text or ""
    errors_line = (
        f"- {stamp} | task={path} | worker={worker} | "
        f"run_id={run_id or '-'} | reason=recovered_after_failed_closed: "
        f"台账已有 failed 记录，本次仅收尾，不重跑任务正文\n"
    )
    errors_changed = errors_line not in existing_errors
    errors_content = (existing_errors.rstrip("\n") + "\n" + errors_line
                      if errors_changed else existing_errors)

    writes = []
    if status_action == "set_failed_terminal":
        writes.append({"path": path, "content": status_text, "sha": "task_file"})
    if ledger_changed:
        writes.append({"path": f"{STATE_DIR}/processed.json",
                       "content": write_json_payload(ledger), "sha": "ledger_file"})
    if claim_removed:
        writes.append({"path": f"{STATE_DIR}/queue.json",
                       "content": write_json_payload(queue_after), "sha": "queue_file"})
    if errors_changed:
        writes.append({"path": "errors.md", "content": errors_content,
                       "sha": "errors_file", "append_only": True})

    text_for_gate = status_text if status_text is not None else "状态：失败（原因）\n"
    return {
        "decision": "recovered_after_failed",
        "result_confirmation": result_confirmation,
        "ledger": {"action": ledger_action, "changed": ledger_changed,
                   "status": ledger_status(ledger, path, blob_sha),
                   "value": ledger},
        "claim_cleanup": {"action": claim_action, "removed": claim_removed,
                          "value": queue_after},
        "status": {"action": status_action, "text": status_text},
        "errors": {"append": errors_changed, "line": errors_line,
                   "content": errors_content,
                   "counts_toward_breaker": False,
                   "reason": "audit_only_not_a_new_failure"},
        "writes": writes,
        "reexecution_blocked": (
            ledger_blocks(ledger, path, blob_sha)
            and gate_decision(candidate, text_for_gate, root, ledger)
            != "execute"
        ),
        "gate_after": gate_decision(candidate, text_for_gate, root, ledger),
        "task_terminal": "待审核",
        "never_mark_completed": True,
    }


def write_json_payload(value) -> str:
    """Exact bytes write_json() would produce, for CAS write planning."""
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def apply_recovered_failed_closeout(plan: dict, reader, writer) -> list[dict]:
    """Execute a closeout plan with CAS on the ORIGINAL blob sha of each file.

    ``reader(rel) -> (text, sha)`` and ``writer(rel, content, sha) -> new_sha``
    are injected so the same code path works offline and against the GitHub
    Contents API. Every write presents the sha it just read; a 409 equivalent
    propagates to the caller (single attempt, no retry - I7/I9).
    """
    evidence = []
    for step in plan["writes"]:
        _, seen_sha = reader(step["path"])
        new_sha = writer(step["path"], step["content"], seen_sha)
        evidence.append({"path": step["path"], "presented_sha": seen_sha,
                         "new_sha": new_sha})
    return evidence


if __name__ == "__main__":
    raise SystemExit(main())
