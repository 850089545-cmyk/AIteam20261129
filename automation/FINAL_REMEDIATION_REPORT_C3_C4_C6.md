# 上线前最终整改报告（C3 / C4 / C6）

- 依据：**GPT 总负责人「上线前最终整改指令」**（本会话）、Muse 第三轮独立审核报告 `automation/AUDIT_ROUND3_MUSE.md`（提交 `d1cfbbe2`，审核基线 `b525d3c0`）、正式验收条件 `automation/ACCEPTANCE_CONDITIONS_C1_C5.md`。
- 对象：`850089545-cmyk/AIteam20261129`，**仅**测试分支 `automation/plan-a-poll`（PR #6）。
- 纪律：**单一执行会话写入**；未合并 PR #6、未改 `main`、未恢复自动化、未部署 v2.3、未执行真实业务任务。本报告提交后**停止写入**，等待 GPT 上线裁决；**交由 Muse 定向复核**，不自行宣告验收通过。

## 结论（逐项，不夸大）

| 项 | 指令要求 | 本轮结果 |
|---|---|---|
| C3 | 最大租期 18000→14400，保留其他参数；**验证续租耗尽、超时退出、租约接管、边界并发**，不能只改常量 | **已整改并实测**：`MAX_TASK_RUNTIME_SECONDS=14400`；新增 `C3LeaseBoundaryConcurrency` 11 项边界/并发用例 + 全套 170 项 + 100/10 压力 + CI 绿灯 |
| C4 | 测试分支 `CONFIG.md` 更新至 v2.3，核对代码/指令/配置一致性；**不得改 `main` 生产配置** | **阶段性满足**：测试分支 `CONFIG.md` 已更新 v2.3；四方一致性矩阵见 `C4_CONFIG_CONSISTENCY_CHECK.md`；`main` 未改（且 `main` 上本无 `automation/CONFIG.md`）；**C4 不标记最终通过**，v2.3 未部署 |
| C6 | 核查两份历史结果，保留原文与历史记录，补真实来源与状态标记，**不得伪造历史验收** | **已关闭**：两份结果原文作为**逐字节不变前缀**保留（仅追加分隔的补记块）；来源取自原文正文 + `processed.json` 台账独立佐证；显式 `acceptance_result=not_asserted` 等状态标记；见 `C6_LEGACY_RESULTS_PROVENANCE.md` |
| 文档/测试 | 更新并重新运行全部回归 | 24 文件落库；全套 `170 cases / 6 modules / EXIT=0`；CI-tree 等价复跑 `170/170` |
| CI | 确保最新 HEAD `verify=success` | **真实绿灯**：本批次 HEAD `59f4abc5`，push + pull_request 两次 run 均 success（Python 3.11） |

> **本轮不宣告 C1–C6 全部验收通过**。C4 为阶段性交付（放行条件 1 的「书面接受草案 + 生产 CONFIG 不切换」路径，仍待 GPT 裁决）；受控试运行、切换生产配置、重新启用自动化均**未执行**，须另行授权。Muse 第三轮 §6 的上线阻断项 4/5（v2.3 未部署、真实运行零记录）依然成立。

## 1. C3：最大租期 18000 → 14400（不是只改常量）

### 1.1 参数与梯子闭合
| 参数 | 值 | 位置 |
|---|---|---|
| `CLAIM_TTL_SECONDS` | 7200 | `scripts/ai_team_poll.py:55` |
| `HEARTBEAT_INTERVAL_SECONDS` | 600 | `:81` |
| `MAX_LEASE_RENEWALS` | 12 | `:85` |
| `MAX_TASK_RUNTIME_SECONDS` | **14400**（原 18000） | `:89–96` |

