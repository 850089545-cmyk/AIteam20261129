# PR #6 第三轮整改报告（Muse 第二轮审核后｜2026-12-01）

- 仓库：`850089545-cmyk/AIteam20261129`｜分支：`automation/plan-a-poll`（**仅此分支**）
- PR #6：`open` / `merged=false` / `mergeable_state=clean`；**未合并、未改 `main`、未部署 v2.2、未部署 v2.3**
- 执行体：WorkBuddy，普通聊天窗口（非每小时自动化）；远端写入仅经已连接的 GitHub 连接器
- 现有每小时自动化 `fe517472-…`：**PAUSED**，prompt 正文仍为 **v2**、未改动、未重新启用；本轮未创建、未修改任何自动化
- 边界：未改 `.github/workflows/`、未切换生产 `CONFIG.md`、未改仓库设置/权限/Secrets、未删除或移动任何文件、未调用付费 API、未使用或写入密钥、未执行任何真实业务任务

> ## ⚠️ 事实更正（2026-12-01，第三轮补正批次）——本段优先于下文任何推定表述
>
> 本文件初稿写「**没有 Muse 首轮 P1–P7 原文，也没有第二轮正式审核报告与 C1–C5 原文**」「P1–P7 / C1–C5 均为推定映射」，**该前提现已不成立**。仓库所有者已于提交 `f85f3bed7e91af3acaedd27c0ae63cd56fadb158`（2026-12-01 10:25 UTC）完成审核资料归档：
>
> - `automation/AUDIT_ROUND1_MUSE.md` —— Muse 首轮 P1–P7 原文，结论「审核不通过」
> - `automation/AUDIT_ROUND2_MUSE.md` —— Muse 第二轮报告原文（N1–N6、C1–C6），结论「有条件通过」
> - `automation/ACCEPTANCE_CONDITIONS_C1_C5.md` —— **正式验收条件 C1–C5**
> - `automation/MUSE_REVIEW_ACCESS_PLAN.md` —— Muse 自动审核接入方案（另行立项）
>
> GPT 总负责人已直接读取上述正式条件。因此本文与 `ROUND3_EVIDENCE_MAP.md` 中一切「原文不可得 / 推定映射 / 待补正」的表述**作废**；`MUSE_ROUND1_P1_P7_ARCHIVE.md` 与 `MUSE_ROUND2_REPORT_ARCHIVE.md` 是当时的检索留痕，**不得替代 Muse 原文**。
>
> **正式 C5 的定义是「批准并应用 CI 接线方案，并在 PR head 拿到 GitHub Actions / Python 3.11 的 `verify=success` 绿灯」**，不是初稿 §1 / §6 所写的「归档 + 证据映射 + 落库」。C5 本轮**等待所有者授权，未执行**。
>
> **权威结论请以 `automation/ROUND3_ACCEPTANCE_REPORT_C1_C4.md`（C1–C4 补正后交 GPT 总负责人的报告）与 `automation/ACCEPTANCE_CONDITIONS_C1_C5.md` 为准。本文件仅保留为第三轮初稿的过程记录，不得单独用于宣告验收通过。**

---

## 0. 六项指令逐条结论

| # | GPT 第三轮指令 | 结论 | 主要交付 |
|---|---|---|---|
| 1 | 修复并发测试 harness，必须使用原始快照 SHA 做 CAS；并发专项连续 ≥100 次、完整回归连续 ≥10 次、零失败 | **已完成** | `scripts/cas_harness.py`；修复 2 处旧 harness；`scripts/run_stress_validation.py`；压力日志 |
| 2 | 补齐 `recovered_after_failed` 收尾（结果确认/台账更新/claim 清理/重复执行防护） | **已完成** | `recovered_failed_closeout_plan()` + `apply_recovered_failed_closeout()`；9 项专项测试 |
| 3 | 心跳间隔、续期上限、超时退出；每次尝试唯一 `run_id`；保持结果幂等 | **已完成** | 600s / 12 次 / 18000s / `timeout_exit`；`new_run_id()`（UUID4）；`scope_id` 稳定；结果路径按 `(path, blob_sha)` |
| 4 | 完整可独立运行 v2.3 prompt + 对应 CONFIG 草案，**不得部署** | **已完成（未部署）** | `AUTOMATION_PROMPT_V23_FULL.md`（12,000+ 字符，自包含）；`CONFIG_V23_DRAFT.md` |
| 5 | 获取 Muse 首轮 P1–P7 原文与第二轮 C1–C5 正式验收条件，逐项核对并提供整改证据 | **原文已取得（`f85f3be`）**，初稿「原文不可得」表述作废；逐项核对见补正报告 | `AUDIT_ROUND1_MUSE.md`、`AUDIT_ROUND2_MUSE.md`、`ACCEPTANCE_CONDITIONS_C1_C5.md`、`ROUND3_ACCEPTANCE_REPORT_C1_C4.md` |
| 6 | 按 C1–C4 完成整改、提交报告，等待 CI 接入授权（C5） | **C1 已满足；C2/C3/C4 经补正批次补齐；C5 等待授权** | 见 `ROUND3_ACCEPTANCE_REPORT_C1_C4.md` |

