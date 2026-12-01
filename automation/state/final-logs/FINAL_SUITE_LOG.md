# 上线前最终整改：本地独立复跑日志（佐证测试数量与退出码）

> 用途：CI 的 stdout 正文因权限限制不可下载（匿名 job-log 端点返回 403，见 `C5_CI_VERIFICATION_REPORT.md` §4.4）；本文件提供与 CI **同一入口脚本**的可复现本地执行证据。
> 定位：本日志是**佐证**，不替代 CI 的 `verify=success`；CI 结论以 Actions run / check run 为准。

- 执行时间：2026-12-01（UTC）
- 环境：Windows 11 / Python 3.13.14（CI 为 `ubuntu-latest` / Python 3.11）
- 命令：`PYTHONPATH=scripts python scripts/run_all_tests.py`
- **退出码：`EXIT=0`**
- 结果：`TOTAL: 170 cases across 6 modules | failed modules: none`

## 逐模块结果

| 模块 | 用例数 | 失败 |
|---|---:|---:|
| `ai_team_poll_test` | 45 | 0 |
| `ai_team_recovery_test` | 24 | 0 |
| `pr6_offline_audit_test` | 19 | 0 |
| `ai_team_remediation_test` | 18 | 0 |
| `ai_team_round3_test` | 44 | 0 |
| `ai_team_acceptance_test` | 20 | 0 |
| **合计** | **170** | **0** |

用例数由 `scripts/run_all_tests.py` 的 `suite.countTestCases()` 动态统计，`MODULES` 元组含全部 6 个模块；新增测试会如实改变 `TOTAL`，**不硬编码 101 / 132 / 153 / 165**。

## 原始 stdout 关键行

```
ai_team_poll_test: 45 cases | 0 failed
ai_team_recovery_test: 24 cases | 0 failed
pr6_offline_audit_test: 19 cases | 0 failed
ai_team_remediation_test: 18 cases | 0 failed
ai_team_round3_test: 44 cases | 0 failed
ai_team_acceptance_test: 20 cases | 0 failed
TOTAL: 170 cases across 6 modules | failed modules: none
```

## 重复验证（同一提交、同一工作树）

| 验证项 | 命令 | 结果 |
|---|---|---|
| C3 租约边界/并发类 ×10 | `python -m unittest ai_team_round3_test.C3LeaseBoundaryConcurrency` | **10/10 通过** |
| C6 契约组 ×10 | `python -m unittest pr6_offline_audit_test.ShippedContract.test_c6_*`（4 项/轮） | **10/10 通过** |
| CI 等价树全套 | 远端 HEAD 全树 + 仅覆盖本次推送文件后跑 `run_all_tests.py` | **170/170，EXIT=0** |
| 100 次并发专项 + 10 次完整回归 | `python scripts/run_stress_validation.py --concurrency-runs 100 --regression-runs 10 --out-dir automation/state/final-logs` | **zero_failures=True**，见 `round3_stress.json` / `ROUND3_STRESS_LOG.md` |

- 压力验证摘要：`concurrency 100 轮 / 23 项每轮 = 2300 次执行，0 失败`；`regression 10 轮 / 170 项每轮 = 1700 次执行，0 失败`；`log_sha256=e3d224f8cace994245d2470835556c03e4c90f6f006a75e445b9ed452d5d6567`。
