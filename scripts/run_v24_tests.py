#!/usr/bin/env python3
"""SEPARATE entry point for the v2.4 review-integration suite.

Authorisation: GPT-WB-20261202-03 (test branch only).

Why a separate runner: the authorised baseline keeps the ORIGINAL 170-case
regression (scripts/run_all_tests.py, 6 modules) byte-identical, and requires
new tests to be counted SEPARATELY. This runner reports the v2.4 module count
honestly via suite.countTestCases() and never mixes totals with the 170.

CI wiring (verify job) touches .github/workflows/ - a hard boundary - so it
is deliberately NOT done here and remains a pending GPT authorisation item.

Run: python scripts/run_v24_tests.py
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

V24_MODULES = (
    "ai_team_v24_test",   # v2.4: review.json CAS / idempotency / lease / recovery
)


def main() -> int:
    total = 0
    failed = []
    for name in V24_MODULES:
        suite = unittest.defaultTestLoader.loadTestsFromName(name)
        result = unittest.TextTestRunner(verbosity=0, stream=sys.stderr).run(suite)
        count = suite.countTestCases()
        bad = len(result.failures) + len(result.errors)
        total += count
        print(f"{name}: {count} cases | {bad} failed")
        if bad:
            failed.append(name)
    print(f"V24 TOTAL: {total} cases across {len(V24_MODULES)} module(s) | "
          f"failed modules: {', '.join(failed) if failed else 'none'}")
    print("(original 170-case regression is counted separately by "
          "scripts/run_all_tests.py and is NOT modified by this branch)")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
