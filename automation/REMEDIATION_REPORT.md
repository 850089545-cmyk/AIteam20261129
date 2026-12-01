# PR #6 整改报告（Muse 审核不通过后｜2026-12-01）

- 仓库：`850089545-cmyk/AIteam20261129`｜分支：`automation/plan-a-poll`（**仅此分支**）
- PR #6：`open` / `merged=false` / `mergeable_state=clean`；**未合并、未改 `main`、未部署 v2.2、未部署 v2.3**
- 执行体：WorkBuddy，普通聊天窗口（非每小时自动化）；远端写入仅经已连接的 GitHub 连接器
- 现有每小时自动化 `fe517472-…`：**已置为 `PAUSED`**，prompt 正文仍为 v2、未改动、未重新启用；不产生重复报告
- 边界：未改 `.github/workflows/`、未改仓库设置/权限/Secrets、未删除或移动任何文件、未调用付费 API、未使用或写入密钥、未执行任何真实业务任务、未新建或修改任何自动化配置（仅暂停状态）

> **重要说明（不得略过）**：仓库内**没有 Muse 审核意见的书面留痕**——PR #6 共 7 条评论全部为 OWNER，`get_reviews` / `get_review_comments` 均为 0 条，Issue #5 仅 1 条评论，历史会话检索亦无命中。因此下文「六项」是按 **GPT 总协调指令五项整改 + 独立复核报告 `PR6_DEV_TEST_REPORT.md`（B1–B7）/ `V22_TEST_REPORT.md`（F1–F5）** 建立的**可核查推定映射**，不是 Muse 原文。请 GPT/Muse 补交书面六项原文，若有出入按原文补正后重跑对应测试。

---

## 0. 六项映射与总览

| # | 问题（推定映射） | 证据来源 | 状态 |
|---|---|---|---|
| 1 | 双实现不一致：租约、未来时间戳、恢复候选修复只在 `claim_lease_v22.py`，生产脚本 `ai_team_poll.py` 未同步 | B4 / D3、F1、GPT 指令 1 | **已整改** |
| 2 | 新增回归测试未接入 CI、各模块测试数量不清、闭环证据不可由 CI 复现 | F2、B6、GPT 指令 1 | **代码与数量已就绪；CI 变更待批准** |
| 3 | 模拟任务与正式队列未隔离；历史基线可被「改回待办 + opt-in」绕过；测试台账有错误未来时间戳、去重语义不一致 | B7、F5、GPT 指令 2 | **已整改** |
| 4 | 真实中断下 `resume_in_progress` 不可达、任务永久孤立；缺租约续期 / 超时接管 / 唯一执行身份 / claim 清理，长任务可能重复接管或重复结果 | B1、B3、D1/D2、GPT 指令 3 | **已整改** |
| 5 | 失败持久化、并发冲突、任务中断与恢复缺少可复现验证（不得用真实业务任务） | B6、GPT 指令 4 | **已在隔离环境验证** |
| 6 | Muse 自动审核未实现、0 条正式 PR review；不得虚报 | B5、F4、GPT 安全边界 | **另行立项；本轮不实现、不虚报** |

---

## 1. 统一生产代码（问题 1）

**代码位置**

| 位置 | 内容 |
|---|---|
| `scripts/ai_team_poll.py:63-70` | `CLOCK_SKEW_TOLERANCE_SECONDS=300`、`SELFTEST_PREFIXES`、`SELFTEST_DIR_MARKERS` |
| `scripts/ai_team_poll.py:217-236` | `claim_is_stale()`：超过 300 秒的未来 `claimed_at` 判 stale；缺失/畸形时间戳仍为 stale |
| `scripts/ai_team_poll.py:238-329` | `classify_claim()` / `renew_claim()` / `takeover_claim()`（原有，继续由唯一实现承载） |
| `scripts/ai_team_poll.py:395-445` | `scan()`：隔离与 `never_queue` 锁在 owner/status 判定之前执行 |
| `scripts/ai_team_poll.py:708-930` | **统一协议区**：`is_selftest_path`、`locked_baseline_paths`、`ledger_status` / `ledger_blocks`、`recovery_candidates`、`build_candidates`、`execution_identity`、`lease_expiry`、`deterministic_result_path`、`claim_task_with_identity`、`heartbeat_claim`、`takeover_claim_with_identity`、`cleanup_own_claim`、`gate_decision` |
| `scripts/claim_lease_v22.py` | 已降级为 **兼容 shim**，只做 `from ai_team_poll import …` re-export，不含任何算法 |
| `automation/AUTOMATION_PROMPT_V23.md` | v2.3 协议草案（delta），**未部署**；`AUTOMATION_PROMPT.md`（v2.2）与 `CONFIG.md` 历史正文未追溯改写 |

