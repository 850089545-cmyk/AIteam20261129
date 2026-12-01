# 方案 A 配置说明（AI 团队双层定时调度）

授权依据：Issue #5（2026-11-30，仓库所有者批准）。本文件只描述配置，不代替验证记录；实际部署与测试结果见 `automation/DEPLOYMENT_REPORT.md`。

## 1. 双层节拍

| 层 | 频率 | 位置 | 职责 |
|---|---|---|---|
| 检查层 | 每 10 分钟 | GitHub Actions `ai-team-poll.yml`，cron `3,13,23,33,43,53 * * * *`（UTC，避开整点） | 只读扫描 `tasks/`，把符合条件的任务写入 `automation/state/queue.json`；**从不执行任务** |
| 执行层 | 每小时 | WorkBuddy 自身自动化（`FREQ=HOURLY;INTERVAL=1`） | 消费队列，真正执行任务，把结果写入 `results/` 并更新状态 |

GitHub 官方限制（已核实）：scheduled workflow 最短间隔 5 分钟；只在默认分支运行；高负载时可能延迟甚至丢弃排队作业；公开仓库 60 天无活动会自动禁用。因此 10 分钟是计划节拍，不是硬实时保证。cron 为 UTC 时间。

## 2. 执行范围（全部满足才入队）

1. 路径为 `tasks/*.md`，且文件名不是 `README.md`
2. 字段 `负责人` **严格等于** `WorkBuddy`；只解析 `负责人` / `Owner` / `Assignee`，**不解析** `执行者` / `文件整理与提交`（避免把 Grok 的任务误判成 WorkBuddy 的）
3. 字段 `状态` **严格属于** `待办` / `待执行`；`待 Grok 执行`、`进行中`、`待审核`、`已完成` 一律排除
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
- `detected_at` 表示任务**首次被发现**的时间，不是每次扫描的时间：对同一 `(path, blob_sha)`，扫描脚本沿用队列里的旧值；只有任务内容变化（blob sha 改变）或新任务才取新时间戳。这样重复扫描时 payload 完全不变，`changed=false`、队列 `version` 不增、Actions 的提交步骤被 `if: steps.poll.outputs.changed == 'true'` 跳过，避免每 10 分钟产生一次空提交。
- Actions 侧 `concurrency: ai-team-poll` 且 `cancel-in-progress: false`，避免两个检查实例互相打断。
- 「进行中」超过 30 分钟未收敛的任务标为 `阻塞-需人工介入`，不自动重跑。

### 4.1 生产者 / 消费者并发协议（2026-11-30 04:53 UTC 补充）

`queue.json` 是生产者（Actions 检查层）与消费者（WorkBuddy 执行层）共享的唯一状态，四个写入点必须互不覆盖：

| 写入方 | 写入对象 | CAS 依据 | 冲突时 |
|---|---|---|---|
| 生产者 | `queue.json` 的 `items` / `blocked` / `version` | 队列 blob sha + `--expect-revision` | 放弃本轮，下一轮重读，不重试 |
| 消费者领取 | `queue.json` 的 `claims` / `version` | 队列 blob sha（HTTP 409） | 放弃本轮，下一轮重读，不重试 |
| 消费者状态变更 | `tasks/*.md` 的状态字段 | 任务文件 blob sha（HTTP 409） | 放弃，不覆盖已变更的状态 |
| 消费者完成 | `processed.json` 的 `items` | 台账文件 blob sha | 放弃，下一轮补写 |

