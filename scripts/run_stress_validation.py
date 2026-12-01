#!/usr/bin/env python3
"""Round-3 stress validation (GPT directive item 1 / C1 acceptance).

  * concurrency-special suite: >= 100 CONSECUTIVE runs, zero failures
  * full regression suite:     >= 10  CONSECUTIVE runs, zero failures

Both are offline (temp dirs, in-memory CAS stores, local bare git). Each run
is a fresh unittest suite in the SAME process, so thread races are genuinely
re-exercised (a suite is never cached). Results are written as a machine-
readable JSON log plus a human-readable Markdown log; the process exits
non-zero on ANY failure. CI wiring itself was separately approved and applied
in C5; this runner remains pure offline and never edits the workflow.

Usage:
  python scripts/run_stress_validation.py --concurrency-runs 100 \
      --regression-runs 10 --out-dir automation/state/round3-logs
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_all_tests  # noqa: E402


def utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_once(suite_factory, label: str, index: int) -> dict:
    suite = suite_factory()
    started = time.perf_counter()
    result = unittest.TextTestRunner(verbosity=0, stream=sys.stderr).run(suite)
    elapsed = time.perf_counter() - started
    failures = len(result.failures) + len(result.errors)
    entry = {
        "run": index,
        "suite": label,
        "cases": suite.countTestCases(),
        "failures": failures,
        "errors": len(result.errors),
        "assertion_failures": len(result.failures),
        "seconds": round(elapsed, 4),
        "ok": result.wasSuccessful(),
    }
    if failures:
        entry["details"] = [str(f)[:400] for f, _ in result.failures]
        entry["error_details"] = [str(e)[:400] for e, _ in result.errors]
    print(f"[{label}] run {index:03d}: {entry['cases']} cases | "
          f"{failures} failed | {entry['seconds']}s | "
          f"{'OK' if entry['ok'] else 'FAILED'}", flush=True)
    return entry


def full_suite():
    loader = unittest.defaultTestLoader
    return unittest.TestSuite(
        loader.loadTestsFromName(name) for name in run_all_tests.MODULES
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--concurrency-runs", type=int, default=100)
    ap.add_argument("--regression-runs", type=int, default=10)
    ap.add_argument("--out-dir", default="automation/state/round3-logs")
    args = ap.parse_args()

    if args.concurrency_runs < 100 or args.regression_runs < 10:
        print("REFUSING to lower Muse acceptance thresholds: "
              "concurrency >= 100, regression >= 10", file=sys.stderr)
        return 2

    out_dir = (HERE.parent / args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started_at = utc()
    t0 = time.perf_counter()
    concurrency, regression = [], []

    print(f"# round-3 stress start {started_at} python={platform.python_version()}")
    print(f"# concurrency suite: {run_all_tests.concurrency_suite().countTestCases()} cases")
    for i in range(1, args.concurrency_runs + 1):
        concurrency.append(run_once(run_all_tests.concurrency_suite,
                                    "concurrency", i))
    for i in range(1, args.regression_runs + 1):
        regression.append(run_once(full_suite, "regression", i))

    c_bad = [e for e in concurrency if not e["ok"]]
    r_bad = [e for e in regression if not e["ok"]]
    summary = {
        "started_at_utc": started_at,
        "finished_at_utc": utc(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
        "concurrency_runs": len(concurrency),
        "concurrency_cases_per_run": concurrency[0]["cases"],
        "concurrency_total_cases": sum(e["cases"] for e in concurrency),
        "concurrency_failed_runs": len(c_bad),
        "regression_runs": len(regression),
        "regression_cases_per_run": regression[0]["cases"],
        "regression_total_cases": sum(e["cases"] for e in regression),
        "regression_failed_runs": len(r_bad),
        "zero_failures": not c_bad and not r_bad,
        "suites": list(run_all_tests.MODULES),
        "concurrency_suites": list(run_all_tests.CONCURRENCY_TESTS),
    }
    payload = {"summary": summary, "concurrency": concurrency,
               "regression": regression}
    raw = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    summary["log_sha256"] = digest
    payload["summary"]["log_sha256"] = digest
    raw = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    (out_dir / "round3_stress.json").write_text(raw, encoding="utf-8")

    lines = [
        "# 第三轮压力验证日志（离线，2026-12-01）", "",
        f"- 开始 UTC：`{started_at}`｜结束 UTC：`{summary['finished_at_utc']}`",
        f"- Python `{summary['python']}`｜`{summary['platform']}`",
        f"- 总耗时：`{summary['elapsed_seconds']}s`｜日志 SHA-256：`{digest}`", "",
        "## 汇总（不得降低验收标准）", "",
        "| 项目 | 要求 | 实际 | 结果 |", "|---|---|---|---|",
        f"| 并发专项连续运行 | ≥ 100 次 | {summary['concurrency_runs']} 次 | "
        f"{'零失败 ✅' if not c_bad else '失败 ❌'} |",
        f"| 并发专项每轮用例 | — | {summary['concurrency_cases_per_run']} | "
        f"累计 {summary['concurrency_total_cases']} 次执行 |",
        f"| 完整回归连续运行 | ≥ 10 次 | {summary['regression_runs']} 次 | "
        f"{'零失败 ✅' if not r_bad else '失败 ❌'} |",
        f"| 完整回归每轮用例 | — | {summary['regression_cases_per_run']} | "
        f"累计 {summary['regression_total_cases']} 次执行 |",
        f"| 总失败轮次 | 0 | {len(c_bad) + len(r_bad)} | "
        f"{'通过' if summary['zero_failures'] else '不通过'} |", "",
        "## 并发专项逐轮结果（每轮均为新建 suite，真实重跑线程竞态）", "",
        "| 轮次 | 用例 | 失败 | 秒 | 结果 |", "|---|---|---|---|---|",
    ]
    for e in concurrency:
        lines.append(f"| {e['run']} | {e['cases']} | {e['failures']} | "
                     f"{e['seconds']} | {'OK' if e['ok'] else 'FAILED'} |")
    lines += ["", "## 完整回归逐轮结果", "",
              "| 轮次 | 用例 | 失败 | 秒 | 结果 |", "|---|---|---|---|---|"]
    for e in regression:
        lines.append(f"| {e['run']} | {e['cases']} | {e['failures']} | "
                     f"{e['seconds']} | {'OK' if e['ok'] else 'FAILED'} |")
    lines += [
        "", "## 复现命令", "",
        "```bash", "python scripts/run_stress_validation.py "
        "--concurrency-runs 100 --regression-runs 10", "```", "",
        "机器可读原始日志：`automation/state/round3-logs/round3_stress.json`。",
        "本脚本任何失败轮次都会使进程返回非零，可直接用于未来经批准的 CI 步骤。",
        "本轮为离线本地执行，未修改 `.github/workflows/`。", "",
    ]
    (out_dir / "ROUND3_STRESS_LOG.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"SUMMARY: concurrency={len(concurrency)}/{len(c_bad)} failed, "
          f"regression={len(regression)}/{len(r_bad)} failed, "
          f"zero_failures={summary['zero_failures']}, sha256={digest[:16]}")
    return 0 if summary["zero_failures"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
