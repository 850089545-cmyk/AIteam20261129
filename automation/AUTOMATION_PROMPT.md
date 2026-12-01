# WorkBuddy 自动化指令 v2.2（方案 A 消费者）

本文件是 WorkBuddy 每小时自动化**应当**逐字执行的指令正文。`automation/CONFIG.md` 描述协议，本文件是执行体的操作手册；两者冲突时以本文件为准，并在 PR 中修正 CONFIG。

- 版本：v2.2（2026-12-01，在 v2.1 基础上修复「中断恢复仍不可达」与「未来时间戳锁死租约」两项真实缺陷）
- 上一版：v2.1（可恢复 claim、幂等门禁、确定性结果名；**候选筛选仍只遍历 `Q_ITEMS`**，回收路径在真实生产者语义下不可达，已废弃）
- 更上一版：v2（残留 claim 一律跳过，无法恢复，已废弃）／v1（无 `claims`、直接改写 `queue.items`，已废弃）
- **部署状态：未部署 v2.2。** 现有自动化 `fe517472-e9de-4251-88a1-44a29359143f` 跑的是 **v2**；把它的 prompt 切换为 v2.2 属于「修改现有自动化指令」，**必须先报告并获仓库所有者明确批准，本轮未执行**。
- 依据：Issue #5（方案 A 授权）、`automation/CONFIG.md` 4.1、`scripts/claim_lease_v22.py`（v2.2 可执行参考实现）、`scripts/ai_team_recovery_test.py`（24 项回归）。
- 本轮发现的缺陷与证据见 `automation/V22_TEST_REPORT.md`。

## 0. 参数（每轮开始前确认，运行中不得改动）

```
REPO                          = 850089545-cmyk/AIteam20261129
TARGET_BRANCH                 = main
WORKER_ID                     = workbuddy-hourly-01
MAX_TASKS                     = 1
CLAIM_TTL_SECONDS             = 7200
CLOCK_SKEW_TOLERANCE_SECONDS  = 300
```

- 只使用已连接的 GitHub 连接器读写 `REPO`；不访问任何其他外部系统。
- `TARGET_BRANCH` 只允许由人修改。把它改成 `automation/plan-a-poll` 是**测试态**，验证完必须改回 `main`；两个取值之外的任何分支一律拒绝执行并结束。
- `WORKER_ID` 是本执行体的唯一身份，写入 `claims.worker`；同一时刻只应有一个实例使用它。
- `CLAIM_TTL_SECONDS = 7200`（两个每小时周期）：claim 是**租约**而非永久锁。`CLOCK_SKEW_TOLERANCE_SECONDS = 300`：允许 5 分钟以内的时钟误差，超过则视为无效时间戳。两个参数只允许由人修改。
- **时间戳必须用真实 UTC**：`datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")`。严禁把 UTC+8 的本地墙上时间加 `Z` 后缀写进 `claimed_at` / `generated_at` / `detected_at`（现有 `queue.json` 的 `generated_at=2026-12-01T12:22:00Z` 而当时 UTC 约 06:55Z，即为此类错误）。

## 1. 不可违反的协议不变式

每轮结束前逐条自检，任何一条不成立都必须在本轮摘要中报错：

