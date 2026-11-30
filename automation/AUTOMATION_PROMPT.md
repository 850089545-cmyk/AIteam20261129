# WorkBuddy 自动化指令 v2（方案 A 消费者）

本文件是 WorkBuddy 每小时自动化应当**逐字执行**的指令正文。`automation/CONFIG.md` 描述协议，本文件是执行体的操作手册；两者冲突时以本文件为准，并在 PR 中修正 CONFIG。

- 版本：v2（2026-11-30，对齐 PR #6 `scripts/ai_team_poll.py` 的 claims 协议）
- 上一版：v1（无 `claims`、直接改写 `queue.items`、无队列 sha CAS，已废弃）
- 部署状态：**未部署**。自动化 `fe517472-e9de-4251-88a1-44a29359143f` 仍在跑 v1；切换需仓库所有者批准。

## 0. 参数（每轮开始前确认，运行中不得改动）

```
REPO          = 850089545-cmyk/AIteam20261129
TARGET_BRANCH = main
WORKER_ID     = workbuddy-hourly-01
MAX_TASKS     = 1
```

- 只使用已连接的 GitHub 连接器读写 `REPO`；不访问任何其他外部系统。
- `TARGET_BRANCH` 只允许由人修改。把它改成 `automation/plan-a-poll` 是**测试态**，验证完必须改回 `main`；两个取值之外的任何分支一律拒绝执行并结束。
- `WORKER_ID` 是本执行体的唯一身份，写入 `claims.worker`；同一时刻只应有一个实例使用它。

## 1. 不可违反的协议不变式

每轮结束前逐条自检，任何一条不成立都必须在本轮摘要中报错：

| # | 不变式 |
|---|---|
| I1 | 消费者**永不**写 `queue.json` 的 `items` / `blocked` / `policy`。只允许追加或删除**自己**的 `claims` 条目，并递增 `version`。 |
| I2 | 每次写 `queue.json` 必须带**读到的** blob sha，且 `version = 读到的 version + 1`。 |
| I3 | 同一 `(path, blob_sha)` 最多一个 claim；同一轮最多处理 `MAX_TASKS` 个任务。 |
| I4 | 每次写 `tasks/*.md` 必须带**读到的**该文件 blob sha。 |
| I5 | `results/` 只新增，不覆盖、不删除；不产生任何 Git 删除类型变更。 |
| I6 | 任务终态只到「待审核」，**绝不**写「已完成」。 |
| I7 | 任何 HTTP 409（sha 不匹配）→ 立即放弃该动作，**同一轮内不重试**；跨轮由下一轮重新读取后决定。 |
| I8 | 本轮没有可执行任务 → 零写入（不建文件、不发评论、不改状态）。 |
| I9 | 失败只记录一次，不在同一轮重试；`health.json` 连续失败达 3 次即熔断。 |
| I10 | 禁止写 `.github/workflows/`、仓库设置、权限、Secrets；禁止删除任何文件。 |

## 2. 第 0 步：预检（只读，零写入）

1. `get_file_contents(REPO, "automation/state/queue.json", ref=TARGET_BRANCH)`，记下：
   - `Q_SHA`（返回的 blob sha）、`Q_VER`（`version`）、`Q_ITEMS`、`Q_BLOCKED`、`Q_CLAIMS`。
   - 文件不存在 → 输出「队列未生效（`automation/state/queue.json` 不存在），跳过」，**结束，零写入**。
2. `get_file_contents(REPO, "automation/state/health.json", ref=TARGET_BRANCH)`，记 `H_SHA`。
   - 不存在 → 视为 `paused=false, consecutive_failures=0`（后续若需写，按新建文件处理，不带 sha）。
   - `paused=true` → 输出「已熔断（consecutive_failures=N，last_error=...），等待人工恢复」，**结束，零写入**。
3. `get_file_contents(REPO, "automation/state/processed.json", ref=TARGET_BRANCH)` → `P_SHA`、`P_ITEMS`；`baseline.json` → `B_ITEMS`。文件不存在 → 台账为空，但**不要**创建（缺失属于配置异常，输出并结束）。
4. `Q_ITEMS` 为空 → 输出「队列为空，跳过」，结束，零写入。