---

## 1. C1–C5 逐项验收证据（严格口径）

| 正式条件（初稿曾误作推定项，现按 `f85f3be` 原文订正） | 验收标准（未降低） | 实际结果 | 证据 |
|---|---|---|---|
| **C1** | 并发 harness 必须 CAS 在**原始快照 SHA**；并发专项连续 ≥100 次；完整回归连续 ≥10 次；**零失败** | 并发专项 **100/100 轮零失败**；完整回归 **10/10 轮零失败**；累计用例执行数见 §2 | `automation/state/round3-logs/ROUND3_STRESS_LOG.md`、`round3_stress.json`（含 SHA-256）、`scripts/cas_harness.py` |
| **C2** | `recovered_after_failed` 四件套全覆盖 | 结果确认（只读、不新建/删除）、台账更新（幂等、不覆盖成功条目）、claim 清理（只清自己）、重复执行防护（`ledger_blocks()=True` 且 `gate_decision()!=execute`）——**9 项测试逐项通过** | `scripts/ai_team_poll.py:1070-1180`、`scripts/ai_team_round3_test.py::RecoveredAfterFailedCloseout` |
| **C3** | 心跳间隔 / 续期上限 / 超时退出 / 唯一 `run_id` / 结果幂等 | 600s 间隔、12 次上限、18000s 绝对超时、`timeout_exit` 终态不重试；50 次尝试 **50 个不同 run_id**；20 次尝试 **1 个结果路径**；超时判定优先于 stale | `scripts/ai_team_poll.py:54-89, 830-930`、`scripts/ai_team_round3_test.py::LeasePolicyAndIdentity`、`ai_team_remediation_test.py::LeaseRenewal` |
| **C4** | 完整可独立运行 v2.3 prompt + 配套 CONFIG 草案，**均不部署** | 自包含 prompt（I1–I13、第 0–7 步、摘要模板、硬边界）与 CONFIG 草案均已交付并通过静态契约测试；生产 `CONFIG.md`、`.github/workflows/` **逐字未改**；自动化 `PAUSED` | `AUTOMATION_PROMPT_V23_FULL.md`、`CONFIG_V23_DRAFT.md`、`ai_team_round3_test.py::StandaloneV23Documents` |
| **C5** | **（正式定义）** 批准并应用 CI 接线方案：`.github/workflows/ai-team-poll.yml` 的 `verify` 作业把 `python scripts/ai_team_poll_test.py` 换成 `python scripts/run_all_tests.py`；其余权限 / schedule / queue / `if: failure()` / 触发器全不动；PR head 在 GitHub Actions **Python 3.11** 上拿到 `verify=success` | **等待所有者授权，本轮未执行**：workflow 逐字未改，Python 3.11 未验证，本轮所有验证均为本地离线（Windows / Python 3.13） | 初稿把 C5 写成「归档 + 证据映射 + 落库」，**与正式条件不符，已作废**；见 `ACCEPTANCE_CONDITIONS_C1_C5.md` §C5 |

**负向对照（C1 的关键证据）**：`ai_team_round3_test.py::test_negative_control_current_sha_protocol_is_defective` 证明旧的「写时重读当前 sha」协议会让两个消费者**同时成功**（无 409、`writes=2`、`conflicts=[]`）；修复后的 `SnapshotStore.cas_write()` 只接受 `read()` 返回的不可变 `Snapshot`，伪造 sha 抛 `ForgedSha`、过期 sha 抛 `StaleSnapshot` 且零写入。两处旧并发用例（`pr6_offline_audit_test.py::IsolatedConcurrency`、`ai_team_remediation_test.py::test_concurrent_claims_have_exactly_one_winner`）已改用统一 harness 与读/写双屏障。

