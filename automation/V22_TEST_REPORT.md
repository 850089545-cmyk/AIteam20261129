# 方案 A v2.2 测试报告（2026-12-01）

- 仓库：`850089545-cmyk/AIteam20261129`｜分支：`automation/plan-a-poll`（PR #6，**open / 未合并**）
- 执行体：WorkBuddy（使用已连接的 GitHub 连接器）｜`TARGET_BRANCH` 演练态 = 测试分支；`main` **未修改**
- **总体结论：测试分支上的 v2.2 协议与参考实现验证通过；生产链路仍为「部分启用」，不得标为已上线。**
- **本报告刻意区分「已通过 / 未通过 / 尚未验证」，不把未实现项写成完成项。**

## 0. 本轮范围与边界

用户要求：① 检查并修复 v2 与仓库 v2.1 指令不一致，重点验证中断恢复 / claim 租约 / 重复执行防护 / 并发冲突；② 仅在测试分支安全测试；③ 设计 Muse 独立自动审核并先核查接入能力；④ 清点测试任务/结果并提出保留或隔离方案；⑤ 提交测试报告并更新 PR #6。

**安全边界（全部遵守）**：未合并 PR、未修改 `main`（HEAD 仍 `f119c49`）、未启用或创建任何自动化、未切换任何自动化指令、未调用付费接口、未修改权限/设置/Secrets、未修改 `.github/workflows/`、未删除任何文件、未执行真实业务任务、未使用或写入密钥。涉及「自动化指令切换 / 新增权限」的事项一律**只报告、等待批准**。

> 关于「GPT 已完成初步审核」：本轮只读核查了 PR #6 的 review comments（0 条）、reviews（0 条）、Issue #5 评论（1 条，为方案 A 实施结果）、`automation/` 目录，**仓库内未找到 GPT 审核留痕文件**。因此本轮按用户转述的审核要求推进，不虚构审核结论；请 GPT 在 PR #6 上补充书面意见以便归档。

## 1. 已通过（有证据）

### 1.1 差异核对与新发现的真实缺陷

| # | 项 | 结果 |
|---|---|---|
| 1 | v2（已部署）vs v2.1 差异 | 复用 `AUTOMATION_CONSISTENCY.md` 的 12 项，逐项复核成立 |
| 2 | **新缺陷 A：恢复路径仍不可达** | v2.1 §3 只遍历 `Q_ITEMS`；生产者 `preserve_claims()` 会把 claimed 任务移出 `items`。中断后队列为 `items=[] + 残留 claim`，§2 第 4 步却输出「队列为空，跳过」→ **死锁依旧**。本地复现输出 `v2.1 §3 walks Q_ITEMS only -> candidates = 0`；`CLOSURE_TEST_REPORT.md` 的 R1–R9 未先跑「生产者重扫」，测的是理想态 |
| 3 | **新缺陷 B：未来时间戳锁死租约** | v2.1 `claim_is_stale()` 用 `(now-at)>=ttl`，未来 `claimed_at` 使 age 为负 → 判活租约。现网证据：`queue.json.generated_at=2026-12-01T12:22:00Z` 而当时 UTC ≈ `06:55Z`（UTC+8 墙上时间加 `Z`）。复现：`t+0h/t+3h` 均为 `other_fresh`，`t+10h` 才 `other_stale` |
| 4 | **新缺陷 C：畸形队列重复 claim** | 新增测试发现重复 `(path, sha)` claim 会产出多个恢复候选；已在参考实现加去重（I3） |
| 5 | **文档内部矛盾** | `CONFIG.md` 的「状态仅待办/待执行」「进行中 30 分钟标阻塞」「结果 `<ID>-<UTC>.md`」「v2.1 已实现并验证」四处与 v2.2 冲突，本轮已修正 |

