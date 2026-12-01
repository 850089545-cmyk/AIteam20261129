#!/usr/bin/env python3
"""Single entry point for EVERY offline regression suite in PR #6.

Since C5 was authorised on 2026-12-01 this IS the CI hook that the verify job
runs under Python 3.11. Module counts come from suite.countTestCases(), so the
TOTAL changes honestly whenever a test is added or removed. The workflow calls
this runner instead of hard-coding any individual module.

Run: python scripts/run_all_tests.py
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

MODULES = (
    "ai_team_poll_test",           # 45 - producer / CAS / concurrency / failure
    "ai_team_recovery_test",       # 24 - lease, recovery candidates, idempotency
    "pr6_offline_audit_test",      # 16 - shipped contract + local git replay
    "ai_team_remediation_test",    # 18 - isolation, heartbeat, recovery replay
    "ai_team_round3_test",         # 33 - original-snapshot CAS + round-3 fixes
    "ai_team_acceptance_test",     # 17 - official C1-C5 contracts + reverse control
)

# Module counts are NEVER hardcoded in the runner: suite.countTestCases() is
# the single source of truth, so adding a test honestly changes TOTAL.
CONCURRENCY_TESTS = (
    "ai_team_poll_test.ProducerConsumerConcurrency",
    "ai_team_recovery_test.ConcurrentConflict",
    "pr6_offline_audit_test.IsolatedConcurrency",
    "ai_team_remediation_test.IsolatedRuntimeReplay.test_concurrent_claims_have_exactly_one_winner",
    "ai_team_round3_test.OriginalSnapshotCAS",
    "ai_team_acceptance_test.OfficialC3Lease.test_simultaneous_starters_are_resolved_by_original_snapshot_cas",
)


def run_module(name: str) -> tuple[int, int]:
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    result = unittest.TextTestRunner(verbosity=0, stream=sys.stderr).run(suite)
    return suite.countTestCases(), len(result.failures) + len(result.errors)


def main() -> int:
    total = 0
    failed = []
    for name in MODULES:
        count, bad = run_module(name)
        total += count
        print(f"{name}: {count} cases | {bad} failed")
        if bad:
            failed.append(name)
    print(f"TOTAL: {total} cases across {len(MODULES)} modules | "
          f"failed modules: {', '.join(failed) if failed else 'none'}")
    return 1 if failed else 0


def concurrency_suite() -> unittest.TestSuite:
    loader = unittest.defaultTestLoader
    return unittest.TestSuite(
        loader.loadTestsFromName(name) for name in CONCURRENCY_TESTS
    )


if __name__ == "__main__":
    raise SystemExit(main())