**消除了什么**：v2.2 时代 `ai_team_poll.py`（未来时间戳判活租约、无 `recovery_candidates`）与 `claim_lease_v22.py`（已修复）语义相反。现在 `claim_is_stale`、`recovery_candidates` 等在两个模块中是**同一个函数对象**（测试用 `assertIs` 断言），生产者 `run()` 与协议辅助函数共用一份实现。

**测试证据**：`scripts/pr6_offline_audit_test.py::test_single_claim_implementation_has_no_divergence`（`assertIs` 同一对象 + 未来时间戳两项都判 stale）；`scripts/ai_team_recovery_test.py` 24 项全部改为从 `ai_team_poll` 取实现，24/24 通过。

**仍未验证**：真实 Actions runner 上执行统一后的脚本；`main` 上的实际运行（PR 未合并）。

---

## 2. 回归测试与 CI 接入（问题 2）

**代码位置**：`scripts/run_all_tests.py`（统一入口，`MODULES` 四元组，逐模块打印 `N cases | M failed` 并汇总）。

**各模块测试数量（本地 Python 3.13，纯离线）**

| 模块 | 数量 | 覆盖 |
|---|---|---|
| `scripts/ai_team_poll_test.py` | **45** | 生产者筛选、CAS/幂等、`detected_at` 稳定化、失败熔断、9 项真实线程并发 |
| `scripts/ai_team_recovery_test.py` | **24** | 未来时间戳租约 6、恢复候选 8、幂等门禁 7、并发 3 |
| `scripts/pr6_offline_audit_test.py` | **16** | 已交付契约静态核对、隔离/基线/门禁正向用例、本地 bare git 并发回放 |
| `scripts/ai_team_remediation_test.py` | **16**（本轮新增） | 唯一执行身份、续租、超时接管、claim 清理、隔离、确定性结果、失败持久化、并发、中断恢复 |
| **合计** | **101 / 101 通过，0 失败** | 命令：`python scripts/run_all_tests.py` |

原 16 项 `test_GAP_*` 特征化测试（断言缺陷存在以保持 CI 绿色）已**反转断言并改名为正向回归**，不再把未修复缺陷写成预期行为；保留 3 项以 `test_PENDING_*` 命名的诚实占位（新套件未入 CI、`.prompt-v2/` harness 缺失、旧结果文件缺标记），它们断言「现状仍待处理」，不会虚报通过。

**CI 变更：已提出方案，等待批准，本轮未改 workflow。** 具体方案见第 8 节。

**仍未验证**：`verify` 作业在 GitHub Actions（Python 3.11）上执行统一入口；`queue` 作业在真实 `schedule` 事件下写队列（至今所有运行均 `skipped`）。

---

## 3. 测试任务隔离、历史基线保护、台账时间戳（问题 3）

**代码位置**

| 位置 | 内容 |
|---|---|
| `scripts/ai_team_poll.py:708-715` | `is_selftest_path()`：`zz-selftest-` / `selftest-` / `_selftest-` / `zz-mock-` / `mock-` 前缀，或路径含 `/selftest/`、`/__selftest__/`、`/mocks/` |
| `scripts/ai_team_poll.py:425-436` | `scan()` 在读取 owner/status **之前**先隔离，命中即 `skip: selftest_isolated`；无 opt-in 例外 |
| `scripts/ai_team_poll.py:405-412` | `locked` 集合：`never_queue: true` 命中 `skip: historical_baseline_locked`，同样不可被 opt-in 绕过 |
| `scripts/ai_team_poll.py:717-723` | `locked_baseline_paths()` |
| `automation/state/baseline.json` | 6 个 `zz-selftest-*` 模拟任务全部登记**真实 git blob sha** + `never_queue: true`；原有 3 个普通历史条目语义不变 |
| `automation/state/processed.json` | 修正两条错误未来时间戳 `12:11:00Z`/`12:22:00Z` → `04:11:00Z`/`04:22:00Z` UTC；首条无 `status` 的旧条目补显式 `status: executed`；version 6→7 |
| `scripts/ai_team_poll.py:725-740` | `ledger_status()` / `ledger_blocks()`：生产者与消费者共用**同一**判定，任何终态条目（含 `failed`、含无 status 的旧条目）都阻止再次触发 |

