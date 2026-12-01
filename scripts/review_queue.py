#!/usr/bin/env python3
"""v2.4 review.json integration: auto-enqueue, CAS, idempotency, leases.

Authorisation: GPT-WB-20261202-03 (v2.4 test branch development ONLY; this
module ships on automation/v24-review-integration and is NOT deployed).

WHAT THIS MODULE ADDS
---------------------
The v2.3 consumer ends at「待审核」with the result file and processed.json
ledger committed. Muse's runbook (GPT-MUSE-20261202-01) expects the executor
to ALSO append a ``pending_review`` entry to ``automation/state/review.json``,
and expects the reviewer to claim a lease on that entry. Neither side had
shared, tested mechanics. This module provides them as PURE planners that
operate on plain dicts and never write anything themselves - exactly like
``recovered_failed_closeout_plan`` / ``apply_recovered_failed_closeout`` in
ai_team_poll.py. Callers drive the writes through a CAS store:

  * Offline tests / design checks: ``cas_harness.SnapshotStore``.
  * Production (v2.4 prompt §15): GitHub Contents API
    ``create_or_update_file`` with the ORIGINAL snapshot blob sha, HTTP 409
    -> give up this round, no retry (I7).

Protocol invariants carried over from v2.3 (I7 / I9 / I11):
  * CAS is always on the ORIGINAL snapshot sha (never a re-read current sha).
  * A conflict (StaleSnapshot / HTTP 409) means: stop, record an audit line,
    do NOT retry in the same round. The backfill path converges next round.
  * review.json is an INDEX file. The facts (results/*.md, processed.json,
    tasks/<x>.md status) are the record of truth; a failed index write never
    rolls the facts back and never counts toward the 3-strike breaker.

Idempotency key: (task, blob_sha, review_round). One entry per key, ever.
Round cap: max_review_rounds from review.json (default 2); the executor only
ever OPENS a round (pending_review) or REOPENs one after returned_for_fix;
conclusions (reviewed / escalated) belong to the reviewer alone.

Pure offline: no network, no GitHub API, no task execution, no deletions.
"""
from __future__ import annotations

from datetime import datetime, timezone

from ai_team_poll import CLOCK_SKEW_TOLERANCE_SECONDS, now_iso, parse_ts

# ---------------------------------------------------------------------------
# States and defaults (mirrors automation/state/review.json + the runbook)
# ---------------------------------------------------------------------------
REVIEW_PENDING = "pending_review"        # executor opens a round
REVIEW_CLAIMED = "review_claimed"        # reviewer holds a lease
REVIEWED = "reviewed"                    # reviewer verdict: pass
RETURNED_FOR_FIX = "returned_for_fix"    # reviewer verdict: rework
REVIEW_ESCALATED = "escalated"           # round cap reached -> GPT decides

# Only the executor opens/reopens rounds. The reviewer's verdicts are NOT
# executor-writable states; enqueue_plan() refuses to touch them.
EXECUTOR_OPENABLE_FROM = (RETURNED_FOR_FIX,)

DEFAULT_LEASE_TTL_SECONDS = 3600
DEFAULT_MAX_REVIEW_ROUNDS = 2
DEFAULT_REVIEWER = "muse"

_ENQUEUE_CONFLICT_REASON = "review_enqueue_conflict"
_BACKFILL_REASON = "review_backfill"


def lease_ttl(review: dict) -> int:
    return int(review.get("lease_ttl_seconds") or DEFAULT_LEASE_TTL_SECONDS)


def max_rounds(review: dict) -> int:
    return int(review.get("max_review_rounds") or DEFAULT_MAX_REVIEW_ROUNDS)


def find_review_entry(
    review: dict, task: str, blob_sha: str, review_round: int | None = None
) -> dict | None:
    """Return the entry for this idempotency key, if present."""
    for item in review.get("items", []):
        if (str(item.get("task")), str(item.get("blob_sha"))) != (task, blob_sha):
            continue
        if review_round is None or int(item.get("review_round", 1)) == review_round:
            return item
    return None


def latest_round(review: dict, task: str, blob_sha: str) -> int:
    """Highest review_round for this (task, blob_sha); 0 when never reviewed."""
    return max(
        (
            int(item.get("review_round", 1))
            for item in review.get("items", [])
            if (str(item.get("task")), str(item.get("blob_sha"))) == (task, blob_sha)
        ),
        default=0,
    )


def _entry(
    task: str, blob_sha: str, result_path: str, worker: str, run_id: str,
    submitted_at: str, review_round: int,
) -> dict:
    return {
        "task": task,
        "blob_sha": blob_sha,
        "result_path": result_path,
        "status": REVIEW_PENDING,
        "review_round": review_round,
        "submitted_at": submitted_at,
        "worker": worker,
        "run_id": run_id,
    }