闭合关系：`7200 + 12×600 = 14400 = MAX_TASK_RUNTIME_SECONDS`。Muse §4.3 指出旧值 18000 只在「1800/6」建议值下才自洽，与 600/12 实现形成 **[14400, 18000+] 重叠窗口**：卡住不心跳的 worker 租约已过期可被接管，却因不心跳而不自行退出。改为 14400 后，worker 自限退出永远不晚于他人可接管时刻，窗口消失。**保留 600 / 12 / 7200 全部不变**（按 Muse §4.4 与 GPT「保留其他参数」）。合作型 worker 仍约在 7800s（第 13 次心跳、续租耗尽）退出，任何文档都不得声称「任务最长可跑 4 小时/5 小时」。

### 1.2 实测验证（对应 GPT「不能仅修改常量就宣告通过」）
`scripts/ai_team_round3_test.py::C3LeaseBoundaryConcurrency`（11 项，全套内运行）逐项证明：
- `test_14400_ladder_is_closed_and_no_overlap_window_remains` — 梯子闭合、旧 18000 窗口消失；
- `test_renewal_exhaustion_exits_at_the_thirteenth_heartbeat` — **续租耗尽**（12 次用尽后第 13 次心跳 `renewal_budget_exhausted`）；
- `test_timeout_exit_at_the_14400_boundary_and_priority_over_stale` — **超时退出**在 14400/14401 边界的正确判定，且 `timeout_exit` 优先于 `stale`；
- `test_live_foreign_lease_is_never_taken_over` / `test_takeover_at_exact_expiry_boundary_gets_fresh_attempt` — **租约接管**：活租约不可被抢，恰好到期边界才允许新尝试；
- `test_two_takers_at_boundary_resolve_to_exactly_one_winner` / `test_timed_out_worker_and_taker_racing_at_boundary_never_coexist` — **边界时刻并发**：双接管者经原始快照 CAS 只有一个赢家；超时 worker 与接管者在边界竞速不共存；
- `test_overlap_precheck_blocks_a_second_live_instance_at_boundary`、`test_result_idempotency_survives_takeover_at_boundary`、`test_no_production_caller_disables_lease_policy`、`test_all_four_live_specs_state_14400_and_not_18000` — WORKER_ID 重叠预检、结果幂等、无生产调用绕过策略、四份规范文档数值一致。
- 两项真实线程竞速已接入 `scripts/run_all_tests.py::CONCURRENCY_TESTS`，纳入 100/10 压力验证。

四份现行规范文档（`AUTOMATION_PROMPT_V23.md`、`AUTOMATION_PROMPT_V23_FULL.md`、`CONFIG.md`、`CONFIG_V23_DRAFT.md`）**均只写 14400、不残留 18000**；顺手订正 Muse §3 C4 指出的 FULL §11/§12 的 `I1..I13`→`I1..I14` 与 `gate_decision()` 文档字符串「§3 / §3.1」。

## 2. C4：测试分支 `CONFIG.md` 更新至 v2.3 + 一致性核对

- `automation/CONFIG.md` 重写为 **v2.3｜测试分支｜未部署**：含 `PAUSED`、prompt 仍 v2、`main` HEAD `f119c49`、`14400`、权威指令指向 `AUTOMATION_PROMPT_V23_FULL.md`、并显式写明「**不得据此认定 C4 已最终通过**」。**无** `当前执行 v2.3`、**无** `18000`、**无**旧的 `当前执行 v2，v2.2 未部署`。
- `automation/C4_CONFIG_CONSISTENCY_CHECK.md`：代码（唯一实现 `ai_team_poll.py`）/ 指令（V23、V23_FULL）/ 配置（本分支 CONFIG、历史草案）**四方逐项矩阵**，覆盖 12 个参数/机制，含梯子闭合等式与 `#` 行号锚点。
- **硬边界**：`main` HEAD 仍 `f119c49e7a36ab9dbfa41d2d98373e05701b945c`（零新增提交）；`main` 上**不存在** `automation/CONFIG.md`，故「不得改变 main 上的生产配置」天然满足。`.github/workflows/ai-team-poll.yml` 本轮**未改**（blob `209dfc7e`）。
- **C4 仅阶段性满足**：v2.3 未部署、自动化仍 `PAUSED` / prompt v2、生产配置未切换。合并与切换均须 GPT / 所有者另行书面授权。

