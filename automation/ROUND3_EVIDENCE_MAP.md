# PR #6 第三轮整改｜逐项证据映射（P1–P7 × C1–C5）

- 仓库：`850089545-cmyk/AIteam20261129`｜分支：`automation/plan-a-poll`（**仅此分支**）
- 生成：2026-12-01（普通聊天窗口，非每小时自动化）
> ## ⚠️ 事实更正（2026-12-01，第三轮补正批次）
>
> 本表初稿写「Muse 首轮 P1–P7 原文、第二轮正式报告与 C1–C5 原文在可访问范围内无书面留痕」「P/C 编号均为推定映射、待补正」，**该前提已不成立**。提交 `f85f3bed7e91af3acaedd27c0ae63cd56fadb158` 已归档 `AUDIT_ROUND1_MUSE.md`（P1–P7 原文）、`AUDIT_ROUND2_MUSE.md`（N1–N6 / C1–C6 原文）、`ACCEPTANCE_CONDITIONS_C1_C5.md`（正式条件）、`MUSE_REVIEW_ACCESS_PLAN.md`。GPT 总负责人已直接读取正式 C1–C5。
>
> 因此：`MUSE_ROUND1_P1_P7_ARCHIVE.md` / `MUSE_ROUND2_REPORT_ARCHIVE.md` 只是当时的**检索留痕**，不得替代 Muse 原文；下表已按**正式 C1–C5 定义**重写，尤其 **C5 是 CI 接线授权 + Python 3.11 `verify=success` 绿灯**，不是「归档 + 证据映射 + 落库」。逐项权威结论见 `ROUND3_ACCEPTANCE_REPORT_C1_C4.md`。
- 所有证据均为**离线隔离测试**（临时目录 + 内存 CAS store + 本地 bare git），**未使用真实业务任务**、未改 `main`、未改 `.github/workflows/`、未切换生产 CONFIG、未重新启用自动化、未合并 PR、未调用付费 API、未使用密钥。

---

## 1. P1–P7 逐项整改证据映射

