# PR #6 第三轮整改｜按正式 C1–C5 验收条件补正后交 GPT 总负责人的报告

- 提交对象：**GPT 总负责人**；抄送 Muse 第三轮独立审核
- 仓库：`850089545-cmyk/AIteam20261129`｜分支：`automation/plan-a-poll`（**仅此分支**）｜PR #6：`open` / 未合并
- 执行体：WorkBuddy（普通聊天窗口，非每小时自动化）；远端写入仅经已连接的 GitHub 连接器
- 权威验收原文：提交 `f85f3bed7e91af3acaedd27c0ae63cd56fadb158` 归档的 `automation/ACCEPTANCE_CONDITIONS_C1_C5.md`、`AUDIT_ROUND1_MUSE.md`、`AUDIT_ROUND2_MUSE.md`
- 本批次性质：**C1–C4 补正批次**。上一批次（`8c8c258` / `f8d4fb2` / `e10cfd1` / `73ccb1f`）已收尾，本批次只做「按正式原文核对后发现的缺口」的最小增量补正，未重复上一轮工作；同一整改任务本批次只有一个写入会话。

> **一句话结论**：C1 满足；C2 / C3 经本批次补正后满足；C4 的第 1、3 项满足，**第 2 项（生产 CONFIG 同步 v2.3）受「禁止切换生产配置」硬边界约束未做，需 GPT / 所有者书面裁决**；C5（CI 接线）**等待授权、未执行**。**因此不得宣告 C1–C5 全部满足**，不得合并、部署或恢复自动化。

---

## 0. 首先纠正上一批次的三处事实错误

1. **「Muse 原文不可得」不成立**。`f85f3be` 已归档 Muse 首轮 P1–P7 原文、第二轮报告原文（N1–N6 / C1–C6）与正式 C1–C5；GPT 已直接读取。`MUSE_ROUND1_P1_P7_ARCHIVE.md` / `MUSE_ROUND2_REPORT_ARCHIVE.md` 只是当时的检索留痕，**不得替代原文**。`ROUND3_REMEDIATION_REPORT.md` 与 `ROUND3_EVIDENCE_MAP.md` 已加「事实更正」段并逐条改写。
2. **C5 定义被改写过**。上一批次把 C5 写成「归档 + 证据映射 + 落库」；正式 C5 是「**批准并应用 CI 接线方案，PR head 在 GitHub Actions / Python 3.11 上拿到 `verify=success` 绿灯**」。已订正，且本轮**未改 workflow、未拿 3.11 绿灯**。
3. **验收对象写错了地方**。正式 C2 / C3 要求在 **`AUTOMATION_PROMPT_V23.md` §3 / §4 正文**逐项写明，而上一批次只把内容放进了 `AUTOMATION_PROMPT_V23_FULL.md` 与代码；V23 本身逐字未改。本批次已补正 V23 §3.1 / §4，并订正 N6 两处引用错误。

---

## 1. 逐项核对正式 C1–C5（以原文为准，不降低标准）

