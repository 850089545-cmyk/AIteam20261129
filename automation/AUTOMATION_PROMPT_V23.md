# 方案 A 消费者指令 v2.3（整改草案，未部署）

- 版本：v2.3（2026-12-01，PR #6 Muse 审核不通过后的整改草案）
- 上一版：v2.2（`automation/AUTOMATION_PROMPT.md`，保留为历史原文，不追溯改写）
- **部署状态：未部署。** 现有每小时自动化 `fe517472-e9de-4251-88a1-44a29359143f` 的 prompt 仍是 **v2**（正文未改动）；2026-12-01 所有者指令已把它置为 **PAUSED**，避免继续产生重复报告。把 prompt 切换为 v2.3、或重新启用，都属于「修改现有自动化」，**必须先取得仓库所有者书面批准**，本轮未执行。v2.2 与 v2.3 均未部署。
- 适用范围：仅 `automation/plan-a-poll` 测试分支的文档与代码；不改 `main`、不合并 PR、不改 `.github/workflows/`。
- 可执行对应物：`scripts/ai_team_poll.py`（**唯一实现**）；`scripts/claim_lease_v22.py` 已降级为兼容 shim，只做 re-export。
- **正式验收口径**：`automation/ACCEPTANCE_CONDITIONS_C1_C5.md`（Muse 第二轮审核 §8 的正式条件，提交 `f85f3bed7e91af3acaedd27c0ae63cd56fadb158`）。本文件 §3.1 按 C2 逐项写明 `recovered_after_failed` 收尾动作，§4 按 C3 写死心跳 / 续租 / 超时 / 唯一 `run_id` / WORKER_ID 重叠防护。

> 本文件是 v2.3 的 **delta 说明与正式 C2/C3 规范正文**，保留供逐条核对，**不是部署依据**。完整、可独立粘贴运行的 v2.3 prompt 已交付为 `automation/AUTOMATION_PROMPT_V23_FULL.md`（**未部署**）。任何切换生产 CONFIG、切换自动化 prompt、合并 PR、重新启用自动化的操作，均需仓库所有者另行书面授权，本轮一律未执行。

---

## 0. 本次整改的六项依据

来源：`automation/PR6_DEV_TEST_REPORT.md`（独立复核，B1–B7）、`automation/V22_TEST_REPORT.md`（F1/F2/F4/F5）、GPT 总协调指令，以及 **2026-12-01 提交 `f85f3bed7e91af3acaedd27c0ae63cd56fadb158` 归档的 Muse 审核原文**：`automation/AUDIT_ROUND1_MUSE.md`（首轮 P1–P7，结论「审核不通过」）、`automation/AUDIT_ROUND2_MUSE.md`（第二轮 N1–N6 / C1–C6，结论「有条件通过」）、`automation/ACCEPTANCE_CONDITIONS_C1_C5.md`（正式验收条件 C1–C5）、`automation/MUSE_REVIEW_ACCESS_PLAN.md`（自动审核接入方案，另行立项）。

> **订正（N6 第 2 处，按 Muse 第二轮报告）**：本文件早期版本写「仓库内没有 Muse 审核意见的书面留痕」「Issue 仅 5 个」，与上述归档及 `automation/REMEDIATION_REPORT.md` 原文的「**Issue #5 仅 1 条评论**」不符，现按原文订正。下表六项编号是上一轮按开发测试报告建立的**历史推定映射**，自本轮起**不再作为验收依据**；验收一律以 Muse 原文与 `ACCEPTANCE_CONDITIONS_C1_C5.md` 为准。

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

### 3.1 `recovered_after_failed` 收尾动作（正式验收条件 C2，逐项写明，无歧义）

`gate_decision()` 返回 `recovered_after_failed`（`ledger_blocks()` 命中且台账 `status == failed`）时，**绝不执行任务正文、绝不新建结果文件、绝不写「已完成」**。消费者依次执行以下六个动作，顺序不可调换；对应实现为 `scripts/ai_team_poll.py::recovered_failed_closeout_plan()` 与 `apply_recovered_failed_closeout()`，每一项写入都带**原始快照 blob sha** 做 CAS（I2 / I4 / I7），409 即放弃、本轮不重试。

