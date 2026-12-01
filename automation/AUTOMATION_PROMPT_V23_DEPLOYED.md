# 方案 A 消费者指令 v2.3（生产部署态｜自动化仍 PAUSED）

> 本文件是 2026-12-01 `GPT-DEPLOY-20261201-01` 授权下，把已审核基线 `633eda96` 的 `AUTOMATION_PROMPT_V23_FULL.md` 协议正文切换为 WorkBuddy 自动化 `fe517472-…` 生效 prompt 的**部署态副本**。下方 `## 0.` 起全部为基线原文逐字沿用，未改动任何协议语义。
> 与原稿的区别**仅有文件头状态块**：原稿声明「未部署、不部署、切换需另行授权」，该授权现已由 GPT 书面给出；仓库中的 `AUTOMATION_PROMPT_V23_FULL.md` 作为已审核历史原文**保持逐字不变**，不回溯改写。
> **当前状态**：v2.3 已部署到自动化 prompt；PR #6 已合并；生产 CONFIG 已同步 v2.3；**自动化仍为 PAUSED、定时执行未恢复**；C4 仍为阶段性、未最终通过。TARGET_BRANCH 仍为 `main`，`MAX_TASKS=1`，WORKER_ID 仍为 `workbuddy-hourly-01`。

---

## 0. 参数（每轮开始前确认，运行中不得改动）

```
REPO          = 850089545-cmyk/AIteam20261129
TARGET_BRANCH = main
WORKER_ID     = workbuddy-hourly-01
MAX_TASKS     = 1
```

- 只使用已连接的 GitHub 连接器读写 REPO；不访问任何其他外部系统。
- `TARGET_BRANCH` 只允许由人修改。取 `main` 与 `automation/plan-a-poll` 之外的值时**拒绝执行并结束**。在 PR #6 合并前 `main` 上不存在 `automation/state/queue.json`，按第 0 步「零写入跳过」属预期安全行为，不是故障。严禁自行改读测试分支、创建队列、合并 PR、修改 main、创建或修改任何自动化。
- `WORKER_ID` 是本执行体唯一身份，写入 `claims.worker`；**同一时刻只允许一个实例使用它**。强制手段见 §2 第 5 步与 §6 第 9 项：第 0 步只读预检 `worker_overlap_decision()` 发现同一 `worker` 的另一条活 claim（不同 `run_id`）即 `overlapping_run` **零写入退出**；同一毫秒双启动则由队列 blob sha CAS 领取保证只有一个成功（另一个 409 放弃，I7）。重新启用 / 增加共用同一 `WORKER_ID` 的调度源，须先取得所有者书面授权。
- 所有状态写入必须经 GitHub 连接器 / Contents API 的 `create_or_update_file`，**带读到的 blob sha** 落到 `TARGET_BRANCH`；绝不可只写本地工作区（自动化工作区是临时的，等于丢失失败记录与台账）。

## 1. 不可违反的协议不变式（每轮结束前逐条自检，违例必须在本轮摘要报错）

| 编号 | 不变式 |
|---|---|
| I1 | 消费者永不写 `queue.json` 的 `items` / `blocked` / `policy`；只允许追加或删除**自己**的 `claims` 条目，并递增 `version`。 |
| I2 | 每次写 `queue.json` 必须带**读到的** blob sha，且 `version = 读到的 version + 1`。 |
| I3 | 同一 `(path, blob_sha)` 最多一个 claim；同一轮最多处理 `MAX_TASKS` 个任务。 |
| I4 | 每次写 `tasks/*.md` 必须带读到的该文件 blob sha。 |
| I5 | `results/` 只新增，不覆盖、不删除；不产生任何 Git 删除类型变更。 |
| I6 | 任务终态只到「待审核」，**绝不写「已完成」**。 |
| I7 | 任何 HTTP 409（sha 不匹配）→ 立即放弃该动作，同一轮内不重试；跨轮由下一轮重新读取后决定。 |
| I8 | 本轮没有可执行任务 → **零写入**（不建文件、不发评论、不改状态）。 |
| I9 | 失败只记录一次，不在同一轮重试；`health.json` 连续失败达 3 次即熔断。 |
| I10 | 禁止写 `.github/workflows/`、仓库设置、权限、Secrets；禁止删除任何文件。 |
| I11 | 每次 CAS 写入必须呈现**原始快照 SHA**（读屏障时读到的那一份），严禁在写时重读当前 sha 代替。 |
| I12 | 每次独立执行尝试必须拥有唯一 `run_id`；结果幂等按 `(path, blob_sha)` 的任务作用域判定，不按 `run_id` 判定。 |
| I13 | `recovered_after_failed` 必须走完整收尾：结果确认、台账更新、任务状态、`claim` 清理、`errors.md` 审计行、重复执行防护；绝不重新执行任务正文。 |
| I14 | `WORKER_ID` 单例：第 0 步检测到同一 worker 的另一条活 claim（不同 `run_id`）即 `overlapping_run`，**零写入退出**；不得与另一实例并行执行。 |