---

## 2. 测试与压力验证结果

> **本节数字为上一批次（`8c8c258` … `73ccb1f`）当时的实测值，保留为过程记录，不是当前总数。** 补正批次新增测试后的真实总数为 **153 项 / 6 模块**，见 `ROUND3_ACCEPTANCE_REPORT_C1_C4.md` §4；按 GPT 指令「新增测试后应如实更新测试总数，不必强行维持 101 项」，未硬编码旧数字。

**逐模块数量（上一批次，`python scripts/run_all_tests.py`）**

| 模块 | 数量 | 说明 |
|---|---|---|
| `scripts/ai_team_poll_test.py` | 45 | 生产者 / CAS / 并发 / 失败熔断 |
| `scripts/ai_team_recovery_test.py` | 24 | 未来时间戳租约 / 恢复候选 / 幂等门禁 |
| `scripts/pr6_offline_audit_test.py` | 16 | 交付契约 / 本地 bare git 回放 / 原始快照 CAS |
| `scripts/ai_team_remediation_test.py` | **18**（+2） | 隔离 / 心跳策略 / 超时终态 / 中断恢复 |
| `scripts/ai_team_round3_test.py` | **29**（本轮新增） | 原始快照 CAS（含负向对照）/ 收尾 / 唯一 run_id / 文档契约 |
| **合计** | **132 / 132 通过，0 失败** | |

**压力验证（`python scripts/run_stress_validation.py --concurrency-runs 100 --regression-runs 10`）**

- 并发专项：**连续 100 次、零失败**（每轮 20 项，累计 **2000 次用例执行**；每轮新建 suite，真实重跑线程竞态；含 100× in-process 原始快照 CAS 回放用例）
- 完整回归：**连续 10 次、零失败**（每轮 132 项，累计 **1320 次用例执行**）
- 实测环境：Python `3.13.14` / `Windows-11-10.0.26100-SP0`；起 `2026-12-01T10:52:51Z`、止 `2026-12-01T10:55:01Z`，总耗时 `130.594s`
- 日志 SHA-256：`27ebec39be9ea6fe1be020225c3064c5317b9500ef776557c1dbe20567086582`
- 逐轮用例数 / 失败数 / 耗时、Python 版本、平台、起止 UTC、日志 SHA-256 全部记录在 `automation/state/round3-logs/round3_stress.json` 与 `ROUND3_STRESS_LOG.md`
- 脚本对 `--concurrency-runs < 100` 或 `--regression-runs < 10` **直接拒绝执行**（退出码 2），防止后续有人悄悄降低标准
- 任一失败轮次使进程返回非零，可直接用于未来经批准的 CI 步骤

**真实任务 dry-run（只读零写入）**：`python scripts/ai_team_poll.py --root . --dry-run` → `items=[]`、`blocked=[]`、`claims=[]`、`payload_unchanged=True`，历史任务 0 入队。

---

## 3. 代码、日志与提交 SHA

本轮落库文件（`automation/plan-a-poll`）：

| 类别 | 文件 |
|---|---|
| 新增脚本 | `scripts/cas_harness.py`、`scripts/ai_team_round3_test.py`、`scripts/run_stress_validation.py` |
| 修改脚本 | `scripts/ai_team_poll.py`、`scripts/claim_lease_v22.py`、`scripts/ai_team_remediation_test.py`、`scripts/pr6_offline_audit_test.py`、`scripts/run_all_tests.py` |
| 新增文档 | `automation/AUTOMATION_PROMPT_V23_FULL.md`、`automation/CONFIG_V23_DRAFT.md`、`automation/MUSE_ROUND1_P1_P7_ARCHIVE.md`、`automation/MUSE_ROUND2_REPORT_ARCHIVE.md`、`automation/ROUND3_EVIDENCE_MAP.md`、`automation/ROUND3_REMEDIATION_REPORT.md` |
| 测试日志 | `automation/state/round3-logs/ROUND3_STRESS_LOG.md`、`automation/state/round3-logs/round3_stress.json` |

**本批次提交 SHA**（均落在 `automation/plan-a-poll`，经 GitHub 连接器 `push_files`）：

