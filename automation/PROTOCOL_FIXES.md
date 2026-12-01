# 消费者指令 / 任务队列协议不一致清单与修复

- 生成时间：2026-11-30 08:55 UTC（测试分支时间基准；实际提交时间以 GitHub 为准）
- 范围：PR #6 测试分支 `automation/plan-a-poll`，**未改 main、未合并、未启用新的生产自动化**
- 历史审计：`automation/CONSUMER_AUDIT.md`（其中结论仍然有效，本文件记录其后的修复）

## 1. 发现的不一致与修复结果

| # | 不一致 | 风险 | 修复 | 验证 |
|---|---|---|---|---|
| F1 | v1 指令步骤 5 要求「从 `queue.json` 的 `items` 中移除该项」 | 覆盖生产者新入队任务与其他消费者的 claim，破坏 `preserve_claims()` 的并发不变量 | v2 指令 I1：消费者**永不**写 `items`/`blocked`/`policy`，只改自己的 `claims` 并递增 `version` | 本地 33/33（含 9 项真实线程并发）；E2E A8 显示生产者重扫后 claim 完整保留、items 清空；A13 清 claim 后 items 未被重写 |
| F2 | v1 指令未对 `queue.json` / `processed.json` 的写入做 blob sha CAS | 旧快照写回会静默覆盖并发写入 | v2 四个写入点全部带读到的 sha；409 即放弃、同轮不重试 | A3 成功；A4 持过期队列 sha 写 claim → **真实 409**；A11 成功；A12 过期台账 sha → **真实 409** |
| F3 | v1 指令没有 `claims` 领取记录 | 状态改为「进行中」之前存在重复领取窗口 | v2 先写 claim（队列 sha CAS），回读确认后才改任务状态；`claim_task()` 保证同一 `(path, blob_sha)` 只一个领取者 | A4 第二个消费者持过期快照抢同一任务被 409；回读确认 v6 只有 1 条 claim |
| F4 | v1 指令硬编码只读 `main`，但该分支没有 `queue.json`；引用的 `CONFIG.md` 也不在 main | 每轮必然零写入跳过；端到端消费永不发生 | v2 抽出 `TARGET_BRANCH` 参数，默认 `main`；测试时由人改为 `automation/plan-a-poll` | 结构性阻塞**仍未解除**：PR 未合并、自动化仍跑 v1 且仍只读 main。此项只完成代码准备，未部署 |
| F5 | **失败状态根本无法持久化**：`run()` 失败退出 1，GitHub Actions 默认跳过后续步骤；提交步骤又被 `changed == 'true'` 限制，而失败时输出为 `false` | `errors.md` 与 `health.json` 的写入随 runner 销毁；3 次熔断在生产中永远不会达成 | workflow 新增 `if: failure()` 的 `Persist failure state` 步骤，只提交 `automation/state/`；使用 `--ignore-removal` 避免把缺失的 baseline 提交成删除 | `breaker_harness.py` 在真实 git + bare origin 中回放 workflow 原步骤：旧行为→重克隆后无错误记录；新行为→3 轮后 `consecutive_failures=3`、`paused=true`、`paused_at` 与 3 行 errors 均持久化；熔断后零提交；`--reset-failures` 结果亦持久化 |
| F6 | `baseline.json` / `processed.json` 缺失时脚本用空默认值，历史任务保护与去重保护同时失效 | 误执行历史任务、重复执行已处理任务 | `run()` 以 `REQUIRED_STATE` 拒绝扫描：exit 1 + 写 errors.md + 累计失败 | 新增 2 项测试（缺失 baseline / 缺失 ledger 均 exit 1 且队列零写入）；workflow 失败步骤保证这类失败也能落盘 |
| F7 | 熔断后只能手工改 `health.json` 恢复，无审计痕迹 | 恢复操作不可追溯，容易误清零 | `reset_failures()` / `--reset-failures`，写 `reset_at` / `reset_reason` | 新增测试证明 pause→reset→下一次正常扫描；E2E B13 在真实分支持久化 |
| F8 | v1 没有「自己的残留 claim」处理，异常退出会永久占用任务 | 单实例崩溃后任务再也不入队 | v2：只清自己的 claim；自己是 worker 且 claim 已存在则复用续跑；90 分钟旧 claim 由人工/同 worker 处理；他人 claim 绝不接管 | `complete_task()` 离线并发测试；E2E A4/B9 claim 清理后 `claims=[]` |
| F9 | 台账仅按 `(path, blob_sha)` 去重 | 人工把任务改回待办但改动了字节时，会被当作新版本重新执行 | 明确保留该语义：字节完全一致 → `already_processed`（A15 验证）；字节变化视为有意的重做，需人工确认 | A15 本地核验；不构成未声明的重复执行 |

## 2. 唯一一处 workflow 变更的说明

`.github/workflows/ai-team-poll.yml` 在本轮被修改了一次（PR 分支内），目的**只是**让失败状态能持久化，并明确禁止在失败路径提交文件删除：

- 新增 `if: failure()` 的 `Persist failure state` 步骤；
- `git add --ignore-removal automation/state`；
- push 失败时 `git pull --rebase --autostash` 后重试一次。

该变更扩大了写队列范围的触发条件（仅限作业失败时提交 `automation/state/`），属于**需要所有者在最终上线审核时单独复核**的安全相关改动。自动化自身仍被 v2 指令 I10 禁止修改 workflow。

## 3. 当前状态

- 代码层：修复已提交到 PR #6 测试分支。
- 部署层：**未部署**。自动化 `fe517472-e9de-4251-88a1-44a29359143f` 仍是 v1 prompt、仍 ACTIVE、仍只读 main；本轮未创建、未启用任何新自动化。
- 结论：协议不一致在代码与指令文本层已修复并在测试分支验证；上线前仍需完成「切换 v2 prompt + 目标分支/合并」这一人工决策。
