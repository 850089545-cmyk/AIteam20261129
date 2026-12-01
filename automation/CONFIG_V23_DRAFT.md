# 方案 A 配置 v2.3 草案（未部署｜不切换生产 CONFIG）

> **状态：草案，未部署。** 本文件是 `AUTOMATION_PROMPT_V23_FULL.md`（完整可独立运行的 v2.3 消费者指令，未部署）的配套配置**草案**，仅供 Muse 第三轮独立审核与所有者裁决。
>
> **不切换生产 CONFIG**：现有 `automation/CONFIG.md` 是生产配置文件，本轮**完全未改动**（其 §4.2 仍如实记载「当前执行 v2，v2.2 未部署」）。本草案不是生效配置，不得据此认定协议已上线。任何把生产 CONFIG 切换为 v2.3、把自动化 prompt 切换为 v2.3、重新启用自动化、合并 PR #6 的操作，均需仓库所有者另行书面授权，本轮一律未执行。
>
> 授权依据：Issue #5（2026-11-30 批准方案 A）。范围：仅 `automation/plan-a-poll` 测试分支新增文档；未改 `main`、未改 `.github/workflows/`、未改仓库设置/权限/Secrets、未删除任何文件。
>
> **状态补记（2026-12-01，GPT 上线前最终整改指令 C4，不回溯改写上文）**：上文「`automation/CONFIG.md` 完全未改动」是**本草案产出时（第三轮）的历史状态**。GPT 后续已授权**仅在测试分支**把 `automation/CONFIG.md` 更新至 v2.3（见该文件与 `C4_CONFIG_CONSISTENCY_CHECK.md`）；**`main` 上不存在该文件、生产配置未改**，自动化仍 `PAUSED` / v2。本草案保留为历史文档，不再作为生效配置；C4 仍为**阶段性满足，未标记最终通过**。

---

## 1. 双层节拍（不变）

| 层 | 频率 | 位置 | 职责 |
|---|---|---|---|
| 检查层 | 每 10 分钟 | GitHub Actions `ai-team-poll.yml`，cron `3,13,23,33,43,53 * * * *`（UTC） | 只读扫描 `tasks/`，写 `automation/state/queue.json`；**从不执行任务** |
| 执行层 | 每小时（当前 PAUSED） | WorkBuddy 自动化 `fe517472-…`，`FREQ=HOURLY;INTERVAL=1` | 消费队列、执行任务、写 `results/` 并更新状态 |

GitHub 官方限制（已核实）：scheduled workflow 最短 5 分钟、只在默认分支运行、高负载可能延迟或丢弃、公开仓库 60 天无活动会自动禁用。10 分钟是计划节拍，不是硬实时保证。现有自动化状态为 **PAUSED**（2026-12-01 所有者指令暂停，避免重复报告），prompt 正文仍是 **v2**。

## 2. 执行范围（生产者入队条件，不变）

1. 路径为 `tasks/*.md`，文件名不是 `README.md`
2. `负责人` 严格等于 `WorkBuddy`（只解析 `负责人` / `Owner` / `Assignee`）
3. `状态` 严格属于 `待办` / `待执行`
4. 不在启用基线中（或已显式 opt-in），且 `(path, blob_sha)` 不在台账中
5. **v2.3 加固**：`is_selftest_path()` 前缀/目录隔离在读取 owner/status **之前**执行，命中即 `skip: selftest_isolated`，无 opt-in 例外；`baseline.json` 中 `never_queue: true` 的条目命中即 `skip: historical_baseline_locked`，同样不可绕过

分配给 Grok / DeepSeek / Muse 的任务永不入队（白名单机制）。

## 3. 历史任务与去重（不变 + v2.3 语义统一）

- `baseline.json`：启用时只读采集的 `tasks/` 快照；历史任务默认永不自动执行，重跑需人同时改状态并加独立一行 `自动执行: 允许`。
- `processed.json`：**生产者与消费者共用 `ledger_blocks()` 一个谓词**——`(path, blob_sha)` 的任何终态条目（含 `failed`、含无 `status` 的旧格式条目）都阻止再次触发；`already_executed()` 只用于判定「已成功执行」这一种收尾方式。
- 文件指纹用 git blob SHA-1 本地计算，与 GitHub Contents API 的 `sha` 同算法。

## 4. 并发协议（v2.3 核心修订）

### 4.1 原始快照 SHA CAS（I11，第三轮整改）

四个写入点均必须以**读屏障时读到的原始快照 blob sha** 做 CAS，**严禁在写屏障阶段重读当前 sha 顶替**：