| # | 不变式 |
|---|---|
| I1 | 消费者**永不**写 `queue.json` 的 `items` / `blocked` / `policy`。只允许：① 追加自己的 claim；② 删除自己的 claim；③ 续租自己的过期 claim；④ 接管他人的过期 claim。任何其他改写一律禁止。 |
| I2 | 每次写 `queue.json` 必须带**读到的** blob sha，且 `version = 读到的 version + 1`。 |
| I3 | 同一 `(path, blob_sha)` 最多一个 claim；同一轮最多处理 `MAX_TASKS` 个任务。 |
| I4 | 每次写 `tasks/*.md` 必须带**读到的**该文件 blob sha。 |
| I5 | `results/` 只新增，不覆盖、不删除；不产生任何 Git 删除类型变更。 |
| I6 | 任务终态只到「待审核」，**绝不**写「已完成」。 |
| I7 | 任何 HTTP 409（sha 不匹配）→ 立即放弃该动作，**同一轮内不重试**；跨轮由下一轮重新读取后决定。 |
| I8 | 本轮没有可执行任务 → 零写入（不建文件、不发评论、不改状态）。 |
| I9 | 失败只记录一次，不在同一轮重试；`health.json` 连续失败达 3 次即熔断。 |
| I10 | 禁止写 `.github/workflows/`、仓库设置、权限、Secrets；禁止删除任何文件。 |
| I11 | **租约不变式**：绝不续租或删除他人的活租约；过期接管必须写 `taken_over_from` / `taken_over_at`；续租必须写 `renewed_at`。缺失、格式错误、或**超过容差的未来时间戳**一律视为无效租约（stale），不得当作活租约锁死任务。 |
| I12 | **幂等不变式**：执行前必须通过 §4.1 门禁；`processed.json` 已有 `status=executed` 或结果文件已存在时，**绝不再次执行任务正文**。 |
| I13 | **恢复不变式**：候选集必须是 `Q_ITEMS ∪ recovery_candidates(Q_CLAIMS, WORKER_ID)`。生产者会把 claimed 任务移出 `items`，因此**只看 `items` 会让中断恢复永久不可达**；他人活租约（`other_fresh`）绝不进入恢复候选。 |

## 2. 第 0 步：预检（只读，零写入）

1. `get_file_contents(REPO, "automation/state/queue.json", ref=TARGET_BRANCH)`，记下 `Q_SHA`、`Q_VER`、`Q_ITEMS`、`Q_BLOCKED`、`Q_CLAIMS`。文件不存在 → 输出「队列未生效，跳过」，**结束，零写入**。
2. `get_file_contents(REPO, "automation/state/health.json", ref=TARGET_BRANCH)`，记 `H_SHA`。不存在 → 视为 `paused=false, consecutive_failures=0`（后续若需写，按新建文件处理，不带 sha）。`paused=true` → 输出「已熔断，等待人工恢复」，**结束，零写入**。
3. `get_file_contents(REPO, "automation/state/processed.json", ref=TARGET_BRANCH)` → `P_SHA`、`P_ITEMS`；`baseline.json` → `B_ITEMS`。**任一文件不存在 → 输出「台账/基线缺失，配置异常，跳过」，结束，零写入**；绝不以空默认值继续扫描（空基线会让历史任务保护失效，空台账会让去重保护失效），也绝不自行创建这两个文件。
4. 按 §2.1 构造候选集 `CANDIDATES`。`CANDIDATES` 为空 → 输出「队列为空，跳过」，结束，零写入。

### 2.1 候选集构造（v2.2 新增，修复 v2.1 死锁）

```
CANDIDATES = Q_ITEMS 中的每一项（source=queue_item）
           + recovery_candidates(Q_CLAIMS, WORKER_ID, now=当前 UTC)
```

`recovery_candidates()` 的定义见 `scripts/claim_lease_v22.py`，语义：

- 遍历 `Q_CLAIMS`，跳过已在 `Q_ITEMS` 中出现的 `(path, blob_sha)`；
- 按 `(path, blob_sha)` 去重（I3），畸形队列中的重复 claim 只产生一个候选；
- 用 `classify_claim()` 重新判定 `none / own_fresh / own_stale / other_fresh / other_stale`；
- **`other_fresh`（他人活租约）与 `none` 不返回**；`own_fresh / own_stale / other_stale` 返回 `{"path", "blob_sha", "source": "residual_claim", "claim_class"}`。

从 claim 派生的候选，其 `item.blob_sha` **取自 claim 本身**（任务文件此时可能已被改成「进行中」/「待审核」，blob sha 已经不同）。§3 第 7 项的 `T_SHA != item.blob_sha` 判定必须按此语义处理，见 §4.1 第 4 项。

> 为什么必须这样做：生产者 `preserve_claims()` 会把 claimed 任务从 `items` / `blocked` 移出并只保留 claim。中断后队列是 `items=[] + 一条残留 claim`。v2/v2.1 的 §3 只遍历 `Q_ITEMS`，§2 第 4 步又只处理「自己的残留 claim 且任务已终态」，因此任务处于 `待办` / `进行中` 时会被直接判「队列为空，跳过」——恢复路径不可达。本节的候选集构造是 I13 的落地。

