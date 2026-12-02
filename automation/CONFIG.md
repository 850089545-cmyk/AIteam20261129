# 【测试分支口径】v2.4 review 集成（GPT-WB-20261202-03｜本分支 automation/v24-review-integration）

> 本节仅描述**测试分支**状态，置于文件最前；下方「v2.3 受控部署」口径块及其后历史正文逐字保留，不回溯改写。
> **时间性状态断言的唯一来源是 `automation/state/state_of_record.json`**（v2.4 新增）；本节与该文件冲突时，以该文件为准。

- 授权：`GPT-WB-20261202-03`（GPT 总负责人，v2.4 测试分支开发）。
- 本分支从 main HEAD `24b59e4c9030bf87c373a6af9bdf5303e333a4a0` 创建；**main 未被修改**，生产 CONFIG / 生产 prompt / 生产自动化均未触碰。
- **v2.4 未部署**：本分支改动不构成生产配置切换；合并与部署须 Muse 审核通过后由 GPT 另行裁决。
- v2.4 增量（仅本分支生效）：(1) `automation/state/state_of_record.json` 单一状态来源；(2) 消费者写入白名单新增 `automation/state/review.json`（仅限追加自己的 `pending_review` 条目与补写，绝不改写 Muse 侧字段）；(3) 新增 `automation/AUTOMATION_PROMPT_V24.md`（§15 审核入队 + §10 白名单修订 + §16 静态契约统一）；(4) 新增 `scripts/review_queue.py` 与 `scripts/ai_team_v24_test.py`（新增测试**单独统计**，`scripts/run_all_tests.py` 及原 170 项回归逐字未动）。
- 协议不变式 I1–I14、CAS（原始快照 SHA）、租约梯子 `7200 + 12×600 = 14400` **全部不变**；v2.4 仅在其上增加 review.json 索引文件的写入协议。

---

# 【当前生效状态】v2.3 受控部署（GPT-DEPLOY-20261201-01）

> 本节是**唯一当前生效口径**，置于文件最前；下方标题、状态块与全部正文均为合并前在测试分支形成的历史原文，按「不回溯改写」惯例逐字保留。 <!-- [F6-订正 2026-12-02] 本节降级为历史口径块：v2.4 起时间性状态断言的唯一来源是 automation/state/state_of_record.json，当前生效组合见本文件顶部测试分支口径块与该文件 -->
> 若下方历史正文中的「测试分支 / 未部署 / 需另行授权 / f119c49」等表述与本节冲突，**一律以本节为准**。 <!-- [F6-订正 2026-12-02] 此处「未部署」为元引用（指代下方历史正文的字样），不代表当前状态；当前状态见文件顶部口径块与 automation/state/state_of_record.json -->

- 授权：`GPT-DEPLOY-20261201-01`（GPT 总负责人，v2.3 受控部署与试运行）。
- PR #6 已合并至 `main`，merge commit：`023e92d44b0ee490c596d5624ad453341268c5b6`；已审核基线 HEAD `633eda960c72cac9efe9f86538c48e719e82784d` 的代码、测试与 workflow **未被改写**。
- **生产配置已切换为 v2.3**：本文件现位于 `main`，是生产 `automation/CONFIG.md`。参数 `CLAIM_TTL_SECONDS=7200` / `HEARTBEAT_INTERVAL_SECONDS=600` / `MAX_LEASE_RENEWALS=12` / `MAX_TASK_RUNTIME_SECONDS=14400`，闭合等式 `7200 + 12×600 = 14400`，与 `scripts/ai_team_poll.py` 及四份规范文档一致。
- **WorkBuddy 自动化 `fe517472-…` 的 prompt 已切换为 v2.3**（部署态完整稿见 `automation/AUTOMATION_PROMPT_V23_DEPLOYED.md`）；状态仍为 **PAUSED**，定时执行**未恢复**，未投放真实业务任务。
- **C4 仍为阶段性交付，不标记最终通过**：生产 CONFIG 切换已执行，但端到端试运行、Muse 最终独立审核与 GPT 正式上线裁决尚未完成。
- 合并后 GitHub Actions 的 10 分钟 cron 已在 `main` 生效（`queue` 作业只扫描入队、不执行任务）；该自动调度源及与受控试运行的并行写入风险已如实写入部署报告，是否停用由 GPT 裁决，本授权未包含修改 workflow。
- 历史正文保留的 `未部署` / `PAUSED` / `f119c49` / `阶段性` 等字样是**部署前快照**，不代表当前状态；静态契约测试因此仍会在形式上通过，其语义过期问题在部署报告中明确标注，建议后续单独授权更新契约并重新送审。 <!-- [F6-订正 2026-12-02] 此处「未部署」为元引用，同上；契约更新已在 GPT-WB-20261202-14/16/17 授权链下完成，当前状态以 automation/state/state_of_record.json 为准 -->