| 编号 | 整改内容 | 代码位置 | 测试证据 | 日志 | 提交 SHA | 未验证 / 待办 |
|---|---|---|---|---|---|---|
| **P1** | 单一实现：租约/未来时间戳/恢复候选/新增策略全部在 `ai_team_poll.py`；`claim_lease_v22.py` 纯 re-export | `scripts/ai_team_poll.py:54-89, 217-236, 708-1100`；`scripts/claim_lease_v22.py:16-60` | `ai_team_round3_test.py::LeasePolicyAndIdentity.test_shim_still_reexports_the_single_implementation`（6 个新函数 `assertIs` 同一对象）；`pr6_offline_audit_test.py::test_single_claim_implementation_has_no_divergence` | `ROUND3_STRESS_LOG.md` | 见 §4 | 真实 Actions runner 上执行统一脚本 |
| **P2** | 统一测试入口 + 逐模块数量；新增 100/10 连续压力 runner；**workflow 仍未改** | `scripts/run_all_tests.py:19-33`、`scripts/run_stress_validation.py` | `run_all_tests.py` 输出 5 模块逐项数量；`run_stress_validation.py` 拒绝 <100/<10 次（防止降低标准） | `round3_stress.json` | 见 §4 | CI 接入仍需改 workflow → **需所有者批准，本轮未做** |
| **P3** | 模拟任务隔离 + `never_queue` 基线锁 + 台账时间戳修正 + 去重语义统一 | `scripts/ai_team_poll.py:395-445, 708-740`；`automation/state/{baseline,processed}.json` | `ai_team_remediation_test.py::IsolationAndBaseline`（3 项）；`pr6_offline_audit_test.py` 3 项 | `ROUND3_STRESS_LOG.md` | 见 §4 | 两份旧结果文件缺 `task=`/`blob_sha=` 标记，补写涉及覆盖历史结果 → 需授权 |
| **P4** | 门禁换序 + 心跳 600s / 续期上限 12 / 超时 18000s + 每次尝试唯一 `run_id` + 结果幂等 | `scripts/ai_team_poll.py:54-89, 811-930, 897-926`；`AUTOMATION_PROMPT_V23_FULL.md §6` | `ai_team_round3_test.py::LeasePolicyAndIdentity`（10 项）、`ai_team_remediation_test.py::LeaseRenewal`（5 项，含策略与超时终态） | `round3_stress.json` | 见 §4 | v2.3 未部署；真实自动化驱动下的长任务中断恢复 |
| **P5** | 隔离环境失败持久化 / 并发冲突 / 中断恢复；**并发 harness 修复为原始快照 SHA CAS** | `scripts/cas_harness.py`（新增）；`scripts/pr6_offline_audit_test.py::IsolatedConcurrency`；`scripts/ai_team_remediation_test.py::IsolatedRuntimeReplay` | `ai_team_round3_test.py::OriginalSnapshotCAS`（6 项，含负向对照与 100 次 in-process 回放） | `ROUND3_STRESS_LOG.md`（100 次连续） | 见 §4 | 真实 GitHub API 同毫秒双写；Actions runner `if: failure()` 真实执行 |
| **P6** | `recovered_after_failed` 完整收尾四件套 | `scripts/ai_team_poll.py::recovered_failed_closeout_plan` / `apply_recovered_failed_closeout` / `write_json_payload` | `ai_team_round3_test.py::RecoveredAfterFailedCloseout`（9 项：四件套、幂等、成功条目保护、已有结果确认、CAS 落库、他人 claim 不动、状态纠正） | `round3_stress.json` | 见 §4 | 真实 GitHub Contents API 上跑一遍收尾链路 |
| **P7** | 完整可独立运行 v2.3 prompt + CONFIG 草案（均未部署）；Muse 自动审核**另行立项、未实现** | `automation/AUTOMATION_PROMPT_V23_FULL.md`、`automation/CONFIG_V23_DRAFT.md`、本文件、`MUSE_ROUND*` 归档 | `ai_team_round3_test.py::StandaloneV23Documents`（3 项静态契约）、`::ArchiveAndEvidenceMap`（3 项） | — | 见 §4 | Muse 自动审核立项（产品身份、连接器、写入白名单、数据外发授权）；切换 prompt / 切生产 CONFIG / 合并 PR 均需授权 |

## 2. C1–C5 逐项验收证据（严格口径，未降低）