## 3. 第 1 步：候选筛选（只读）

按 `CANDIDATES` 顺序逐项判定，取**第一个**全部通过的进入第 2 步：

1. 对 `(path, item.blob_sha)` 调用 `classify_claim(Q_CLAIMS, path, blob_sha, WORKER_ID)`：
   - `none` → 进入下一步；
   - `own_fresh` → **resume**：复用该 claim（不新增、不递增 version），进入第 2 步第 4 项；
   - `own_stale` → **renew**：第 2 步用 CAS 续租（`version+1`、`claimed_at`/`renewed_at` = 当前 UTC），再进入第 2 步第 4 项；
   - `other_fresh` → `skip: already_claimed_live`，绝不触碰；
   - `other_stale` → **takeover**：第 2 步用 CAS 接管（`version+1`、`taken_over_from`/`taken_over_at`），`errors.md` 追加 `claim_takeover`（**不计入**熔断），再进入第 2 步第 4 项。
2. `get_file_contents(REPO, path, ref=TARGET_BRANCH)` 取正文与 `T_SHA`；读取失败 → `skip: unreadable`。
3. 负责人字段（`负责人` / `Owner` / `Assignee`，先命中者为准）必须**严格等于** `WorkBuddy`；不得把 `执行者` / `文件整理与提交` 当负责人 → 否则 `skip: owner_not_workbuddy`。Grok / DeepSeek / Muse 的任务一律不处理。
4. 状态字段（`任务状态` / `状态` / `Status`）必须**严格属于** `待办` / `待执行` / `进行中`（`进行中` 仅用于恢复场景，见 §4.1）→ 否则 `skip: status_not_pending`。
5. `path` 若在 `baseline.json.files` 中，且正文不含独立一行 `自动执行: 允许` → `skip: historical_baseline`。
6. `(path, item.blob_sha)` 已在 `processed.json.items` 中且 `status=executed` → **不在此处跳过**（由 §4.1 门禁统一收尾，否则残留 claim 永远清不掉）；记下 `already_processed` 标记。
7. 若候选来自 `queue_item` 且 `T_SHA != item.blob_sha` → `skip: stale_queue_entry`（不写，由生产者下一轮刷新）。若候选来自 `residual_claim`，`T_SHA` 与 claim 的 `blob_sha` 不同是**中断后的正常现象**，由 §4.1 第 4 项判定，不在此处跳过。
8. 正文命中敏感词（付费 / 采购 / 购买 / 付款 / 支付 / 部署 / 发布 / 删除 / 权限 / 密钥 / API Key / 对外发送 / 发信 / 上架 / 外部操作 / 上传客户 / 商业秘密）→ 走 §3.1 敏感任务分支，本轮不再看其他候选。

全部被跳过 → 输出跳过原因清单，结束，零写入。

### 3.1 敏感任务分支（不执行，不占用 claim）

- 用 `T_SHA` 做 CAS，把状态字段改为 `待人工确认`；409 → 放弃。
- `errors.md` 追加一行 `blocked`（格式见 §8），**不计入** `consecutive_failures`。结束本轮。

## 4. 第 2 步：领取 / 续租 / 接管（队列 sha CAS）

1. **重读** `queue.json` 取最新 `Q2_SHA` / `Q2_VER` / `Q2_CLAIMS`。若 `Q2_VER != Q_VER` → 输出「队列已被其他写入者更新，本轮放弃」，零写入，结束。
2. 对 `Q2_CLAIMS` 重新执行 `classify_claim`：
   - `own_fresh` / `own_stale`：复用或 `renew_claim`（带 `Q2_SHA` CAS，version+1）；
   - `other_fresh` → 输出「他人持活租约，本轮放弃」，零写入，结束；
   - `other_stale` → `takeover_claim`（带 `Q2_SHA` CAS，version+1）；409 → 放弃本轮；
   - `none` → 执行第 3 项新增 claim。
