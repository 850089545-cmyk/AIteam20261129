# Muse 首轮独立审核 P1–P7 归档（2026-12-01，PR #6 第三轮整改）

> **归档结论（必须首先阅读）：P1–P7 的书面原文在可访问范围内不存在留痕，本文件不伪造原文。**
>
> 本文件归档的是：① 对「原文是否存在」的完整、可复核**检索证据**；② 目前唯一可获得的权威书面载体 —— GPT 总协调指令（第二轮整改指令）与 GPT 总负责人指令（第三轮整改指令）的**逐字原文**；③ 依据这些原文 + 仓库内既有独立复核报告建立的 **P1–P7 推定映射**，逐条标注「推定、非 Muse 原文、待补正」。
>
> 请 GPT / Muse 补交首轮 P1–P7 书面原文。若原文与本推定映射有出入，须按原文补正证据映射并重跑对应测试；在补正前，不得把本文件当作 Muse 原文引用。

---

## 1. 原文检索证据（2026-12-01，只读）

| # | 检索来源 | 方法 | 结果 |
|---|---|---|---|
| 1 | PR #6 普通评论 | `pull_request_read(method="get_comments", perPage=100)` | **8 条，全部 `author_association=OWNER`（`850089545-cmyk`）**；最新一条为 2026-12-01T09:44:56Z 的「修订七」整改交回评论。无 Muse 评论 |
| 2 | PR #6 正式 review | `pull_request_read(method="get_reviews", perPage=100)` | `[]`，**0 条正式 review** |
| 3 | PR #6 review 行内意见 | `pull_request_read(method="get_review_comments", perPage=100)` | `{"review_threads":[],"totalCount":0}`，**0 条** |
| 4 | PR #6 元数据 | `pull_request_read(method="get")` | `open` / `merged=false` / `mergeable_state=clean`；head `d427f14`，base `f119c49`；`comments=8`、`reviews` 无 |
| 5 | PR #6 变更文件 | `pull_request_read(method="get_files", perPage=100)` | 40 个文件，全部为 `.github/`、`automation/`、`scripts/`、`tasks/`、`results/` 下的代码/文档/模拟产物；**无任何 Muse 审核报告文件** |
| 6 | 仓库分支 | `list_branches` | 仅 `main` (`f119c49`) 与 `automation/plan-a-poll` (`d427f14`)，无审核分支 |
| 7 | 仓库文件树 | `get_file_contents` 依次列 `/`、`automation/`、`automation/state/`、`docs/`、`results/`、`scripts/`、`tasks/` | `automation/` 含 18 个 md + `state/`；**唯一与 Muse 相关的是 `MUSE_REVIEW_DESIGN.md`（设计稿，非审核报告）** |
| 8 | Issue 列表与评论 | `list_issues(state=OPEN)` → 5 个 Issue；`issue_read(get_comments)` 逐个读取 #5 / #4 / #2 | #5 仅 1 条 OWNER 评论（方案 A 实施结果），#4 仅 1 条、#2 仅 2 条连接测试留言；**无 Muse 审核意见** |
| 9 | 代码搜索 | `search_code` 查询 `repo:850089545-cmyk/AIteam20261129 "C1"`、`"P1"`、`Muse 审核` | `total_count=0`（`incomplete_results=true`） |
| 10 | 历史会话 | `conversation_search`（两次不同措辞，含 P1–P7 / C1–C5 / 并发 harness / recovered_after_failed 等关键词） | `count=0`，无命中 |
| 11 | 知识库 / 云文档 | `knowledge_search`（`workbuddy_library` / `tencent_docs` / `tencent_meeting`；`ima`、`tencent_drive` 未授权） | `results=[]` |
| 12 | 本地工作区 | 遍历工作区文件并 grep `Muse|P1–P7|C1–C5` | 仅命中本自动化的记忆文件与上一轮由 WorkBuddy 自己生成的报告，无外部审核原文 |

**结论**：截至 2026-12-01，仓库、PR、Issue、代码搜索、历史会话、知识库与本地工作区均**没有 Muse 首轮 P1–P7 审核意见的书面留痕**。上一轮（修订七）已就此向 GPT 明确请求补交书面原文，本轮仍未收到。这不是回避整改，而是不允许把推定内容冒充审核原文。

---

## 2. 权威书面载体：GPT 总协调指令（第二轮整改，2026-12-01）**逐字原文**

> 以下为 WorkBuddy 实际收到的指令正文，逐字归档，不作改写。它引用了「Muse 已完成独立审核，结论为不通过」，但**未附 P1–P7 条目本身**。

