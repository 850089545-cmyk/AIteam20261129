# PR #6 第三轮整改｜逐项证据映射（P1–P7 × C1–C5）

- 仓库：`850089545-cmyk/AIteam20261129`｜分支：`automation/plan-a-poll`（**仅此分支**）
- 生成：2026-12-01（普通聊天窗口，非每小时自动化）
- 前置事实：Muse 首轮 P1–P7 原文、第二轮正式报告与 C1–C5 原文**在可访问范围内无书面留痕**，检索证据见 `MUSE_ROUND1_P1_P7_ARCHIVE.md` 第 1 节与 `MUSE_ROUND2_REPORT_ARCHIVE.md` 第 1 节。下表 P/C 编号均为**推定映射、待补正**，不是 Muse 原文。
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

| 推定项 | 验收标准（取 GPT 指令给出的上限） | 实际结果 | 证据位置 | 提交 SHA | 未验证 |
|---|---|---|---|---|---|
| **C1** | 原始快照 SHA CAS + 并发专项连续 ≥100 次 + 完整回归连续 ≥10 次 + **零失败** | 见 `ROUND3_REMEDIATION_REPORT.md §2`（本批次实际数值） | `scripts/cas_harness.py`、`scripts/run_stress_validation.py`、`automation/state/round3-logs/ROUND3_STRESS_LOG.md`、`round3_stress.json` | 见 §4 | 真实 GitHub API 409 并发、Actions runner 连续运行 |
| **C2** | 结果确认 / 台账更新 / claim 清理 / 重复执行防护四项全覆盖 | 9 项专项测试全部通过；收尾后 `ledger_blocks()=True`、`gate_decision()=recovered_after_failed` | `ai_team_round3_test.py::RecoveredAfterFailedCloseout` | 见 §4 | 真实 API 收尾链路 |
| **C3** | 心跳间隔 + 续期上限 + 超时退出 + 每次尝试唯一 `run_id` + 结果幂等 | 600s / 12 次 / 18000s / `timeout_exit` 终态；50 次尝试 50 个不同 `run_id`；20 次尝试 1 个结果路径 | `ai_team_round3_test.py::LeasePolicyAndIdentity`、`ai_team_remediation_test.py::LeaseRenewal` | 见 §4 | 真实长任务运行下的心跳链路 |
| **C4** | 完整自包含 v2.3 prompt + 配套 CONFIG 草案，**均不部署** | 两份文档已交付并通过静态契约测试；生产 `CONFIG.md` 与 `.github/workflows/` 逐字未改；自动化 `PAUSED` | `AUTOMATION_PROMPT_V23_FULL.md`、`CONFIG_V23_DRAFT.md` | 见 §4 | 切换 prompt / 生产 CONFIG / 合并 PR（均需授权） |
| **C5** | 归档 + 逐项证据映射 + 代码/测试日志/提交 SHA/整改报告全部写入 GitHub | 两轮归档 + 本映射 + 压力日志 + 整改报告 + PR #6 评论均已落测试分支 | 本文件、`ROUND3_REMEDIATION_REPORT.md`、`automation/state/round3-logs/*` | 见 §4 | Muse 第三轮独立审核结论（尚未产生） |

> **C1–C5 原文待补正**：若 Muse 正式报告的 C1–C5 定义不同或更严格，本轮不视为已通过该正式标准，须补交原文后补做验证。本表未降低任何已给出的验收条件。

## 3. 测试模块数量（`python scripts/run_all_tests.py`）

| 模块 | 数量 | 覆盖 |
|---|---|---|
| `scripts/ai_team_poll_test.py` | 45 | 生产者 / CAS / 并发 / 失败熔断 |
| `scripts/ai_team_recovery_test.py` | 24 | 未来时间戳租约 / 恢复候选 / 幂等门禁 |
| `scripts/pr6_offline_audit_test.py` | 16 | 交付契约 / 本地 bare git 回放 / 原始快照 CAS |
| `scripts/ai_team_remediation_test.py` | 18 | 隔离 / 心跳策略 / 超时终态 / 中断恢复 |
| `scripts/ai_team_round3_test.py` | **29**（本轮新增） | 原始快照 CAS（含负向对照）/ 收尾 / 唯一 run_id / 文档契约 |
| **合计** | **132** | 逐轮结果见 `ROUND3_STRESS_LOG.md` |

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
5. Muse 两轮审核原文不可得；P1–P7 / C1–C5 均为推定映射，待补正。
6. 两份历史结果文件缺 `task=`/`blob_sha=` 标记，补写需授权；本轮未覆盖任何历史结果文件。