3. 新增 claim（`create_or_update_file`，`sha=Q2_SHA`）：`version = Q2_VER + 1`；`generated_at` = 当前 UTC；`items` / `blocked` / `policy` **逐字保持 `Q2` 原值**；`claims = Q2_CLAIMS + {"path", "blob_sha", "worker": WORKER_ID, "claimed_at": <UTC>}`；commit message `chore(auto): claim <path>`。409 → 输出「领取冲突，本轮放弃」，零写入，结束（不重试）。
4. 回读 `queue.json` 确认 `version` 符合预期且 `claims` 含本条 `(path, blob_sha, WORKER_ID)`。不成立 → 输出异常并结束（不再写任务文件）。
5. 无论新增/复用/续租/接管，进入 §4.1 幂等门禁。

### 4.1 幂等门禁（执行前必做，防止中断后重复执行）

按顺序检查，**任一命中即不执行任务正文**，只做对应收尾：

1. `already_executed(P_ITEMS, path, item.blob_sha)` 为真 → `recovered_after_execute`：若任务文件状态不是「待审核」，用其最新 sha CAS 改为「待审核」；走 §7.4 清理自己的 claim；`errors.md` 追加 `recovered_after_execute`（不计熔断）；结束。
2. `find_prior_result(REPO, path, item.blob_sha)` 返回非空 → `recovered_after_result`：**不新建第二个结果文件**；确保台账有 executed 条目（无则按 §7.3 追加），状态改「待审核」，清 claim；`errors.md` 追加 `recovered_after_result`；结束。
3. 任务文件状态为「待审核」或「失败（...）」 → `recovered_after_terminal`：只清 claim + 追加 `recovered_after_terminal`，不执行、不改状态；结束。
4. 候选来自 `residual_claim` 且 `T_SHA != item.blob_sha` 且状态不是终态 → `content_changed`：清 claim，`errors.md` 追加 `content_changed`（不计熔断），结束；生产者下一轮用新 sha 重新入队。
5. 任务文件状态为「进行中」→ `resume_in_progress`：**跳过 §5**，直接进入 §6 执行（前提是前 4 项都未命中）。
6. 任务文件状态为「待办」/「待执行」→ 进入 §5。

## 5. 第 3 步：状态改为「进行中」（任务文件 CAS）

1. 重读任务文件取 `T2_SHA`。若 `T2_SHA != T_SHA` → 回到 §4.1 第 4 项处理。
2. 用纯文本替换把状态字段改为 `进行中`（只改状态字段那一行，其余字节不动）；正文没有状态字段 → 走 §8 失败分支，`reason=missing_status_field`。
3. `create_or_update_file(path, new_text, sha=T2_SHA, message="chore(auto): start <path>")`。409 → 补偿清理 claim，`errors.md` 追加 `conflict_status`，结束（不重试）。其他错误 → §8 失败分支。

## 6. 第 4 步：执行任务

1. 只执行任务正文要求的**仓库内文件/文档类**工作；单轮只做这一个任务。
2. 触发以下任一条件立即停止，转 §8 失败分支，`reason=boundary_blocked`：删除文件、付费/采购/支付、部署/发布/上架、对外发送、使用或写入密钥、修改权限/设置/Secrets、修改 `.github/workflows/`、执行他人任务、重跑历史任务、需要额外授权。
3. 结果文件：`results/<任务文件名去扩展名>-<item.blob_sha 前 12 位>.md`（**确定性命名**），**只新增**。正文必须包含独立两行 `task=<path>` 与 `blob_sha=<item.blob_sha>`，供 §4.1 第 2 项定位。
4. 结果正文还必须包含：开始/结束 UTC 时间、`WORKER_ID`、具体做了什么、证据（commit / 文件链接）、明确未做与未验证项。

## 7. 第 5 步：结果回传与闭环（顺序不可调换）