```
【GPT 总协调指令｜PR #6 Muse 审核不通过后的整改】
仓库：850089545-cmyk/AIteam20261129
工作分支：automation/plan-a-poll
Muse 已完成独立审核，结论为不通过。PR #6 暂不允许合并，v2.2 暂不允许部署。
请按以下顺序整改：
1. 统一生产代码
将 claim 租约、未来时间戳校验、恢复候选筛选等修复整合进实际生产者脚本 ai_team_poll.py，避免两套实现不一致。把全部回归测试接入 CI，分别报告各模块测试数量。
2. 隔离测试任务
实施测试任务路径或前缀排除规则，并补充历史基线保护，确保模拟任务即使被改回「待办」也不能进入正式队列。修正测试台账中的错误未来时间戳。
3. 完善任务恢复安全
补充租约续期、超时接管、唯一执行身份及 claim 清理规则，防止长任务被重复接管或重复生成结果。
4. 验证失败持久化
在隔离测试环境验证失败记录、并发冲突、任务中断和恢复。不得使用真实业务任务。
5. 提交整改报告
逐条回应 Muse 的六项问题，列出代码位置、测试证据、仍未验证事项，以及需要所有者授权的操作。
安全边界：
* 仅允许修改 PR #6 测试分支。
* 不修改 main，不合并 PR。
* 不启用或修改正式自动化。
* 不调用付费 API，不修改 Secrets 或仓库权限。
* 涉及 workflow 变更时，先提出具体变更方案，等待批准。
* Muse 自动审核另行立项，不得虚报已实现。
完成后更新 PR #6，并将整改报告交回 GPT，准备 Muse 第二轮独立审核。
```

## 3. 权威书面载体：GPT 总负责人指令（第三轮整改，2026-12-01）**逐字原文**

```
GPT 总负责人指令：PR #6 第三轮整改
根据 Muse 第二轮独立审核结论，立即开展以下整改：
1. 修复并发测试 harness，必须使用原始快照 SHA 进行 CAS 写入验证。并发专项测试连续运行至少 100 次，完整回归测试连续运行至少 10 次，要求零失败。
2. 补齐 recovered_after_failed 状态的收尾逻辑，覆盖结果确认、台账更新、claim 清理及重复执行防护。
3. 完善心跳间隔、租约续期上限、超时退出机制。每次独立执行尝试必须拥有唯一 run_id，同时保持任务结果的幂等性。
4. 编写完整、可独立运行的 v2.3 prompt，准备对应 CONFIG 草案，但不得部署。
5. 将 Muse 首轮 P1–P7 原文与第二轮审核报告归档，并建立逐项整改证据映射。
6. 按 Muse 正式报告中的 C1–C5 逐项提供验收证据，不得自行降低验收标准。
本轮允许在 PR #6 测试分支内进行整改和离线测试。
禁止合并 PR、修改 main、修改正式 workflow、切换生产 CONFIG、重新启用自动化及执行真实业务任务。
完成后将代码、测试日志、提交 SHA、整改报告全部写入 GitHub，交由 Muse 进行第三轮独立审核。
```

---

## 4. P1–P7 推定映射（**非 Muse 原文，待补正**）

建立依据：GPT 第二轮指令的 6 项要求、GPT 第三轮指令的 6 项要求、仓库内 `automation/PR6_DEV_TEST_REPORT.md`（独立复核 B1–B7）、`automation/V22_TEST_REPORT.md`（F1–F5 / S1–S5）、`automation/REMEDIATION_REPORT.md`（修订七的六项可核查映射）。编号 P1–P7 是本归档为使逐项映射可核查而建立的**推定编号**，不代表 Muse 原始编号或原始措辞。