修复交付：`automation/AUTOMATION_PROMPT.md` 升级 **v2.2**（新增 §2.1 候选集构造、I13 恢复不变式、`CLOCK_SKEW_TOLERANCE_SECONDS=300`、修正 §2 第 3 步「台账为空」措辞歧义、摘要增加「恢复候选」行与 I1..I13 自检）；`scripts/claim_lease_v22.py` 提供可执行参考实现；`CONFIG.md` / `AUTOMATION_CONSISTENCY.md` 同步。

### 1.2 离线测试（本地 Python 3.13，纯离线、无 API）

| 套件 | 结果 |
|---|---|
| `scripts/ai_team_poll_test.py`（原有，45 项） | **45/45 通过**（回归未破坏） |
| `scripts/ai_team_recovery_test.py`（本轮新增，24 项） | **24/24 通过** |
| 合计 | **69/69 通过** |

24 项分布：`FutureTimestampLease` 6（未来时间戳 / 容差内仍为活租约 / 缺失或畸形 / 接管审计字段 / 续租 `renewed_at` / 他人活租约不可抢）、`RecoveryCandidates` 8（空 items 恢复、他人活租约不返回、过期接管、未来时间戳仍可恢复、已在 items 不重复、输入不变、畸形去重、完整生产者→恢复链路）、`IdempotencyGates` 7、`ConcurrentConflict` 3（真实线程 + 文件级 blob sha CAS）。

- 真实任务 `dry-run`：`items=[]`、`blocked=[]`、`claims=[]`，6 个模拟任务与 3 个历史任务全部按预期跳过。
- 收敛后重扫：`DRY-RUN: payload_unchanged=True`（队列字节不变、version 不增）。

### 1.3 测试分支真实 GitHub API 安全演练（S1–S5）

演练对象为**已终态的既有模拟任务** `tasks/zz-selftest-claim-recovery.md`（状态「待审核」，processed 有 executed，结果文件已存在）。**未新建任何任务文件、未新建任何结果文件、未执行任务正文**。所有写入均带**读到的** blob sha。

| 步骤 | 动作 | 返回 blob sha / 结果 | 本地预算 | commit |
|---|---|---|---|---|
| S1 | 构造中断态：`items=[]` + 一条 `claimed_at=2026-12-01T20:00:00Z`（未来时间戳）残留 claim，v23→v24 | `6f3c845b89ba2bee55120f683884e1c1e3035ca0` | 一致 | `8d6169b` |
| S2 | 用**过期 sha** `8180d3ab…` 抢写（模拟并发） | **真实 409**：`provided SHA 8180d3ab… is stale. Current file SHA is 6f3c845b…`，零写入 | 命中 | — |
| S2b | 回读确认 | 仍 v24、1 条 claim、sha `6f3c845b…`，未被覆盖 | 一致 | — |
| S3 | 续租自己的过期 claim（写 `claimed_at`/`renewed_at` 为真实 UTC），v24→v25 | `5bc2fa9ecfd50ccb51c4c434d866ad817656212f` | 一致 | `61a119b` |
| S4 | `errors.md` 追加 1 行恢复留痕（只追加，不计熔断） | `359ff61459e90d89c931d56df3c37968cbcc8939` | 一致 | `d24ef23` |
| S5 | 幂等门禁命中后只清自己的 claim，v25→v26 | `4222bdc160ecb207431840f7e5c4722fbe34b2fc` | 一致 | `834003b` |

**4 次成功写入的返回 sha 与本地预算逐字一致；1 次过期 sha 写入被 GitHub 真实 409 拒绝且零写入。**

### 1.4 四项重点验证结论