---

# 方案 A 配置说明（v2.3｜测试分支｜未部署）

<!-- [F6-订正 2026-12-02] 此标题中的「未部署」表述已过期：本文件现位于本测试分支且 v2.3 已部署至 main（PR #6 已合并）；当前状态见文件顶部口径块与 automation/state/state_of_record.json -->

> **本文件状态（必读，2026-12-01 GPT 上线前最终整改指令 C4）**
>
> - 本文件**仅存在于 `automation/plan-a-poll`（PR #6 测试分支）**，已按 GPT 授权更新为 **v2.3 配置说明**。`main` 当前 HEAD 仍为 `f119c49e7a36ab9dbfa41d2d98373e05701b945c`，**`main` 上不存在 `automation/CONFIG.md`，本轮未对 `main` 做任何写入**——「不得改变 main 上的生产配置」已遵守。
> - **v2.3 未部署**：现有每小时自动化 `fe517472-e9de-4251-88a1-44a29359143f` 仍为 **PAUSED**，其 prompt 正文仍是 **v2**。切换 prompt、切换生产配置、重新启用自动化、合并 PR #6，均需仓库所有者/GPT **另行书面授权**，本轮一律未执行。不得把本文件当作生效的生产配置，也不得据此认定 C4 已最终通过。 <!-- [F6-订正 2026-12-02] 此处「v2.3 未部署」表述已过期：v2.3 已部署 main（PR #6 已合并，见上方口径块）；当前状态见 automation/state/state_of_record.json -->
> - 权威指令：`automation/AUTOMATION_PROMPT_V23_FULL.md`（完整、可独立运行、未部署）与 `automation/AUTOMATION_PROMPT_V23.md`（协议 delta 与订正说明）。`automation/CONFIG_V23_DRAFT.md` 是 C4 阶段性草案，**作为历史文档保留**，不再作为配置口径；四方一致性核对见 `automation/C4_CONFIG_CONSISTENCY_CHECK.md`。 <!-- [F6-订正 2026-12-02] 此处「未部署」表述已过期；当前状态见文件顶部口径块与 automation/state/state_of_record.json -->
> - 已完成的 C5：`.github/workflows/ai-team-poll.yml` 的 `verify` 作业在 **Python 3.11** 上通过 `scripts/run_all_tests.py` 跑全套（见 `automation/C5_CI_VERIFICATION_REPORT.md`）。已关闭的 C6：`automation/C6_LEGACY_RESULTS_PROVENANCE.md`。
> - C3 最终整改：GPT 原则上接受 Muse 第三轮 `AUDIT_ROUND3_MUSE.md` §4 建议，保留 600s / 12 次，**最大租期由旧值收紧为 14400 秒**（见 §4.2）。
> - 授权依据：Issue #5（2026-11-30 批准方案 A）；GPT 第三轮/第四阶段/上线前最终整改指令。范围：仅测试分支文档、测试与代码；未改 `main`、未改生产配置、未恢复自动化、未执行真实业务任务。

授权依据：Issue #5（2026-11-30，仓库所有者批准）。本文件只描述配置，不代替验证记录；实际部署与测试结果见各测试报告。

---

## 1. 双层节拍

| 层 | 频率 | 位置 | 职责 |
|---|---|---|---|
| 检查层 | 每 10 分钟 | GitHub Actions `ai-team-poll.yml`，cron `3,13,23,33,43,53 * * * *`（UTC，避开整点） | 只读扫描 `tasks/`，把符合条件的任务写入 `automation/state/queue.json`；**从不执行任务** |
| 执行层 | 每小时（**当前 PAUSED**） | WorkBuddy 自动化 `fe517472-…`，`FREQ=HOURLY;INTERVAL=1` | 消费队列，执行任务，写 `results/` 并更新状态；prompt 仍为 v2 |