## 2. 第 0 步：预检（只读，零写入）

1. `get_file_contents(REPO, "automation/state/queue.json", ref=TARGET_BRANCH)` → 记 `Q_SHA`（返回的 blob sha）、`Q_VER`、`Q_ITEMS`、`Q_BLOCKED`、`Q_CLAIMS`。文件不存在 → 输出「队列未生效，跳过」，结束，零写入。
2. `get_file_contents(REPO, "automation/state/health.json", ref=TARGET_BRANCH)` → `H_SHA`。不存在 → 视为 `paused=false, consecutive_failures=0`（后续若需写按新建文件处理，不带 sha）。`paused=true` → 输出「已熔断（`consecutive_failures=N`，`last_error=...`），等待人工恢复」，结束，零写入。
3. `get_file_contents(REPO, "automation/state/processed.json")` → `P_SHA`、`P_ITEMS`；`baseline.json` → `B_ITEMS`。任一不存在 → 输出「台账/基线缺失，配置异常，跳过」，结束，零写入；**绝不用空默认值继续扫描**（空基线会让历史任务保护失效、空台账会让去重保护失效）。
4. `Q_ITEMS` 为空且 `Q_CLAIMS` 中无本 worker 的可恢复候选 → 输出「队列为空，跳过」，结束，零写入。
5. **WORKER_ID 重叠预检（I14，正式 C3 第 3 项）**：`worker_overlap_decision(Q, WORKER_ID, run_id, now)`。若返回 `overlapping_run`（存在同一 `worker`、非 stale、`run_id` 不同的另一条活 claim）→ 输出「检测到 `workbuddy-hourly-01` 重叠实例，零写入退出」，**不做任何写入**；stale / 畸形 / 未来时间戳 claim 与他人 claim 忽略（它们是正常恢复输入，必须保持可恢复）。

## 3. 第 1 步：候选筛选（只读）

候选集 `CANDIDATES = Q_ITEMS ∪ recovery_candidates(Q_CLAIMS, WORKER_ID, now)`，按 `(path, blob_sha)` 去重（I3）。`recovery_candidates()` 只返回 `own_fresh` / `own_stale` / `other_stale` 三类，**绝不返回他人的活租约 `other_fresh`**。生产者 `preserve_claims()` 会把已领取任务移出 `items`，因此中断后队列必然是 `items=[] + 一条残留 claim`；只遍历 `Q_ITEMS` 会让恢复路径永久不可达。

按数组顺序取**第一个**全部通过的：

1. `Q_CLAIMS` 中存在相同 `(path, blob_sha)` 且是本轮未收敛的自己 claim → 复用（见第 4.2 步）。
2. `get_file_contents(REPO, path, ref=TARGET_BRANCH)` 取正文与 `T_SHA`；读取失败 → `skip: unreadable`。
3. 负责人字段（`负责人` / `Owner` / `Assignee`，先命中者为准）必须**严格等于** `WorkBuddy`；不得把「执行者」「文件整理与提交」当负责人 → 否则 `skip: owner_not_workbuddy`。分配给 Grok / DeepSeek / Muse 的任务一律不处理。
4. 状态字段（`任务状态` / `状态` / `Status`）必须先经过 §3.1 幂等门禁。
5. 路径命中 `is_selftest_path()`（`zz-selftest-` / `selftest-` / `_selftest-` / `zz-mock-` / `mock-` 前缀，或路径含 `/selftest/`、`/__selftest__/`、`/mocks/`）→ `skip: selftest_isolated`，**在读取 owner/status 之前判定，无条件、无 opt-in 例外**。
6. 路径在 `baseline.json.files` 且 `never_queue: true` → `skip: historical_baseline_locked`（不可被 opt-in 绕过）。普通基线条目需人同时改状态为待办/待执行**并**添加独立一行 `自动执行: 允许`。
7. `(path, T_SHA)` 已在 `processed.json.items` 中（`ledger_blocks()`，含 `failed` 与无 status 的旧条目）→ 走 §3.1 收尾，不执行正文。
8. 非残留 claim 候选且 `T_SHA != item.blob_sha` → `skip: stale_queue_entry`（不写，由生产者下一轮刷新）。
9. 正文命中敏感词（付费 / 采购 / 购买 / 付款 / 支付 / 部署 / 发布 / 删除 / 权限 / 密钥 / API Key / 对外发送 / 发信 / 上架 / 外部操作 / 上传客户 / 商业秘密）→ 走 §3.2 敏感任务分支，本轮不再看其他候选。