| 写入方 | 写入对象 | CAS 依据 | 冲突时 |
|---|---|---|---|
| 生产者 | `queue.json` 的 `items` / `blocked` / `version` | 队列 blob sha + `--expect-revision` | 放弃本轮，下一轮重读，不重试 |
| 消费者领取 / 续租 / 接管 / 清 claim | `queue.json` 的 `claims` / `version` | 队列原始快照 blob sha（HTTP 409） | 放弃本轮，下一轮重读，不重试 |
| 消费者状态变更 | `tasks/*.md` 状态字段 | 任务文件原始快照 blob sha（HTTP 409） | 放弃，不覆盖已变更的状态 |
| 消费者完成 | `processed.json` 的 `items` | 台账文件原始快照 blob sha | 放弃，下一轮补写 |

- `scripts/cas_harness.py::SnapshotStore` 是不可变 `Snapshot(value, sha)` + 读/写双屏障的唯一 harness；`cas_write()` 只接受 `read()` 返回的 Snapshot 对象，手搓 sha / 重读当前 sha / 来自其他 store 的 sha 一律抛 `ForgedSha`；sha 过期抛 `StaleSnapshot`（HTTP 409 等价）且**零写入**。
- 负向对照 `cas_write_current_sha()` + `ai_team_round3_test.py::test_negative_control_current_sha_protocol_is_defective` 证明：错误的「当前 sha」协议会让两个消费者同时成功（无 409），因此修复后的 harness 确实能抓住 Muse 第二轮指出的缺陷。
- 并发专项连续 ≥100 次、完整回归连续 ≥10 次、零失败，日志见 `automation/state/round3-logs/ROUND3_STRESS_LOG.md`。

### 4.2 心跳间隔 / 续期上限 / 超时退出（第三轮整改）

| 常量 | 值 | 含义 |
|---|---|---|
| `CLAIM_TTL_SECONDS` | 7200 | 单次租约有效期；活租约绝不接管 |
| `CLOCK_SKEW_TOLERANCE_SECONDS` | 300 | 未来时间戳超容差视为 stale |
| `HEARTBEAT_INTERVAL_SECONDS` | **600** | 两次心跳最小间隔；过早心跳被拒，不写队列、不消耗配额 |
| `MAX_LEASE_RENEWALS` | **12** | 单次尝试续期上限；达到即 `timeout_exit` |
| `MAX_TASK_RUNTIME_SECONDS` | **14400** | 从 `started_at` 起算的绝对墙钟上限；= `CLAIM_TTL_SECONDS` + `MAX_LEASE_RENEWALS` × `HEARTBEAT_INTERVAL_SECONDS` = 7200 + 12 × 600，即他人可接管的最早时刻 |
| `TIMEOUT_REASON` | `lease_timeout_exit` | 超时退出的失败原因码 |

**C3 最终整改（GPT 上线前指令，依据 `AUDIT_ROUND3_MUSE.md` §4）**：GPT 已原则上接受 Muse 建议，保留 600s / 12 次，仅把绝对上限收紧为 **14400**，使自限退出不晚于他人可接管时刻，重叠窗口消失。合作型 worker 仍约 7800s 退出，不得声称任务可跑 4 小时。代码、V23 §4.1、FULL §6、本草案 §4.2 与新增边界/并发测试已同步（见 `C4_CONFIG_CONSISTENCY_CHECK.md`）。

`lease_policy_decision()` 判定顺序（不可调换）：`not_owner` → `run_id_mismatch` → **`timeout_exit`（runtime 超限 / 续期耗尽）** → `stale` → `heartbeat_too_soon` → `renew`。超时必须**优先于** stale 判定，否则长任务永远被 stale 抢先、超时机制形同虚设。超时退出是**终态**：写 `失败（lease_timeout_exit）`、追加 `errors.md`、台账记 `failed`、清 claim；**不新建尝试、不重试**。

### 4.3 唯一执行身份与结果幂等（I12，第三轮整改）

- 每次**独立执行尝试**由 `new_run_id(worker, path, blob_sha, at)` 生成全新 `run_id`（含 UUID4，跨进程唯一）；`scope_id = execution_identity(worker, path, blob_sha)` 保持稳定，供任务作用域关联。
- 领取 / 接管时把 `run_id`、`scope_id`、`started_at`、`last_heartbeat_at`、`lease_expires_at`、`renew_count=0`、三个策略常量一并写入 claim。
- 续租必须 `worker` 与 `run_id` **同时匹配**；他人活租约绝不接管；他人过期租约接管时生成全新 `run_id` 并保留 `taken_over_from` / `taken_over_at`。
- **结果幂等按任务作用域**：`deterministic_result_path(path, blob_sha) = results/<stem>-<sha12>.md`，**不含 `run_id`**。`find_prior_result()` + `gate_decision()` 保证同一任务只产生一个结果文件（I5）。

