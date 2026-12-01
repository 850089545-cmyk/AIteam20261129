# C4 一致性核对：代码 / 指令 / 配置（GPT 上线前最终整改指令第 2 项）

- 核对时间：2026-12-01（本批次）
- 授权：GPT「上线前最终整改指令」第 2 项——**仅在 `automation/plan-a-poll` 测试分支**把 `automation/CONFIG.md` 更新至 v2.3，并核对代码、指令与配置的一致性；**不得改变 `main` 上的生产配置**。
- 依据：`automation/AUDIT_ROUND3_MUSE.md`（提交 `d1cfbbe2`）§3 C4、§4、§6；`automation/ACCEPTANCE_CONDITIONS_C1_C5.md`；`automation/AUTOMATION_PROMPT_V23.md`；`automation/AUTOMATION_PROMPT_V23_FULL.md`；`scripts/ai_team_poll.py`。
- 边界：**C4 为阶段性满足，不标记最终通过**。v2.3 未部署，自动化 `fe517472-…` 仍 `PAUSED` / prompt 仍 v2；`main` HEAD 仍 `f119c49e7a36ab9dbfa41d2d98373e05701b945c`，且 **`main` 上不存在 `automation/CONFIG.md`**（该分支初始提交未包含此文件），本批次未对 `main` 做任何写入。

## 1. 四方一致性矩阵（逐项核对，非转述）

| 项目 | 唯一实现 `scripts/ai_team_poll.py` | `AUTOMATION_PROMPT_V23.md` | `AUTOMATION_PROMPT_V23_FULL.md` | `CONFIG.md`（本分支 v2.3） | `CONFIG_V23_DRAFT.md`（历史草案，已同步数值） |
|---|---|---|---|---|---|
| `CLAIM_TTL_SECONDS` | `7200`（:55） | §4.1 表 | §3 claim / §6 | §4.2 表 | §4.2 表 |
| `HEARTBEAT_INTERVAL_SECONDS` | `600`（:81） | §4.1 表 | §6 第 4 项 | §4.2 表 | §4.2 表 |
| `MAX_LEASE_RENEWALS` | `12`（:85） | §4.1 表 | §6 第 5 项 | §4.2 表 | §4.2 表 |
| `MAX_TASK_RUNTIME_SECONDS` | **`14400`**（:89） | §4.1 表 + C3 整改说明 | §3 claim / §6 第 6 项 / §12 | §4.2 表 + 梯子说明 | §4.2 表 + C3 整改说明 |
| `TIMEOUT_REASON` | `lease_timeout_exit` | §4.1 表 | §6 第 6 项 | §4.2 表 | §4.2 表 |
| `CLOCK_SKEW_TOLERANCE_SECONDS` | `300`（:70） | §4.1 说明 | §6 第 9 项 | §4.2 表 | §4.2 表 |
| 判定顺序 | `lease_policy_decision()`：not_owner → run_id_mismatch → **timeout_exit** → stale → heartbeat_too_soon → renew | §4.1 | §6 | §4.2 | §4.2 |
| 唯一 `run_id` | `new_run_id()` UUID4；`scope_id=execution_identity()` | §4.2（方案 b） | §6 第 7 项 / I12 | §4.3 / I12 | §4.3 / I12 |
| WORKER_ID 重叠防护 | `worker_overlap_decision()` / `overlapping_run_detected()` / `OVERLAP_REASON` | §4.3（三层） | §6 第 9 项 / I14 | §4.4 / I14 | §4.4 / I14 |
| `recovered_after_failed` 六动作 | `recovered_failed_closeout_plan()` / `apply_recovered_failed_closeout()` | §3.1 | §3.3 / I13 | §6 / I13 | §6 / I13 |
| 原始快照 SHA CAS | `cas_harness.py::SnapshotStore` | §4.1 前置 | §2 / I11 | §4.1 / I11 | §4.1 / I11 |
| 结果幂等 | `deterministic_result_path()` / `find_prior_result()` 不含 `run_id` | §4.2 | §6 第 8 项 | §4.3 / §5 | §4.3 / §5 |

**梯子闭合（C3 最终整改）**：`CLAIM_TTL_SECONDS + MAX_LEASE_RENEWALS × HEARTBEAT_INTERVAL_SECONDS = 7200 + 12 × 600 = 14400 = MAX_TASK_RUNTIME_SECONDS`。四份现行规范文档**均只写 14400、不再出现旧上限**；该等式由 `ai_team_acceptance_test.py::OfficialC3Lease` 与 `ai_team_round3_test.py::C3LeaseBoundaryConcurrency` 双向断言。合作型 worker 仍约 7800s 退出，任何文档都不得声称「任务最长可跑 4 小时 / 5 小时」。

