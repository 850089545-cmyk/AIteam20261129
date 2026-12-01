# 方案 A 消费者指令 v2.3（整改草案，未部署）

- 版本：v2.3（2026-12-01，PR #6 Muse 审核不通过后的整改草案）
- 上一版：v2.2（`automation/AUTOMATION_PROMPT.md`，保留为历史原文，不追溯改写）
- **部署状态：未部署。** 现有每小时自动化 `fe517472-e9de-4251-88a1-44a29359143f` 的 prompt 仍是 **v2**（正文未改动）；2026-12-01 所有者指令已把它置为 **PAUSED**，避免继续产生重复报告。把 prompt 切换为 v2.3、或重新启用，都属于「修改现有自动化」，**必须先取得仓库所有者书面批准**，本轮未执行。v2.2 与 v2.3 均未部署。
- 适用范围：仅 `automation/plan-a-poll` 测试分支的文档与代码；不改 `main`、不合并 PR、不改 `.github/workflows/`。
- 可执行对应物：`scripts/ai_team_poll.py`（**唯一实现**）；`scripts/claim_lease_v22.py` 已降级为兼容 shim，只做 re-export。

> 本文件是协议草案（delta），不是可直接粘贴运行的完整 prompt。完整切换稿需在所有者批准后，以 v2 正文为底稿合并本文件的 delta 生成，并保留 v2 的全部安全边界。

---

## 0. 本次整改的六项依据

来源：`automation/PR6_DEV_TEST_REPORT.md`（独立复核，B1–B7）、`automation/V22_TEST_REPORT.md`（F1/F2/F4/F5）、GPT 总协调指令。**仓库内没有 Muse 审核意见的书面留痕**（PR #6 评论 7 条均为 OWNER，0 条 review，0 条 review thread，Issue 仅 5 个），六项问题编号为本报告按可核查证据建立的推定映射，原文缺失时须补正。

| # | 问题 | 对应整改 |
|---|---|---|
| 1 | 生产者 `ai_team_poll.py` 与 `claim_lease_v22.py` 双实现不一致；未来 `claimed_at` 锁死租约；无 `recovery_candidates` | 全部修复整合进 `ai_team_poll.py`；shim 化另一模块 |
| 2 | 新增回归测试未接入 CI，模块数量不清 | 提供统一入口 `scripts/run_all_tests.py` 与逐模块数量；**workflow 变更待批准** |
| 3 | 模拟任务与正式队列未隔离；基线保护可被「改回待办 + opt-in」绕过；测试台账存在错误未来时间戳 | 前缀隔离 + `never_queue` 基线锁 + 台账时间戳修正 |
| 4 | 真实中断（状态已写「进行中」）下 `resume_in_progress` 不可达，任务永久孤立 | 门禁换序 + 租约续期 / 超时接管 / 唯一执行身份 / claim 清理 |
| 5 | 失败持久化、并发冲突、中断恢复缺少可复现验证 | 隔离环境离线回放，附测试结果 |
| 6 | Muse 自动审核未实现 | **另行立项，本轮不实现、不虚报** |

---

## 1. 单一实现（修复 B4 / V22 F1）

- `scripts/ai_team_poll.py` 是唯一权威实现，导出：
  `claim_is_stale`（含 `CLOCK_SKEW_TOLERANCE_SECONDS=300` 未来时间戳守卫）、
  `classify_claim`、`renew_claim`、`takeover_claim`、`recovery_candidates`、
  `build_candidates`、`ledger_status`/`ledger_blocks`、`gate_decision`、
  `execution_identity`、`heartbeat_claim`、`cleanup_own_claim`、
  `deterministic_result_path`、`is_selftest_path`。
- `scripts/claim_lease_v22.py` 只 `from ai_team_poll import ...`，不再含任何算法。
- `scan()` 现在拒绝任何超过 300 秒的未来 `claimed_at` 被判为活租约；缺失/畸形时间戳仍为 stale。

## 2. 测试任务隔离与历史基线保护（修复 B7 / V22 F5）

- `is_selftest_path(rel)`：文件名前缀 `zz-selftest-` / `selftest-` / `_selftest-` / `zz-mock-` / `mock-`，或路径含 `/selftest/`、`/__selftest__/`、`/mocks/`。
- `scan()` 在**读取 owner/status 之前**先判断隔离，命中即 `skip: selftest_isolated`，无条件、无 opt-in 例外。模拟任务即使被改回「待办」、即使加 `自动执行: 允许`，也**不会**进入正式队列或 `blocked`。
- 基线新增 `never_queue: true`：命中即 `skip: historical_baseline_locked`，同样不可被 opt-in 绕过。仓库现有 6 个模拟任务已全部登记进 `automation/state/baseline.json`，带真实 blob sha 与 `never_queue: true`，构成第二道保护。
- 普通历史基线条目保持原语义：需要人同时改状态并添加独立一行 `自动执行: 允许`。
- `processed.json` 中两条错误未来时间戳（`2026-12-01T12:11:00Z`、`12:22:00Z`，实为 UTC+8 墙上时间误加 `Z`）已按提交证据修正为 UTC，并为无 `status` 的旧条目补显式状态。

## 3. 门禁顺序修正（修复 B1 / B3）