| commit | 内容 | 文件数 |
|---|---|---|
| `8c8c2588b748abf8c9487f761c29c107cc344fcf` | 原始快照 CAS harness、唯一 `run_id`、租约策略、`recovered_after_failed` 收尾、修复两处旧并发用例、第三轮专项测试与压力 runner | 8 |
| `f8d4fb2824fb195e99cb8e6d1fcd530aa28b6dbb` | 完整 v2.3 prompt、CONFIG 草案（均未部署）、Muse 两轮归档、逐项证据映射、本整改报告 | 6 |
| `e10cfd141dfd440708f16e11a53a9cc8a0fed925` | 100 次并发专项 + 10 次完整回归压力验证日志（Markdown + JSON） | 2 |
| `<SHA 回填提交>` | 仅把上述三笔真实 SHA 回填进本报告与证据映射，不改动任何代码或测试 | 2 |

> 第 4 笔的 SHA 由该笔提交自身产生，落库后记录在本 PR 的「修订八」评论中；回填不改变任何代码、测试或日志内容，压力验证结果不受影响。

---

## 4. 关键代码位置索引

| 位置 | 内容 |
|---|---|
| `scripts/cas_harness.py:40-170` | `Snapshot` 不可变对、`SnapshotStore.cas_write()`（只接受读到的 Snapshot）、`cas_write_current_sha()` 负向对照、`two_phase_race()` 读/写双屏障、`assert_single_winner()` |
| `scripts/ai_team_poll.py:54-89` | `HEARTBEAT_INTERVAL_SECONDS=600`、`MAX_LEASE_RENEWALS=12`、`MAX_TASK_RUNTIME_SECONDS=18000`、`TIMEOUT_REASON` |
| `scripts/ai_team_poll.py:785-810` | `execution_identity()`（稳定 scope）与 `new_run_id()`（每次尝试唯一，UUID4） |
| `scripts/ai_team_poll.py:830-900` | `heartbeat_due()` / `renewal_budget_exhausted()` / `runtime_exceeded()` / `lease_policy_decision()`（超时优先于 stale）/ `heartbeat_claim(enforce_policy=True)` |
| `scripts/ai_team_poll.py:811-828, 858-877` | 领取与接管写入 `run_id` / `scope_id` / `started_at` / `renew_count=0` 与策略常量 |
| `scripts/ai_team_poll.py:930-1000` | `gate_decision()` 门禁顺序（进行中优先） |
| `scripts/ai_team_poll.py:1000-1180` | `recovered_failed_closeout_plan()` / `write_json_payload()` / `apply_recovered_failed_closeout()` |
| `automation/AUTOMATION_PROMPT_V23_FULL.md` | 完整自包含 v2.3 指令（I1–I13、§3.3 收尾、§6 心跳策略、§11 摘要模板） |
| `automation/CONFIG_V23_DRAFT.md` | v2.3 配置草案（明确「不切换生产 CONFIG」） |

---

## 5. 需所有者 / GPT 授权、本轮一律未执行

1. 把 `scripts/run_all_tests.py` / `run_stress_validation.py` 接入 `.github/workflows/`（**需改 workflow，硬边界要求先提方案等批准**；上一轮已提交单行方案，本轮仍未应用）。
2. 把现有每小时自动化的 prompt 从 v2 切换为 v2.3，或重新启用该自动化（本轮仅保持 `PAUSED`，未改 prompt）。
3. 把生产 `automation/CONFIG.md` 同步为 v2.3（本轮只新增草案，生产 CONFIG 逐字未改）。
4. 合并 PR #6。
5. 给两份旧结果文件补 `task=` / `blob_sha=` 标记（涉及覆盖历史结果文件）。
6. Muse 自动审核立项：产品身份与调用通道、外部/付费调用、独立自动化、写入白名单扩展到 `review.json`/`reviews/`、审核规则批准、数据外发授权、对 GPT 的反馈通道。
7. ~~补交 Muse 首轮 P1–P7 与第二轮正式报告（含 C1–C5）书面原文~~ **已完成**：提交 `f85f3be` 已归档 `AUDIT_ROUND1_MUSE.md` / `AUDIT_ROUND2_MUSE.md` / `ACCEPTANCE_CONDITIONS_C1_C5.md`，GPT 已直接读取正式条件；本项从待办中移除。

