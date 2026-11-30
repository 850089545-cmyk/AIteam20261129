# 方案 A 端到端联调测试报告（PR #6 测试分支）

- 执行时间：2026-11-30 06:20–06:28 UTC（北京时间 14:20–14:28）
- 分支：`automation/plan-a-poll`（PR #6 测试分支）；`main` 全程未改动
- 授权范围：仓库所有者本轮指令 —— 仅用无实际业务影响的模拟任务，在 PR 测试分支联调；不改 `main`、不合并 PR、不调用付费 API、不删除文件、不执行真实业务任务
- **测试结论：协议层端到端联调 11 步全部通过，2 次真实 GitHub API 409 生效，未发现任务丢失、重复执行或数据覆盖。**
- **但必须明确：这是 WorkBuddy 按 claims 协议用真实 GitHub API 手工执行的协议层联调，不是「每小时自动化真实驱动」。自动化 prompt 仍未实现 claims 协议，该项仍为未验证。**

## 1. 每小时自动化是否实际运行

| 项 | 事实 | 证据 |
|---|---|---|
| 配置 | `fe517472-e9de-4251-88a1-44a29359143f`，`ACTIVE`，`FREQ=HOURLY;INTERVAL=1`，连接器 `github` | 平台 `automation view` |
| 首次运行 | **2026-11-30 04:39 UTC（北京 12:39）确实发生一次** | 自动化运行工作目录 `memory.md`，写入时间 12:41:30 |
| 该次结论 | **跳过、零写入**：`main` 上不存在 `automation/state/queue.json` | 该 `memory.md` 第 3–4 行 |
| 05:39 UTC 一轮 | 按 HOURLY 规则应当被调度，但运行目录**无新增痕迹**，平台不返回结构化运行历史 | 工作目录仅 1 个文件，mtime 仍为 12:41:30 |

诚实说明：prompt 明确要求「零写入时不创建任何文件、不发评论」，因此后续轮次**按设计不产生痕迹**。能确认的是「有 1 次真实运行记录且为零写入跳过」，**无法独立证实 05:39 那轮是否真的触发**。无论哪种情况，自动化**从未执行过任何消费动作**。

## 2. 任务队列能否正常读取

| 位置 | 结果 |
|---|---|
| `main` 的 `automation/state/queue.json` | **不存在**（Contents API 明确返回 path does not exist）。自动化硬编码只读 `main`，因此每轮必然跳过 |
| PR 测试分支的 `automation/state/queue.json` | **可读**，初始 `version: 0`、`items: []`、`blocked: []`、无 `claims` 字段，blob sha `7c9a4804` |
| 联调期间 | 从 v0 连续写到 v4，每次均带 blob sha 条件写入成功；11 步返回 sha 与本地预算 **11/11 逐字一致** |

## 3. 自动化是否支持最新 claims 领取协议

**不支持。** 当前 prompt 仍是方案 A 初始版本，逐项核对（详见 `automation/CONSUMER_AUDIT.md`）：完整实现 2 项、部分 2 项、**完全缺失 2 项**（SHA 条件写入领取记录、生产者/消费者并发不覆盖），且步骤 5「从 `queue.json` 的 items 中移除该项」与生产者 `preserve_claims()` **直接冲突**。

因此本轮联调的领取、清理、合并动作由 WorkBuddy 按 `scripts/ai_team_poll.py` 的真实纯函数（`claim_task` / `set_status` / `complete_task` / `preserve_claims`）生成内容，再用 GitHub API 带 sha 写入，**验证的是协议本身在真实 API 上成立**，不是验证自动化 prompt 的行为。

## 4. 端到端联调逐步记录（9 个真实提交 + 2 次真实 409）

模拟任务 `tasks/zz-selftest-e2e.md`（负责人 WorkBuddy、状态 待办、不在基线、无敏感词），原始 blob sha `1ba104f5…`。任务正文不含真实业务动作，唯一执行产物是一份固定文本的结果记录。

| 步 | 操作 | commit | 写入后 blob sha | 结果 |
|---|---|---|---|---|
| 1 | 新建模拟任务 | `77ee469` | `1ba104f5` | 入队条件成立 |
| 2 | 生产者入队 v0→v1（`poll.run()` 真实产物） | `8904642` | `b6c1901e` | `items=1` |
| 3 | 消费者领取 v1→v2（队列 sha CAS） | `159be8d` | `fc3b8449` | `claims=1` |
| 4 | 第二消费者持**过期**队列 sha 抢同一任务 | 无 | — | **409**：`SHA mismatch ... is stale`，零写入 |
| 5 | 状态改「进行中」（任务文件 sha CAS） | `d49a81b` | `b75090c3` | 成功 |
| 6 | 持**过期**任务 sha 改状态 | 无 | — | **409**，任务文件字节不变 |
| 7 | 生产者重扫 v2→v3（`preserve_claims`） | `e3ae80e` | `d50c2d2e` | `items=[]` 但 **claim 完整保留** |
| 8 | 结果回传（只新增 `results/zz-selftest-e2e-20261130T061200Z.md`） | `30c1109` | `08dd96b1` | 成功 |
| 9 | 状态置「待审核」，绝不标「已完成」 | `3095c47` | `2be27b14` | 成功 |
| 10 | 台账追加 `(path, 执行前 blob_sha)` | `f12b7d3` | `ae8feab9` | `version 1→2`，1 条记录 |
| 11 | 只清理自己的 claim v3→v4 | `0afd76b` | `2e9c5cca` | `claims=[]` |