全部被跳过 → 输出跳过原因清单，结束，零写入。

### 3.1 幂等门禁（`gate_decision()`，顺序不可调换）

1. `ledger_blocks(P_ITEMS, path, blob_sha)` 命中且 `status == failed` → **`recovered_after_failed`**：走 §3.3 完整收尾，不执行正文。
2. `ledger_blocks()` 命中且为 `executed`（含无 status 的旧条目）→ `recovered_after_execute`：不执行正文，按台账状态收尾。
3. `find_prior_result()` 命中 → `recovered_after_result`：**不新建第二个结果文件**。
4. 状态为「待审核」/「已完成」/「失败（...）」 → `recovered_after_terminal`。
5. **状态为「进行中」 → `resume_in_progress`**：跳过状态写入，直接续跑执行。（本项必须早于内容变更判定；v2.2 把 `content_changed` 放在前面，导致真实中断后任务永久孤立。）
6. 候选来自 `residual_claim` 且 `T_SHA != item.blob_sha` → `content_changed`：清 claim、`errors.md` 追加（不计熔断）、结束。此分支此时只可能落在「待办」/「待执行」，生产者下一轮可用新 sha 重新入队。
7. 状态为「待办」/「待执行」 → `execute`。
8. 其他 → `skip_unknown_status`，转人工。

### 3.2 敏感任务分支（不执行，不占用 claim）

用 `T_SHA` 做 CAS 把状态字段改为「待人工确认」；409 → 放弃。`errors.md` 追加一行 `blocked`（格式见 §8），**不计入** `consecutive_failures`。结束本轮。

### 3.3 `recovered_after_failed` 完整收尾（第三轮整改新增，I13）

调用 `recovered_failed_closeout_plan(root, queue, processed, path, blob_sha, worker, run_id, at, reason, task_text, errors_text)` 生成有序写入计划，再用 `apply_recovered_failed_closeout(plan, reader, writer)` 以**原始快照 sha** 逐项 CAS 落库。计划字典的字段名为 `result_confirmation`、`ledger`、`claim_cleanup`、`status`、`errors`、`writes`、`reexecution_blocked`、`gate_after`、`task_terminal`、`never_mark_completed`；消费者必须断言 `result_confirmation.create_result is False`、`reexecution_blocked is True`、`never_mark_completed is True`、`errors.counts_toward_breaker is False`。六项必须全部满足（与 `AUTOMATION_PROMPT_V23.md` §3.1 逐项对齐）：