GitHub 官方限制（已核实）：scheduled workflow 最短间隔 5 分钟；只在默认分支运行；高负载时可能延迟甚至丢弃排队作业；公开仓库 60 天无活动会自动禁用。10 分钟是计划节拍，不是硬实时保证。现有自动化状态为 **PAUSED**（2026-12-01 所有者指令暂停，避免重复报告）。

## 2. 执行范围（生产者入队条件，全部满足）

1. 路径为 `tasks/*.md`，且文件名不是 `README.md`
2. `负责人` **严格等于** `WorkBuddy`；只解析 `负责人` / `Owner` / `Assignee`，**不解析** `执行者` / `文件整理与提交`
3. `状态` 严格属于 `待办` / `待执行`；`待 Grok 执行`、`进行中`、`待审核`、`已完成` 一律**不入队**（`进行中` 仅作为消费者中断恢复候选，见 §4.3 幂等门禁）
4. 不在启用基线中（或已显式 opt-in），且 `(path, blob_sha)` 不在已处理台账中
5. **v2.3 加固**：`is_selftest_path()` 前缀/目录隔离在读取 owner/status **之前**执行，命中即 `skip: selftest_isolated`，无 opt-in 例外；`baseline.json` 中 `never_queue: true` 的条目命中即 `skip: historical_baseline_locked`，不可绕过

分配给 `Grok` / `DeepSeek` / `Muse` 的任务永不入队（白名单机制，不是黑名单）。

## 3. 历史任务与去重

- `automation/state/baseline.json`：启用瞬间从 GitHub Contents API 只读采集的 `tasks/` 快照，记录 `path` 与 `blob_sha`。基线内文件永久视为历史任务，默认永不自动执行。
- 确需重跑历史任务：必须由人显式把状态改成 `待办`/`待执行`，**并**在文件中加入独立一行 `自动执行: 允许`；两个条件缺一不可。
- `automation/state/processed.json`：**生产者与消费者共用 `ledger_blocks()` 一个谓词**——`(path, blob_sha)` 的任何终态条目（含 `failed`、含无 `status` 的旧格式条目）都阻止再次触发；`already_executed()` 只用于判定「已成功执行」这一种收尾方式。
- `scripts/ai_team_poll.py` 用 git blob SHA-1 算法本地计算文件指纹，与 GitHub Contents API 的 `sha` 同算法。
- `baseline.json` 或 `processed.json` 缺失时脚本拒绝扫描（exit 1 + 错误记录）；消费者侧同样必须**结束、零写入**，绝不自行创建。

## 4. 并发协议（v2.3 核心）

### 4.1 原始快照 SHA CAS（I11）

四个写入点均必须以**读屏障时读到的原始快照 blob sha** 做 CAS，**严禁在写屏障阶段重读当前 sha 顶替**：

| 写入方 | 写入对象 | CAS 依据 | 冲突时 |
|---|---|---|---|
| 生产者 | `queue.json` 的 `items` / `blocked` / `version` | 队列 blob sha + `--expect-revision` | 放弃本轮，下一轮重读，不重试 |
| 消费者领取 / 续租 / 接管 / 清 claim | `queue.json` 的 `claims` / `version` | 队列原始快照 blob sha（HTTP 409） | 放弃本轮，下一轮重读，不重试 |
| 消费者状态变更 | `tasks/*.md` 状态字段 | 任务文件原始快照 blob sha（HTTP 409） | 放弃，不覆盖已变更的状态 |
| 消费者完成 | `processed.json` 的 `items` | 台账原始快照 blob sha | 放弃，下一轮补写 |

- `scripts/cas_harness.py::SnapshotStore` 是不可变 `Snapshot(value, sha)` + 读/写双屏障的唯一 harness；`cas_write()` 只接受 `read()` 返回的 Snapshot，手搓 sha / 重读当前 sha / 来自其他 store 的 sha 一律抛 `ForgedSha`；过期抛 `StaleSnapshot`（HTTP 409 等价）且**零写入**。
- 负向对照 `cas_write_current_sha()` + `test_negative_control_current_sha_protocol_is_defective` 证明旧协议会让两个消费者同时成功。
- `claims` 是队列一等字段；`preserve_claims()` **合并**而非覆盖；消费者**绝不改写 `items` / `blocked` / `policy`（I1）**；所有冲突方**单次不重试**，由下一调度周期用新快照重做。