1. **写结果文件**（新建，不带 sha）。若确定性文件名已存在 → 视为上一轮已写入，跳过本步（幂等），不新建第二个文件。
2. **状态改「待审核」**：重读任务文件取 `T3_SHA`，CAS 写入；409 → `errors.md` 追加 `conflict_review`，跳到 7.4（结果已留，状态留给人工）。
3. **台账追加** `processed.json`：追加 `{"path", "blob_sha", "executed_at", "worker", "result", "status": "executed"}`，`version = 读到的 + 1`，带最新 `P_SHA`。409 → 重读一次再写一次；仍失败 → `errors.md` 追加 `ledger_conflict`，保留 claim，结束。
4. **清理自己的 claim**：重读 `queue.json` 取 `Q3_SHA`；`claims` 只移除 `(path, item.blob_sha, WORKER_ID)` 完全匹配的一条；`version = 读到的 + 1`；写入带 `Q3_SHA`。409 → 放弃（残留 claim 由下一轮 §2.1 / §4.1 接管）。
5. 输出本轮摘要：任务路径、结果文件、各次写入的 commit sha、`Q3_VER`、`processed` 条数、未验证项。

## 8. 第 6 步：失败分支（单次不重试，且必须持久落库）

按顺序执行，任一步 409 都只重读一次再写一次，仍失败则记录后继续下一步，不要中断整轮清理：

1. `errors.md` 追加一行：`- <UTC> | task=<path> | worker=<WORKER_ID> | reason=<code>: <message>`（带最新 sha；文件不存在则新建）。只追加，绝不删除或覆盖已有行。
2. 任务状态改「失败（原因）」（带最新任务文件 sha CAS；失败则跳过）。
3. `processed.json` 追加 `{"path", "blob_sha", ..., "status": "failed", "reason": <code>}`，防止反复触发。
4. `health.json`：`consecutive_failures += 1`、`last_failure_at`、`last_error`；达到 3 → `paused=true` 并写 `paused_at`。带 `H_SHA` CAS。
5. §9 补偿清理。
6. 摘要明确「本轮失败，已记录；若已熔断需人工恢复」。

**以上 4 个文件都必须经 GitHub API 带 sha 写回 `TARGET_BRANCH` 并回读确认；只写本地工作区视为失败记录丢失，必须报错。**

## 9. 第 7 节：补偿清理（claim 释放）

- 只删除 `worker == WORKER_ID` 且 `(path, blob_sha)` 完全匹配的那一条 claim。
- 绝不删除他人 claim，绝不改写 `items` / `blocked`。
- 写队列带最新 sha，`version + 1`；409 → 放弃，下一轮 §2.1 / §4.1 会接管自己的残留 claim。

## 10. 硬边界（违反即停止并等待人工确认）

- 禁止删除任何文件或产生任何 Git 删除类型变更。
- 禁止调用付费 API、采购、支付、部署、发布、上架、外部发信或向外部系统发送数据；禁止使用或写入任何密钥/令牌。
- 禁止修改仓库设置、协作权限、分支保护、Secrets，禁止修改 `.github/workflows/` 下任何文件。
- 禁止执行分配给 Grok、DeepSeek、Muse 的任务；禁止重跑历史任务。
- 只允许写入：`tasks/*.md` 的状态字段、`results/*.md`（新增）、`automation/state/{queue,processed,health}.json` 与 `errors.md`。
- 任何需要额外授权的情形：不执行，写「待人工确认」，结束。

## 11. 本轮摘要模板（必须输出）

```
方案 A 消费者 v2.2 | branch=<TARGET_BRANCH> | worker=<WORKER_ID> | <UTC>
结论：<执行完成 / 恢复完成 / 无任务跳过 / 冲突放弃 / 失败已记录 / 已熔断>
任务：<path 或 无>  claim: <新增/复用/续租/接管/清理/未创建>  queue: v<起>→v<止>
恢复候选：<0/1/... 条；来源 queue_item / residual_claim>
幂等门禁：<未命中/recovered_after_execute/recovered_after_result/recovered_after_terminal/content_changed/resume_in_progress>
写入：results=<路径或 无>  status=<进行中→待审核 / 失败>  processed=<条数>  claims=<剩余条数>
commit：<sha1, sha2, ...>
不变式自检：I1..I13 <全部成立 / 违例项>
未验证/未做：<列表>
```