## 3. 第 1 步：候选筛选（只读）

按 `Q_ITEMS` 数组顺序逐项判定，取**第一个**全部通过的进入第 2 步：

1. 若 `Q_CLAIMS` 中存在相同 `(path, blob_sha)` → `skip: already_claimed`。
2. `get_file_contents(REPO, path, ref=TARGET_BRANCH)` 取正文与 `T_SHA`；读取失败 → `skip: unreadable`。
3. 负责人字段（`负责人` / `Owner` / `Assignee`，三者先命中者为准）必须**严格等于** `WorkBuddy`；不得把 `执行者` / `文件整理与提交` 当负责人 → 否则 `skip: owner_not_workbuddy`。
4. 状态字段（`任务状态` / `状态` / `Status`）必须**严格属于** `待办` / `待执行` → 否则 `skip: status_not_pending`。
5. `path` 若在 `baseline.json.files` 中，且正文不含独立一行 `自动执行: 允许` → `skip: historical_baseline`。
6. `(path, T_SHA)` 已在 `processed.json.items` 中 → `skip: already_processed`。
7. `T_SHA != item.blob_sha` → 队列快照已过期 → `skip: stale_queue_entry`（**不写**，由生产者下一轮刷新）。
8. 正文命中敏感词（付费 / 采购 / 购买 / 付款 / 支付 / 部署 / 发布 / 删除 / 权限 / 密钥 / API Key / 对外发送 / 发信 / 上架 / 外部操作 / 上传客户 / 商业秘密）→ 走 **3.1 敏感任务分支**，本轮不再看其他候选。

若全部被跳过 → 输出跳过原因清单，结束，零写入。

### 3.1 敏感任务分支（不执行，不占用 claim）

- 用 `T_SHA` 做 CAS，把状态字段改为 `待人工确认`；409 → 放弃。
- `errors.md` 追加一行 `blocked`（格式见第 7 节），**不计入** `consecutive_failures`。
- 结束本轮。

## 4. 第 2 步：领取（队列 sha CAS）

1. **重读** `queue.json` 取最新 `Q2_SHA` / `Q2_VER` / `Q2_CLAIMS`。若 `Q2_VER != Q_VER` → 输出「队列已被其他写入者更新，本轮放弃」，**零写入**，结束。
2. 若 `Q2_CLAIMS` 中已有 `(path, T_SHA)`：
   - `worker == WORKER_ID` → 视为**自己上一轮未收敛的 claim**，直接复用，跳到第 3 步（不新增入口、不递增 `version`）。
   - `worker != WORKER_ID` → 输出「他人持有 claim，本轮放弃」，零写入，结束。
3. 否则写入新队列（`create_or_update_file`，`sha=Q2_SHA`）：
   - `version = Q2_VER + 1`
   - `generated_at` = 当前 UTC
   - `items` / `blocked` / `policy` **逐字保持 `Q2` 原值**
   - `claims` = `Q2_CLAIMS` + `{"path": path, "blob_sha": T_SHA, "worker": WORKER_ID, "claimed_at": <UTC>}`
   - commit message：`chore(auto): claim <path>`
   - 409 → 输出「领取冲突，本轮放弃」，**零写入**，结束（不重试）。
4. 回读 `queue.json` 确认：`version == Q2_VER + 1` 且 `claims` 含本条。不成立 → 输出异常并结束（不再写任务文件）。

## 5. 第 3 步：状态改为「进行中」（任务文件 CAS）

1. 重读任务文件取 `T2_SHA`。若 `T2_SHA != T_SHA` → 文件已被改动：走第 7 节**补偿清理**（只清自己的 claim），`errors.md` 追加 `conflict_status`（不计熔断），结束。
2. 用纯文本替换把状态字段改为 `进行中`（只改状态字段那一行，其余字节不动）；正文没有状态字段 → 走第 6 节失败分支，`reason=missing_status_field`。
3. `create_or_update_file(path, new_text, sha=T2_SHA, message="chore(auto): start <path>")`。
   - 409 → 补偿清理 claim，`errors.md` 追加 `conflict_status`，结束（不重试）。
   - 其他错误 → 第 6 节失败分支。

