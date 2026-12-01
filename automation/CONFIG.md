# 方案 A 配置说明（AI 团队双层定时调度）

授权依据：Issue #5（2026-11-30，仓库所有者批准）。本文件只描述配置，不代替验证记录；实际部署与测试结果见 `automation/DEPLOYMENT_REPORT.md` 及后续测试报告。

> **v2.2 同步（2026-12-01）**：本轮修正了 §2、§4、§4.1、§5、§8 中与消费者指令 v2.2 不一致的表述（状态口径、30 分钟阻塞规则、结果文件命名、实现状态）。权威口径以 `automation/AUTOMATION_PROMPT.md` v2.2 为准；差异清单见 `automation/AUTOMATION_CONSISTENCY.md` 第 5.3 节。

## 1. 双层节拍

| 层 | 频率 | 位置 | 职责 |
|---|---|---|---|
| 检查层 | 每 10 分钟 | GitHub Actions `ai-team-poll.yml`，cron `3,13,23,33,43,53 * * * *`（UTC，避开整点） | 只读扫描 `tasks/`，把符合条件的任务写入 `automation/state/queue.json`；**从不执行任务** |
| 执行层 | 每小时 | WorkBuddy 自身自动化（`FREQ=HOURLY;INTERVAL=1`） | 消费队列，真正执行任务，把结果写入 `results/` 并更新状态 |

GitHub 官方限制（已核实）：scheduled workflow 最短间隔 5 分钟；只在默认分支运行；高负载时可能延迟甚至丢弃排队作业；公开仓库 60 天无活动会自动禁用。因此 10 分钟是计划节拍，不是硬实时保证。cron 为 UTC 时间。

## 2. 执行范围（生产者入队条件，全部满足）

1. 路径为 `tasks/*.md`，且文件名不是 `README.md`
2. 字段 `负责人` **严格等于** `WorkBuddy`；只解析 `负责人` / `Owner` / `Assignee`，**不解析** `执行者` / `文件整理与提交`（避免把 Grok 的任务误判成 WorkBuddy 的）
3. 字段 `状态` **严格属于** `待办` / `待执行`；`待 Grok 执行`、`进行中`、`待审核`、`已完成` 一律**不入队**。
   - 注：`进行中` 只在**消费者中断恢复**场景中作为候选状态（v2.2 §3 第 4 项），由 §4.1 幂等门禁接管；它永远不是生产者的入队条件。
4. 不在启用基线中（或已显式 opt-in），且 `(path, blob_sha)` 不在已处理台账中

分配给 `Grok` / `DeepSeek` / `Muse` 的任务永不入队（白名单机制，不是黑名单）。

## 3. 历史任务与新增任务

- `automation/state/baseline.json`：启用瞬间从 GitHub Contents API 只读采集的 `tasks/` 快照，记录每个文件的 `path` 与 `blob_sha`。基线内文件永久视为历史任务，**默认永不自动执行**，即使内容被编辑也一样。
- 新增任务 = 基线中不存在的文件，且通过第 2 节四项筛选。
- 确需重跑历史任务时，必须由人显式把状态改成 `待办`/`待执行`，**并**在文件中加入一行 `自动执行: 允许`。两个条件缺一不可。
- `automation/state/processed.json`：记录每次成功执行的 `(path, blob_sha)`。相同组合直接跳过，这是防重复的第二道闸。
- `scripts/ai_team_poll.py` 用 git blob SHA-1 算法本地计算文件指纹，与 GitHub Contents API 的 `sha` 同一算法，因此无需联网即可完成基线/台账比对。

## 4. 重复任务防护与并发锁

- 执行前：WorkBuddy 消费端先用 `get_file_contents` 取当前 blob `sha`，再用 `create_or_update_file` 带该 `sha` 把状态改为 `进行中`。SHA 不匹配（HTTP 409）说明已有实例在处理，**立即放弃本轮，不重试**。
- `claim(expect_sha, current_sha)` 是该 CAS 的判定函数，离线模拟测试覆盖。
- 队列写入用 `version` 做 CAS：`--expect-revision` 与当前版本不符即放弃本轮。
- 队列内容未变化时不写文件、不产生提交（幂等）。
- `detected_at` 表示任务**首次被发现**的时间，不是每次扫描的时间：对同一 `(path, blob_sha)`，扫描脚本沿用队列里的旧值；只有任务内容变化（blob sha 改变）或新任务才取新时间戳。这样重复扫描时 payload 完全不变，`changed=false`、队列 `version` 不增、Actions 的提交步骤被 `if: steps.poll.outputs.changed == 'true'` 跳过。
- Actions 侧 `concurrency: ai-team-poll` 且 `cancel-in-progress: false`，避免两个检查实例互相打断。
- **claim 是租约而非永久锁**：`CLAIM_TTL_SECONDS = 7200`（两个每小时周期）。未过期为活租约，任何人都不得抢占；过期后可由本 worker 续租（`renewed_at`）或被他人接管（`taken_over_from` / `taken_over_at`）。
  - 旧表述「『进行中』超过 30 分钟标为 `阻塞-需人工介入`」已删除：它既与 7200 秒租约冲突，又会让执行体写入协议未定义的状态。
  - `CLOCK_SKEW_TOLERANCE_SECONDS = 300`：缺失、格式错误、或超出容差的**未来时间戳**一律视为无效租约（stale），避免 UTC+8 墙上时间加 `Z` 后缀把任务永久锁死。所有时间戳必须用 `datetime.now(timezone.utc)` 生成。