### 4.2 心跳间隔 / 续期上限 / 超时退出（C3 最终整改）

| 常量 | 值 | 含义 |
|---|---|---|---|
| `CLAIM_TTL_SECONDS` | 7200 | 单次租约有效期；活租约绝不接管 |
| `CLOCK_SKEW_TOLERANCE_SECONDS` | 300 | 未来时间戳超容差视为 stale |
| `HEARTBEAT_INTERVAL_SECONDS` | **600** | 两次心跳最小间隔；过早心跳被拒，不写队列、不消耗配额 |
| `MAX_LEASE_RENEWALS` | **12** | 单次尝试续期上限；达到即 `timeout_exit` |
| `MAX_TASK_RUNTIME_SECONDS` | **14400** | 从 `started_at` 起算的绝对墙钟上限 |
| `TIMEOUT_REASON` | `lease_timeout_exit` | 超时退出的失败原因码 |

- 判定顺序（不可调换）：`not_owner` → `run_id_mismatch` → **`timeout_exit`（runtime 超限 / 续期耗尽）** → `stale` → `heartbeat_too_soon` → `renew`。超时优先于 stale。超时退出是**终态**：写 `失败（lease_timeout_exit）`、追加 `errors.md`、台账记 `failed`、清 claim；**不新建尝试、不重试**。
- **梯子闭合**：`14400 = CLAIM_TTL_SECONDS + MAX_LEASE_RENEWALS × HEARTBEAT_INTERVAL_SECONDS = 7200 + 12 × 600`，即最后一次合法续租后他人可接管租约的最早时刻。GPT 已按 Muse 第三轮 §4 建议把旧最大租期收紧到该值，消除「租约已可被接管、卡住不心跳的 worker 却不自行退出」的重叠窗口。**合作型 worker 仍在第 13 次心跳（约 7800s）因续租耗尽退出，绝不可声称任务最长可跑 4 小时或 5 小时。**
- 不是只改常量：`scripts/ai_team_round3_test.py::C3LeaseBoundaryConcurrency` 实测续租耗尽、14400/14401 边界超时优先、活/到期租约接管、边界时刻双接管者原始快照 CAS 单赢、结果幂等与 WORKER_ID 重叠预检；`scripts/run_stress_validation.py` 以 100 次并发专项 + 10 次完整回归复验。

### 4.3 唯一执行身份与结果幂等（I12）

- 每次**独立执行尝试**由 `new_run_id()` 生成全新 `run_id`（含 UUID4，跨进程唯一）；`scope_id = execution_identity(worker, path, blob_sha)` 保持稳定，供任务作用域关联，**它明确不是「每次执行唯一」**。
- 领取 / 接管时把 `run_id`、`scope_id`、`started_at`、`last_heartbeat_at`、`lease_expires_at`、`renew_count=0` 与三个策略常量一并写入 claim；续租必须 `worker` 与 `run_id` **同时匹配**；他人活租约绝不接管，他人过期租约接管时生成全新 `run_id` 并保留 `taken_over_from` / `taken_over_at`。
- 候选集是 `Q_ITEMS ∪ recovery_candidates(Q_CLAIMS, WORKER_ID)`；`gate_decision()` 门禁顺序保证 `resume_in_progress` 早于 `content_changed`。
- **结果幂等按任务作用域**：`deterministic_result_path(path, blob_sha) = results/<stem>-<sha12>.md`，**不含 `run_id`**；`find_prior_result()` + `gate_decision()` 保证同一任务只产生一个结果文件（I5）。

### 4.4 WORKER_ID 重叠防护（I14）

`WORKER_ID = workbuddy-hourly-01` 为**单例身份**，`OVERLAP_REASON = "overlapping_run"`。三层强制手段：