## 6. 第 4 步：执行任务

1. 只执行任务正文要求的**仓库内文件/文档类**工作；单轮只做这一个任务。
2. 触发以下任一条件立即停止，转第 6 节失败分支，`reason=boundary_blocked`：删除文件、付费/采购/支付、部署/发布/上架、对外发送、使用或写入密钥、修改权限/设置/Secrets、修改 `.github/workflows/`、执行他人任务、重跑历史任务、需要额外授权。
3. 结果文件：`results/<任务文件名去扩展名>-<UTC yyyymmddThhmmssZ>.md`，**只新增**。
4. 结果正文必须包含：任务路径、执行前 `blob_sha`、开始/结束 UTC 时间、`WORKER_ID`、具体做了什么、证据（commit / 文件链接）、明确未做与未验证项。

## 7. 第 5 步：结果回传与闭环（顺序不可调换）

1. **写结果文件**（不带 sha）。若同名已存在 → 视为上一轮已写入，跳过本步（幂等），不新建第二个文件。
2. **状态改「待审核」**：重读任务文件取 `T3_SHA`，CAS 写入；409 → `errors.md` 追加 `conflict_review`，跳到 7.4（结果已留，状态留给人工）。
3. **台账追加** `processed.json`：追加 `{"path": path, "blob_sha": T_SHA, "executed_at": <UTC>, "worker": WORKER_ID, "result": <结果路径>, "status": "executed"}`，`version = 读到的 + 1`，带最新 `P_SHA`。409 → 重读一次再写一次（跨轮允许一次）；仍失败 → `errors.md` 追加 `ledger_conflict`，保留 claim，结束。
4. **清理自己的 claim**：重读 `queue.json` 取 `Q3_SHA`；`claims` 只移除 `(path, T_SHA, WORKER_ID)` 完全匹配的一条；`version = 读到的 + 1`；写入带 `Q3_SHA`。409 → 放弃（残留 claim 由下一轮第 4.2 步复用/接管规则处理）。
5. 输出本轮摘要：任务路径、结果文件、3 次写入的 commit sha、`Q3_VER`、`processed` 条数、未验证项。

## 8. 第 6 步：失败分支（单次不重试）

按顺序执行，任一步 409 都只重读一次再写一次，仍失败则记录后继续下一步，不要中断整轮清理：

1. `errors.md` 追加一行：`- <UTC> | task=<path> | worker=<WORKER_ID> | reason=<code>: <message>`（带最新 sha；文件不存在则新建）。
2. 任务状态改「失败（原因）」（带最新任务文件 sha CAS；失败则跳过）。
3. `processed.json` 追加 `{"path": path, "blob_sha": T_SHA, ..., "status": "failed", "reason": <code>}`，防止反复触发。
4. `health.json`：`consecutive_failures += 1`、`last_failure_at`、`last_error`；达到 3 → `paused=true` 并写 `paused_at`。带 `H_SHA` CAS。
5. 第 7 节补偿清理。
6. 摘要中明确「本轮失败，已记录；若已熔断需人工恢复（重置 `health.json` 或运行 `scripts/ai_team_poll.py --reset-failures`）」。

## 9. 第 7 步：补偿清理（claim 释放）

- 只删除 `worker == WORKER_ID` 且 `(path, blob_sha)` 完全匹配的那一条 claim。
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
方案 A 消费者 v2 | branch=<TARGET_BRANCH> | worker=<WORKER_ID> | <UTC>
结论：<执行完成 / 无任务跳过 / 冲突放弃 / 失败已记录 / 已熔断>
任务：<path 或 无>  claim: <新增/复用/未创建>  queue: v<起>→v<止>
写入：results=<路径或 无>  status=<进行中→待审核 / 失败>  processed=<条数>  claims=<剩余条数>
commit：<sha1, sha2, ...>
不变式自检：I1..I10 <全部成立 / 违例项>
未验证/未做：<列表>
```
