# 方案 A 闭环测试报告（v2.1，2026-12-01）

- 仓库：`850089545-cmyk/AIteam20261129`
- 测试分支：`automation/plan-a-poll`（PR #6，**未合并**）
- 安全边界：未改 main、未执行真实业务任务、未调用付费 API、未新建或启用自动化、未删除任何文件
- 载荷生成与核验：`.prompt-v2/closure_gen.py` → `.prompt-v2/closure/`，每个载荷的本地预测 SHA 与 GitHub 返回 SHA 逐字比对

## 1. 已真实验证

### 1.1 离线逻辑（45/45）

`python scripts/ai_team_poll_test.py`：

- 原有 33 项（含 9 项真实线程并发）全部保持通过；
- 新增 `ClaimRecovery` 8 项：活租约不抢占、过期自有 claim 可续租、无时间戳按过期处理、他人活租约不可接管、续租保留其他 claim 且输入不被修改、过期他人 claim 接管可审计且不可重复接管、台账幂等门禁、结果文件定位（标记 + 确定性文件名）；
- 新增 `PersistFailureLogic` 4 项：错误行追加幂等、从远端值递增计数、保留已有 `paused_at`、`GITHUB_OUTPUT` 在失败路径可用。

### 1.2 失败持久化并发（真实 git + bare origin，4/4）

`.prompt-v2/failure_concurrency_harness.py` 用 `scripts/persist_failure.py` 原文，从两个独立 clone 并发推送到同一 bare origin，再从新 clone 校验：

| 场景 | 结果 |
|---|---|
| 2 个并发失败 | errors 2 行、count=2、paused=false；两个进程 rc=0，其中一个经历 1 次 push 拒绝后重试成功 |
| 3 个并发失败 | errors 3 行、count=3、paused=true、paused_at 存在；最多 2 次重试 |
| 远端已先记 1 次、本地副本陈旧 | 最终 count=2，`last_error` 为后一次，证明从远端重算而非本地覆盖 |
| 本地 baseline.json 缺失 | 提交只含 `errors.md` + `health.json`；远端 baseline.json 仍存在，无删除类型变更 |

### 1.3 PR 分支真实 GitHub API 端到端（24 个载荷）

| 场景 | 步骤 | 真实证据 |
|---|---|---|
| **异常恢复** | R1–R9 | 新建模拟任务 → 入队 v13 → 模拟中断（claim `claimed_at=2026-11-30T00:00:00Z`）→ 续租 v14→v15（`renewed_at`）→ 进行中 → 确定性结果文件 → 待审核 → 台账 v4→v5 → 清 claim v15→v16。9 次写入返回 SHA 与预算一致；该任务只有 **1 个**结果文件 |
| **并发冲突 / 重复领取** | D1–D6 | 从同一 v17 快照，consumer A 成功写 v18；consumer B（不同 worker）与同 worker 的第二次领取用陈旧 SHA 写入，**均被 GitHub 真实 409 拒绝**，返回「Current file SHA is d7593950…」；随后从最新 SHA 成功清 claim v18→v19 |
| **过期 claim 接管** | X1–X9 | 他人 worker `workbuddy-hourly-99` 留下过期 claim → v21→v22 接管，写入 `taken_over_from` / `taken_over_at` → 进行中 → 结果 → 待审核 → 台账 v5→v6 → 清 claim v22→v23。9 次写入 SHA 一致 |
| **终态收敛** | — | 队列 v23：`items/blocked/claims` 全空；14/14 文件 blob 与远端字节一致；再跑一次生产者 `changed=false`、队列 blob 不变、9 个任务全部按预期 skip |

结果目录最终 4 个文件（本轮新增 2 个确定性命名，上一轮 2 个），**无重复结果**；任务共 9 个（本轮新增 3 个模拟任务），无文件删除。

### 1.4 指令一致性核对

`automation/AUTOMATION_CONSISTENCY.md`：现有每小时自动化 `fe517472-…` 实际是 **v2**（上一轮报告推断为 v1 已过时），与 v2.1 有 12 项差异，其中 5 项直接影响闭环安全（候选筛选一律跳过 claim、无幂等门禁、时间戳结果名等）。一致项与差异项均已逐条列出。

## 2. 明确未验证（不得标通过）

1. v2.1 prompt **未部署**：`fe517472-…` 仍跑 v2；本轮未创建、未修改、未启用任何自动化。
2. `schedule` 定时触发的真实 GitHub Actions run 未发生；`queue` 作业从未在 Actions 上跑过。
3. v2.1 自动化真实驱动消费者流程未验证——本轮 E2E 是「按指令语义手工驱动 API」，不是自动化本体执行。
4. workflow 失败步骤（`persist_failure.py`）在**真实 Actions runner** 上的执行未验证；只在本地 bare origin 上回放了等价 git 语义。
5. 真业务任务链路未验证；3 个新任务均为模拟任务。
6. 并发冲突只验证了「陈旧 SHA 被 409 拒绝」，未验证「两个进程在同一毫秒同时提交且都成功」的极端调度。
7. 触发熔断的第 2/3 次计数在上一轮是合成写入；本轮并发 harness 的 3 次失败是真实并发脚本执行，但不是 Actions 触发。

## 3. 下一步上线建议（需所有者 / ChatGPT 批准，本轮均未执行）

1. 先由 ChatGPT 审核本报告、`RECOVERY_FIXES.md`、`AUTOMATION_CONSISTENCY.md` 与 PR #6 的 workflow 改动。
2. 批准后合并 PR #6 到 main；合并后确认 main 的 15 个原有 blob 未被改写、3 个真实任务 SHA 未变。
3. 把 `fe517472-…` 的 prompt 正文整体替换为 `automation/AUTOMATION_PROMPT.md` v2.1（保持 `TARGET_BRANCH=main`）。这是**修改现有自动化**，不是新建；需所有者明确授权。
4. 观察首轮真实 Actions run：main 上 `automation/state/queue.json` 在合并后存在，若 producers 成功入队则消费者应按 v2.1 处理；若队列缺失则零写入跳过属预期。
5. 人为制造一次可恢复的中断（在测试态或经所有者批准的模拟任务上），确认摘要出现 `幂等门禁` 字段、claim 被续租而非跳过、只产生一个结果文件。
6. 上述真实运行记录出现前，上线状态继续保持「部分启用」，不得写「已上线」。
7. 测试产物（3 个新模拟任务 + 2 个新结果文件 + v13–v23 状态轨迹）建议在合并前保留作为证据，合并后由所有者决定是否清理；本轮未删除任何文件。

## 4. 总体结论

本轮把「残留 claim 永久卡死」和「失败记录并发丢失」两个阻断闭环的问题修掉，并在测试分支用真实 API 跑通了恢复、接管、并发冲突、重复领取四类路径；但 v2.1 仍**未部署**、真实 Actions 链路仍**未验证**。因此方案 A 仍为**部分启用**，等待审核与上线批准。
