# 消费者自动化 claims 协议对齐审计

- 审计时间：2026-11-30 05:24 UTC（北京时间 13:24）
- 审计对象：WorkBuddy 自动化 fe517472-e9de-4251-88a1-44a29359143f，ACTIVE，FREQ=HOURLY;INTERVAL=1
- 审计结论：现有自动化指令未实现 claims 协议，不得声称已验证。
- 性质：只读核查；未改自动化指令、未创建测试任务、未合并 PR、未改 main、未改 workflows、未删除文件、未建令牌或密钥。
- 本文件不追溯改写 DEPLOYMENT_REPORT.md 第 1-9 节；第 5 节列出历史状态更正。

> **后续修订（2026-11-30 08:55 UTC）**：本审计结论描述的是 v1 指令，**当时**的结论仍然有效。本轮已产出 v2 指令 `automation/AUTOMATION_PROMPT.md` 并在 PR 测试分支完成协议验证，但 v2 **未部署**，现有自动化仍执行 v1、仍只读 main。修复清单见 `automation/PROTOCOL_FIXES.md`，验证报告见 `automation/PROMPT_V2_TEST_REPORT.md`。请勿把本审计中的「缺失」解读为当前仓库代码缺失。

## 1. 真实运行记录（已核实，非推测）

| 项 | 事实 | 证据 |
|---|---|---|
| 首次运行 | 2026-11-30 04:39 UTC（北京时间 12:39）确实发生一次 | 自动化运行工作目录下 .workbuddy/memory/automations/fe517472-.../memory.md，写入时间 12:41:30 |
| 运行结论 | 跳过、零写入：main 上不存在 automation/state/queue.json | 该 memory.md 第 3-4 行，自动化自己的结论 |
| 自动化自查 | main 的 automation/ 仅有 dispatcher-plan.md；CONFIG.md 与 state/ 全不存在，仅在未合并的 PR #6 分支 | 该 memory.md 第 5-6 行 |
| GitHub 旁证 | main 最新提交仍是 f119c49（02:39:40Z），之后无新提交；results/ 不存在；tasks/002-grok-research-test.md 的 blob sha 仍为 798f20a8、状态仍「待 Grok 执行」 | Contents API / Commits API 只读回读 |
| 写入量 | 0：未创建文件、未发评论、未改任务状态、未改 workflow | 该 memory.md 第 7 行 + GitHub 零新增提交 |

结论：自动化确实被调度过一次，但走的是跳过分支，第 2 节的 6 项操作没有任何一项被真实执行过。有运行记录不等于验证通过。

## 2. 当前执行指令 6 项逐项核对

| # | 要求 | 当前 prompt 现状 | 判定 |
|---|---|---|---|
| 1 | 读取 main 最新队列及文件 SHA | 步骤 1 读 queue/processed/baseline/health 内容；步骤 3 取任务文件 blob sha。未读 queue.json 自身 sha、未读 processed.json sha，指令中完全没有 claims 字段概念 | 部分 |
| 2 | 通过 GitHub API 的 SHA 条件写入领取记录，冲突时停止、不重复执行 | 完全缺失。唯一的 CAS 是「任务文件 sha 改状态为进行中」，不是领取记录写入；没有 claims 写入步骤、没有队列 sha 条件写、没有重复领取拒绝 | 缺失 |
| 3 | 将任务状态更新为「进行中」 | 步骤 3 明确有：get_file_contents 取 sha，create_or_update_file 带 sha 改状态，409 即放弃不重试 | 已含（旧协议语义） |
| 4 | 执行后新增结果文件，将状态置「待审核」 | 步骤 4 results/ 只新增不覆盖；步骤 5 改「待审核」、绝不标「已完成」 | 已含 |
| 5 | 更新已处理台账并安全清理自己的领取记录 | 步骤 5 有追加 processed.json 与「从 queue.json 的 items 中移除该项」；但没有清理 claims（无此概念）、没有对台账/队列做 sha 条件写入，且「移除该项」是直接改队列 | 部分，且与新协议冲突 |
| 6 | 生产者和消费者并发写入时，不覆盖彼此的数据 | 完全缺失：无 preserve_claims 合并、无队列 sha CAS、无 --expect-revision、无 claims 去重；步骤 5 直接重写 queue.json 的 items | 缺失，且与协议冲突 |

