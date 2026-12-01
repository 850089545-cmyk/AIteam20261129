#!/usr/bin/env python3
"""v2.2 authoritative claim-lease reference implementation.

WHY THIS MODULE EXISTS
----------------------
scripts/ai_team_poll.py is the PRODUCER. Its run() never calls any claim
helper; the claim functions there are offline reference implementations for
the consumer prompt. Two of them are defective in v2.1:

  1. claim_is_stale() uses (now - at) >= ttl. A claimed_at written by a UTC+8
     host with a "Z" suffix is in the FUTURE, so the age stays negative and
     the lease is treated as live for the whole offset. Renewing with the same
     wrong clock pins the task forever. Real evidence: queue.json had
     generated_at=2026-12-01T12:22:00Z while UTC was ~06:55Z.
  2. There is no recovery_candidates(). The producer's preserve_claims()
     removes a claimed task from items, so after an interrupted run the queue
     is items=[] + a residual claim. v2/v2.1 walk Q_ITEMS only and declare
     "queue empty" - the recovery path is unreachable even in v2.1.

This module is self-contained and is the executable counterpart of
automation/AUTOMATION_PROMPT.md v2.2. It does NOT rewrite the 730-line
producer script: syncing these fixes back into ai_team_poll.py before merging
PR #6 is recorded as a pending approval item in the test report.

No network, no API calls, no writes.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

CLAIM_TTL_SECONDS = 7200
CLOCK_SKEW_TOLERANCE_SECONDS = 300
CLAIM_REASON = "claimed_in_progress"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(str(value), "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
    except (ValueError, TypeError):
        return None


def git_blob_sha(text: str) -> str:
    data = text.encode("utf-8")
    header = b"blob " + str(len(data)).encode("ascii") + b"\x00"
    return hashlib.sha1(header + data).hexdigest()


def active_claims(queue: dict) -> list[dict]:
    return [dict(item) for item in queue.get("claims", []) if item.get("path")]


def claim_is_stale(
    claim: dict, now: datetime | None = None, ttl: int = CLAIM_TTL_SECONDS
) -> bool:
    """Stale = expired, unreadable, or implausibly in the future."""
    at = parse_ts(claim.get("claimed_at", ""))
    if at is None:
        return True
    now = now or datetime.now(timezone.utc)
    age = (now - at).total_seconds()
    if age < -CLOCK_SKEW_TOLERANCE_SECONDS:
        return True
    return age >= ttl


def classify_claim(
    queue: dict, path: str, blob_sha: str, worker: str,
    now: datetime | None = None, ttl: int = CLAIM_TTL_SECONDS,
) -> str:
    found = next(
        (item for item in active_claims(queue)
         if (str(item.get("path")), str(item.get("blob_sha"))) == (path, blob_sha)),
        None,
    )
    if found is None:
        return "none"
    prefix = "own" if str(found.get("worker", "")) == worker else "other"
    return prefix + ("_stale" if claim_is_stale(found, now, ttl) else "_fresh")


def renew_claim(
    queue: dict, path: str, blob_sha: str, worker: str, at: str | None = None
) -> dict | None:
    claims = active_claims(queue)
    index = next(
        (i for i, item in enumerate(claims)
         if (str(item.get("path")), str(item.get("blob_sha"))) == (path, blob_sha)),
        None,
    )
    if index is None or str(claims[index].get("worker", "")) != worker:
        return None
    stamp = at or now_iso()
    claims[index] = {**claims[index], "worker": worker,
                     "claimed_at": stamp, "renewed_at": stamp}
    return {**queue, "version": int(queue.get("version", 0)) + 1, "claims": claims}


def takeover_claim(
    queue: dict, path: str, blob_sha: str, worker: str, at: str | None = None,
    now: datetime | None = None, ttl: int = CLAIM_TTL_SECONDS,
) -> dict | None:
    claims = active_claims(queue)
    index = next(
        (i for i, item in enumerate(claims)
         if (str(item.get("path")), str(item.get("blob_sha"))) == (path, blob_sha)),
        None,
    )
    if index is None or str(claims[index].get("worker", "")) == worker:
        return None
    if not claim_is_stale(claims[index], now, ttl):
        return None
    stamp = at or now_iso()
    claims[index] = {
        "path": path, "blob_sha": blob_sha, "worker": worker,
        "claimed_at": stamp,
        "taken_over_from": str(claims[index].get("worker", "")),
        "taken_over_at": stamp,
    }
    return {**queue, "version": int(queue.get("version", 0)) + 1, "claims": claims}


def recovery_candidates(
    queue: dict, worker: str,
    now: datetime | None = None, ttl: int = CLAIM_TTL_SECONDS,
) -> list[dict]:
    """Rebuild candidates from residual claims when items is empty.

    Never returns another worker's LIVE lease. De-duplicates by
    (path, blob_sha) so a malformed queue cannot yield two candidates (I3).
    """
    queued = {
        (str(item.get("path")), str(item.get("blob_sha")))
        for item in queue.get("items", [])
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
        if kind in ("other_fresh", "none"):
            continue
        out.append({"path": path, "blob_sha": blob_sha,
                    "source": "residual_claim", "claim_class": kind})
    return out


def already_executed(processed: dict, path: str, blob_sha: str) -> bool:
    return any(
        (str(item.get("path")), str(item.get("blob_sha"))) == (path, blob_sha)
        and str(item.get("status", "executed")) == "executed"
        for item in processed.get("items", [])
    )


def find_prior_result(root: Path, path: str, blob_sha: str) -> str | None:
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
    """Producer merge: carry claims over, remove claimed entries from items."""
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


def queue_blob_payload(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"