1. **结果确认**：`find_prior_result()` 只读确认是否已有结果；`create_result=false`、`delete_result=false`，绝不新建第二个结果文件（I5）。没有结果时也不伪造一个。
2. **台账更新**：`processed.json` 已有该 `(path, blob_sha)` 的 `failed` 条目 → `already_recorded_failed`，**不重复追加、`version` 不变**；已有成功 / 旧格式条目 → 原样保留，**绝不覆盖成失败**；仅当完全缺失时追加一条带 `status=failed` / `reason` / `run_id` 的记录并 `version + 1`。
3. **任务状态**：保持 `失败（...）` 终态（`keep_failed_terminal`）；若被人为改回「待办」，纠正为 `失败（<reason>）`（`set_failed_terminal`）。**绝不回写「待办」「进行中」「待审核」，绝不写「已完成」**（I6）。
4. **claim 清理**：只移除 `(path, blob_sha, worker, run_id)` 完全匹配的**自己**那一条 claim，`version + 1`；绝不删除他人 claim，绝不改写 `items` / `blocked` / `policy`（I1）。`no_own_claim` 时不写队列。
5. **`errors.md` 追加内容**：**追加且仅追加一行**审计记录（append-only，按整行去重）：
   `- <UTC> | task=<path> | worker=<WORKER_ID> | run_id=<id> | reason=recovered_after_failed_closed: 台账已有 failed 记录，本次仅收尾，不重跑任务正文`
   该行是**收尾审计，不是新失败**：`counts_toward_breaker=false`，**不计入** `consecutive_failures`、**不触发 3 次熔断**（I9）。失败本身已在上一轮 §8 失败分支记录过一次，不得重复记账。
6. **重复执行防护**：收尾后断言 `ledger_blocks() == True`、`gate_decision() != execute`（仍为 `recovered_after_failed` / `recovered_after_terminal`）、`never_mark_completed == True`；`task_terminal` 固定为「待审核」。

**反向对照**：`scripts/ai_team_acceptance_test.py::OfficialC2Closeout` 把上述契约写成可判定的布尔断言；去掉 `errors.md` 审计行、把它标成计入熔断、或去掉 claim 清理 / 重复执行防护中的任一项，该契约立即变红。`scripts/ai_team_round3_test.py::RecoveredAfterFailedCloseout` 另以 10 项离线用例覆盖四件套、幂等、成功条目保护、已有结果确认、原始快照 CAS 落库、他人 claim 不动与状态纠正。

> 代码与本文逐项对齐：`gate_decision()` 唯一返回 `recovered_after_failed` 的分支即走本收尾；不存在「只在代码里有、prompt 里没有」或反之的分支。

## 4. 租约续期、超时接管、唯一执行身份与 claim 清理（修复「长任务重复接管 / 重复结果」）

### 4.1 心跳节拍、续租上限与超时退出（正式验收条件 C3 第 1 项，数值写死）

| 常量 | 值 | 语义 |
|---|---|---|
| `HEARTBEAT_INTERVAL_SECONDS` | **600**（10 分钟） | 长任务每 10 分钟调用一次 `heartbeat_claim(queue, path, blob_sha, worker, run_id, at)`；**早于间隔到达的心跳直接拒绝**，不写队列、不消耗续租配额，防止热循环无限推迟超时。 |
| `MAX_LEASE_RENEWALS` | **12** | 单次执行尝试的 `renew_count` 硬上限；达到上限即 `lease_policy_decision()` 返回 `timeout_exit`，**绝不无限续租**把任务永久挂住。 |
| `MAX_TASK_RUNTIME_SECONDS` | **14400**（4 小时，自 `started_at` 起算） | 绝对墙钟上限；**等于最后一次合法续租（7200s）+ 单个 TTL（7200s）**，即他人可接管该租约的最早时刻；超时即 `timeout_exit`。 |
| `TIMEOUT_REASON` | `lease_timeout_exit` | 超时退出是**终态失败**，不新建尝试、不重试（I9）；走 §8 失败分支写 `失败（lease_timeout_exit）`、清 claim。 |

