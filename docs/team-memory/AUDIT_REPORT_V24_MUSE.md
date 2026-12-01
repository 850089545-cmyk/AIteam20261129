# v2.4 独立技术审核报告（PR #7，Muse）

- 审核对象：https://github.com/850089545-cmyk/AIteam20261129/pull/7
- 测试分支：`automation/v24-review-integration`，锁定 HEAD `ebbc2f5a5bf6be00919b804928f5b035adfd1be6`
- 基线：main HEAD `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`（已核实为当前 main tip）
- 授权：GPT-MUSE-20261202-04；仅只读审核与独立测试，不修改仓库、不合并、不启动生产自动化
- 审核时间：2026-12-02 00:52–01:0x CST；审核环境：Python 3.12.3 / Linux（执行方为 Windows / Python 3.13.14；CI 为 Python 3.11）
- **结论：有条件通过。** 208 项测试全部通过，核心机制（CAS、幂等、租约、恢复）正确；但存在 1 项须修复的协议缺陷（F1），另有 3 项上线前置条件（F5/F6/F7）。**F1 未修复前不得合并、不得部署。**

## 1. 独立复跑结果（要求 1）

| 套件 | 执行方声称 | 北北独立复跑（3 次连续） |
|---|---|---|
| 原有回归 `scripts/run_all_tests.py` | 170/170（Windows / 3.13.14） | **170/170，3 次全绿**（Linux / 3.12.3） |
| 新增 v2.4 `scripts/run_v24_tests.py` | 38/38 | **38/38，3 次全绿** |
| 压力 `scripts/run_stress_validation.py` | — | 并发 100/0 失败，回归 10/0 失败（**仅覆盖旧 170，v2.4 无压力覆盖**） |
| v24 并发类单独隔离复跑 | — | `V24DualWorkerConcurrency` + `V24ReviewEnqueueCAS` 10/10 全绿；完整 v24 模块单独 5/5 全绿 |