1. **第 0 步只读预检** `worker_overlap_decision()`：发现同一 `worker`、非 stale、`run_id` 不同的另一条活 claim 即 `overlapping_run`，**零写入退出**（claim / 状态 / 结果 / 台账 / `errors.md` 全不写）。
2. **队列 blob sha CAS 领取（I2 / I7）**：同一毫秒双启动只有一个写成功，另一个 HTTP 409 放弃；I3 + `MAX_TASKS=1` 保证不会并行处理两个任务。
3. **调度层单点**：自动化仍 `PAUSED`、prompt 仍 v2；重新启用或新增共用该 `WORKER_ID` 的调度源须所有者书面授权。

stale / 时间戳缺失或畸形 / 他人 claim **不算活实例**，仍须可恢复。

## 5. 状态机与结果落盘

`待办 / 待执行` → `进行中` → `待审核` →（人工验收）→ `已完成`。自动化的终点是 `待审核`，**绝不直接写「已完成」**。

- 结果文件 `results/<任务文件名去扩展名>-<执行前 blob_sha 前 12 位>.md`（**确定性命名**），**只新增不覆盖**，正文必须含独立两行 `task=<path>` 与 `blob_sha=<blob_sha>`，并写 `run_id=<id>` 便于审计。
- 成功后把 `(path, blob_sha)` 追加到 `processed.json`（带台账 blob sha CAS），并**只清理自己的 claim**。
- 两份历史自测结果文件的真实来源与状态标记见 `automation/C6_LEGACY_RESULTS_PROVENANCE.md`（C6：原文逐字节保留，只追加补记，不伪造历史验收结论）。

## 6. `recovered_after_failed` 收尾（I13）

`gate_decision()` 返回 `recovered_after_failed` 后必须调用 `recovered_failed_closeout_plan()` + `apply_recovered_failed_closeout()` 完成六项：结果确认（只读，绝不新建/删除）、台账更新（幂等，已有 `failed` 不追加、成功条目绝不覆盖）、任务状态（保持失败终态，绝不回写待办/进行中/待审核，绝不写已完成）、claim 清理（只清自己 `worker` + `run_id` 完全匹配的一条）、`errors.md` **追加且仅追加一行**收尾审计（`reason=recovered_after_failed_closed`，`counts_toward_breaker=false`，**不计入**熔断）、重复执行防护（收尾后 `ledger_blocks()` 为真且 `gate_decision()` 不为 `execute`）。写入顺序：任务状态（仅需纠正时）→ `processed.json` → `queue.json` → `errors.md`，每项带原始快照 sha CAS；**结果目录零写入**。逐项文字见 `AUTOMATION_PROMPT_V23.md` §3.1。

## 7. 失败处理

单次运行内不重试；`errors.md` 只追加；3 次连续失败 `paused=true` 需人工恢复；`scripts/persist_failure.py` 每次从远端 tip 重算、只提交 errors/health、CAS 重试 5 次；`baseline.json` / `processed.json` 缺失时拒绝扫描，绝不静默关闭保护。命中敏感词的任务进入 `blocked`，**不执行**，状态建议置 `待人工确认`。

## 8. 权限限制（硬边界）

允许：`tasks/*.md` 状态字段、`results/*.md`（新增）、`automation/state/*`、仓库内追加 Issue 评论留痕；Actions 作业级 `contents: read`（检查/verify）/ `contents: write`（queue）。

禁止：删除任何文件或任何 Git 删除类型变更；调用付费 API、采购、支付、部署、发布、上架；修改仓库设置、协作权限、分支保护、Secrets；对外发信、向外部系统发送数据、使用或写入密钥；执行他人任务、重跑历史任务。

**关于 workflow**：消费者自动化本身永不修改 `.github/workflows/`（防自我提权）。GPT 第四阶段已单独授权在**测试分支**把 `verify` 作业接入统一测试入口（C5），`main` 上的 workflow 未改；任何后续改动仍需单独授权。

## 9. 测试与 CI（如实标注，不硬编码总数）