| 重点 | 结论 | 关键证据 |
|---|---|---|
| **任务中断恢复** | **通过（v2.2 语义）** | 在真实 S1 快照（`items=[]` + 残留 claim）上，`recovery_candidates()` 返回 1 条 `own_stale` 候选；而 v2.1 的候选集为 0。证明 I13 修复了不可达死锁 |
| **claim 租约** | **通过** | 同一快照：v2.1 `classify_claim = own_fresh`（判活租约、不可恢复）；v2.2 `= own_stale`（无效租约、可恢复）。续租写入 `renewed_at`，他人活租约不可抢（离线 6 项） |
| **重复执行防护** | **通过** | `already_executed = True`；`find_prior_result = results/zz-selftest-claim-recovery-69161cee42d4.md`；任务状态「待审核」为终态 → 门禁命中 `recovered_after_execute/terminal`，**不执行正文、不新建结果、不改状态**。回读确认 results 仍 4 个文件、任务 sha 仍 `34b7483f…`、processed sha 仍 `69f040a4…` |
| **并发冲突** | **通过** | 真实 API 409（S2）+ 离线双消费者同快照「恰好 1 成功 / 1 冲突」、`version` 只 +1、items 一字未变；生产者重扫保留 in-flight claim |

### 1.5 完整性与 CI

- 收敛状态：`queue.json` v26，`items/blocked/claims` 全空；`health.json` 仍 `consecutive_failures=0, paused=false`（sha `b52c31f3…` 未变）；`processed.json` v6 / 5 条（sha 未变）；`baseline.json` 未改。
- 提交类型抽查：`a00f3c1` → `status=added`；`d24ef23` → `status=modified, additions=1, deletions=0`；`834003b` → `status=modified`（JSON 行级删除 claim 条目，**非文件删除**）。**无任何 `removed` 类型变更、无删除文件**。
- `main` HEAD 仍 `f119c49e…`（2026-11-30 02:39:40Z），零新增提交；PR #6 `open / merged=false / mergeable_state=clean`，base `f119c49`。
- CI（PR head 触发）：`verify = success`（2 次运行 `46599159187` / `46599152376`），`queue = skipped`（非 schedule 事件，符合设计）。

## 2. 未通过 / 未修复（如实标注，不得标为通过）

| # | 项 | 状态与原因 |
|---|---|---|
| F1 | **`scripts/ai_team_poll.py` 未就地修复** | 其 `claim_is_stale()` 仍有未来时间戳缺陷、且无 `recovery_candidates()`。它是**生产者脚本**，`run()` 不调用这些 claim 辅助函数（已核实），故不影响当前生产者行为；修复语义由新增 `scripts/claim_lease_v22.py` 承载。存在 **C/D 双参考实现**，合并前需同步（需所有者批准，属整体重写 730 行文件） |
| F2 | **新增 24 项测试未接入 CI** | `verify` 作业只执行 `scripts/ai_team_poll_test.py`。挂入需修改 `.github/workflows/ai-team-poll.yml`，受硬边界禁止，本轮未做。24 项为人工本地执行，非 CI 验证 |
| F3 | **v2.2 指令未部署** | 现有自动化 `fe517472-…` 仍跑 **v2**。切换属「修改现有自动化指令」，按用户要求**先报告、等待批准**；本轮未创建/修改/启用任何自动化 |
| F4 | **Muse 自动审核未实现** | 仓库与平台两侧核查均无可用的 Muse 自动调用接口；`MUSE_REVIEW_DESIGN.md` 只是设计稿。审核通过/退回修改状态、审核记录文件、反馈 GPT 通道全部未实现（详见该文档第 5 节） |
| F5 | **测试产物隔离方案未实施** | 本轮只清点并提交 `SELFTEST_ISOLATION.md` 方案，未改 `baseline.json`、未建归档目录、未删除/移动任何测试任务或结果文件 |
| F6 | **历史报告中的过时结论未追溯改写** | `PROMPT_V2_TEST_REPORT.md`、`CLOSURE_TEST_REPORT.md`、`CONSUMER_AUDIT.md` 等仍描述 v2/v2.1 与「30/30、45/45」，其中「v2.1 已实现并验证」已被本轮证伪（恢复路径不可达）。这些是历史原文，按惯例不改写；请以本报告与 `AUTOMATION_CONSISTENCY.md` 为准 |
| F7 | **真实 API 演练不是自动化本体执行** | S1–S5 由 WorkBuddy 按 v2.2 语义手工驱动 GitHub API，不是每小时自动化触发；与历次 E2E 的限制相同 |