| 正式条件（`ACCEPTANCE_CONDITIONS_C1_C5.md` 原文定义） | 验收标准 | 实际结果 | 证据位置 | 提交 SHA | 未验证 |
|---|---|---|---|---|---|
| **C1** | 修 `test_single_winner_for_simultaneous_claims` 的快照 sha 错误；单测连续 10 次 10/10、模块连续 5 次 5/5、全套连续 3 次通过 | **已满足**：原始快照 CAS harness + 负向对照；单测 10/10、模块 5/5、全套连续 3 次 0 失败；并发专项 100 轮、完整回归 10 轮零失败 | `scripts/cas_harness.py`、`scripts/pr6_offline_audit_test.py`、`scripts/run_stress_validation.py`、`automation/state/round3-logs/*`、补正验收日志 | 见 §4 | 真实 GitHub API 409 并发、Actions runner 连续运行 |
| **C2** | **V23 §3** 写明 `recovered_after_failed` 的 claim / 状态 / 台账 / `errors.md` 四动作；补 ≥1 项离线测试且反向对照成立；代码与文字逐项对齐 | **已补正**：`AUTOMATION_PROMPT_V23.md §3.1` 逐项写明六动作；新增 `errors.md` 审计行（不计熔断）；`ai_team_acceptance_test.py::OfficialC2Closeout` 提供可判定契约 + 反向对照；10 项收尾测试通过 | `AUTOMATION_PROMPT_V23.md §3.1`、`AUTOMATION_PROMPT_V23_FULL.md §3.3`、`scripts/ai_team_poll.py`、`scripts/ai_team_round3_test.py`、`scripts/ai_team_acceptance_test.py` | 见 §4 | 真实 API 收尾链路 |
| **C3** | **V23 §4** 写死心跳间隔 / 续租上限 / 唯一 `run_id` 语义 / **WORKER_ID 重叠防护**；对应离线测试通过 | **已补正**：§4.1 常量 600s / 12 次 / 18000s / `timeout_exit`；§4.2 采用方案 b（`new_run_id()` UUID4 + 稳定 `scope_id`）；§4.3 三层重叠防护 `worker_overlap_decision()`；新增 4 项重叠测试 + 4 项文档契约测试 | `AUTOMATION_PROMPT_V23.md §4`、`scripts/ai_team_poll.py`、`scripts/ai_team_round3_test.py`、`scripts/ai_team_acceptance_test.py` | 见 §4 | 真实长任务心跳链路；C3 建议值（30min / 6 次）与实现值差异待 GPT 裁决 |
| **C4** | ①完整可切换 v2.3 prompt；②**CONFIG 正文同步到 v2.3**；③订正 N6 两处引用错误 | **①已满足**：`AUTOMATION_PROMPT_V23_FULL.md` 自包含（I1–I14、摘要模板、心跳与收尾）。**③已满足**：V23 §6「第 6 节」→「第 8 节」、§0「Issue 仅 5 个」→「Issue #5 仅 1 条评论」。**②未满足**：GPT 第三轮纪律与所有者指令明确「禁止切换生产配置」，故生产 `automation/CONFIG.md` 逐字未改，仅交付 `CONFIG_V23_DRAFT.md`；需 GPT / 所有者裁决 | `AUTOMATION_PROMPT_V23_FULL.md`、`CONFIG_V23_DRAFT.md`、`AUTOMATION_PROMPT_V23.md`、静态契约测试 | 见 §4 | 切换 prompt / 生产 CONFIG / 合并 PR（均需授权）；C4② 需书面裁决 |
| **C5** | 批准并应用 CI 接线方案（workflow `verify` 单行替换）；PR head 在 GitHub Actions **Python 3.11** 上拿到 `verify=success`；diff 只有两行 | **等待 CI 接入授权，本轮未执行**：`.github/workflows/ai-team-poll.yml` 逐字未改、Python 3.11 未验证、无 CI 绿灯。本轮全部验证为本地离线（Windows / Python 3.13） | `ACCEPTANCE_CONDITIONS_C1_C5.md §C5`、`CONFIG_V23_DRAFT.md §11`、补正验收报告 | — | Muse 第三轮独立审核结论（尚未产生） |

> **结论**：C1 满足；C2 / C3 经补正批次满足；**C4 第 2 项受硬边界约束未满足（需裁决）、C5 等待授权未执行**。因此**不得宣告 C1–C5 全部满足**，不得合并、部署或恢复自动化。初稿把 C5 写成「归档 + 证据映射 + 落库」属推定口径，作废。

## 3. 测试模块数量（`python scripts/run_all_tests.py`）

| 模块 | 数量 | 覆盖 |
|---|---|---|
| `scripts/ai_team_poll_test.py` | 45 | 生产者 / CAS / 并发 / 失败熔断 |
| `scripts/ai_team_recovery_test.py` | 24 | 未来时间戳租约 / 恢复候选 / 幂等门禁 |
| `scripts/pr6_offline_audit_test.py` | 16 | 交付契约 / 本地 bare git 回放 / 原始快照 CAS |
| `scripts/ai_team_remediation_test.py` | 18 | 隔离 / 心跳策略 / 超时终态 / 中断恢复 |
| `scripts/ai_team_round3_test.py` | **33**（本轮新增 + 补正） | 原始快照 CAS（含负向对照）/ 收尾 / 唯一 run_id / WORKER_ID 重叠 |
| `scripts/ai_team_acceptance_test.py` | **17**（补正批次新增） | 正式 C1–C5 静态契约 / C2 反向对照 / CAS 双启动 / 硬边界 |
| **合计** | **153** | 6 个模块，动态计数；逐轮结果见 `ROUND3_STRESS_LOG.md` 与补正验收日志 |