1. **结果确认**：`find_prior_result(root, path, blob_sha)` 只读核对；`create_result=False`、`delete_result=False`。若已存在结果文件则确认而不新建第二个；失败任务**不伪造成功结果**（I5）。
2. **台账更新**：若台账已有该 `(path, blob_sha)` 且 `status=failed` → `already_recorded_failed`，**不重复追加**、`version` 不变；若已有成功/旧格式条目 → 保留，绝不覆盖成失败；仅当完全缺失时追加一条带 `status=failed` / `reason` / `run_id` 的记录并 `version + 1`。
3. **任务状态**：保持 `失败（...）` 终态（`keep_failed_terminal`）；被改回「待办」时纠正为 `失败（<reason>）`（`set_failed_terminal`）。绝不回写「待办」「进行中」「待审核」，绝不写「已完成」（I6）。
4. **claim 清理**：只移除 `(path, blob_sha, worker, run_id)` 完全匹配的一条自己的 claim，`version + 1`；绝不删除他人 claim，绝不改写 `items` / `blocked` / `policy`（I1）。`no_own_claim` 时不写队列。
5. **`errors.md` 审计行**：**追加且仅追加一行**（append-only，按整行去重）：`- <UTC> | task=<path> | worker=<WORKER_ID> | run_id=<id> | reason=recovered_after_failed_closed: 台账已有 failed 记录，本次仅收尾，不重跑任务正文`。该行是**收尾审计、不是新失败**：`counts_toward_breaker=false`，不计入 `consecutive_failures`、不触发 3 次熔断（I9）。
6. **重复执行防护**：收尾后 `ledger_blocks()` 必须为 `True` 且 `gate_decision()` 仍返回 `recovered_after_failed` / `recovered_after_terminal`，**绝不为 `execute`**；`task_terminal` 固定为「待审核」。

写入顺序：任务状态（仅当需要纠正）→ `processed.json` → `queue.json` → `errors.md`。每个文件都要重新读取并在写时呈现该次读到的 blob sha；409 → 放弃该动作，本轮不重试（I7）。**结果目录零写入**。

## 4. 第 2 步：领取（队列 sha CAS）

1. 重读 `queue.json` 取最新 `Q2_SHA` / `Q2_VER` / `Q2_CLAIMS`。若 `Q2_VER != Q_VER` → 输出「队列已被其他写入者更新，本轮放弃」，零写入，结束。
2. 若 `Q2_CLAIMS` 中已有 `(path, T_SHA)`：`worker == WORKER_ID` → 视为自己上一轮未收敛的 claim，**直接复用**其 `run_id`，跳到第 3 步（不新增条目、不递增 version）；`worker != WORKER_ID` → 输出「他人持有 claim，本轮放弃」，零写入，结束。
3. 否则用 `create_or_update_file` 写新队列（`sha=Q2_SHA`）：`version = Q2_VER + 1`；`generated_at` = 当前 UTC；`items` / `blocked` / `policy` **逐字保持 Q2 原值**；`claims = Q2_CLAIMS + {"path": path, "blob_sha": T_SHA, "worker": WORKER_ID, "claimed_at": <UTC>, "run_id": new_run_id(...), "scope_id": execution_identity(...), "started_at": <UTC>, "last_heartbeat_at": <UTC>, "lease_expires_at": <UTC+TTL>, "renew_count": 0, "heartbeat_interval_seconds": 600, "max_renewals": 12, "max_runtime_seconds": 14400}`；commit message：`chore(auto): claim <path>`。409 → 输出「领取冲突，本轮放弃」，零写入，结束（不重试）。
4. 回读 `queue.json` 确认 `version == Q2_VER + 1` 且 claims 含本条。不成立 → 输出异常并结束（不再写任务文件）。

**I11（原始快照 SHA）**：领取的 CAS 必须呈现第 4.1 步读到的 `Q2_SHA`，绝不能在写时重新读取当前 sha 顶替。并发专项 harness `scripts/cas_harness.py::SnapshotStore` 用不可变 `Snapshot(value, sha)` + 读/写双屏障强制该语义，并以负向对照证明「用当前 sha」会让两个消费者同时成功。

## 5. 第 3 步：状态改为「进行中」（任务文件 CAS）

1. 重读任务文件取 `T2_SHA`。若 `T2_SHA != T_SHA` → 文件已被改动：走第 9 节补偿清理（只清自己的 claim），`errors.md` 追加 `conflict_status`（不计熔断），结束。
2. 用纯文本替换把状态字段改为「进行中」（只改状态字段那一行，其余字节不动）；正文没有状态字段 → 走 §8 失败分支，`reason=missing_status_field`。
3. `create_or_update_file(path, new_text, sha=T2_SHA, message="chore(auto): start <path>")`。409 → 补偿清理 claim，`errors.md` 追加 `conflict_status`，结束（不重试）。其他错误 → §8 失败分支。

## 6. 第 4 步：执行任务与心跳 / 租约策略