### 4.4 WORKER_ID 重叠防护（正式 C3 第 3 项 / I14，第三轮补正）

`WORKER_ID = workbuddy-hourly-01` 为**单例身份**，`OVERLAP_REASON = "overlapping_run"`。强制手段三层：

1. **第 0 步只读预检**：`worker_overlap_decision(queue, WORKER_ID, run_id, now)` → `overlapping_run_detected()` 扫描同一 `worker`、非 stale、`run_id` 不同的另一条活 claim；命中即 `overlapping_run`，**零写入退出**（claim / 状态 / 结果 / 台账 / `errors.md` 全不写）。
2. **队列 blob sha CAS 领取（I2 / I7）**：同一毫秒双启动时只有一个写成功，另一个 HTTP 409 放弃；I3 + `MAX_TASKS=1` 保证不会并行处理两个任务。
3. **调度层单点**：每小时自动化仍 `PAUSED`、prompt 仍 v2；重新启用或新增共用同一 `WORKER_ID` 的调度源须所有者书面授权。

stale / 时间戳缺失或畸形 / 超过 300 秒未来时间戳的 claim 与他人 claim **不算活实例**，仍须可恢复。若未来要多实例并发，必须改为「每次运行生成唯一 worker instance 号并写进 claim，同步调整 `own` / `other` 判定」并重新走审核。

## 5. 状态机与结果落盘（不变）

`待办 / 待执行` → `进行中` → `待审核` →（人工验收）→ `已完成`。自动化的终点是 `待审核`，**绝不直接写「已完成」**。结果文件只新增，正文含独立两行 `task=<path>` 与 `blob_sha=<blob_sha>`，并新增 `run_id=<id>` 便于审计。

## 6. `recovered_after_failed` 收尾（I13，第三轮整改）

`gate_decision()` 返回 `recovered_after_failed` 后必须调用 `recovered_failed_closeout_plan()` + `apply_recovered_failed_closeout()` 完成六项：结果确认（只读，绝不新建/删除结果）、台账更新（幂等，已有 `failed` 则不追加、成功条目绝不覆盖）、任务状态（保持失败终态，绝不回写待办/进行中/待审核，绝不写已完成）、claim 清理（只清自己 `worker` + `run_id` 完全匹配的一条）、`errors.md` **追加且仅追加一行**收尾审计（`reason=recovered_after_failed_closed`，`counts_toward_breaker=false`，**不计入** `consecutive_failures`、不触发熔断）、重复执行防护（收尾后 `ledger_blocks()` 为真且 `gate_decision()` 不为 `execute`）。写入顺序：任务状态（仅需纠正时）→ `processed.json` → `queue.json` → `errors.md`，每项带原始快照 sha CAS；**结果目录零写入**。逐项文字见 `AUTOMATION_PROMPT_V23.md` §3.1。

## 7. 失败处理（不变）

单次运行内不重试；`errors.md` 只追加；3 次连续失败 `paused=true` 需人工恢复；`scripts/persist_failure.py` 每次从远端 tip 重算、只提交 errors/health、CAS 重试 5 次；`baseline.json` / `processed.json` 缺失时拒绝扫描，绝不静默关闭保护。

## 8. 权限限制（硬边界，不变）

允许：`tasks/*.md` 状态字段、`results/*.md`（新增）、`automation/state/*`、仓库内追加 Issue 评论留痕。禁止：删除任何文件、修改 `.github/workflows/`、付费 API/采购/支付/部署/发布/上架、修改设置/权限/分支保护/Secrets、对外发信、使用或写入密钥、执行他人任务、重跑历史任务。

## 9. 与新测试 / 日志的对应

| 模块 | 数量 | 覆盖 |
|---|---|---|
| `scripts/ai_team_poll_test.py` | 45 | 生产者、CAS、并发、失败熔断 |
| `scripts/ai_team_recovery_test.py` | 24 | 租约、恢复候选、幂等门禁 |
| `scripts/pr6_offline_audit_test.py` | 19 | 交付契约、本地 bare git 回放、原始快照 CAS、**C6 历史结果来源契约** |
| `scripts/ai_team_remediation_test.py` | 18 | 隔离、心跳策略、中断恢复 |
| `scripts/ai_team_round3_test.py` | 44 | 原始快照 CAS（含负向对照）、收尾、唯一 run_id、WORKER_ID 重叠、**C3 14400 边界与并发实测** |
| `scripts/ai_team_acceptance_test.py` | 20 | 正式 C1–C5 静态契约、C2 反向对照、CAS 双启动、硬边界、**C4 v2.3 配置契约 + C6 档案契约** |
| **合计** | **170** | `python scripts/run_all_tests.py`（6 个模块，`countTestCases()` 动态计数） |