## 3. 尚未验证（不得标为通过）

1. v2.2 自动化**真实驱动**消费者流程；`schedule` 定时触发；`queue` 作业写队列 + 自动提交（至今所有 `queue` 作业均 `skipped`）。
2. workflow 的 `if: failure()` 持久化步骤在**真实 Actions runner** 上的执行（此前只在本地 bare origin 回放等价 git 语义）。
3. 真实业务任务链路（本轮只操作已终态的模拟任务，未执行任何业务正文）。
4. 极端并发：两个进程在同一毫秒同时提交且都成功；本轮只验证「陈旧 sha 被 409 拒绝」。
5. `results/` 旧时间戳文件的 `find_prior_result()` 定位（两个旧文件缺 `task=`/`blob_sha=` 标记且非确定性命名，见隔离方案 R2）。
6. Muse 相关全部链路（见 `MUSE_REVIEW_DESIGN.md` 第 5 节）。
7. 「合并 PR #6 后 main 上的真实运行」——PR 仍未合并，main 上 `automation/state/queue.json` 仍不存在，自动化按设计每轮零写入跳过。
8. GPT 初步审核的书面结论（仓库内未找到留痕）。

## 4. 需先报告、等待批准的事项（本轮一律未执行）

1. **切换自动化指令**：把 `fe517472-…` 的 prompt 整体替换为 v2.2（保持 `TARGET_BRANCH=main`）—— 属修改现有自动化。
2. **脚本同步**：把 `claim_lease_v22.py` 的修复合入 `ai_team_poll.py`，消除双实现。
3. **CI 接入**：把 `ai_team_recovery_test.py` 挂入 `verify` —— 需改 `.github/workflows/`（硬边界）。
4. **隔离方案实施**：方案 A（baseline 追加 6 个模拟任务 sha）+ B（归档副本）+ C（生产者前缀白名单），涉及配置文件与脚本变更。
5. **Muse 相关**：确认 Muse 产品身份、新增独立自动化、扩展写入白名单到 `reviews/`、配置 Secrets / 权限、评估付费接口、建立对 GPT 的反馈通道。
6. **合并 PR #6**（用户明确禁止本轮合并）。

## 5. 本轮提交清单（测试分支）

| commit | 内容 |
|---|---|
| `702aeb9` | `AUTOMATION_PROMPT.md` → v2.2（I13 / §2.1 / 时钟容差 / I1..I13 摘要） |
| `a00f3c1` | 新增 `scripts/claim_lease_v22.py`（修复后的参考实现） |
| `204f0bb` | 新增 `scripts/ai_team_recovery_test.py`（24 项） |
| `b50b51f` | `AUTOMATION_CONSISTENCY.md` 更新（12 + 2 项差异、待批准项） |
| `3618f9b` | `CONFIG.md` 修正 4 处矛盾 + §4.2 恢复候选 |
| `8d6169b` | S1 队列 v23→v24（中断态 + 未来时间戳） |
| `61a119b` | S3 续租 v24→v25 |
| `d24ef23` | S4 `errors.md` 追加恢复留痕 |
| `834003b` | S5 清 claim、收敛 v25→v26 |
| `e455a22` | 新增 `MUSE_REVIEW_DESIGN.md`（设计稿，未实现） |
| `98e6d1e` | 新增 `SELFTEST_ISOLATION.md`（方案，未实施） |
| 本文件 | `V22_TEST_REPORT.md` |

## 6. 结论

本轮把「v2/v2.1 恢复路径不可达」与「未来时间戳锁死租约」两个真实缺陷定位、复现、修复到 v2.2 指令与参考实现，并在测试分支用真实 GitHub API 跑通恢复、续租、409 冲突、幂等收敛四类路径；69/69 离线测试通过；但 **v2.2 未部署、新测试未入 CI、主脚本未同步、Muse 自动审核未实现、隔离方案未实施、PR 未合并**。因此方案 A 仍为**部分启用**，等待所有者与 GPT 审核及上述批准事项。
