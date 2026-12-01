# C5 本地独立复跑日志（佐证测试数量与退出码）

> 用途：CI 的 stdout 因权限限制不可下载（见 `C5_CI_VERIFICATION_REPORT.md` §4.4），本文件提供与 CI **同一入口脚本**的可复现本地执行证据。
> 定位：本日志是**佐证**，不替代 CI 的 `verify=success`；CI 结论以 Actions run / check run 为准。

- 执行时间：2026-12-01（UTC）
- 环境：Windows 11 / Python 3.13.14（CI 为 `ubuntu-latest` / Python 3.11）
- 命令：`PYTHONPATH=scripts python scripts/run_all_tests.py`
- **退出码：`EXIT=0`**
- 结果：`TOTAL: 153 cases across 6 modules | failed modules: none`

## 逐模块结果

| 模块 | 用例数 | 失败 |
|---|---:|---:|
| `ai_team_poll_test` | 45 | 0 |
| `ai_team_recovery_test` | 24 | 0 |
| `pr6_offline_audit_test` | 16 | 0 |
| `ai_team_remediation_test` | 18 | 0 |
| `ai_team_round3_test` | 33 | 0 |
| `ai_team_acceptance_test` | 17 | 0 |
| **合计** | **153** | **0** |

用例数由 `scripts/run_all_tests.py` 的 `suite.countTestCases()` 动态统计，`MODULES` 元组含全部 6 个模块；新增测试会如实改变 `TOTAL`，**不硬编码 101 / 132 / 153**。

## 负向对照输出说明

stderr 中出现的 `FAILED: simulated failure`、`CONFLICT: queue revision ...`、`missing state file(s)` 等字样，均为测试内部**故意构造的失败 / 冲突场景**所打印的预期输出；每个模块的 unittest 汇总均为 `OK`，`run_all_tests.py` 的 `failed modules: none` 与退出码 0 是唯一判定依据。

## 与 CI 的关系

CI 的 verify 第 5 步执行完全相同的 `python scripts/run_all_tests.py`，且该 step 的 `conclusion=success`（非 0 退出码会使 step 与 job 失败）。因此 CI 侧可核验「退出码为 0」，本日志补充「153 项 / 6 模块」的具体数值来源。