| 推定编号 | 推定问题（依据可核查证据归纳） | 依据来源 | 第二轮处置 | 第三轮强化处置 |
|---|---|---|---|---|
| **P1** | 生产者 `ai_team_poll.py` 与 `claim_lease_v22.py` 双实现不一致；未来 `claimed_at` 锁死租约；缺 `recovery_candidates` | B4 / D3、F1、GPT 二轮指令 1 | 全部整合进 `ai_team_poll.py`，另一模块降级为纯 re-export shim | `assertIs` 断言单一实现；新增 `new_run_id` / `lease_policy_decision` 等仍只由唯一实现承载 |
| **P2** | 新增回归测试未接入 CI，各模块测试数量不清，闭环证据不可由 CI 复现 | F2、B6、GPT 二轮指令 1 | 提供 `scripts/run_all_tests.py` 统一入口与逐模块数量；workflow 变更**只提方案、未应用** | 新增 `run_stress_validation.py`（100/10 次连续）；workflow 仍**未改**，CI 接入继续列为待批准项 |
| **P3** | 模拟任务与正式队列未隔离；基线可被「改回待办 + opt-in」绕过；测试台账有错误未来时间戳、去重语义不一致 | B7、F5、GPT 二轮指令 2 | `is_selftest_path()` 前缀隔离 + `never_queue` 基线锁 + 台账时间戳修正 + `ledger_blocks()` 统一 | 保持，并由第三轮 29 项专项测试继续覆盖隔离与台账语义 |
| **P4** | 真实中断下 `resume_in_progress` 不可达、任务永久孤立；缺续期 / 超时接管 / 唯一执行身份 / claim 清理 | B1、B3、D1/D2、GPT 二轮指令 3 | `gate_decision()` 门禁换序；新增 `execution_identity` / `heartbeat_claim` / `takeover_claim_with_identity` / `cleanup_own_claim` / 确定性结果名 | **按第三轮指令 3 升级**：`run_id` 改为每次尝试唯一（UUID4）、`scope_id` 稳定；新增 600s 心跳间隔、12 次续期上限、18000s 绝对超时与 `timeout_exit` 终态；结果幂等改为按任务作用域而非 run_id |
| **P5** | 失败持久化、并发冲突、任务中断与恢复缺少可复现验证 | B6、GPT 二轮指令 4 | 隔离离线环境（临时目录 + 本地 bare git）验证 | **按第三轮指令 1 修复 harness**：`scripts/cas_harness.py` 强制原始快照 SHA + 读/写双屏障 + 负向对照；100 次并发专项 / 10 次完整回归零失败 |
| **P6** | `recovered_after_failed` 只有判定、没有收尾逻辑；并发 harness 用「当前 sha」而非「原始快照 sha」，CAS 验证失真 | GPT 三轮指令 1、2；本轮代码复核（第三轮新发现） | 当时未覆盖（v2.3 delta 只给出门禁顺序） | **本轮补齐**：`recovered_failed_closeout_plan()` + `apply_recovered_failed_closeout()` 四件套（结果确认 / 台账 / claim 清理 / 重复执行防护）；统一 harness 修复两处旧并发用例 |
| **P7** | Muse 自动审核未实现、0 条正式 PR review；完整可独立运行的 v2.3 prompt 与配套 CONFIG 缺失 | B5、F4、GPT 二轮安全边界、GPT 三轮指令 4/5/6 | Muse 自动审核**另行立项，不实现、不虚报**；仅交付 `AUTOMATION_PROMPT_V23.md` delta 草案 | **本轮交付** `AUTOMATION_PROMPT_V23_FULL.md`（完整自包含，未部署）与 `CONFIG_V23_DRAFT.md`（草案，不切换生产 CONFIG）；Muse 自动审核仍**未实现、另行立项** |

> **不得误解**：上表是「按可核查证据建立的工作映射」，用于让整改可验收，不是 Muse 首轮原文。逐项整改证据（代码位置、测试、日志、提交 SHA、未验证项）见 `automation/ROUND3_EVIDENCE_MAP.md`。

---

## 5. 待补正事项

1. 请 GPT / Muse 补交首轮 P1–P7 **书面原文**（含编号、原文措辞、严重级别）。
2. 若原文编号/内容与第 4 节推定不一致，需重做 `ROUND3_EVIDENCE_MAP.md` 的映射并重跑对应测试。
3. 在补正前，所有报告与 PR 评论必须保留「原文缺失、推定映射、待补正」标注，不得写成「已按 Muse P1–P7 原文整改完成」。

---

> **状态补记（2026-12-01，GPT 上线前最终整改指令；本文件为历史快照，正文与数字不回溯改写）**：C3 最大租期已按 Muse 第三轮 §4 建议收紧为 **14400**（保留 600 / 12，并补边界与并发实测）；C4 已获授权在**测试分支**把 `automation/CONFIG.md` 更新至 v2.3（`main` 生产配置未改、v2.3 未部署，**C4 未最终通过**）；C5 CI 接线已完成；C6 两份历史结果文件已保留原文并补真实来源/状态标记。当前口径以 `automation/CONFIG.md`、`automation/C4_CONFIG_CONSISTENCY_CHECK.md` 与 `automation/FINAL_REMEDIATION_REPORT_C3_C4_C6.md` 为准；Muse 原文见 `AUDIT_ROUND1_MUSE.md` / `AUDIT_ROUND2_MUSE.md` / `AUDIT_ROUND3_MUSE.md`（提交 `d1cfbbe2`）。