## 3. C6：两份历史结果文件（保留原文 + 真实来源 + 状态标记）

按 GPT 书面决定选择 Muse 放行条件 2 的「批准补标记」路径，但采用**只追加**：

| 结果文件 | 原始字节 | 原始 git blob sha | 补记后字节 | 补记后 sha |
|---|---:|---|---:|---|
| `results/zz-selftest-e2e-20261130T061200Z.md` | 906 | `08dd96b1bf7c…` | 2348 | `b451757665e8…` |
| `results/zz-selftest-prompt-v2-20261130T081300Z.md` | 630 | `57ad6474211a…` | 2116 | `a6a9b258ee6d…` |

- **原文逐字节未改**：本地文件前 906 / 630 字节经 `git hash-object` 等价算法验算，与远端原文件 blob sha 完全一致；`results/` 目录仍是 **4 个** `.md`（未新建第二份结果文件）。
- **真实来源，不推测不重算**：`task=` / `blob_sha=` 逐字取自各文件**原始正文**，并与 `automation/state/processed.json` 台账条目独立核对一致（见 `C6_LEGACY_RESULTS_PROVENANCE.md` §2、§4 与 `automation/state/c6-legacy-results.json`）。**未**把当前 `tasks/*.md` 的 blob sha 当作执行前 sha。
- **状态标记，明确拒绝伪造验收**：`status=historical_selftest_artifact`、`acceptance_result=not_asserted`、`not_a_formal_acceptance_record=true`、`marker_policy=append_only_provenance_not_a_new_result`；补记块显式声明「不是任何一轮审核结论，不追加/不追认/不改写任何验收判定」。静态契约 `pr6_offline_audit_test.py::ShippedContract` 对 `验收通过` / `status=passed` / `正式验收结果` 等字样做反向断言。
- `automation/C6_LEGACY_RESULTS_PROVENANCE.md` 为逐字原文副本 + 决定记录；7 份历史文档仅**追加**状态补记块指向本报告，未回溯改写历史正文。

## 4. 文档与测试同步 / 全部回归

### 4.1 落库文件清单（本批次 HEAD `59f4abc5`，24 文件，全部字节级回读一致）
| 文件 | blob sha（前 12） | 类别 |
|---|---|---|
| `scripts/ai_team_poll.py` | `b6c1e8a7adad` | C3 代码/测试 |
| `scripts/ai_team_round3_test.py` | `8fa59525fd0b` | C3 代码/测试 |
| `scripts/run_all_tests.py` | `4538257e6218` | C3 代码/测试 |
| `scripts/run_stress_validation.py` | `ef693fbb37da` | C3 代码/测试 |
| `automation/CONFIG.md` | `94ca57ffcdd0` | C4 配置/规范 |
| `automation/AUTOMATION_PROMPT_V23.md` | `037e3c3e5d4d` | C4 配置/规范 |
| `automation/AUTOMATION_PROMPT_V23_FULL.md` | `871d87701c14` | C4 配置/规范 |
| `automation/CONFIG_V23_DRAFT.md` | `357997f0787c` | C4 配置/规范 |
| `automation/C4_CONFIG_CONSISTENCY_CHECK.md` | `f369d2cf2763` | C4 配置/规范 |
| `results/zz-selftest-e2e-20261130T061200Z.md` | `b451757665e8` | C6 结果/台账 |
| `results/zz-selftest-prompt-v2-20261130T081300Z.md` | `a6a9b258ee6d` | C6 结果/台账 |
| `automation/C6_LEGACY_RESULTS_PROVENANCE.md` | `1f6003840f59` | C6 结果/台账 |
| `automation/state/c6-legacy-results.json` | `8a44424c1fa6` | C6 结果/台账 |
| `scripts/ai_team_acceptance_test.py` | `ca3db3dc6932` | 静态契约测试 |
| `scripts/pr6_offline_audit_test.py` | `dab1af1e884d` | 静态契约测试 |
| `automation/ROUND3_ACCEPTANCE_REPORT_C1_C4.md` | `9687e741283b` | 历史文档状态补记（仅追加） |
| `automation/ROUND3_EVIDENCE_MAP.md` | `802169718d35` | 历史文档状态补记（仅追加） |
| `automation/ROUND3_REMEDIATION_REPORT.md` | `11bfe66ff06a` | 历史文档状态补记（仅追加） |
| `automation/C5_CI_VERIFICATION_REPORT.md` | `26d4beda8e16` | 历史文档状态补记（仅追加） |
| `automation/MUSE_ROUND1_P1_P7_ARCHIVE.md` | `e3dde12b705f` | 历史文档状态补记（仅追加） |
| `automation/MUSE_ROUND2_REPORT_ARCHIVE.md` | `45839c87c2c0` | 历史文档状态补记（仅追加） |
| `automation/AUTOMATION_CONSISTENCY.md` | `9c5f4b70c1c3` | 历史文档状态补记（仅追加） |
| `automation/state/final-logs/round3_stress.json` | `f54b25625c07` | 本轮压力日志 |
| `automation/state/final-logs/ROUND3_STRESS_LOG.md` | `e8ada1751f72` | 本轮压力日志 |