| 条件 | 正式条件要点 | 本轮结论 | 证据 |
|---|---|---|---|
| **C1** | 修 `test_single_winner_for_simultaneous_claims` 的快照 sha 错误（`snapshot, sha = store.read()` → `store.write(claimed, sha)`）；单测连续 **10 次 10/10**、模块连续 **5 次 5/5**、全套连续 **3 次**通过 | **满足** | 统一 harness `scripts/cas_harness.py`（`SnapshotStore` 只接受 `read()` 返回的不可变 `Snapshot`；伪造 sha 抛 `ForgedSha`、过期抛 `StaleSnapshot` 且零写入）；负向对照 `test_negative_control_current_sha_protocol_is_defective`；独立复跑结果见 §2 |
| **C2** | V23 §3 写明 `recovered_after_failed` 的 **claim / 状态 / 台账 / `errors.md`** 四动作；≥1 项离线测试且反向对照成立；`gate_decision()` 与文字逐项对齐 | **已补正、满足** | `AUTOMATION_PROMPT_V23.md §3.1` 六动作逐项写明；`AUTOMATION_PROMPT_V23_FULL.md §3.3` / `CONFIG_V23_DRAFT.md §6` 同步；`ai_team_poll.py::recovered_failed_closeout_plan()` 新增 `errors.md` 审计行（`counts_toward_breaker=False`，不计入 `consecutive_failures`、不触发熔断）；`ai_team_acceptance_test.py::OfficialC2Closeout` 把六动作写成可判定契约，去掉任一动作即变红 |
| **C3** | V23 §4 写死心跳间隔 / 续租上限、**澄清或修正 `run_id`**、**WORKER_ID 重叠防护**；对应离线测试通过 | **已补正、满足** | `AUTOMATION_PROMPT_V23.md §4`：§4.1 常量 `600` / `12` / `18000` / `timeout_exit`；§4.2 选方案 b——`new_run_id()`（UUID4）每次尝试唯一，`execution_identity()` 降级为稳定 `scope_id`，明确写出「它明确不是『每次执行唯一』」；§4.3 三层 WORKER_ID 重叠防护（第 0 步 `worker_overlap_decision()` 零写入退出 + 队列 blob sha CAS 领取 + 调度层单点 PAUSED）。新增 `OVERLAP_REASON`、`overlapping_run_detected()`、`worker_overlap_decision()` 与 4 项重叠测试 |
| **C4** | ①以 v2 为底稿生成完整可切换 v2.3 prompt；②**`automation/CONFIG.md` 正文同步到 v2.3**；③订正 N6 两处引用错误 | **① ③ 满足；② 未满足（需裁决）** | ①`AUTOMATION_PROMPT_V23_FULL.md`（自包含 I1–I14、第 0–7 步、摘要模板、收尾与心跳）；③V23 §0「Issue 仅 5 个」→「Issue #5 仅 1 条评论」、§6「第 6 节」→「第 8 节」；②**生产 `CONFIG.md` 逐字未改**，只交付 `CONFIG_V23_DRAFT.md` 草案 —— 因 GPT 第三轮纪律与所有者指令均明确「禁止切换生产配置」，且用户要求「C1–C4 完成后提交报告，等待 CI 接入授权」。请裁决是否授权切换，或书面接受「草案 + 不切换生产」为满足 C4 |
| **C5** | 批准并应用 CI 接线方案（`.github/workflows/ai-team-poll.yml` 的 `verify` 作业单行替换为 `python scripts/run_all_tests.py`，其余权限 / schedule / queue / `if: failure()` / 触发器全不动），PR head 在 **Python 3.11** 上拿 `verify=success` | **等待授权，未执行** | `.github/workflows/ai-team-poll.yml` 逐字未改；本轮全部验证为**本地离线**（Windows 11 / Python 3.13），**Python 3.11 未验证**，无 CI 绿灯 |

> C6（两份旧结果文件缺 `task=` / `blob_sha=` 标记）不属 C1–C5，不阻塞合并但需合并前书面决定；本轮未覆盖任何历史结果文件。

---

## 2. 独立复跑结果（干净检出，非执行方自述）

本会话在 `.round3_verify` 建立只读干净检出，字节级拉取远端 HEAD 的文档与脚本（git blob sha 与远端目录 sha 逐一比对一致），独立复跑：

| 验证项 | 命令 | 结果 |
|---|---|---|
| 全套回归（上一批次 HEAD） | `python scripts/run_all_tests.py` | `132 cases / 5 modules`，0 失败 |
| 正式 C1 验证①（单测 10 次） | `PYTHONPATH=scripts python -m unittest pr6_offline_audit_test.IsolatedConcurrency.test_single_winner_for_simultaneous_claims` | **10/10** |
| 正式 C1 验证②（模块 5 次） | `PYTHONPATH=scripts python -m unittest pr6_offline_audit_test` | **5/5** |
| 并发专项 100 次 + 完整回归 10 次 | `python scripts/run_stress_validation.py --concurrency-runs 100 --regression-runs 10` | `concurrency=100/0 failed, regression=10/0 failed, zero_failures=True` |
| 补正后全套回归（本批次） | `python scripts/run_all_tests.py` 连续 3 次 | 见 §4（**153 项**），0 失败 |
| 补正后压力验证 | `python scripts/run_stress_validation.py --concurrency-runs 100 --regression-runs 10 --out-dir automation/state/round3-acceptance-logs` | 并发 100 轮 / 21 项每轮 = 2100 次执行；回归 10 轮 / **153 项每轮** = 1530 次执行；`zero_failures=True`；`log_sha256=9d0f3f0e7f67e043f56ae1057c1594d336edcf12f322c81351987e2c42ec92cf`；起 `11:35:33Z` 止 `11:38:40Z`，耗时 187.402s，退出码 0 |

> 说明：正式 C1 原文写「101/101」，系新增测试前的数字。按 GPT 指令「新增测试后应如实更新测试总数，不必强行维持 101 项」，本轮如实按 **153 项**报告，未硬编码 101；`run_all_tests.py` 用 `suite.countTestCases()` 动态统计，`run_stress_validation.py` 拒绝把 100/10 降到以下。

---

## 3. 本批次改动清单（仅测试分支）