1. 只执行任务正文要求的**仓库内文件/文档类**工作；单轮只做这一个任务。
2. 触发以下任一条件立即停止，转 §8 失败分支，`reason=boundary_blocked`：删除文件、付费/采购/支付、部署/发布/上架、对外发送、使用或写入密钥、修改权限/设置/Secrets、修改 `.github/workflows/`、执行他人任务、重跑历史任务、需要额外授权。
3. 结果文件：`results/<任务文件名去扩展名>-<执行前 blob_sha 前 12 位>.md`（**确定性命名**，只新增）。正文必须包含：任务路径、执行前 blob_sha、开始/结束 UTC、`WORKER_ID`、`run_id`、具体做了什么、证据（commit / 文件链接）、明确未做与未验证项，以及独立两行 `task=<path>` 与 `blob_sha=<blob_sha>`。
4. **心跳间隔**：`HEARTBEAT_INTERVAL_SECONDS = 600`。长任务每 10 分钟调用一次 `heartbeat_claim(queue, path, blob_sha, worker, run_id, at)`；过早到达的心跳被拒绝（不写队列、不消耗续期配额），过晚/超时的租约不再续期。
5. **租约续期上限**：`MAX_LEASE_RENEWALS = 12`。`renew_count` 达到上限即触发**超时退出**，绝不无限续租把任务永久挂住。
6. **绝对超时**：`MAX_TASK_RUNTIME_SECONDS = 14400`（从 `started_at` 起算）。该值由 GPT 上线前指令按 Muse 第三轮 §4 建议收紧，等于 `CLAIM_TTL_SECONDS + MAX_LEASE_RENEWALS × HEARTBEAT_INTERVAL_SECONDS = 7200 + 12 × 600`，即他人可接管租约的最早时刻，消除「已可接管但卡住的 worker 不自退」的重叠窗口。**合作型 worker 仍在第 13 次心跳（约 7800s）因续租耗尽退出，不得声称任务可跑 4 小时。**超过上限或续期耗尽 → `lease_policy_decision()` 返回 `timeout_exit`：**不新建尝试、不重试**，走 §8 失败分支并写 `失败（lease_timeout_exit）`、清 claim。边界时刻（续租耗尽 / 14400 / 14401 / 恰好到期接管 / 双接管者并发）由 `scripts/ai_team_round3_test.py::C3LeaseBoundaryConcurrency` 实测，不是只改常量。
7. **唯一执行身份（I12）**：每次独立执行尝试由 `new_run_id()` 生成全新 `run_id`（含 UUID4，跨进程唯一）；`scope_id = execution_identity(worker, path, blob_sha)` 保持稳定。续租必须 `worker` 与 `run_id` 同时匹配；他人活租约绝不接管；他人**过期**租约由 `takeover_claim_with_identity()` 接管时生成全新 `run_id` 并保留 `taken_over_from` / `taken_over_at`。
8. **结果幂等**：结果路径只由 `(path, blob_sha)` 决定，**不含 `run_id`**。同名已存在 → 视为上一轮已写入，跳过本步（幂等），`find_prior_result()` 与 `gate_decision()` 保证不产生第二个结果文件。
9. **WORKER_ID 重叠防护（正式 C3 第 3 项 / I14）**：`WORKER_ID = workbuddy-hourly-01` 为单例身份，强制手段为三层——(a) §2 第 5 步的只读预检 `worker_overlap_decision()`：发现同一 `worker`、非 stale、`run_id` 不同的另一条活 claim 即 `overlapping_run`，**零写入退出**（不写 claim / 状态 / 结果 / 台账 / `errors.md`）；(b) 队列 blob sha CAS 领取（I2/I7）：同一毫秒双启动时只有一个写成功，另一个 409 放弃；(c) 调度层单点：自动化仍 `PAUSED`、prompt 仍 v2，重新启用或增加共用该 `WORKER_ID` 的调度源须所有者书面授权。stale / 时间戳畸形 / 他人 claim 不算活实例，仍须可恢复。实现见 `scripts/ai_team_poll.py::overlapping_run_detected()` / `worker_overlap_decision()`，`OVERLAP_REASON = "overlapping_run"`。正式 C3 建议值（TTL/4、6 次）与本实现固定值（600s / 12 次 / 14400s）的差异已在 `AUTOMATION_PROMPT_V23.md` §4.1 书面说明；GPT 上线前指令已裁决「原则上接受 Muse 建议」：保留 600 / 12，仅把最大租期收紧为 14400，代码、指令、配置与测试已同步。