> **C3 最终整改（GPT 上线前指令，依据 `AUDIT_ROUND3_MUSE.md` §4）**：Muse 第三轮独立计算指出，原上限是按建议值（间隔 1800s / 续租 6 次）推导出来的，与已实现的 600s / 12 次不成一个梯子，会留下「租约已可被接管、卡住的 worker 却不会自行退出」的重叠窗口。GPT 已原则上接受 Muse 建议：**保留 600s 间隔与 12 次续租上限，把绝对上限收紧为 14400**（`CLAIM_TTL_SECONDS + MAX_LEASE_RENEWALS × HEARTBEAT_INTERVAL_SECONDS = 7200 + 12 × 600`）。改后自限退出永远不晚于他人可接管的时刻，重叠窗口消失。**合作型 worker 仍在第 13 次心跳（约 7800s）因续租耗尽退出，绝不可据此声称「任务最长可跑 4 小时 / 5 小时」。**
>
> 数值一致性由 `scripts/ai_team_round3_test.py::C3LeaseBoundaryConcurrency` 与 `scripts/ai_team_acceptance_test.py::OfficialC3Lease` 双向锁定；并且**不是只改常量**：新增测试实际调用唯一实现，验证① 12 次续租耗尽后第 13 次心跳为 `timeout_exit` 且零写入；② 14400 / 14401 边界上超时优先于 stale、心跳被拒；③ 活租约绝不接管、恰好到期边界可接管且获得全新 `run_id`；④ 两位接管者在同一边界时刻基于原始快照 sha CAS 只有一个赢家，超时 worker 与接管者并发时不会同时存在两个活尝试；⑤ 结果幂等不因接管产生第二个结果文件；⑥ 边界时刻 WORKER_ID 重叠预检仍零写入拦截第二个活实例。

### 4.2 唯一 `run_id` 语义（正式验收条件 C3 第 2 项，选择方案 b）

- `execution_identity(worker, path, blob_sha)` = `run-<sha256(worker|path|blob_sha)[:16]>` 是**确定性派生**的，仅用作稳定的 `scope_id`（任务版本指纹）。**它明确不是「每次执行唯一」**：同一 worker 对同一任务版本重试必然得到同一个值。本文件早期版本把 `execution_identity()` 写成「唯一执行身份、同一 `(worker, path, blob_sha)` 永远只有一个 run id」，与 C3 及 GPT 第三轮指令相反，**现予订正**。
- 每次**独立执行尝试**在领取时由 `new_run_id()` 生成全新 `run_id`（含 UUID4，跨进程唯一）并持久化进 claim；崩溃续跑 **沿用已持久化的 `run_id`**，不重新生成。`scope_id = execution_identity(...)` 在同一任务版本内保持稳定，用于归属与审计。
- 续租必须 `worker` 与 `run_id` **同时匹配**（`lease_policy_decision()` 返回 `run_id_mismatch` 时拒绝）；不同 `run_id` 不能续租他人租约。他人**活**租约绝不接管；他人**过期**租约由 `takeover_claim_with_identity()` 接管时生成全新 `run_id`，并保留 `taken_over_from` / `taken_over_at`。
- 结果幂等按 `(path, blob_sha)` 的任务作用域判定，**不按 `run_id`**；`deterministic_result_path()` 不含 `run_id`，因此重试不会产生第二个结果文件。

### 4.3 WORKER_ID 重叠运行防护（正式验收条件 C3 第 3 项，写明强制手段）

`WORKER_ID = workbuddy-hourly-01` 是**单例身份**，同一时刻只允许一个实例使用。强制手段由三层组成，缺一不可：

1. **第 0 步只读预检**：`worker_overlap_decision(queue, WORKER_ID, run_id, now)` 扫描 `claims`，若存在**同一 `worker`、非 stale、`run_id` 与本次尝试不同**的另一条活 claim，即判定 `overlapping_run` —— 说明已有第二个实例在跑。此时**零写入退出**（不写 claim、不写状态、不写结果、不写台账、不写 `errors.md`），让在跑的实例自行收敛。实现见 `scripts/ai_team_poll.py::overlapping_run_detected()` / `worker_overlap_decision()`，常量 `OVERLAP_REASON = "overlapping_run"`。
2. **队列 blob sha CAS 领取（I2 / I7）**：若两个实例在同一毫秒启动、尚未来得及看到对方的 claim，则二者基于同一 `queue.json` 快照写 claim；`version + 1` 且带读到的 blob sha，**只有一个能成功**，另一个收到 HTTP 409 后按 I7 立即放弃、本轮不重试。I3「同一 `(path, blob_sha)` 最多一个 claim」与 `MAX_TASKS = 1` 共同保证不会并行处理两个任务。
3. **调度层单点**：现有每小时自动化 `fe517472-…` 状态为 **PAUSED**、prompt 仍为 v2；重新启用、切换 prompt、或引入第二个使用同一 `WORKER_ID` 的调度源，均属「修改现有自动化 / 生产配置」，**必须先取得仓库所有者书面批准**。