> 另有 `automation/state/final-logs/FINAL_SUITE_LOG.md`、`final_ci_batch_A_evidence.json` 与本报告、定向复核请求一并落库（见 §5）。

### 4.2 测试总数如实更新
| 阶段 | 总数 | 模块数 |
|---|---:|---:|
| Muse 第三轮基线（`b525d3c0`） | 153 | 6 |
| 本轮 C3/C4/C6 整改后 | **170** | 6 |

逐模块：`ai_team_poll_test 45`、`ai_team_recovery_test 24`、`pr6_offline_audit_test 19`、`ai_team_remediation_test 18`、`ai_team_round3_test 44`、`ai_team_acceptance_test 20`。`run_all_tests.py` 用 `suite.countTestCases()` 动态计数，**未硬编码** 101/132/153/165。新增 17 项来自 C3 边界/并发 11 项、C6 契约 3 项、C4 契约 3 项。

### 4.3 验证矩阵
| 验证项 | 命令 | 结果 |
|---|---|---|
| 全套回归 | `python scripts/run_all_tests.py` | **170/170，EXIT=0** |
| C1① 单测 / C1② 模块 / C1③ 全套 | 10 / 5 / 3 次 | **10/10、5/5、3/3** |
| C3 边界并发类 ×10 | `-m unittest ai_team_round3_test.C3LeaseBoundaryConcurrency` | **10/10** |
| C6 契约组 ×10 | `ShippedContract.test_c6_*` | **10/10** |
| 100 次并发专项 + 10 次完整回归 | `run_stress_validation.py --concurrency-runs 100 --regression-runs 10` | **zero_failures=True**，2300 + 1700 次执行，`log_sha256=e3d224f8…` |
| **CI 等价树** | 远端 `d1cfbbe2` 全树 + 仅覆盖本次 24 文件后跑全套 | **170/170，EXIT=0**（确保 CI 检出的是真实远端树） |

## 5. 最新 HEAD 的 CI 证据（真实 verify=success）

- **验证对象 HEAD：`59f4abc5fd805baac4c2824cfb36c45295593f5d`**（本批次代码/配置/测试提交）。
- workflow：`.github/workflows/ai-team-poll.yml`（C5 已授权接线，本轮未改），`python-version: '3.11'`，`verify` 作业执行 `python scripts/run_all_tests.py`。

| Run ID | 事件 | Head | 结论 | 链接 |
|---|---|---|---|---|
| `46660494189` | push | `59f4abc5fd80` | **success** | [Actions](https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46660494189) |
| `46660503807` | pull_request | `59f4abc5fd80` | **success** | [Actions](https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46660503807) |