def enqueue_plan(
    review: dict, task: str, blob_sha: str, result_path: str,
    worker: str, run_id: str, submitted_at: str | None = None,
) -> dict:
    """PURE planner: append ONE pending_review entry for this round, or skip.

    Decisions, in order:
      1. An open round already exists for this key (pending_review or
         review_claimed at the latest round)  -> ``skip_already_enqueued``
         (idempotent, version untouched, NOTHING is written twice).
      2. A verdict exists for the latest round:
         - ``returned_for_fix`` and rounds remain -> open round N+1.
         - ``returned_for_fix`` but the cap is exhausted -> the reviewer
           should have set ``escalated``; the executor writes nothing.
         - ``reviewed`` / ``escalated`` -> terminal, never reopened here.
      3. Nothing found -> open round 1.

    The plan carries the FULL next review.json document so the caller can
    cas_write() it in one shot; ``changed`` tells whether a write is needed
    at all (I8: no change -> zero writes).
    """
    stamp = submitted_at or now_iso()
    cap = max_rounds(review)
    latest = latest_round(review, task, blob_sha)
    current = find_review_entry(review, task, blob_sha, latest) if latest else None

    if current is not None and current.get("status") in (REVIEW_PENDING, REVIEW_CLAIMED):
        return {
            "action": "skip_already_enqueued", "changed": False,
            "review_round": int(current.get("review_round", latest)),
            "reason": "same key already open in review.json",
            "next_review": review, "entry": None,
        }
    if current is not None and current.get("status") in (REVIEWED, REVIEW_ESCALATED):
        return {
            "action": "skip_terminal_verdict", "changed": False,
            "review_round": latest, "reason": current["status"],
            "next_review": review, "entry": None,
        }
    if current is not None and current.get("status") == RETURNED_FOR_FIX:
        if latest >= cap:
            return {
                "action": "skip_round_exhausted", "changed": False,
                "review_round": latest,
                "reason": "max_review_rounds reached; escalation belongs to the reviewer",
                "next_review": review, "entry": None,
            }
        new_round = latest + 1
    else:
        new_round = 1

    entry = _entry(task, blob_sha, result_path, worker, run_id, stamp, new_round)
    next_review = {
        **review,
        "version": int(review.get("version", 0)) + 1,
        "items": [dict(i) for i in review.get("items", [])] + [entry],
    }
    action = "append_next_round" if new_round > 1 else "append"
    return {
        "action": action, "changed": True, "review_round": new_round,
        "reason": _BACKFILL_REASON if action == "append_next_round" else "review_enqueue",
        "next_review": next_review, "entry": entry,
    }


def backfill_needed(
    review: dict, task: str, blob_sha: str, facts_status: str,
    ledger_status: str | None, result_path: str | None,
) -> bool:
    """True when the FACTS say「executed + awaiting review」but review.json
    has no OPEN entry for this (task, blob_sha).

    This is the failure-recovery predicate: a crash or a 409 between the
    consumer closeout and the review enqueue leaves exactly this state. The
    facts are authoritative (results/*.md + processed.json + task status);
    the index must converge to them WITHOUT re-executing the task.
    """
    if facts_status != "待审核":
        return False
    if ledger_status != "executed":
        return False
    if not result_path:
        return False
    latest = latest_round(review, task, blob_sha)
    current = find_review_entry(review, task, blob_sha, latest) if latest else None
    if current is None:
        return True
    # FIX F1/F2 (GPT-WB-20261202-07): backfill is the crash-recovery predicate
    # for the narrow window between consumer closeout and review enqueue, where
    # there is NO index entry at all. Any existing entry for this key means the
    # index already reflects the facts, so NO backfill is needed.
    # In particular:
    #   * returned_for_fix: rework not done yet -> must NOT be re-enqueued as a
    #     fresh round (F1: burned round 2 / spurious GPT escalation).
    #   * escalated: terminal verdict -> must not be reopened (F2).
    # Re-enqueueing after genuine rework goes through the NORMAL enqueue path
    # with a NEW run_id/result, never through this backfill predicate.
    return False