**关键性质**：模拟任务即使被人工改回「待办」并加上独立一行 `自动执行: 允许`，也**不会**进入 `items` 或 `blocked`；普通历史条目仍需「人改状态 + opt-in」双条件。两道保护互相独立，前缀规则不依赖基线文件是否被改坏。

**测试证据**：`pr6_offline_audit_test.py::test_selftest_prefix_is_never_queued_even_with_opt_in`、`::test_baseline_never_queue_blocks_opt_in`、`::test_plain_baseline_opt_in_still_works`、`::test_shared_ledger_predicate_blocks_all_terminal_entries`；`ai_team_remediation_test.py::test_all_selftest_prefix_variants_are_isolated`、`::test_mock_task_reset_to_pending_with_opt_in_stays_out_of_queue`、`::test_locked_baseline_helper_blocks_even_with_opt_in`。

**边界**：未删除、未移动、未覆盖任何模拟任务或结果文件；`results/` 只新增原则未破坏（本轮未新增结果文件）。

**仍需所有者确认**：两份旧结果文件 `results/zz-selftest-e2e-20261130T061200Z.md`、`results/zz-selftest-prompt-v2-20261130T081300Z.md` 缺 `task=` / `blob_sha=` 标记且非确定性命名，`find_prior_result()` 定位不到，目前只靠台账兜底。补标记涉及覆盖历史结果文件，本轮**未改**。

---

## 4. 任务恢复安全（问题 4）

**代码位置**

| 位置 | 内容 |
|---|---|
| `scripts/ai_team_poll.py:897-…` | `gate_decision()`：门禁顺序不可调换 |
| `scripts/ai_team_poll.py:742-783` | `recovery_candidates()` / `build_candidates()`：`CANDIDATES = Q_ITEMS ∪ recovery_candidates(Q_CLAIMS)`，按 `(path, blob_sha)` 去重，绝不返回他人**活**租约 |
| `scripts/ai_team_poll.py:785-790` | `execution_identity()`：`run-<sha256(worker|path|blob_sha)[:16]>`，同一三元组永远一个 run id |
| `scripts/ai_team_poll.py:811-828` | `claim_task_with_identity()`：领取即写 `run_id` / `lease_expires_at` / `renew_count=0` |
| `scripts/ai_team_poll.py:830-856` | `heartbeat_claim()`：长任务周期性续租；只有 `worker` 与 `run_id` **同时匹配**才能续租，递增 `renew_count`，阻止长任务被误判超时 |
| `scripts/ai_team_poll.py:858-876` | `takeover_claim_with_identity()`：仅当他人租约 `claim_is_stale()` 为真才接管，写新 `run_id` 并保留 `taken_over_from` / `taken_over_at`；他人活租约绝不接管 |
| `scripts/ai_team_poll.py:798-801` | `deterministic_result_path()`：`results/<stem>-<sha12>.md`，同名已存在即视为上一轮已写入，不产生第二份结果 |
| `scripts/ai_team_poll.py:878-895` | `cleanup_own_claim()`：只移除 `(path, blob_sha, worker)` 完全匹配且 `run_id` 属于本次执行的一条；绝不删他人 claim、绝不改写 `items` / `blocked` / `policy` |
| `automation/AUTOMATION_PROMPT_V23.md` §3/§4 | 协议草案（未部署） |