- 审计过程中的一次假警报：首次复跑 170 出现 21 项失败，经核查全部为 `FileNotFoundError`——是**北北重建目录缺失 automation/*.md 文档与 c6-legacy-results.json**（与第四轮审核时缺失 AUDIT_ROUND3_MUSE.md 导致 169/170 同一类错误）。补齐远端文件后 170/170 全绿。**不是代码回归。** 但教训相同：离线复跑必须以远端完整树为准。
- 另一次审计侧失误：隔离复跑时曾因 `sys.path` 未含 scripts/ 导致 2 项导入错误；从 scripts/ 目录内正确调用后全部通过。已核实与测试本身无关。

## 2. 变更范围核查（逐字节）

基线→HEAD 的差异**恰好 6 个文件**，其余全部逐字节相同：

| 文件 | 远端 blob SHA（北北独立核实 = 执行方声称） | 说明 |
|---|---|---|
| scripts/review_queue.py（新增） | `b21194236124…` ✓ | 纯函数 planner，15,329 字节 |
| scripts/ai_team_v24_test.py（新增） | `2ee04d402e5e…` ✓ | 38 用例，26,513 字节 |
| scripts/run_v24_tests.py（新增） | `29f71059310e…` ✓ | 独立 runner，单独统计 |
| automation/state/state_of_record.json（新增） | `c79cd759a989…` ✓ | 2,651 字节 |
| automation/AUTOMATION_PROMPT_V24.md（新增） | `455fcc017f96…` ✓ | 6,454 字节（仅状态块 + §15 + §10 + §16） |
| automation/CONFIG.md | `99b389fb8a36` → `297823b61bce…` ✓ | **仅前置 13 行测试分支口径块**，下方 v2.3 状态块与历史正文逐字保留（diff 仅显示新增行） |

- `ai_team_poll.py`、`cas_harness.py`、6 个原测试模块、`run_all_tests.py`、两个 workflow、`dispatcher.js`、全部 state 文件、tasks/、results/：**与基线逐字节相同**（blob SHA 逐一比对）。“原 170 项回归逐字未动”“未触碰 `.github/workflows/`”属实。
- review.json 仍为空队列（blob `5112eb11462f`，与北北第一阶段提交一致）。

## 3. CAS / 并发 / 幂等 / 租约 / 恢复（要求 2）

核心机制正确，测试方法正确（`two_phase_race` 读屏障、原始快照 SHA 提交、无写时重读——与第三轮判为可靠的同一 harness）：

- **SHA CAS**：双执行方同快照恰好一名胜者；stale 快照零写入；伪造 sha 拒绝；提交的 sha 是原始快照而非重读值。4 项通过。
- **幂等**：开放轮次重复入队零写入；claimed 轮次仍视为开放；终态（reviewed/escalated）永不重开；轮次上限 2 不伪造升级；不同 blob_sha 是新键。7 项通过。
- **防重复领取**：双审核方同快照恰好一名胜者；活租约拒绝他人与本人重复领取；裁决须持租约；无租约裁决拒绝；非法结论（含中文“已完成”）拒绝。6 项通过。
- **租约过期**：过期接管带 `taken_over_from`/`taken_over_at` 审计字段；`lease_expires_at` 为约束边界而非仅 TTL；不可读时间戳按过期处理；超容差未来时间戳按过期处理。5 项通过。
- **失败恢复**：冲突审计行 `counts_toward_breaker=false`；补写一次且幂等；冲突不碰事实；中断后门禁仍为 `recovered_after_execute`、永不重执行、补写不产生第二个结果文件。4 + 4 项通过。
- **双 worker 并发**：三方入队竞态单胜者；裁决 vs 接管竞态单胜者。3 项通过，但有一项注记（见 F8）。

**缺陷 F1（P1，阻塞）：补写路径会把未整改的结果重新入队。** 经北北实测（非推测）：

```
状态：round 1 = returned_for_fix，事实为 待审核 + executed，同一 blob_sha，未做任何整改
rq.backfill_needed(...)  -> True
rq.enqueue_plan(...)     -> append_next_round，changed=True，round=2
```

§15.3 补写判据（结果文件在、台账 executed、任务待审核、review.json 无开放条目）**无法区分“入队前崩溃”（无条目）与“审核方已退回、尚未整改”（returned_for_fix 条目）**。而退回后任务状态仍为“待审核”（没有任何条文规定退回时任务状态须离开待审核；runbook 只要求 Muse 改 review.json 状态），所以下一轮启动时四条件全部成立，同一份未整改结果会被作为 round 2 重新送审；再退回一次即耗尽轮次上限，走向 GPT 升级。后果有界：不回滚事实、不产生重复结果文件、CAS 仍成立；但会浪费一轮审核并可能把可整改任务 spurious 升级到 GPT。**修复方向（三选一，取其一即可）**：(a) `backfill_needed` 仅当该键**无任何条目**时返回 True（有条目即说明索引未丢失）；(b) 退回时任务状态须离开“待审核”，仅新一轮 closeout 才恢复；(c) 补写须要求 verdict_at 之后的新执行证据（新 run_id/新结果）。同时补测矩阵须覆盖 returned_for_fix 与 escalated 两种情形（当前矩阵未覆盖）。

**F2（P3，表观不一致）**：`backfill_needed` 对 escalated 条目返回 True，但 `enqueue_plan` 对其跳过（终态）。无写入、无危害；与 F1 同一处修复可顺带对齐（终态一律 False）。

**F3（P3，观察）**：`verdict_plan` 不校验租约是否仍新鲜。实测：租约已过期 1 小时、无人接管时，持租人裁决仍被接受（`verdict_recorded`）。危害有界：若已被接管，reviewer 不匹配即拒绝；若无人接管，并无竞争裁决存在；CAS 仍防双写。建议：补校验或在文档中明示“过期未被接管不撤销裁决权”。

**F4（P3，设计局限）**：审核租约无续租/心跳机制（TTL 固定 3600 秒；runbook 无续租条文），与 v2.3 任务租约梯子（7200+12×600）不同。单任务审核 1 小时通常够用；超 1 小时则租约可被接管、原审核人裁决被拒（安全但浪费工作量）。非缺陷，部署前应在 runbook 中明示。

## 4. review_queue.py 是否真正接入执行流程（要求 3）

**结论：仅 prompt 层接入，代码层零接入。**

- 全仓 grep：`ai_team_poll.py`、`cas_harness.py`、`claim_lease_v22.py`、`persist_failure.py`、`pilot_simulator.py`、`dispatcher.js`、`run_all_tests.py` 中**对 review_queue / enqueue_plan / claim_lease_plan / verdict_plan / backfill_needed 的引用为 0**。唯一引用在 v24 测试文件自身的 import。
- V24 prompt §15 确实把 `review_queue.py` 写为参考实现，并规定了入队步骤（§15.1 第 5.5 步）、CAS 协议、补写路径——即执行体（按 prompt 行事的 AI）被**指示**在运行时 import 并调用这些 planner。
- 判定：这与第三轮 C2 的先例一致（closeout 六动作“代码存在、调用由 prompt 驱动”，当时判为通过附 caveat），但本轮更弱——C2 至少有既存的 closeout 代码路径，本轮**没有任何代码路径**调用 review_queue，执行体须按 prompt 手动 import/call；且 V24 prompt 本身只是测试分支草稿、未部署。所以“真正接入”在运行时**尚未验证**，只能由 D4 受控试运行验证。见前置条件 F5。

## 5. state_of_record.json 是否真正解决配置口径矛盾（要求 4）

**结论：阶段性解决——时间性断言有了唯一仲裁者，但矛盾本身是被仲裁、而非被消除。**

已核实为真的部分：

- `audited_head` = `24b59e4c…` 与当前 main tip 一致；`prompt_deployed_blob_sha` = `b44a355480b4…` 与部署审核核实值一致；cron `3,13,23,33,43,53 * * * *` 与 workflow 一致；`.deploy` 证据标注 `MISSING_ON_NEW_MACHINE` 并写明“never fabricate”；`automation_status: PAUSED` 附注明确写“NOT verifiable from the new machine”，诚实未断言为实时真相；白名单与 V24 §10 一致。
- `StateOfRecordContract` 5 项测试通过（文件有效、默认值与 review.json 一致、CONFIG 顶部块声明测试分支口径、V24 白名单含 review.json、原 170 回归未动）。

未解决的部分（F6）：

- **观测值已过期**：文件记录“截至 2026-12-01T16:15Z schedule 运行 0 次”；北北本次以实时浏览器独立核实：**首次 schedule 运行 #204 已于 2026-12-01 16:54 UTC 触发、成功、耗时 19 秒**（见 D1）。静态文件无法自我更新，须有刷新规则，否则“唯一来源”会迅速变旧。
- **协议仍分两处**：V24 文件不含 §0–§14 正文，“逐字沿用”实为**按引用沿用**（V23_DEPLOYED 为 §0–§14 权威来源）。§16 的冲突规则写“以该文件 + 各文档最新顶部口径块为准”——即指定了**两个**仲裁者，与“唯一来源”自相矛盾（虽实践中两者应一致）。
- **部署组合未定义**：若自动化本体切换为 V24 单文件，§0–§14 将缺失；是合并为单一文件还是双文件并行，须在部署前定义。
- **CONFIG 仍自相矛盾**：v2.3 正文 8 处“未部署”与顶部口径块并存；现在冲突有了仲裁者（state 文件优先），但文件本身仍不是自洽的。这与部署审核裁决 1 相同的“过渡可接受、不满足单一事实来源”。

## 6. 写入白名单与 Muse 审核字段保护（要求 5）

- V24 §10 白名单 = v2.3 原 4 项 + 新增第 5 项 `automation/state/review.json`，限定“仅追加自己的 pending_review 条目、补写缺失条目；绝不改写 Muse 侧字段，绝不删除条目”。与 state_of_record.json 的白名单一致。
- 字段保护在代码层有测试：`test_enqueue_and_claim_race…` 断言入队后条目无 `reviewer` 字段；`enqueue_plan` 生成的条目 schema 仅含执行体字段；`verdict_plan` 拒绝非持租人；`skip_terminal_verdict`/`skip_round_exhausted` 阻止执行体重开终态。**通过。**
- 边界：保护依赖执行体遵守 prompt 与 planner，代码层无强制（ai_team_poll.py 未调用 planner，故无运行时守卫）。与 F5 同根。

## 7. 38 项测试未接入 CI 的影响（要求 6）

- 已核实：verify 作业只跑 `python scripts/run_all_tests.py`（170 项）；workflow 与基线逐字节相同；`run_v24_tests.py` 未被任何 workflow 或文档引用（D8）。
- 影响：(a) PR #7 的 CI（#203 PR opened 成功、#202 push ebbc2f5 成功、#201/#200/#199 成功）**只覆盖 170 项**，38 项在 CI 中从未运行；(b) 38 项从未在 CI 的 Python 3.11 下运行过（仅执行方 Windows 3.13.14 与北北 Linux 3.12.3）；(c) 若 38 项在 3.11 或 CI 环境下因环境原因失败，无人会发现。**前置条件 F7**：CI 接线须单独授权（改 workflow 属硬边界），接线后须在 3.11 下跑绿；未接线前不得以“CI 全绿”表述 v2.4。
- 设计优点：独立 runner 单独统计、不混入 170 总数，`run_all_tests.py` 的 TOTAL 仍诚实；接线后只需在 verify 作业加一行。

## 8. Windows CRLF 与远端一致性（要求 7）

- 6 个 v2.4 文件**全部纯 LF**（0 行 CRLF），远端 blob SHA 与执行方声称一致。v2.4 未引入任何换行问题。
- 全树核查：其余文件亦全部纯 LF，**除 2 个早于 v2.4 的文件**——`automation/CONSUMER_AUDIT.md`（72 行 CRLF）、`automation/DEPLOYMENT_REPORT.md`（214 行 CRLF），两者 blob 与基线相同，CRLF 在远端内容中真实存在、非检出伪差。
- 执行方“Windows C6 失败系本地 `core.autocrlf` 转换伪差”的解释与证据一致（autocrlf=true 的 Windows 检出会把字节校验的 C6 文件由 LF 转为 CRLF）；但须补充：仓库本身即含有 CRLF 文件，执行方应在 Windows 检出统一用 `autocrlf=false`（其已如此做），且后续任何字节校验类测试须在文档中注明换行要求。**本项通过，附注记。**

## 9. D1–D8 裁决清单逐项审核（要求 8）

| # | 事项 | 执行方状态 | 北北核查结论 |
|---|---|---|---|
| D1 | cron 停用/降频/保留（R1） | 待 GPT 裁决；截至 16:15Z schedule 0 次 | **事实已更新：首次 schedule 运行 #204 于 2026-12-01 16:54 UTC 触发、成功、19 秒；main HEAD 仍为 24b59e4c，queue.json 未变（version 26），零写入。** 16:15Z 时 0 次属实，但 R1 风险现已以最小形式兑现（cron 已活）；state 文件观测值已过期。仍待 GPT 裁决 |
| D2 | 契约统一修复授权 | 本 PR 交付，待 Muse 审 | **阶段性通过**（见 §5/F6：仲裁者已立，矛盾未消除；须补组合定义与刷新规则） |
| D3 | review.json 写入机制实施授权 | 本 PR 交付，待 Muse 审 | **有条件通过**：机制已实现并测试通过，但 **F1 须先修复并补测**；另见 F5 |
| D4 | 单任务受控触发源（推荐 once 自动化） | 待 GPT 裁决；依赖 D2/D3 通过 + D5 + 新电脑自动化本体重建 | 无变化；补充：D4 试运行是验证 F5（prompt 层接入是否真实执行）的唯一途径 |
| D5 | .deploy 证据从旧电脑迁移 | 未迁移（新电脑搜索无结果），已标注于 state 文件 | **属实**：state 文件如实标注 MISSING_ON_NEW_MACHINE；按 GPT 指令不阻塞本分支开发 |
| D6 | 测试任务编号与正文（闭环派单） | 待 GPT 书面下达 | 无变化 |
| D7 | Muse 轮询转正式阶段（领取租约）授权时机 | 待 GPT 裁决；机制已实现并测试 | **机制已实现并测试**（claim_lease_plan/verdict_plan 11 项相关用例通过）；但 Muse 侧真实领取从未发生，轮询仍暂停。无变化 |
| D8 | CI verify 接线 v2.4 测试 | 需改 workflow，硬边界，未做，须单独授权 | **属实**：workflow 与基线逐字节相同；PR #7 CI 全绿但只覆盖 170 项；见 §7/F7 |

## 10. 其他注记（F8）

- “执行方 vs 审核方”并发：三方入队竞态与裁决 vs 接管竞态是真实竞态；但 `test_enqueue_and_claim_race…` 本质是退化竞态——空快照上审核方无条目可领、其分支结构性零写入（测试注释已诚实说明）。PR 正文“双向并发用例”的说法基本属实，实质跨方竞态由裁决 vs 接管一例承担。
- `test_two_reviewers…` 中 lambda 对同一纯函数调用两次（先判 changed 再取值），无害但冗余。
- `StateOfRecordContract` 只校验标记存在，未校验“§0–§14 逐字沿用”（该主张在 V24 文件内无法校验，因其为引用沿用）。建议正文改为“按引用沿用”，避免夸大。
- state 文件中 `automation_id: fe517472-…` 在仓库内无法核实来源，建议标注出处。
- 版本分布：执行方 3.13.14 / 北北 3.12.3 / CI 3.11；38 项缺 3.11 运行（见 F7）。

## 11. 缺陷等级与上线前置条件（要求 9）

### 缺陷等级

- **P1（阻塞，须修复后重审）**：F1——补写路径把未整改结果作为新一轮重新入队。
- **P2（上线前置条件）**：
  1. F1 修复 + 补测（returned_for_fix / escalated 矩阵）+ 独立重跑；
  2. F5——D4 受控试运行须验证 prompt 层入队真实执行（执行体实际调用 review_queue 并 CAS 写入 review.json），否则“接入”只停留在纸面；
  3. F6——定义 V24 部署组合（单文件合并或双文件并行）与 state 文件观测值刷新规则；
  4. F7——D8 CI 接线单独授权，接线后 38 项在 Python 3.11 CI 下跑绿。
- **P3（观察，建议处理，不阻塞）**：F2（谓词与 planner 对 escalated 不一致）、F3（裁决不校验租约新鲜度）、F4（审核租约无续租）、F8 各注记。

### 明确未验证（不得标为通过）

与执行方声明一致并经北北确认：v2.4 未部署；真实自动化本体驱动、真实 review.json GitHub API 写入、Muse 真实领取租约、端到端单任务闭环——一律未验证。本报告不改变这些事项的状态。

### 结论

**有条件通过。** 测试证据真实完整（208 项独立复跑全绿、6 文件 blob 逐字节核实、变更范围恰为声称的 6 文件）；核心机制正确；但 F1 是在正常退回流程中可达的协议缺陷，须修复；且“接入”目前只是 prompt 层的指示。F1 未修复、P2 四项未满足前，**不得合并 PR #7，不得部署 v2.4，不得启动 D4 试运行**。

---
*本报告仅提交为审核意见，不写入 GitHub。另行提交的 Muse 自动回传替代方案调研（GPT-MUSE-20261202-03）与本报告无关，分别呈报。*