| Run ID | Step | 名称 | 结论 |
|---|---|---|---|
| `46660494189` | 4 | Confirm Python 3.11 runtime | success |
| `46660494189` | 5 | Full offline regression (all 6 modules via run_all_tests.py) | success |
| `46660494189` | 6 | Dry-run scan against real tasks | success |
| `46660494189` | — | queue 作业 | skipped |
| `46660503807` | 4 | Confirm Python 3.11 runtime | success |
| `46660503807` | 5 | Full offline regression (all 6 modules via run_all_tests.py) | success |
| `46660503807` | 6 | Dry-run scan against real tasks | success |
| `46660503807` | — | queue 作业 | skipped |

- 两次运行的 `head_sha` 经 `/actions/runs/{id}` 回读均为 `59f4abc5…`，`Full offline regression` step 成功 → `run_all_tests.py` 退出码为 0（170 项）。`queue` 作业 `skipped`（schedule 事件、`ref: main` 才触发），**未执行真实业务任务**。
- **能力边界（如实说明，不虚报）**：连接器 46 个工具中无 Actions 日志读取工具，匿名 `/actions/runs/*/jobs/.../logs` 返回 403，故 **CI stdout 正文未取得**。替代证据：step 级 `success` 结论（非零退出必致 step/job 失败）、同一入口脚本的本地 170/170 复跑（`FINAL_SUITE_LOG.md`）、以及上面的 run/job/step 机器可读证据（`final_ci_batch_A_evidence.json`）。
- 本报告与定向复核请求提交后，`verify` 作业会对**最终 HEAD** 再跑一次全套（内容纯文档、不改任何脚本/测试），其结论以 PR check runs 为准；本报告不回溯改写。

## 6. 交 Muse 定向复核（仅 C3 / C4 / C6 / 最新 CI 证据）

见 `automation/MUSE_TARGETED_REREVIEW_REQUEST.md`。范围严格限定为：
1. **C3**：14400 梯子闭合是否成立；续租耗尽 / 超时退出 / 接管 / 边界并发的实测是否充分、是否真能排除重叠窗口。
2. **C4**：测试分支 CONFIG v2.3 与代码/指令/配置是否一致；`main` 生产配置是否确未改变；「C4 阶段性、不最终通过」的标注是否恰当。
3. **C6**：两份原文是否逐字节保留、`task=`/`blob_sha=` 来源是否真实且与台账一致、状态标记是否确实排除伪造历史验收。
4. **最新 CI 证据**：`59f4abc5` 两次 run 是否 `verify=success`、是否同一 HEAD、Python 3.11 与 170 项全套是否可采信。

**不重复**已关闭的 C1 / C2 / C5 全部审核工作（Muse 第三轮已判满足），也不重跑 P1–P7 全量核查。复核结论以 Muse 独立书面意见为准，执行方不预判。

## 7. 硬边界与未做事项（复核用）

- PR #6：`open` / `merged=false` / `clean`；base `main=f119c49`，未合并、未改描述或评论以外的合并动作。
- `main` HEAD 仍 `f119c49e7a36ab9dbfa41d2d98373e05701b945c`，零写入；生产配置未切换。
- 自动化 `fe517472-…` 仍 `PAUSED`、prompt 仍 v2；v2.3 **未部署**；未重新启用、未新建自动化。
- 未改 `.github/workflows/`（本轮）；未执行真实业务任务、真实 schedule / queue 作业、真实长任务心跳链路、真实 GitHub API 同毫秒双写。
- 未删除任何文件；历史结果原文与历史报告正文均保留。
- **放行条件 4（受控试运行计划）与切换/重新启用自动化，仍待 GPT 上线裁决**；本轮完成后停止写入。

---
*本报告由单一执行会话生成，所有 Run ID / SHA / 测试数 / 退出码均来自真实工具回读，未推定、未补写。*