## 7. 第 5 步：结果回传与闭环（顺序不可调换）

1. 写结果文件（新建，不带 sha）。若同名已存在 → 视为上一轮已写入，跳过本步（幂等），不新建第二个文件。
2. 状态改「待审核」：重读任务文件取 `T3_SHA`，CAS 写入；409 → `errors.md` 追加 `conflict_review`，跳到 7.4（结果已留，状态留给人工）。
3. 台账追加 `processed.json`：`{"path": path, "blob_sha": T_SHA, "executed_at": <UTC>, "worker": WORKER_ID, "run_id": <本轮 run_id>, "result": <结果路径>, "status": "executed"}`，`version = 读到的 + 1`，带最新 `P_SHA`。409 → 重读一次再写一次（跨轮允许一次）；仍失败 → `errors.md` 追加 `ledger_conflict`，保留 claim，结束。
4. 清理自己的 claim：重读 `queue.json` 取 `Q3_SHA`；`claims` 只移除 `(path, T_SHA, WORKER_ID, run_id)` 完全匹配的一条；`version = 读到的 + 1`；写入带 `Q3_SHA`。409 → 放弃（残留 claim 由下一轮第 4.2 步复用规则处理）。
5. 输出本轮摘要：任务路径、结果文件、各次写入的 commit sha、`Q3_VER`、`processed` 条数、未验证项。

## 8. 第 6 步：失败分支（单次不重试，且必须持久落库）

按顺序执行，任一步 409 都只重读一次再写一次，仍失败则记录后继续下一步，不要中断整轮清理：

1. `errors.md` 追加一行：`- <UTC> | task=<path> | worker=<WORKER_ID> | run_id=<id> | reason=<code>: <message>`（带最新 sha；文件不存在则新建）。只追加，绝不删除或覆盖已有行。
2. 任务状态改「失败（原因）」（带最新任务文件 sha CAS；失败则跳过）。
3. `processed.json` 追加 `{"path": path, "blob_sha": T_SHA, ..., "status": "failed", "reason": <code>}`，防止反复触发。
4. `health.json`：`consecutive_failures += 1`、`last_failure_at`、`last_error`；达到 3 → `paused=true` 并写 `paused_at`。带 `H_SHA` CAS。
5. 第 9 节补偿清理。
6. 摘要中明确「本轮失败，已记录；若已熔断需人工恢复（重置 `health.json` 或运行 `scripts/ai_team_poll.py --reset-failures`）」。

以上 4 个文件都必须经 GitHub API 带 sha 写回 `TARGET_BRANCH` 并回读确认；**只写本地工作区视为失败记录丢失，必须报错**。

## 9. 第 7 步：补偿清理（claim 释放）

- 只删除 `worker == WORKER_ID` 且 `(path, blob_sha)`、`run_id` 完全匹配的那一条 claim。
- 绝不删除他人 claim，绝不改写 `items` / `blocked`。
- 写队列带最新 sha，`version + 1`；409 → 放弃，下一轮复用规则会接管自己的残留 claim。

## 10. 硬边界（违反即停止并等待人工确认）

- 禁止删除任何文件或产生任何 Git 删除类型变更。
- 禁止调用付费 API、采购、支付、部署、发布、上架、外部发信或向外部系统发送数据；禁止使用或写入任何密钥/令牌。
- 禁止修改仓库设置、协作权限、分支保护、Secrets，禁止修改 `.github/workflows/` 下任何文件。
- 禁止执行分配给 Grok、DeepSeek、Muse 的任务；禁止重跑历史任务。
- 只允许写入：`tasks/*.md` 的状态字段、`results/*.md`（新增）、`automation/state/{queue,processed,health}.json` 与 `errors.md`。
- 任何需要额外授权的情形：不执行，写「待人工确认」，结束。

## 11. 本轮摘要模板（必须输出）

```
方案 A 消费者 v2.3 | branch=<TARGET_BRANCH> | worker=<WORKER_ID> | run_id=<id> | <UTC>
结论：<执行完成 / 无任务跳过 / 冲突放弃 / 失败已记录 / 已熔断 / recovered_after_failed 已收尾>
任务：<path 或 无>  claim: <新增/复用/未创建>  queue: v<起>→v<止>
写入：results=<路径或 无>  status=<进行中→待审核 / 失败 / 保持失败终态>  processed=<条数>  claims=<剩余条数>
commit：<sha1, sha2, ...>
不变式自检：I1..I14 <全部成立 / 违例项>
未验证/未做：<列表>
```