def claim_lease_plan(
    review: dict, task: str, blob_sha: str, reviewer: str = DEFAULT_REVIEWER,
    at: str | None = None, now: datetime | None = None,
) -> dict:
    """PURE planner for the reviewer lease (runbook §2, Muse side).

    Decisions:
      * no open entry                    -> ``no_entry`` (nothing to claim)
      * verdict already recorded         -> ``already_reviewed``
      * lease fresh (someone else holds) -> ``lease_fresh`` (REFUSE: this is
        the duplicate-claim guard; two claimants on the same snapshot resolve
        to exactly one winner via CAS, the loser is zero-write)
      * lease expired / unreadable       -> ``lease_takeover`` with audit
        fields taken_over_from / taken_over_at and a brand-new lease
      * pending_review                   -> ``claim`` (first claim)

    Mirrors ai_team_poll.claim_is_stale(): a missing or malformed timestamp
    is treated as EXPIRED so a broken entry can never pin a review forever;
    a future stamp beyond the clock-skew tolerance is also expired.
    """
    stamp = at or now_iso()
    ttl = lease_ttl(review)
    latest = latest_round(review, task, blob_sha)
    entry = find_review_entry(review, task, blob_sha, latest) if latest else None

    if entry is None or entry.get("status") not in (REVIEW_PENDING, REVIEW_CLAIMED):
        return {
            "action": "no_entry" if entry is None else "already_reviewed",
            "changed": False, "next_review": review, "entry": None,
            "review_round": latest,
        }

    holder = str(entry.get("reviewer", ""))
    claimed = entry.get("claimed_at", "")
    expires = entry.get("lease_expires_at", "")
    fresh = False
    if entry.get("status") == REVIEW_CLAIMED:
        start = parse_ts(claimed)
        if start is None:
            fresh = False                     # unreadable -> recoverable
        else:
            current = now or datetime.now(timezone.utc)
            age = (current - start).total_seconds()
            if age < -CLOCK_SKEW_TOLERANCE_SECONDS:
                fresh = False                 # impossible future stamp
            elif expires:
                end = parse_ts(expires)
                fresh = end is not None and current <= end
            else:
                fresh = age < ttl

    if fresh:
        return {
            "action": "lease_fresh", "changed": False,
            "next_review": review, "entry": None, "review_round": latest,
            "holder": holder,
        }

    new_entry = {
        **entry,
        "status": REVIEW_CLAIMED,
        "reviewer": reviewer,
        "claimed_at": stamp,
        "lease_expires_at": _lease_expiry(stamp, ttl),
    }
    if entry.get("status") == REVIEW_CLAIMED:
        # Takeover of an expired/unreadable lease: leave an audit trail.
        new_entry["taken_over_from"] = holder
        new_entry["taken_over_at"] = stamp

    items = [
        new_entry
        if (str(i.get("task")), str(i.get("blob_sha")),
            int(i.get("review_round", 1)))
        == (task, blob_sha, latest)
        else dict(i)
        for i in review.get("items", [])
    ]
    return {
        "action": "lease_takeover" if entry.get("status") == REVIEW_CLAIMED else "claim",
        "changed": True,
        "next_review": {**review, "version": int(review.get("version", 0)) + 1,
                        "items": items},
        "entry": new_entry, "review_round": latest,
    }


def _lease_expiry(stamp: str, ttl: int) -> str:
    start = parse_ts(stamp)
    if start is None:
        # Unparseable stamps never occur from now_iso(); fall back to epoch
        # so the lease reads as immediately expired instead of forever-fresh.
        return "1970-01-01T00:00:00Z"
    from datetime import timedelta
    end = start + timedelta(seconds=ttl)
    return end.strftime("%Y-%m-%dT%H:%M:%SZ")


def verdict_plan(
    review: dict, task: str, blob_sha: str, verdict: str, reviewer: str,
    at: str | None = None, notes: str | None = None,
    record_path: str | None = None,
) -> dict:
    """PURE planner for the reviewer verdict (runbook §4.3 step 3).

    verdict must be one of reviewed / returned_for_fix / escalated. The
    executor NEVER calls this; it exists so both sides share one tested
    state machine. The verdict may only be recorded on an entry this
    reviewer currently HOLDS (status review_claimed with a matching
    reviewer) - a verdict written over someone else's fresh lease is a
    protocol violation and returns action=lease_not_held.
    """
    if verdict not in (REVIEWED, RETURNED_FOR_FIX, REVIEW_ESCALATED):
        return {"action": "invalid_verdict", "changed": False,
                "next_review": review, "entry": None}
    stamp = at or now_iso()
    latest = latest_round(review, task, blob_sha)
    entry = find_review_entry(review, task, blob_sha, latest) if latest else None
    if (entry is None or entry.get("status") != REVIEW_CLAIMED
            or str(entry.get("reviewer", "")) != reviewer):
        return {"action": "lease_not_held", "changed": False,
                "next_review": review, "entry": None, "review_round": latest}

    new_entry = {
        **entry,
        "status": verdict,
        "verdict_at": stamp,
        "verdict_notes": notes or "",
        "review_record": record_path or "",
    }
    items = [
        new_entry
        if (str(i.get("task")), str(i.get("blob_sha")),
            int(i.get("review_round", 1)))
        == (task, blob_sha, latest)
        else dict(i)
        for i in review.get("items", [])
    ]
    return {
        "action": "verdict_recorded", "changed": True,
        "next_review": {**review, "version": int(review.get("version", 0)) + 1,
                        "items": items},
        "entry": new_entry, "review_round": latest,
    }


# ---------------------------------------------------------------------------
# Failure-recovery audit line (errors.md is append-only, I9-compatible)
# ---------------------------------------------------------------------------
AUDIT_LINE_TEMPLATE = (
    "- {at} | task={task} | worker={worker} | run_id={run_id} | "
    "reason={reason}: {detail} | counts_toward_breaker=false"
)


def audit_line(at: str, task: str, worker: str, run_id: str,
               reason: str = _ENQUEUE_CONFLICT_REASON,
               detail: str = "review.json CAS conflict; facts unchanged; "
                             "backfill converges next round") -> str:
    """One append-only errors.md line. NEVER counts toward the breaker: the
    facts (result + ledger + status) are already committed; only the index
    write failed."""
    return AUDIT_LINE_TEMPLATE.format(
        at=at, task=task, worker=worker, run_id=run_id,
        reason=reason, detail=detail,
    )