**代码 / 测试**
- `scripts/ai_team_poll.py`：新增 `OVERLAP_REASON`、`overlapping_run_detected()`、`worker_overlap_decision()`；`recovered_failed_closeout_plan()` 新增 `errors_text` 入参、`errors` 声明字段与 `errors.md` append-only CAS 写入。
- `scripts/claim_lease_v22.py`：re-export 上述新名称（单一实现不变）。
- `scripts/ai_team_round3_test.py`：新增 4 项（含 C2 审计行幂等、WORKER_ID 重叠 3 项），调整 3 项既有断言以覆盖 `errors.md` 写入；该模块 29 → **33** 项。
- `scripts/ai_team_acceptance_test.py`（**新增**）：17 项，按正式 C1–C5 原文做静态契约、反向对照、CAS 双启动验证与硬边界核查。
- `scripts/run_all_tests.py`：注册第 6 个模块并把该模块并发用例加入 `CONCURRENCY_TESTS`；用例数全部动态统计。

**文档**
- `automation/AUTOMATION_PROMPT_V23.md`：新增 §3.1（C2 六动作）、重写 §4 为 §4.1–4.4（C3 四项）、订正 N6 两处、补正式验收口径与原文归档说明。
- `automation/AUTOMATION_PROMPT_V23_FULL.md`：新增 I14、§2 第 5 步重叠预检、§3.3 补 `errors.md` / 状态两项、§6 第 9 项重叠防护；与 V23 口径一致。
- `automation/CONFIG_V23_DRAFT.md`：新增 §4.4 重叠防护、§6 补 `errors.md`、§11 按正式 C1–C5 逐项标注状态与 C4② / C5 冲突。
- `automation/ROUND3_REMEDIATION_REPORT.md`、`ROUND3_EVIDENCE_MAP.md`：加「事实更正」段，作废「原文不可得 / 推定映射」，按正式 C1–C5 重写验收表。
- `automation/ROUND3_ACCEPTANCE_REPORT_C1_C4.md`（**本文件**）。
- `automation/state/round3-logs/ROUND3_ACCEPTANCE_VERIFY_LOG.md`（本批次独立复跑日志，不覆盖历史日志）。
- `automation/state/round3-acceptance-logs/round3_stress.json`、`ROUND3_STRESS_LOG.md`（本批次 100/10 压力验证逐轮原始日志与 SHA-256，**新建目录**，不覆盖上一批次日志）。

**未改**：`main`、`.github/workflows/*`、`automation/CONFIG.md`、`automation/state/queue.json`、`processed.json`、`baseline.json`、任何 `tasks/*.md` 状态、任何 `results/*`、任何历史结果文件、任何自动化定义。

---

## 4. 测试总数（如实更新）

| 模块 | 数量 | 覆盖 |
|---|---|---|
| `scripts/ai_team_poll_test.py` | 45 | 生产者 / CAS / 并发 / 失败熔断 |
| `scripts/ai_team_recovery_test.py` | 24 | 租约 / 恢复候选 / 幂等门禁 |
| `scripts/pr6_offline_audit_test.py` | 16 | 交付契约 / 本地 bare git 回放 / 原始快照 CAS |
| `scripts/ai_team_remediation_test.py` | 18 | 隔离 / 心跳策略 / 超时终态 / 中断恢复 |
| `scripts/ai_team_round3_test.py` | 33 | 原始快照 CAS（含负向对照）/ 收尾 / 唯一 run_id / 重叠防护 |
| `scripts/ai_team_acceptance_test.py` | 17 | 正式 C1–C5 静态契约 / C2 反向对照 / CAS 双启动 / 硬边界 |
| **合计** | **153** | `python scripts/run_all_tests.py` 连续 3 次，0 失败 |

---

## 5. 明确未做 / 未验证（不得标为通过）

1. **C5 未做**：未获 CI 接入授权，workflow 逐字未改，无 Python 3.11 `verify=success`。
2. **C4 第 2 项未做**：生产 `CONFIG.md` 未同步 v2.3（禁止切换生产配置）；只有草案。
3. 正式 C3 的建议值（TTL/4 = 30 分钟、`renew_count` 上限 6 次）与实现固定值（600s / 12 次 / 18000s）不同；均为写死的有限上限，差异已在 V23 §4.1 书面说明，**待 GPT 裁决**是否需改成建议值。
4. v2.3 prompt 与 CONFIG 草案**均未部署**；v2.2 未部署；自动化 `fe517472-…` 仍 **PAUSED**、prompt 仍 v2。
5. 真实 `schedule` Actions run、`queue` 作业写队列、自动化真实驱动、真实业务任务、真实 GitHub API 同毫秒双写、真实 API 层收尾 / 心跳链路、Actions runner 上的连续压力验证 —— **全部未验证**；本轮均为离线隔离（临时目录 + 内存 CAS + 本地 bare git）。
6. Muse 自动审核**未实现**（另行立项，`MUSE_REVIEW_ACCESS_PLAN.md`）；Muse 第三轮独立审核结论尚未产生。
7. 两份历史结果文件缺 `task=` / `blob_sha=` 标记，补写涉及覆盖历史结果，需授权，本轮未动。
8. **不得宣告 C1–C5 全部满足**；不得合并 PR #6、不得改 `main`、不得部署、不得恢复自动化、不得执行真实业务任务。

