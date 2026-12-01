#!/usr/bin/env python3
"""Compatibility shim - v2.2 claim-lease reference is now UNIFIED.

PR #6 remediation (Muse review, B4 / V22 F1): there must be exactly ONE
implementation. All claim-lease logic now lives in ``scripts/ai_team_poll.py``
(the actual producer). This module only re-exports those names so the existing
24-case suite ``scripts/ai_team_recovery_test.py`` keeps working unchanged and
now exercises the real production code instead of a look-alike copy.

No network, no API calls, no writes.
"""
from __future__ import annotations

import json

from ai_team_poll import (  # noqa: F401  (single source of truth)
    CLAIM_REASON,
    CLAIM_TTL_SECONDS,
    CLOCK_SKEW_TOLERANCE_SECONDS,
    HEARTBEAT_INTERVAL_SECONDS,
    MAX_CONSECUTIVE_FAILURES,
    MAX_LEASE_RENEWALS,
    MAX_TASK_RUNTIME_SECONDS,
    OVERLAP_REASON,
    TIMEOUT_REASON,
    SELFTEST_PREFIXES,
    SELFTEST_REASON,
    active_claims,
    already_executed,
    build_candidates,
    claim_is_stale,
    claim_task,
    claim_task_with_identity,
    classify_claim,
    cleanup_own_claim,
    complete_task,
    deterministic_result_path,
    execution_identity,
    find_claim_index,
    find_prior_result,
    gate_decision,
    git_blob_sha,
    heartbeat_claim,
    heartbeat_due,
    is_selftest_path,
    lease_expiry,
    lease_policy_decision,
    ledger_blocks,
    ledger_status,
    locked_baseline_paths,
    new_run_id,
    now_iso,
    overlapping_run_detected,
    parse_ts,
    preserve_claims,
    recovery_candidates,
    recovered_failed_closeout_plan,
    apply_recovered_failed_closeout,
    renew_claim,
    renewal_budget_exhausted,
    runtime_exceeded,
    set_status,
    takeover_claim,
    takeover_claim_with_identity,
    worker_overlap_decision,
)


def queue_blob_payload(value: dict) -> str:
    """Exact bytes used by write_json - kept here for the old harness callers."""
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"