> 正式 C1 原文写「101/101」，为新增测试前的数字。按 GPT 指令「新增测试后应如实更新测试总数，不必强行维持 101 项」，此处如实写 **153**；`run_all_tests.py` 用 `suite.countTestCases()` 动态统计，`run_stress_validation.py` 拒绝把 100/10 降到以下。

## 4. 提交 SHA

本批次所有文件经已连接的 GitHub 连接器写入 `automation/plan-a-poll`。真实提交 SHA：

| commit | 内容 |
|---|---|
| `8c8c2588b748abf8c9487f761c29c107cc344fcf` | 8 个脚本（新增 harness / 专项测试 / 压力 runner；修改生产者、shim、两处旧并发用例、统一入口） |
| `f8d4fb2824fb195e99cb8e6d1fcd530aa28b6dbb` | 6 个文档（完整 v2.3 prompt、CONFIG 草案、两轮归档、本映射、整改报告） |
| `e10cfd141dfd440708f16e11a53a9cc8a0fed925` | 2 个压力验证日志 |
| 见 PR #6「修订八」评论 | SHA 回填提交（仅更新本报告与整改报告的 SHA 表格，不改代码/测试/日志） |

各 P/C 项的「见 §4」即指本表这些 commit；逐笔文件清单见 `ROUND3_REMEDIATION_REPORT.md §3`。

## 5. 逐轮验证日志

- 机器可读：`automation/state/round3-logs/round3_stress.json`（含每轮用例数/失败数/耗时、SHA-256 校验）
- 人类可读：`automation/state/round3-logs/ROUND3_STRESS_LOG.md`（100 行并发逐轮 + 10 行回归逐轮）
- 复现命令：`python scripts/run_stress_validation.py --concurrency-runs 100 --regression-runs 10`
- 任何失败轮次使进程返回非零；脚本拒绝把次数降到 100/10 以下。

## 6. 明确未验证 / 未做（不得标为通过）

1. v2.3 prompt 与 CONFIG 草案**未部署**；生产 `CONFIG.md` **未切换**；现有每小时自动化仍 `PAUSED`、prompt 仍 v2。
2. `.github/workflows/` **未改**；统一测试入口与压力验证**尚未接入 CI**（需所有者批准）。
3. 真实 `schedule` Actions run、`queue` 作业写队列、自动化本体真实驱动、真实业务任务链路、真实 GitHub API 同毫秒双写、Actions runner 上的连续压力验证。
4. Muse 自动审核**未实现**（另行立项）；Muse 第三轮审核结论尚未产生。
5. ~~Muse 两轮审核原文不可得；P1–P7 / C1–C5 均为推定映射，待补正~~ **已更正**：`f85f3be` 已归档 Muse 原文与正式 C1–C5，本表已按原文重写；仍待 C5 授权与 Muse 第三轮独立审核结论。
6. 两份历史结果文件缺 `task=`/`blob_sha=` 标记，补写需授权；本轮未覆盖任何历史结果文件。

---

> **状态补记（2026-12-01，GPT 上线前最终整改指令；本文件为历史快照，正文与数字不回溯改写）**：C3 最大租期已按 Muse 第三轮 §4 建议收紧为 **14400**（保留 600 / 12，并补边界与并发实测）；C4 已获授权在**测试分支**把 `automation/CONFIG.md` 更新至 v2.3（`main` 生产配置未改、v2.3 未部署，**C4 未最终通过**）；C5 CI 接线已完成；C6 两份历史结果文件已保留原文并补真实来源/状态标记。当前口径以 `automation/CONFIG.md`、`automation/C4_CONFIG_CONSISTENCY_CHECK.md` 与 `automation/FINAL_REMEDIATION_REPORT_C3_C4_C6.md` 为准；Muse 原文见 `AUDIT_ROUND1_MUSE.md` / `AUDIT_ROUND2_MUSE.md` / `AUDIT_ROUND3_MUSE.md`（提交 `d1cfbbe2`）。