---

## 6. 明确未验证 / 未做（不得标为通过）

- v2.3 prompt 与 CONFIG 草案**未部署**；v2.2 亦未部署；生产 CONFIG **未切换**；自动化仍 `PAUSED`。
- `.github/workflows/` **未改**；统一测试入口与 100/10 压力验证**尚未接入 CI**；本轮压力验证为**本地离线执行**（Python 3.13 / Windows），非 GitHub Actions runner。
- 真实 `schedule` Actions run、`queue` 作业写队列、自动化本体真实驱动、真实业务任务链路、真实 GitHub API 同毫秒双写、真实 API 层 `recovered_after_failed` 收尾链路、真实长任务心跳链路——**全部未验证**。
- Muse 自动审核**未实现**（另行立项）；PR #6 仍是 0 条正式 review、0 条 review thread；Muse 第三轮独立审核结论尚未产生。
- ~~Muse 两轮审核原文不可得，P1–P7 / C1–C5 均为推定映射、待补正~~ **已更正**：Muse 两轮审核原文及 C1–C5 正式条件已由 `f85f3be` 归档，推定映射作废；按正式条件复核的结论见 `ROUND3_ACCEPTANCE_REPORT_C1_C4.md`。本报告仍**不声称** C1–C5 全部通过（C4 第 2 项受硬边界约束、C5 待授权）。

---

## 7. 边界自查

- 仅写入 `automation/plan-a-poll`：**未合并 PR、未改 `main`、未改 `.github/workflows/`、未切换生产 CONFIG、未部署 v2.2/v2.3**。
- **未删除、未移动、未覆盖任何已有任务文件 / 结果文件 / 历史报告**；无 Git 删除类型变更（本次全部为新增 + 修改）。
- 未改仓库设置、协作权限、分支保护、Secrets；未调用付费 API、未对外发送、未使用或写入密钥。
- 未执行分配给 Grok / DeepSeek / Muse 的任务；未重跑历史任务；未使用真实业务任务（全部为临时目录 + 内存 CAS + 本地 bare git 的离线仿真）。
- 未创建或修改任何自动化；现有每小时自动化保持 `PAUSED`、prompt 正文保持 v2。
- 所有验证均为离线隔离环境；不得据此声称「已上线」「CI 已接入」或「Muse 已通过」。

---

## 8. 交回 Muse 第三轮独立审核

1. ~~请 GPT 补交 Muse 首轮 P1–P7 与第二轮正式报告（含 C1–C5）书面原文~~ **已由 `f85f3be` 完成归档**；正式条件已按 `ACCEPTANCE_CONDITIONS_C1_C5.md` 逐项复核，补正结论见 `ROUND3_ACCEPTANCE_REPORT_C1_C4.md`。
2. 建议 Muse 第三轮重点核查：`cas_harness.py` 是否真的强制原始快照 SHA（含负向对照）、`recovered_after_failed` 四项收尾是否完整且幂等、唯一 `run_id` 与结果幂等是否解耦、心跳/续期/超时的判定顺序、100/10 次连续零失败日志的真实性与 SHA-256、完整 v2.3 prompt 是否自包含且未部署、本报告所有「未验证」条目是否与事实一致。
3. 审核通过前 PR #6 保持 `open / 未合并`，每小时自动化保持 `PAUSED`。

---

> **状态补记（2026-12-01，GPT 上线前最终整改指令；本文件为历史快照，正文与数字不回溯改写）**：C3 最大租期已按 Muse 第三轮 §4 建议收紧为 **14400**（保留 600 / 12，并补边界与并发实测）；C4 已获授权在**测试分支**把 `automation/CONFIG.md` 更新至 v2.3（`main` 生产配置未改、v2.3 未部署，**C4 未最终通过**）；C5 CI 接线已完成；C6 两份历史结果文件已保留原文并补真实来源/状态标记。当前口径以 `automation/CONFIG.md`、`automation/C4_CONFIG_CONSISTENCY_CHECK.md` 与 `automation/FINAL_REMEDIATION_REPORT_C3_C4_C6.md` 为准；Muse 原文见 `AUDIT_ROUND1_MUSE.md` / `AUDIT_ROUND2_MUSE.md` / `AUDIT_ROUND3_MUSE.md`（提交 `d1cfbbe2`）。