## 2. 顺手订正的引用滞后（Muse 第三轮 §3 C4 / §6）

| 位置 | 订正前 | 订正后 |
|---|---|---|
| `AUTOMATION_PROMPT_V23_FULL.md` §11 摘要模板 | `不变式自检：I1..I13` | `I1..I14` |
| `AUTOMATION_PROMPT_V23_FULL.md` §12 差异表 | `不变式 \| I1..I10 \| I1..I13` | `I1..I14`（§1 早已是 I1..I14） |
| `AUTOMATION_PROMPT_V23_FULL.md` §12 心跳行 | `18000s 绝对超时` | `14400s 绝对超时` |
| `AUTOMATION_PROMPT_V23_FULL.md` §13 | 称 CI 接线与生产 CONFIG 切换均「待批准 / 禁止」 | 如实写明 C5 已接线（Python 3.11）、本分支 CONFIG 已更新至 v2.3、`main` 生产配置未改、自动化仍 PAUSED |
| `scripts/ai_team_poll.py::gate_decision()` 文档字符串 | `v2.3 §4.1 idempotency gates` | `v2.3 §3 / §3.1 idempotency gates`（门禁实际在 §3） |
| `scripts/ai_team_poll.py::heartbeat_claim()` 文档字符串 | 未说明 `enforce_policy=False` 风险 | 明确标注**仅供离线回放、生产调用方禁止传入**，并新增契约测试 `test_no_production_caller_disables_lease_policy` 验证全仓库无调用方绕过 |
| 三处静态契约断言（acceptance / round3 / pr6） | 断言生产 CONFIG 含「当前执行 v2，v2.2 未部署」 | 按授权翻转为断言**测试分支 CONFIG 为 v2.3 且未部署 / PAUSED / main 未改 / 14400**，并保留、加强全部 workflow 安全边界断言 |

## 3. 机器可复验的一致性证据

```bash
python scripts/run_all_tests.py                 # 6 模块，用例数由 countTestCases() 动态统计
python scripts/run_stress_validation.py --concurrency-runs 100 --regression-runs 10
```

- `ai_team_round3_test.py::C3LeaseBoundaryConcurrency::test_all_four_live_specs_state_14400_and_not_18000`：四份现行规范必须含 `14400`、不得含旧上限。
- `ai_team_acceptance_test.py::OfficialC3Lease::test_v23_section4_writes_all_four_items`：V23 §4 常量与代码常量逐项相等，且梯子等式成立。
- `ai_team_acceptance_test.py::OfficialC4AndBoundaries` / `ai_team_round3_test.py::StandaloneV23Documents` / `pr6_offline_audit_test.py::ShippedContract`：三处独立断言 CONFIG.md 的 v2.3 状态与未部署边界。
- `ai_team_round3_test.py::LeasePolicyAndIdentity::test_shim_still_reexports_the_single_implementation`：`claim_lease_v22.py` 仍是纯 re-export，唯一实现仍是 `ai_team_poll.py`。

## 4. 部署边界（不得误读为「已切换」）

| 项 | 事实 |
|---|---|
| `main` 分支 | HEAD 仍 `f119c49…`，本批次零写入；`main` 上无 `automation/CONFIG.md` |
| 测试分支 `automation/plan-a-poll` | `automation/CONFIG.md` 已更新为 v2.3 配置说明（本批次） |
| 生产消费者 | WorkBuddy 自动化 `fe517472-…`：`PAUSED`，prompt 仍 v2；v2.3 **未部署** |
| CI | `.github/workflows/ai-team-poll.yml` 的 `verify` 已在 Python 3.11 跑 `scripts/run_all_tests.py`（C5，见 `C5_CI_VERIFICATION_REPORT.md`） |
| PR #6 | `open` / `merged=false`，未合并 |
| C4 判定 | **阶段性满足**：配置正文已同步、四方一致；生产配置/自动化切换未授权，故**不得标记 C4 最终通过** |

## 5. 历史文档的处理（不回溯改写）

`ROUND3_ACCEPTANCE_REPORT_C1_C4.md`、`ROUND3_EVIDENCE_MAP.md`、`ROUND3_REMEDIATION_REPORT.md`、`C5_CI_VERIFICATION_REPORT.md`、`MUSE_ROUND1_P1_P7_ARCHIVE.md`、`MUSE_ROUND2_REPORT_ARCHIVE.md`、`AUTOMATION_CONSISTENCY.md` 均为**授权前历史快照**，正文与数字一律保留，仅在末尾追加一条带日期的「状态补记」指针，指向本文件、最终整改报告与 Muse 原文归档，避免读者误判 C3/C4/C5/C6 的当前状态。