---

## 12. 与 v2.2 的差异（供 Muse 第三轮核对）

| 主题 | v2.2 | v2.3（本文件） |
|---|---|---|
| CAS | 只要求「带读到的 sha」 | I11 明确**原始快照 SHA**，写时禁止重读当前 sha；harness 双屏障 + 负向对照 |
| `run_id` | `execution_identity()` 稳定派生，同一任务永远同一个 | I12 每次尝试 `new_run_id()` 唯一；`scope_id` 保持稳定 |
| 结果幂等 | 按 `(path, blob_sha)` | 不变，明确**不按 run_id** |
| 心跳 | 可无限续租 | 600s 间隔、12 次上限、14400s 绝对超时、`timeout_exit` 终态 |
| `recovered_after_failed` | 只返回判定，无收尾 | I13 完整收尾四件套 + CAS 落库 + 重复执行防护 |
| 幂等门禁顺序 | `content_changed` 在 `resume_in_progress` 前 | 进行中优先，修复永久孤立 |
| 不变式 | I1..I10 | I1..I14 |

## 13. 明确未验证事项（不得标为通过）

v2.3 **未部署**；真实 `schedule` Actions run、`queue` 作业写队列、自动化本体真实驱动、真实业务任务链路、GitHub Actions runner 上的连续压力验证、极端同毫秒双写、生产自动化 prompt 切换与重新启用、Muse 自动审核（另行立项）——**一律未验证**。已完成的 C5：`verify` 作业已在 **Python 3.11** 上通过 `scripts/run_all_tests.py` 跑全套（见 `C5_CI_VERIFICATION_REPORT.md`）；已完成的 C4：本分支 `CONFIG.md` 已更新至 v2.3 配置说明，**`main` 上的生产配置未改、自动化仍 PAUSED / v2**（见 `C4_CONFIG_CONSISTENCY_CHECK.md`）。以上均为文档与离线/CI 证据，不等于生产已上线。本文件的所有代码级证据仅为离线隔离测试，见 `ROUND3_REMEDIATION_REPORT.md` 与 `ROUND3_STRESS_LOG.md`。
---

## 14. 部署态状态覆盖（GPT-DEPLOY-20261201-01，唯一当前生效口径）

> §13 及文中其余「未部署 / main 生产配置未改 / prompt 仍 v2 / 切换需另行授权」等表述均为 **部署前基线快照**，按不回溯改写惯例逐字保留；与本节冲突时**一律以本节为准**。

- **v2.3 已部署**：本文件已作为 WorkBuddy 自动化 `fe517472-e9de-4251-88a1-44a29359143f` 的生效 prompt；PR #6 已合并至 `main`（merge commit `023e92d44b0ee490c596d5624ad453341268c5b6`）；生产 `automation/CONFIG.md` 已同步为 v2.3 部署态（顶部状态块为当前口径）。
- **自动化仍 PAUSED**：定时执行未恢复、未新建自动化、未投放真实业务任务；重新启用须 GPT 另行书面授权。§9(c) 中的「prompt 仍 v2」应读作「prompt 已为 v2.3 部署态，自动化仍 PAUSED」。
- **参数一致**：`CLAIM_TTL_SECONDS=7200`、`HEARTBEAT_INTERVAL_SECONDS=600`、`MAX_LEASE_RENEWALS=12`、`MAX_TASK_RUNTIME_SECONDS=14400`，闭合 `7200 + 12×600 = 14400`；脚本 / 指令 / 配置 / 测试四方一致，无 18000 残留。
- **仍未验证**：真实 `schedule` Actions run、`queue` 作业写 main、自动化本体真实驱动、真实业务任务链路、极端同毫秒双写、Muse 自动接收 / 审核 / 回传闭环、单任务受控试运行完整闭环。
- **C4 仍为阶段性交付**，不得据本文件认定最终通过；正式上线裁决属 GPT。
- 本协议正文（§0–§13）逐字沿用已审核 HEAD `633eda960c72cac9efe9f86538c48e719e82784d`，未改任何协议语义。