---

## 6. 请 GPT 总负责人裁决 / 授权（本轮到此为止，等待指令）

1. **C5**：是否批准按 `REMEDIATION_REPORT.md` 第 8 节的单行 CI 接线方案修改 `.github/workflows/ai-team-poll.yml`？批准后需重新跑 PR head 的 Python 3.11 `verify`。**本轮等待，不自行接线。**
2. **C4 第 2 项**：是否授权把生产 `automation/CONFIG.md` 正文同步到 v2.3，或书面接受「`CONFIG_V23_DRAFT.md` 草案 + 生产 CONFIG 不切换」为满足 C4？
3. **C3 数值**：是否要求严格采用正式条件的建议值（30 分钟 / 6 次）？
4. 以上三项有结论后，再交 Muse 第三轮独立审核；审核通过前 PR #6 保持 `open / 未合并`、自动化保持 `PAUSED`。

---

## 7. 提交 SHA

本批次全部文件经已连接的 GitHub 连接器写入 `automation/plan-a-poll`。提交 SHA 见本节（回填）：

| commit | 内容 |
|---|---|
| `b3cd8fbd50c665983f64ac5ac5981f38ae0d6f11` | 代码 / 测试补正（4 个脚本修改 + 新增验收测试模块 `scripts/ai_team_acceptance_test.py`） |
| `3035841fbd02720ca765e8972c3125c7c2ed6b55` | 文档补正（V23、FULL、CONFIG 草案、两份报告、本文件、验证日志） |
| `ac965ea55e6f6db074f580d4f90088c281719ab6` | 补正批次 100/10 压力验证逐轮原始日志（JSON + Markdown） |

> 上一批次真实 SHA（保留供追溯）：`8c8c2588b748abf8c9487f761c29c107cc344fcf`、`f8d4fb2824fb195e99cb8e6d1fcd530aa28b6dbb`、`e10cfd141dfd440708f16e11a53a9cc8a0fed925`、`73ccb1f3f7ec9d7a81544624872f3fd228e70fcb`；Muse 审核资料归档：`f85f3bed7e91af3acaedd27c0ae63cd56fadb158`。

---

## 8. 硬边界自查

- 只写 `automation/plan-a-poll`；**未合并 PR #6、未改 `main`、未改 `.github/workflows/`、未切换生产 CONFIG、未部署 v2.2/v2.3、未重新启用自动化**。
- 未删除 / 未移动 / 未覆盖任何已有任务文件、结果文件或历史报告；无 Git 删除类型变更（全部为新增 + 修改）。
- 未改仓库设置、协作权限、分支保护、Secrets；未调用付费 API、未对外发送、未使用或写入密钥。
- 未执行分配给 Grok / DeepSeek / Muse 的任务；未重跑历史任务；未使用真实业务任务（全部为离线仿真）。
- 未创建或修改任何自动化；每小时自动化保持 `PAUSED`、prompt 正文保持 v2。

---

> **状态补记（2026-12-01，GPT 上线前最终整改指令；本文件为历史快照，正文与数字不回溯改写）**：C3 最大租期已按 Muse 第三轮 §4 建议收紧为 **14400**（保留 600 / 12，并补边界与并发实测）；C4 已获授权在**测试分支**把 `automation/CONFIG.md` 更新至 v2.3（`main` 生产配置未改、v2.3 未部署，**C4 未最终通过**）；C5 CI 接线已完成；C6 两份历史结果文件已保留原文并补真实来源/状态标记。当前口径以 `automation/CONFIG.md`、`automation/C4_CONFIG_CONSISTENCY_CHECK.md` 与 `automation/FINAL_REMEDIATION_REPORT_C3_C4_C6.md` 为准；Muse 原文见 `AUDIT_ROUND1_MUSE.md` / `AUDIT_ROUND2_MUSE.md` / `AUDIT_ROUND3_MUSE.md`（提交 `d1cfbbe2`）。