两步 409 的原文证据：

- 队列：`SHA mismatch: provided SHA b6c1901e… is stale. Current file SHA is fc3b8449…`
- 任务：`SHA mismatch: provided SHA 1ba104f5… is stale. Current file SHA is b75090c3…`

这补上了此前报告第 5 节一直标注「未实测」的 **GitHub API 层 `create_or_update_file` 带 sha 的 409 行为**：本轮为**真实实测通过**。

## 5. 任务丢失 / 重复执行 / 数据覆盖检查

| 检查项 | 方法与结果 |
|---|---|
| 无文件删除 | 对比 `main` 与 PR 分支的完整 git tree：`main` 15 个 blob 在 PR 分支**全部存在**，缺失列表为空 |
| 真实任务未被改动 | 3 个真实任务 sha 与 `main` **完全一致**：`798f20a8` / `bf63ed70` / `68265646` |
| 结果文件 | 仅新增 1 个，无覆盖 |
| 队列版本单调 | `0→1→2→3→4`，无跳跃、无回退、无丢失更新 |
| 领取记录 | 最终 `claims=[]` 无残留；他人不能清除（`complete_task` 对非本人返回 `None`） |
| 重复领取 | 同一 `(path, blob_sha)` 第二次领取被拒；过期 blob sha 领取被拒 |
| 过期写入覆盖 | 2 次真实 409 阻止；回读确认队列仍是 v2 且只有 1 条 claim、任务文件仍是「进行中」 |
| 生产者覆盖消费者 | 步骤 7 重扫后 claim 完整保留，`items` 正确清空 |
| **收敛后防重复** | 用**从 GitHub 拉回的真实最终状态**重建本地镜像再跑 `poll.run()`：`changed=false`、队列文件**字节完全一致**、version 仍为 4、不会产生新提交 |
| **台账防重复** | 把模拟任务内容恢复成原始「待办」字节后重新 `scan()`：命中 `already_processed`、**不入队** |
| `main` 与合并状态 | `main` 最新提交仍 `f119c49`（02:39:40Z）；PR #6 `open` / `merged=false` / `mergeable_state=clean` |

**结论：未发现任务丢失、重复执行或数据覆盖。**

## 6. CI 运行证据

本轮 9 个提交触发 **17 次** Actions 运行（push + pull_request；`30c1109` 仅 1 次 pull_request，为 GitHub 对连续推送的合并）：全部 `conclusion=success`。逐作业核对 **17/17** 均为 `verify=success`、`queue=skipped`（首次查询有 2 次网络超时，重试后补齐，无遗漏）。

`queue` 作业继续 skipped 符合设计（事件非 `schedule`），因此 **schedule 自动触发与 queue 作业自动写队列仍未验证**。

## 7. 授权边界（本轮一律未越界）

- 本轮**未触发额外授权**：所有写入都在用户明确给定的「PR 测试分支 + 无业务影响模拟任务」范围内。
- **未改 `main`、未合并 PR、未改 `.github/workflows/`、未改自动化 prompt 或任何配置、未删除任何文件、未调用付费 API、未使用或写入密钥/令牌、未访问外部系统、未执行真实业务任务。**
- 需要额外授权才能做、本轮**主动停止未做**的两件事（按用户「如果需要额外授权，先向我确认」）：
  1. 更新自动化 `fe517472-…` 的 prompt，补齐 claims 领取 / 清理与队列 sha CAS 六步；
  2. 让该自动化读取 PR 分支（或合并 PR），否则它硬编码只读 `main`，在「暂不合并」前提下每轮必然跳过。

## 8. 仍未验证项（不得标记为通过）

| 项 | 状态 |
|---|---|
| 每小时自动化按 claims 协议**真实驱动**端到端 | **未验证**，prompt 未实现且只读 main，需额外授权 |
| 自动化 05:39 UTC 及之后轮次是否真实触发 | **无法独立证实**，零写入设计不产生痕迹 |
| `schedule` 每 10 分钟定时触发 | 未验证（只在默认分支生效，PR 未合并） |
| `queue` 作业写队列 + 自动提交 | 未验证（所有运行均 skipped） |
| 真实业务任务的执行链路 | 本轮按安全要求**刻意不测**，仅用模拟任务 |
| 总体 | **部分启用**；本轮新增的已验证项是「真实 GitHub API 409」与「协议层端到端」，不改变总体结论 |

完整本地证据：`scripts/ai_team_poll_test.py` 30/30 通过（本轮未改脚本、未增加测试数量）；驱动与核验脚本仅存于本地工作区，未提交仓库。