- `claims` 是队列的一等字段，记录 `(path, blob_sha, worker, claimed_at)`。`claim_task()` 只在任务仍在 `items` 且 `blob_sha` 匹配时登记，**同一 `(path, blob_sha)` 只能有一个领取者**，输入队列不被修改，每次成功写入 `version` 恰好 +1。
- 生产者每轮用 `preserve_claims()` **合并**而非覆盖 `claims`：已领取任务从 `items`/`blocked` 移出并记为 `claimed_in_progress`，防止「领取成功但状态尚未改成进行中」的窗口里被第二个消费者重复领取。
- 消费者用 `set_status()` 生成新文本，再以读到的 blob sha 做 CAS 写入；`complete_task()` 只允许领取者本人清除自己的 claim。
- 所有冲突方**单次不重试**（符合第 6 节），由下一个调度周期用新快照重做；因此不会互相回滚，也不会丢失更新。
- 离线并发测试用真实线程 + 文件级 blob sha CAS 模拟 GitHub 409，覆盖三消费者同抢一任务、生产者持过期 revision、过期 sha 改状态、台账并发追加、多轮混合竞争；结果见 `DEPLOYMENT_REPORT.md` 第 9 节。
- **未改动 `.github/workflows/`**：真实环境里生产者的文件级保护由 `git push` 的快进检查提供，消费者的由 `create_or_update_file` 的 sha 检查提供；本节的 CAS 函数是同一语义的离线可验证实现。
- **实现状态（2026-12-01 更新）**：本节协议已在测试分支上由 `automation/AUTOMATION_PROMPT.md` **v2.1** 指令实现并验证（领取/续租/接管 CAS、状态 CAS、结果回传、台账 CAS、claim 清理、执行前幂等门禁、并发不覆盖）。上一版 v2 的「残留 claim 一律跳过」已被修复，详见 `automation/RECOVERY_FIXES.md`。**更正历史说法**：WorkBuddy 每小时自动化 `fe517472-...` 当前执行的是 **v2**（不是 v1；owner 于 2026-12-01 曾授权更新过一次），与 v2.1 存在 12 项差异，逐项见 `automation/AUTOMATION_CONSISTENCY.md`。v2.1 **尚未部署**，该自动化仍硬编码只读 `main`。验证证据见 `automation/PROMPT_V2_TEST_REPORT.md`、`automation/CLOSURE_TEST_REPORT.md`。在切换指令并处理分支问题前，不得据此认定生产消费者已按本协议运行。

## 5. 状态机与结果落盘

`待办 / 待执行` → `进行中` → `待审核` →（人工验收）→ `已完成`

- 结果写入 `results/<任务ID>-<UTC时间戳>.md`，**只新增不覆盖**，附证据链接与 commit 链接。
- 自动化的终点是 `待审核`，**不直接标 `已完成`**：遵循 `tasks/README.md`「未验证的连接或自动化不得标记为已完成」。
- 成功后把 `(path, blob_sha)` 追加到 `processed.json`，并从队列移除。

## 6. 失败处理

- 单次运行内**不重试**。失败追加一行到 `automation/state/errors.md`（只追加，不删除），含 UTC 时间与错误原因；任务状态置 `失败（原因）`；`(path, sha)` 记入台账防止反复触发。
- `automation/state/health.json` 累计连续失败次数，达到 3 次置 `paused=true`，之后所有扫描直接跳过，需人工确认后恢复。
- 命中敏感词（付费/采购/付款/部署/发布/删除/权限/密钥/API Key/对外发送/发信/上架等）的任务进入队列的 `blocked`，**不执行**，状态建议置 `待人工确认`，暂停等待人工批准。
- **持久化要求（2026-12-01 加固）**：检查层脚本失败时退出 1，默认步骤会被跳过；`queue` 作业的 `if: failure()` 步骤现在调用 `scripts/persist_failure.py`：每次从远端 tip 重算 `errors.md` / `health.json` 增量，只暂存这两个文件，push 被拒后带 CAS 重试（最多 5 次），因此并发失败不会互相覆盖计数或覆盖 `queue.json` / `processed.json` / `baseline.json`。成功步骤也收窄为只暂存 `queue.json` + `health.json`。消费者侧的 errors/health 由 v2.1 指令用 API 带 sha 写入，本身即产生提交。熔断后的人工恢复使用 `python scripts/ai_team_poll.py --reset-failures`，会留下 `reset_at` / `reset_reason`。
- `baseline.json` 或 `processed.json` 缺失时脚本拒绝扫描（exit 1 + 错误记录），不再以空默认值静默关闭历史任务与去重保护。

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

离线模拟测试只能证明脚本逻辑正确，**不能证明 GitHub Actions 已按 schedule 实际运行，也不能证明 WorkBuddy 自动化已实际触发**。只有 PR 合并到默认分支并出现真实 Actions run、以及自动化按 v2.1 指令产生真实运行记录之后，相应机制才算验证通过。测试分支上的协议验证（含真实 API 409、残留 claim 恢复、过期 claim 接管、失败持久化并发语义）见 `automation/PROMPT_V2_TEST_REPORT.md` 与 `automation/CLOSURE_TEST_REPORT.md`；历史部署记录见 `automation/DEPLOYMENT_REPORT.md`。未验证项一律标注为「部分启用 / 未验证」。