### 4.1 生产者 / 消费者并发协议（2026-11-30 04:53 UTC 补充，2026-12-01 v2.2 修订）

`queue.json` 是生产者（Actions 检查层）与消费者（WorkBuddy 执行层）共享的唯一状态，四个写入点必须互不覆盖：

| 写入方 | 写入对象 | CAS 依据 | 冲突时 |
|---|---|---|---|
| 生产者 | `queue.json` 的 `items` / `blocked` / `version` | 队列 blob sha + `--expect-revision` | 放弃本轮，下一轮重读，不重试 |
| 消费者领取 / 续租 / 接管 | `queue.json` 的 `claims` / `version` | 队列 blob sha（HTTP 409） | 放弃本轮，下一轮重读，不重试 |
| 消费者状态变更 | `tasks/*.md` 的状态字段 | 任务文件 blob sha（HTTP 409） | 放弃，不覆盖已变更的状态 |
| 消费者完成 | `processed.json` 的 `items` | 台账文件 blob sha | 放弃，下一轮补写 |

- `claims` 是队列的一等字段，记录 `(path, blob_sha, worker, claimed_at)`；同一 `(path, blob_sha)` 只能有一个领取者（I3），每次成功写入 `version` 恰好 +1。
- 生产者每轮用 `preserve_claims()` **合并**而非覆盖 `claims`：已领取任务从 `items`/`blocked` 移出并记为 `claimed_in_progress`。
- 消费者用 `set_status()` 生成新文本，再以读到的 blob sha 做 CAS 写入；`complete_task()` 只允许领取者本人清除自己的 claim；**绝不改写 `items` / `blocked` / `policy`（I1）**。
- 所有冲突方**单次不重试**，由下一个调度周期用新快照重做。
- 离线并发测试用真实线程 + 文件级 blob sha CAS 模拟 GitHub 409；结果见 `DEPLOYMENT_REPORT.md` 第 9 节、`CLOSURE_TEST_REPORT.md` 第 1 节与 `V22_TEST_REPORT.md`。

### 4.2 恢复候选与幂等门禁（v2.2 新增）

- **问题**：生产者 `preserve_claims()` 把 claimed 任务移出 `items` 后，中断恢复时队列是 `items=[] + 一条残留 claim`。只遍历 `Q_ITEMS` 的候选筛选（v1/v2/v2.1）会直接判「队列为空，跳过」，**恢复路径不可达**。
- **规则**：消费者候选集必须是 `Q_ITEMS ∪ recovery_candidates(Q_CLAIMS, WORKER_ID)`（I13）。`recovery_candidates()` 返回 `own_fresh` / `own_stale` / `other_stale` 三类，**绝不返回他人的活租约 `other_fresh`**，并按 `(path, blob_sha)` 去重。
- 从 claim 派生的候选，其 `blob_sha` 取自 claim 本身（任务文件此时可能已改状态、sha 不同）；执行前必须过 §4.1 五道幂等门禁：台账已 executed / 结果文件已存在 / 任务已终态 / 内容已变 / 恢复「进行中」。任一命中都**不执行任务正文**，只做收尾。
- 结果文件采用确定性命名（见 §5），保证中断在「结果已写、claim 未清」时不会生成第二个结果。

**实现状态（2026-12-01 v2.2 更新，如实标注）**：

- `automation/AUTOMATION_PROMPT.md` 已修订为 **v2.2**（领取/续租/接管 CAS、恢复候选 I13、时钟容差、状态 CAS、结果回传、台账 CAS、claim 清理、执行前幂等门禁、I1..I13 自检）。
- `scripts/claim_lease_v22.py` 是 v2.2 的**可执行参考实现**；`scripts/ai_team_recovery_test.py` 有 24 项回归。`scripts/ai_team_poll.py` 仍是 v2.1 参考实现，其 `claim_is_stale()` 仍有未来时间戳缺陷、且没有 `recovery_candidates()`；它是**生产者脚本**，`run()` 不调用这些函数，故不影响当前生产者行为，但合并前需同步（需所有者批准）。
- **WorkBuddy 每小时自动化 `fe517472-…` 当前执行 v2，v2.2 未部署**。切换属于「修改现有自动化指令」，需所有者明确授权。本轮未创建、未修改、未启用任何自动化。
- 新测试套件**尚未接入 CI**（`verify` 作业只跑 `scripts/ai_team_poll_test.py`）；挂入需修改 `.github/workflows/`，受 §7 硬边界限制，列为待批准项。
- 在切换指令并处理分支问题前，不得据此认定生产消费者已按本协议运行。