统一入口 `scripts/run_all_tests.py`；压力验证 `scripts/run_stress_validation.py --concurrency-runs 100 --regression-runs 10`。用例数由 `suite.countTestCases()` 动态统计，**新增测试后如实变化，不硬编码 101 / 132 / 153**。C5 已获 GPT 单独授权接线：`verify` 作业在 Python 3.11 上跑该统一入口（见 `C5_CI_VERIFICATION_REPORT.md`）；本表数字以本批次最终整改报告为准。

## 10. 实现状态（如实标注）

- 本草案与 `AUTOMATION_PROMPT_V23_FULL.md` 均为**未部署**文档；生产 `CONFIG.md` **未切换**。
- 现有每小时自动化 `fe517472-…`：**PAUSED**，prompt 仍为 v2，未启用。
- 代码级验证全部为**离线隔离测试**；真实 `schedule` run、`queue` 作业、自动化真实驱动、真实业务任务链路、Actions runner 上的连续压力验证、Muse 自动审核，一律**未验证**。
- 总体仍为「部分启用 / 待审核」，PR #6 保持 `open` / 未合并。

## 11. 与正式验收条件 C1–C5 的口径说明（提交 `f85f3be` 归档）

权威原文：`automation/ACCEPTANCE_CONDITIONS_C1_C5.md`（Muse 第二轮审核 §8）、`AUDIT_ROUND1_MUSE.md`、`AUDIT_ROUND2_MUSE.md`。本轮以这些原文为准，不再使用「推定映射」。

| 条件 | 本草案 / 本轮交付的位置 | 状态 |
|---|---|---|
| C1 原始快照 SHA CAS + 稳定性 | `scripts/cas_harness.py`、§4.1、`run_stress_validation.py` | 已满足（独立复跑见验收报告） |
| C2 `recovered_after_failed` 四动作 + 测试 | `AUTOMATION_PROMPT_V23.md` §3.1、本文 §6、`ai_team_acceptance_test.py` | 已补正 |
| C3 心跳 / 上限 / 唯一 run_id / WORKER_ID 重叠 | `AUTOMATION_PROMPT_V23.md` §4、本文 §4.2–4.4 | 已补正 |
| C4 完整 prompt + **CONFIG 正文同步 v2.3** + N6 订正 | `AUTOMATION_PROMPT_V23_FULL.md`、本文（**草案**）、V23 §0/§6 两处订正 | **C4 第 2 项未满足，需裁决**：GPT 第三轮纪律与所有者指令明确「禁止切换生产配置」，故生产 `automation/CONFIG.md` 逐字未改，只能交付本草案。请 GPT / 所有者裁决：是否授权切换，或书面接受「草案 + 不切换生产」为满足 C4。 |
| C5 CI 接线授权 + Python 3.11 `verify=success` | `.github/workflows/ai-team-poll.yml` | **等待授权，未执行**：workflow 逐字未改，3.11 未验证。 |

**结论**：C5 未做、C4 第 2 项受硬边界约束未做，故**不得宣告 C1–C5 全部满足**；本草案也不得被当作生效配置。

---

## 12. 状态补记（2026-12-01，GPT 上线前最终整改指令；上表为授权前历史快照，不回溯改写）

| 条件 | 授权后实际状态 | 权威文档 |
|---|---|---|
| C3 | GPT 原则上接受 Muse 第三轮 §4 建议：`MAX_TASK_RUNTIME_SECONDS` = **14400**，保留 600 / 12；新增边界与并发实测 | `AUTOMATION_PROMPT_V23.md §4.1`、`scripts/ai_team_round3_test.py::C3LeaseBoundaryConcurrency` |
| C4 | GPT 授权**测试分支** `CONFIG.md` 更新至 v2.3；`main` 生产配置未改，v2.3 未部署，**C4 阶段性满足、未最终通过** | `CONFIG.md`、`C4_CONFIG_CONSISTENCY_CHECK.md` |
| C5 | 已授权接线并取得 Python 3.11 `verify=success` | `C5_CI_VERIFICATION_REPORT.md` |
| C6 | GPT 决定保留原文、补真实来源与状态标记、不伪造历史验收结果 | `C6_LEGACY_RESULTS_PROVENANCE.md`、`automation/state/c6-legacy-results.json` |

本草案仍是**未部署**的历史草案；当前配置口径以 `CONFIG.md` 与 `FINAL_REMEDIATION_REPORT_C3_C4_C6.md` 为准。