- 统一入口 `scripts/run_all_tests.py` 由 `suite.countTestCases()` **动态统计**用例数，新增测试后总数如实变化，不硬编码 101 / 132 / 153。
- 压力验证 `scripts/run_stress_validation.py --concurrency-runs 100 --regression-runs 10`（低于阈值直接拒绝执行）。
- **C5 已接线**：`verify` 作业 `python-version: '3.11'`，`python --version` 回显，`python scripts/run_all_tests.py` 跑全套，`python scripts/ai_team_poll.py --root . --dry-run`；`queue` 作业仍只在 schedule + `main` 上跑且从未真实执行过。CI 证据见 `C5_CI_VERIFICATION_REPORT.md` 与 `automation/state/c5-logs/`。

## 10. 实现状态（如实标注）

- 本文件（v2.3 配置说明）与 `AUTOMATION_PROMPT_V23_FULL.md` 均为**未部署**文档；生产自动化 `fe517472-…`：**PAUSED**，prompt 仍为 v2。 <!-- [F6-订正 2026-12-02] 此行「未部署」表述已过期（v2.3 已部署 main）；「PAUSED / prompt 仍为 v2」的实时状态以 automation/state/state_of_record.json 为准 -->
- 代码级验证全部为**离线隔离测试 + GitHub Actions Python 3.11 的 verify**；真实 `schedule` run、`queue` 作业写队列、自动化本体真实驱动、真实业务任务链路、真实长任务心跳链路、真实 GitHub API 同毫秒双写、Actions runner 上的连续压力验证与 `if: failure()` 持久化、Muse 自动审核，一律**未验证**。
- 总体仍为「部分启用 / 待审核」，PR #6 保持 `open` / 未合并。

## 11. 与正式验收条件 C1–C6 的口径说明

权威原文：`automation/ACCEPTANCE_CONDITIONS_C1_C5.md`（Muse 第二轮 §8）、`AUDIT_ROUND1_MUSE.md`、`AUDIT_ROUND2_MUSE.md`、`AUDIT_ROUND3_MUSE.md`（提交 `d1cfbbe2`）。

| 条件 | 交付位置 | 状态 |
|---|---|---|
| C1 原始快照 SHA CAS + 稳定性 | `scripts/cas_harness.py`、§4.1、压力日志 | 已满足 |
| C2 `recovered_after_failed` 四动作 + 反向对照 | `AUTOMATION_PROMPT_V23.md` §3.1、本文 §6、`ai_team_acceptance_test.py` | 已满足 |
| C3 心跳 / 上限 / 唯一 run_id / WORKER_ID 重叠 | `AUTOMATION_PROMPT_V23.md` §4、本文 §4.2–4.4 | **本轮已按 GPT 指令把最大租期改为 14400 并补边界/并发实测**；参数逻辑关系仍由 Muse 定向复核 |
| C4 完整 prompt + **CONFIG 正文同步 v2.3** + N6 订正 | `AUTOMATION_PROMPT_V23_FULL.md`、**本文（测试分支 v2.3）**、V23 §0/§6 订正 | **阶段性满足**：GPT 授权测试分支 CONFIG 更新至 v2.3；`main` 生产配置未改、v2.3 未部署，**C4 不标记最终通过** <!-- [F6-订正 2026-12-02] 此格「v2.3 未部署」表述已过期：v2.3 已部署 main；C4 的实时状态以 automation/state/state_of_record.json 为准 --> |
| C5 CI 接线 + Python 3.11 `verify=success` | `.github/workflows/ai-team-poll.yml`、`C5_CI_VERIFICATION_REPORT.md` | 已满足（最终 HEAD 的 verify 见最终整改报告） |
| C6 两份历史结果文件 | `C6_LEGACY_RESULTS_PROVENANCE.md`、`automation/state/c6-legacy-results.json` | 本轮按 GPT 决定关闭：保留原文、补真实来源与状态标记、不伪造验收 |

**结论**：C4 仅为阶段性交付、v2.3 未部署、真实运行零记录；**不得宣告 C1–C6 全部验收通过**。合并、切换生产配置、重新启用自动化、投放真实业务任务均须 GPT / 所有者另行裁决。 <!-- [F6-订正 2026-12-02] 此行「v2.3 未部署」与「真实运行零记录」两处表述均已过期：v2.3 已部署 main；main 的 schedule 已实际运行多次（截至 2026-12-02T00:20Z 观测共 4 次：#204/#205/#212/#218）且全部零写入；当前状态以 automation/state/state_of_record.json 为准 -->