**B1 根因修复**：v2.2 把 `content_changed`(#4) 放在 `resume_in_progress`(#5) 之前；真实中断发生在状态已写「进行中」之后，任务文件 sha 必然已变，#4 一定先命中 → 清 claim → 生产者永不入队「进行中」→ 任务永久孤立。v2.3 把「状态为进行中 → `resume_in_progress`，跳过状态写入直接续跑」提到内容变更判定之前；`content_changed` 此时只可能落在「待办」/「待执行」，由生产者下一轮用新 sha 重新入队。台账语义统一为 `ledger_blocks()`，`already_executed()` 只用于判定已成功执行这一种收尾方式。

闭环顺序不变：结果 → 待审核 → 台账 → 清 claim；终点只到「待审核」，绝不写「已完成」。

**测试证据**：`pr6_offline_audit_test.py::test_gate_order_resumes_real_interruption`、`::test_content_changed_only_for_edited_pending_task`；`ai_team_remediation_test.py::test_claim_with_identity_has_unique_run_id_and_expiry`、`::test_heartbeat_renews_only_with_matching_run_id`、`::test_heartbeat_keeps_other_claims_and_blocks_premature_takeover`、`::test_expired_foreign_claim_takeover_gets_a_fresh_identity`、`::test_live_foreign_lease_is_never_a_recovery_candidate`、`::test_cleanup_removes_only_my_claim_with_my_run_id`、`::test_deterministic_result_path_is_stable_and_sha_scoped`、`::test_find_prior_result_prevents_a_second_result_file`。

**仍未验证**：v2.3 指令未部署；真实自动化驱动下的中断恢复；极端同毫秒双写。

---

## 5. 隔离环境验证失败持久化 / 并发冲突 / 中断恢复（问题 5）

全部在**隔离离线环境**完成：临时目录 + 本地 `git init --bare` 作为 origin，**未使用任何真实业务任务**、未接触 `main`、未调用外部系统。

| 场景 | 位置 | 结果 |
|---|---|---|
| 失败记录只追加、3 次熔断 | `ai_team_remediation_test.py::test_failure_persistence_is_append_only_and_trips_the_breaker`；`pr6_offline_audit_test.py::test_two_concurrent_failures_are_both_persisted`、`::test_three_concurrent_failures_trip_the_breaker` | 通过：errors 行数与并发失败数一致、第 3 次 `paused=true` 且 `paused_at` 存在、5 个 state 文件全部保留、无删除 |
| 并发冲突（队列 blob sha CAS） | `pr6_offline_audit_test.py::test_single_winner_for_simultaneous_claims`；`ai_team_remediation_test.py::test_concurrent_claims_have_exactly_one_winner`；`ai_team_recovery_test.py::test_two_consumers_on_same_snapshot_only_one_wins` | 通过：同一快照恰好 1 成功 1 冲突，`version` 只 +1，`items` 一字未变 |
| 任务中断与恢复 | `ai_team_remediation_test.py::test_interruption_recovery_produces_exactly_one_result` | 通过：真实中断态（进行中 + sha 已变 + 残留过期 claim + 生产者已跑一轮）最终**只产生 1 个结果文件**，任务到「待审核」，claim 清空 |
| 真实 API 409（历史证据，本轮未重跑） | `V22_TEST_REPORT.md` S2 | 1 次过期 sha 写入被 GitHub 真实 409 拒绝、零写入 |

`101/101` 通过，命令与逐模块数量见第 2 节。

**明确未验证**：真实 Actions runner 的 `if: failure()` 持久化步骤；真实 `schedule` / `queue` 作业；自动化本体真实驱动；真实业务任务链路；两个进程在同一毫秒同时提交且都成功。

---

## 6. Muse 自动审核（问题 6）——另行立项，不虚报

**结论：未实现，本轮也未实现。** `automation/MUSE_REVIEW_DESIGN.md` 仍是设计稿；仓库内 `EXCLUDED_OWNERS` 中「Muse」的语义是「Muse 的任务永不入队」，不是「Muse 来审核」；状态机无 `审核中 / 审核通过 / 退回修改 / 升级`；`queue.json` / `processed.json` 无 `reviewer` / `review_status` / `round` / `verdict`；无 `reviews/` 目录、无审核产物、无调度 Muse 的连接器或自动化；PR #6 仍是 **0 条正式 review、0 条 review thread**。

本轮未创建任何审核状态字段、未新建自动化、未扩展写入白名单、未配置任何连接器或 Secrets、未调用外部或付费 API。按 GPT 指令，Muse 自动审核**另行立项**，Muse 第二轮独立审核由 GPT 组织；本报告只准备被审核材料，不代替审核结论。

**需先解决的授权（沿用 `PR6_DEV_TEST_REPORT.md` §3.3）**：Muse 产品身份与调用通道（三份文档岗位定义互相冲突）、外部调用与费用、自动化变更、写权限范围扩展到 `review.json` / `reviews/`、审核规则正式批准、数据外发授权、CI 与范围决策。

---

## 7. 需所有者 / GPT 授权、本轮一律未执行

| # | 事项 | 类型 |
|---|---|---|
| 1 | 把 `scripts/run_all_tests.py` 挂入 `verify`（第 8 节方案） | **需改 `.github/workflows/`，先提方案等批准** |
| 2 | 把现有每小时自动化的 prompt 从 v2 切换为 v2.2 / v2.3；或重新启用该自动化 | 修改现有自动化指令 / 状态（本轮仅**暂停**，未改 prompt、未启用） |
| 3 | 把 `CONFIG.md` 正文同步为 v2.3 | 配置文件变更（本轮以 V23 草案 + 本报告作 delta，历史正文未追溯改写） |
| 4 | 合并 PR #6 | 用户明确禁止 |
| 5 | 给两份旧结果文件补 `task=` / `blob_sha=` 标记 | 涉及覆盖历史结果文件 |
| 6 | Muse 自动审核立项、扩展写入白名单、外部/付费调用、对 GPT 的主动反馈通道 | 需产品身份与授权 |
| 7 | 真实 `schedule` Actions run、`queue` 作业写队列、真实业务任务链路、极端同毫秒双写 | 上线后观察项，不能作为合并前「已通过」证据 |

---

## 8. CI 变更方案（**仅方案，未应用**，等待批准）

目标：把全部 101 项回归测试接入 CI，并逐模块输出数量；不改权限、不改 schedule、不改 `queue` 作业、不新增 Secrets。

文件：`.github/workflows/ai-team-poll.yml`，`verify` 作业唯一改动（第 39-40 行）：

```diff
-      - name: Offline simulation tests (no writes, no API calls)
-        run: python scripts/ai_team_poll_test.py
+      - name: All offline regression suites (no writes, no API calls)
+        run: python scripts/run_all_tests.py
```

- `run_all_tests.py` 逐模块打印 `ai_team_poll_test: 45 cases | 0 failed` 等四行，末行 `TOTAL: 101 cases across 4 modules | failed modules: none`；任一模块失败即返回非零退出码，CI 变红。
- 纯离线、无网络业务调用、无写入、无 API、无删除；`permissions: contents: read` 保持不变。
- `Dry-run scan against real tasks` 步骤、`queue` 作业、`if: failure()` 持久化步骤、`on:` 触发器全部不动。
- 批准后由人应用该改动；本轮**未修改任何 workflow 文件**。

---

## 9. 本轮边界自查

- 仅写入 `automation/plan-a-poll`：**未合并 PR、未改 `main`、未部署 v2.2、未部署 v2.3**。
- **未修改 `.github/workflows/` 下任何文件**（第 8 节只是方案）。
- **未删除、未移动、未覆盖任何已有任务文件 / 结果文件 / 历史报告**；无 Git 删除类型变更。
- 未改仓库设置、协作权限、分支保护、Secrets；未调用付费 API、未对外发送、未使用或写入密钥。
- 未执行分配给 Grok / DeepSeek / Muse 的任务；未重跑历史任务；未使用真实业务任务。
- 未创建任何新自动化；现有每小时自动化仅由 `ACTIVE` 置为 `PAUSED`（所有者本轮明确指令），prompt 正文保持 v2 未动。
- 所有验证均为离线隔离环境；不得据此声称「已上线」或「CI 已接入」。

---

## 10. 交回 GPT / 准备 Muse 第二轮独立审核

1. 请 GPT 补交 **Muse 六项问题书面原文**；本报告的六项是可核查推定映射，原文若有出入需补正。
2. 请 GPT / 所有者逐项裁决第 7 节授权清单，尤其是第 8 节 workflow 变更方案。
3. Muse 第二轮独立审核建议核查：单一实现 `assertIs` 断言、隔离与 `never_queue` 双保护、门禁换序的真实中断回放、101/101 逐模块数量、本报告所有「未验证」条目是否与事实一致。
4. 审核通过前 PR #6 保持 `open / 未合并`；每小时自动化保持 `PAUSED`，不产生重复报告。
