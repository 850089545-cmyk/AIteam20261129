# 现有每小时自动化 vs v2.1 协议一致性核对

- 核对时间：2026-12-01（UTC+8）
- 自动化：`fe517472-e9de-4251-88a1-44a29359143f`，`AI 团队方案 A｜每小时消费任务队列`，状态 ACTIVE，`FREQ=HOURLY;INTERVAL=1`
- 对比对象：
  - A = 自动化 `fe517472` 当前部署的 prompt 正文（经 `automation_update view` 读取）
  - B = `automation/AUTOMATION_PROMPT.md` v2.1（本轮修复后，未部署）
  - C = `scripts/ai_team_poll.py`（生产者，PR #6 分支）

## 结论

**不一致，且差异会影响安全闭环。** A 是 v2（不是上一轮报告里推断的 v1——该推断已过时：owner 于 2026-12-01 授权更新过 A，但更新目标仍是 v2）。A 缺少 v2.1 的租约/恢复/幂等三项核心机制，因此：

1. 中断后残留 claim 会被 A 在候选筛选阶段**永久跳过**，任务再也不会执行；
2. 中断发生在「结果已写、claim 未清」时，A 会用新的 UTC 文件名再写一份结果，产生**重复执行**；
3. A 的摘要模板不含 I11/I12 自检，无法发现上述两类问题。

A 与 B 一致的部分：REPO、TARGET_BRANCH=main、WORKER_ID、MAX_TASKS=1、三类 blob sha CAS、待审核终态、硬边界、失败必须经 API 持久落库、409 同轮不重试、main 上队列缺失时零写入跳过。

## 逐项差异

| # | 项 | A（已部署 v2） | B（v2.1，未部署） | 影响 |
|---|---|---|---|---|
| 1 | 版本声明 | v2，无 TTL 参数 | v2.1，`CLAIM_TTL_SECONDS=7200` | 无租约概念，claim 是永久锁 |
| 2 | 不变式 I1 | 只允许追加/删除**自己**的 claim | 增加**续租自己过期 claim**、**接管他人过期 claim** | A 无法恢复 |
| 3 | 不变式 I11/I12 | 不存在 | 租约审计 + 执行前幂等门禁 | 无自检、无防重复 |
| 4 | §2 预检第 4 步 | `Q_ITEMS` 空即结束，零写入 | 空队列时仍检查自己的残留 claim 并只清理不执行 | 残留 claim 永远不清理 |
| 5 | §3 候选筛选第 1 项 | **所有** claim 一律 `skip: already_claimed` | `classify_claim`：none/own_fresh/own_stale/other_fresh/other_stale 分别处理 | **核心缺陷**：own_stale 被跳过，恢复路径不可达 |
| 6 | §3 状态筛选 | 仅 `待办`/`待执行` | 增加 `进行中`（仅恢复场景） | 中断在「进行中」的任务被跳过 |
| 7 | §4 领取 | 仅「新增」与「复用」；复用无新鲜度判断、无续租、无接管 | 续租 `renew_claim`（version+1、`renewed_at`）、接管 `takeover_claim`（`taken_over_from`/`taken_over_at`） | 无法安全恢复；他人 worker 失效后任务永久卡住 |
| 8 | §4.1 幂等门禁 | 不存在 | 5 道门禁：processed 已执行 / 结果文件已存在 / 终态 / 内容已变 / resume_in_progress | 可能重复执行 |
| 9 | §6 结果命名 | `results/<stem>-<UTC>.md`（时间戳） | `results/<stem>-<sha12>.md`（确定性）+ 正文 `task=`/`blob_sha=` 标记 | 重跑会生成第二个结果文件 |
| 10 | §7 结果幂等 | 仅判断「同名文件已存在」 | 确定性命名天然幂等 + 4.1 第 2 项扫描已有结果 | 时间戳不同 → 幂等判断失效 |
| 11 | §9 失败清理 | 409 → 「下一轮复用规则会接管」 | 409 → 「下一轮 4.1 幂等门禁接管」 | A 的断言为假（见第 5 项） |
| 12 | §11 摘要 | 无 `幂等门禁` 行，自检 I1..I10 | 增加 `幂等门禁` 行，自检 I1..I12 | 可观测性不足 |

## 与生产者脚本 C 的一致性

- C 新增的 `classify_claim` / `renew_claim` / `takeover_claim` / `already_executed` / `find_prior_result` / `CLAIM_TTL_SECONDS` 与 B 完全对齐，45/45 离线测试通过（含 8 项 ClaimRecovery）。
- C 的生产者 `preserve_claims` 仍是「合并而非覆盖」，与 B 的 I1 一致：续租/接管只由消费者写，生产者只搬运 claims。
- **A 与 C 不一致**：A 复用的「直接跳过 claim」与 C 的 `preserve_claims` 组合后，claimed 任务从 items 移除、又被候选筛选跳过，形成死锁。

## 建议（需所有者批准，本轮未执行）

1. PR #6 合并后，把 A 的 prompt 正文整体替换为 B（v2.1），并确认 `TARGET_BRANCH` 仍为 `main`。
2. 部署后首轮应观察到：main 上队列文件仍不存在 → 零写入跳过（预期），不要误判为故障。
3. 替换后需重新跑一次「残留 claim 恢复」真实链路（测试分支已验证 v2.1 语义），并确认摘要中出现 `幂等门禁` 字段与 I11/I12 自检。
4. 在 v2.1 真正部署并产生真实运行记录前，上线状态仍应标注为「部分启用」。