> stale / 时间戳缺失 / 畸形 / 超过 300 秒未来时间戳的 claim **不算活实例**（它们是正常的中断恢复输入，必须保持可恢复）；其他 worker 的 claim 也不构成本 `WORKER_ID` 的身份重叠。若未来确需多实例并发，必须改为「每次运行生成唯一 worker instance 号并写进 claim，同步调整 `own` / `other` 判定」，并重新走审核。

### 4.4 其余租约语义（不变）

- **超时接管**：仅当他人租约 `claim_is_stale() == True` 才允许 `takeover_claim_with_identity()`；他人**活**租约绝不接管。
- **确定性结果名**：`deterministic_result_path(path, blob_sha)` = `results/<stem>-<sha12>.md`，正文含独立两行 `task=<path>` 与 `blob_sha=<blob_sha>`。同名已存在即视为上一轮已写入，不新建第二个结果文件。
- **claim 清理**：`cleanup_own_claim()` 只移除 `(path, blob_sha, worker)` 完全匹配且 `run_id` 属于本次执行的一条；绝不删他人 claim、绝不改写 `items` / `blocked` / `policy`。409 → 放弃，残留 claim 由下一轮 `build_candidates()` 接管。
- 幂等闭环顺序不变：结果 → 待审核 → 台账 → 清 claim；终点只到「待审核」，绝不写「已完成」。

## 5. 失败持久化与并发（验证范围，不是部署声明）

- `errors.md` 只追加；`health.json` 每次从远端 tip 重算、`consecutive_failures` 累加、达 3 次 `paused=true` 并写 `paused_at`；`scripts/persist_failure.py` 只提交 errors/health 两文件、CAS 重试 5 次。
- 并发冲突由队列 blob sha CAS 保证：同一快照两个消费者恰好 1 成功 1 冲突（409 等价），version 只 +1。
- 以上均在**隔离离线环境**（临时目录 + 本地 bare git origin）验证，不使用真实业务任务、不接触真实 `main`。

## 6. 仍需所有者批准、本轮一律未执行

1. **把全部回归测试接入 CI（正式验收条件 C5）**：需改 `.github/workflows/ai-team-poll.yml`（硬边界：先提方案、等批准）。具体方案见 `automation/REMEDIATION_REPORT.md` **第 8 节**（**订正 N6 第 1 处**：早期版本误写为「第 6 节」）。正式 C5 的定义是「批准并应用 CI 接线方案后，PR head 的 `verify` 作业在 GitHub Actions / Python 3.11 上拿到 `success`」；本轮**未获授权、workflow 逐字未改、3.11 未验证**，须等待所有者授权后再做。
2. 把现有自动化 `fe517472-…` 的 prompt 切换为 v2.3（修改现有自动化指令）。
3. 把 `CONFIG.md` 正文同步为 v2.3（本轮以本文件 + 整改报告作为 delta，历史正文未追溯改写）。
4. 合并 PR #6；Muse 自动审核另行立项（需先确认产品身份、连接器、写入白名单、预算与数据外发授权）。
5. 真实 `schedule` Actions run、`queue` 作业、自动化真实驱动、真实业务任务链路、极端同毫秒双写——均未验证。
6. 旧结果文件补 `task=` / `blob_sha=` 标记：涉及覆盖历史结果，需所有者确认是否允许（本轮未改）。

## 7. 硬边界（沿用 v2，不放宽）

禁止删除任何文件或产生 Git 删除类型变更；禁止付费 API、采购、支付、部署、发布、上架、对外发送、使用或写入密钥；禁止修改仓库设置、协作权限、分支保护、Secrets；禁止修改 `.github/workflows/`；禁止执行 Grok / DeepSeek / Muse 的任务、禁止重跑历史任务；只允许写 `tasks/*.md` 状态字段、`results/*.md`（新增）、`automation/state/{queue,processed,health}.json` 与 `errors.md`。任何需要额外授权的情形：不执行，写「待人工确认」，结束。