## 5. 状态机与结果落盘

`待办 / 待执行` → `进行中` → `待审核` →（人工验收）→ `已完成`

- 结果写入 `results/<任务文件名去扩展名>-<任务执行前 blob_sha 前 12 位>.md`（**确定性命名**），**只新增不覆盖**，正文必须含独立两行 `task=<path>` 与 `blob_sha=<blob_sha>`，供幂等门禁定位；附证据链接与 commit 链接。
  - 旧表述 `results/<任务ID>-<UTC时间戳>.md` 已废弃：时间戳命名会让中断重跑生成第二个结果文件，破坏防重复。
- 自动化的终点是 `待审核`，**不直接标 `已完成`**：遵循 `tasks/README.md`「未验证的连接或自动化不得标记为已完成」。
- 成功后把 `(path, blob_sha)` 追加到 `processed.json`（带台账 blob sha CAS），并**只清理自己的 claim**；消费者绝不改写队列的 `items` / `blocked`。

## 6. 失败处理

- 单次运行内**不重试**。失败追加一行到 `automation/state/errors.md`（只追加，不删除），含 UTC 时间与错误原因；任务状态置 `失败（原因）`；`(path, sha)` 记入台账防止反复触发。
- `automation/state/health.json` 累计连续失败次数，达到 3 次置 `paused=true`，之后所有扫描直接跳过，需人工确认后恢复。
- 命中敏感词（付费/采购/付款/部署/发布/删除/权限/密钥/API Key/对外发送/发信/上架等）的任务进入队列的 `blocked`，**不执行**，状态建议置 `待人工确认`。
- **持久化要求（2026-12-01 加固）**：检查层脚本失败时退出 1，默认步骤会被跳过；`queue` 作业的 `if: failure()` 步骤现在调用 `scripts/persist_failure.py`：每次从远端 tip 重算 `errors.md` / `health.json` 增量，只暂存这两个文件，push 被拒后带 CAS 重试（最多 5 次），因此并发失败不会互相覆盖计数或覆盖 `queue.json` / `processed.json` / `baseline.json`。成功步骤也收窄为只暂存 `queue.json` + `health.json`。
- `baseline.json` 或 `processed.json` 缺失时脚本拒绝扫描（exit 1 + 错误记录），不再以空默认值静默关闭历史任务与去重保护；消费者侧同样必须**结束、零写入**，绝不自行创建。

## 7. 权限限制（硬边界）

允许：
- 写入 `tasks/*.md` 的状态字段、`results/*.md`（新增）、`automation/state/*`（基线/台账/队列/健康/错误）
- 在仓库内追加 Issue 评论作为留痕
- Actions 作业级 GITHUB_TOKEN 权限：检查作业 `contents: read`；排队作业 `contents: write`（最小集）

禁止：
- 删除任何文件或任何 Git 删除类型变更
- 修改 `.github/workflows/`（防自我提权）—— 初始配置由本次经授权的 PR 一次性创建，之后自动化不得改动
- 调用付费 API、采购、支付、部署、发布、上架
- 修改仓库设置、协作权限、分支保护、Secrets
- 对外发信、向外部系统发送数据、使用或写入任何密钥
- 执行分配给其他 AI 的任务、重跑历史任务

## 8. 验证状态声明

离线模拟测试只能证明脚本逻辑正确，**不能证明 GitHub Actions 已按 schedule 实际运行，也不能证明 WorkBuddy 自动化已实际触发**。只有 PR 合并到默认分支并出现真实 Actions run、以及自动化按 v2.2 指令产生真实运行记录之后，相应机制才算验证通过。

- 测试分支上的协议验证（含真实 API 409、残留 claim 恢复、过期 claim 接管、失败持久化并发语义）：`PROMPT_V2_TEST_REPORT.md`、`CLOSURE_TEST_REPORT.md`、`E2E_SELFTEST.md`。
- **本轮 v2.2 测试报告**：`V22_TEST_REPORT.md`（已通过 / 未通过 / 尚未验证逐项列明）。
- 历史部署记录：`DEPLOYMENT_REPORT.md`；消费者指令审计：`CONSUMER_AUDIT.md`。
- **总体仍是「部分启用」**：v2.2 指令未部署、真实 schedule run 与 queue 作业未发生、真实业务任务链路未验证、Muse 自动审核未实现（见 `MUSE_REVIEW_DESIGN.md`）。未验证项一律不标为通过。