汇总：完整实现 2 项（3、4），部分实现 2 项（1、5），完全缺失 2 项（2、6）。该 prompt 是方案 A 初始版本，未随 PR #6 的 claims 协议同步更新：上一轮只修改了 scripts/ai_team_poll.py 与离线测试，没有同步 WorkBuddy 自动化指令。

关键冲突：步骤 5「从 queue.json 的 items 中移除该项」与生产者 preserve_claims() 直接冲突。新协议下已领取任务由生产者在合并时移出 items 并记 claimed_in_progress，消费者只应清除自己的 claim；消费者直接改 items 会覆盖生产者刚扫描出的新任务，也会抹掉其他消费者的 claims。这不是少写一步，而是现有行为会破坏上一轮刚建立的并发不变量。

## 3. 额外发现的不一致

- 指令引用的 automation/CONFIG.md 在 main 上不存在（只在 PR 分支），运行时读不到，等于引用了一份不可达配置。
- PR 分支的 automation/state/queue.json 当前仍是 version 0 / items [] / blocked []，没有 claims 字段。脚本 active_claims() 用 .get 兼容，功能不报错，但状态文件尚未按新协议初始化。
- 平台 automation list/view 只返回配置与状态，不返回结构化运行历史；本次运行记录来自自动化自己写入的 memory.md 与 GitHub 侧零写入旁证，二者交叉印证。
- GitHub API 层 create_or_update_file 带 sha 的真实 409 行为仍未实测；离线测试只是同语义仿真。

## 4. 测试结论（严格区分已验证与未验证）

| 验证项 | 结论 |
|---|---|
| 自动化是否按 claims 协议运行 | 否，指令未实现，明确报告缺口 |
| 6 项操作是否有真实执行证据 | 无。唯一一次真实运行为零写入跳过 |
| 上一轮 30/30 离线测试 | 只验证脚本纯函数与线程竞态，不能证明自动化 prompt 的行为；测试通过不等于消费者按协议运行 |
| GitHub API 层真实 409 并发写入 | 未实测 |
| schedule 定时触发 / queue 作业写队列 / 端到端任务执行 | 均未验证 |
| 总体 | 部分启用，新增阻塞项：消费者指令与目标协议脱节 |

## 5. 对 DEPLOYMENT_REPORT.md 的状态更正（原文保留，不追溯改写）

- 报告开头「自动化首轮执行尚未发生」更正为：04:39 UTC 已真实运行一次，结论「跳过、零写入」。
- 报告第 5 节「WorkBuddy 每小时自动化实际执行 = 未验证」更正为「有 1 次真实运行记录，但为零写入跳过；完整消费流程未验证」。
- PR #6 描述中「尚无首次运行记录」同步在 PR body 更新。
- 以上更正均不改变「不得标记为已验证」的结论。

## 6. 结构性障碍（影响后续验证方案）

自动化硬编码「只处理 main 分支上已存在的 queue.json」，而 queue.json 只存在于未合并分支 automation/plan-a-poll。在用户要求「暂时不要合并」的前提下，每轮运行都必然跳过，端到端验证在当前状态下不可能发生。要用「无实际业务影响的测试任务」验证完整流程，必须先商定隔离方式（例如临时把验证范围指向 PR 分支并手动触发一次，或先合并 PR 再验证），任何方案都涉及配置变更或新增任务，须先经仓库所有者确认。

## 7. 待确认后方可执行（本轮一律未做）

1. 更新自动化 fe517472-... 的 prompt，补齐 6 步：队列与文件 SHA 读取、claims 领取记录（队列 sha CAS，冲突即停）、状态改「进行中」、结果新增 + 置「待审核」、台账更新 + 只清自己的 claim、并发不覆盖；保留全部既有安全边界。
2. 创建「无实际业务影响」的测试任务做端到端验证：用户要求优先采用，但明确规定新增测试任务或额外授权须先确认。
3. 商定与「PR 暂不合并」兼容的隔离验证方式（见第 6 节）。
4. 合并 PR #6：本轮明确不合并。