v2.2 把「内容变更判定」(#4) 放在「进行中恢复判定」(#5) 之前。真实中断发生在状态已写「进行中」之后，任务文件 sha 必然已变，#4 一定先命中 → 清 claim → 生产者永不入队「进行中」→ 任务永久孤立。

**v2.3 顺序（`gate_decision()`，不可调换）**：

1. `ledger_blocks(P_ITEMS, path, blob_sha)` 命中 → `recovered_after_execute` / `recovered_after_failed`：不执行正文，按台账状态收尾。
2. `find_prior_result()` 命中 → `recovered_after_result`：**不新建第二个结果文件**。
3. 状态为「待审核」/「已完成」/「失败（...）」 → `recovered_after_terminal`。
4. **状态为「进行中」 → `resume_in_progress`：跳过状态写入，直接续跑执行。**（本项必须早于内容变更判定）
5. 候选来自 `residual_claim` 且 `T_SHA != item.blob_sha` → `content_changed`：清 claim、`errors.md` 追加（不计熔断）、结束。此分支此时只可能落在「待办」/「待执行」，生产者下一轮可用新 sha 重新入队；不得把这句话用于「进行中」。
6. 状态为「待办」/「待执行」 → `execute`。
7. 其他 → `skip_unknown_status`，转人工。

台账语义统一：生产者与消费者共用 `ledger_blocks()`——`(path, blob_sha)` 的任何台账条目（含 `failed`、含无 status 的旧条目）都阻止再次触发；窄口径 `already_executed()` 只用于判定「已成功执行」这一种收尾方式。

## 4. 租约续期、超时接管、唯一执行身份与 claim 清理（修复「长任务重复接管 / 重复结果」）

- **唯一执行身份**：`execution_identity(worker, path, blob_sha)` = `run-<sha256(worker|path|blob_sha)[:16]>`。领取时经 `claim_task_with_identity()` 写入 `run_id`、`lease_expires_at`、`renew_count=0`。同一 `(worker, path, blob_sha)` 永远只有一个 run id。
- **租约续期**：长任务在执行期间周期性调用 `heartbeat_claim(queue, path, blob_sha, worker, run_id, at)`。只有 `worker` 与 `run_id` 同时匹配才能续租；每次写 `claimed_at` / `last_heartbeat_at` / `lease_expires_at` 并递增 `renew_count`，带队列最新 sha、version+1。续租使活租约不被误判超时。
- **超时接管**：仅当他人租约 `claim_is_stale() == True`（过期、时间戳缺失/畸形、或超过 300 秒的未来时间戳）才允许 `takeover_claim_with_identity()`，写入新的 `run_id` / `lease_expires_at` 并保留 `taken_over_from` / `taken_over_at`。他人**活**租约绝不接管。
- **确定性结果名**：`deterministic_result_path(path, blob_sha)` = `results/<stem>-<sha12>.md`，正文含独立两行 `task=<path>` 与 `blob_sha=<blob_sha>`。同名已存在即视为上一轮已写入，不新建第二个结果文件。
- **claim 清理**：`cleanup_own_claim()` 只移除 `(path, blob_sha, worker)` 完全匹配且 `run_id` 属于本次执行的一条；绝不删他人 claim、绝不改写 `items` / `blocked` / `policy`。409 → 放弃，残留 claim 由下一轮 `build_candidates()` 接管。
- 幂等闭环顺序不变：结果 → 待审核 → 台账 → 清 claim；终点只到「待审核」，绝不写「已完成」。

## 5. 失败持久化与并发（验证范围，不是部署声明）

- `errors.md` 只追加；`health.json` 每次从远端 tip 重算、`consecutive_failures` 累加、达 3 次 `paused=true` 并写 `paused_at`；`scripts/persist_failure.py` 只提交 errors/health 两文件、CAS 重试 5 次。
- 并发冲突由队列 blob sha CAS 保证：同一快照两个消费者恰好 1 成功 1 冲突（409 等价），version 只 +1。
- 以上均在**隔离离线环境**（临时目录 + 本地 bare git origin）验证，不使用真实业务任务、不接触真实 `main`。

## 6. 仍需所有者批准、本轮一律未执行

1. **把全部回归测试接入 CI**：需改 `.github/workflows/ai-team-poll.yml`（硬边界：先提方案、等批准）。具体方案见 `automation/REMEDIATION_REPORT.md` 第 6 节。
2. 把现有自动化 `fe517472-…` 的 prompt 切换为 v2.3（修改现有自动化指令）。
3. 把 `CONFIG.md` 正文同步为 v2.3（本轮以本文件 + 整改报告作为 delta，历史正文未追溯改写）。
4. 合并 PR #6；Muse 自动审核另行立项（需先确认产品身份、连接器、写入白名单、预算与数据外发授权）。
5. 真实 `schedule` Actions run、`queue` 作业、自动化真实驱动、真实业务任务链路、极端同毫秒双写——均未验证。
6. 旧结果文件补 `task=` / `blob_sha=` 标记：涉及覆盖历史结果，需所有者确认是否允许（本轮未改）。

## 7. 硬边界（沿用 v2，不放宽）

禁止删除任何文件或产生 Git 删除类型变更；禁止付费 API、采购、支付、部署、发布、上架、对外发送、使用或写入密钥；禁止修改仓库设置、协作权限、分支保护、Secrets；禁止修改 `.github/workflows/`；禁止执行 Grok / DeepSeek / Muse 的任务、禁止重跑历史任务；只允许写 `tasks/*.md` 状态字段、`results/*.md`（新增）、`automation/state/{queue,processed,health}.json` 与 `errors.md`。任何需要额外授权的情形：不执行，写「待人工确认」，结束。
