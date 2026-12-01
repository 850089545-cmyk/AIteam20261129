# 方案 A 部署与验证报告

- 生成时间：2026-11-30 03:42 UTC（北京时间 11:42）
- **补充修订：2026-11-30 04:04 UTC（北京时间 12:04）**，见第 8 节「重复扫描幂等修复」。第 1–7 节保留初始部署时点的原始记录，未追溯改写。
- **补充修订：2026-11-30 04:53 UTC（北京时间 12:53）**，见第 9 节「生产者 / 消费者并发测试」。第 1–8 节同样不追溯改写。
- 授权依据：Issue #5（2026-11-30，仓库所有者批准方案 A 及其安全限制）
- 配置说明：`automation/CONFIG.md`
- **总体结论：部分启用。** 配置已通过 PR 提交并经真实 Actions 运行验证，但定时调度与自动化首轮执行尚未发生，不得标记为已通过。

## 1. GitHub 提交记录

分支 `automation/plan-a-poll`，基于 `main` 的 `f119c49e7a36ab9dbfa41d2d98373e05701b945c` 创建；**未直接修改 main**。

| commit | 时间 (UTC) | 内容 |
|---|---|---|
| `a92fca08f5781bc861f9e4ef676bc5ed4e92afb5` | 03:30:20 | workflow、5 个 state 文件、CONFIG.md（共 7 个新增文件） |
| `ec219ae1b9f8295a8c494ef465fd07cfa4310b78` | 03:34:26 | `scripts/ai_team_poll.py` |
| `2b02698e077b5bddd2bd9023c06d8f16830f613b` | 03:36:25 | `scripts/ai_team_poll_test.py` |
| 本文件所在提交 | 03:42 | `automation/DEPLOYMENT_REPORT.md` |

Pull Request：**https://github.com/850089545-cmyk/AIteam20261129/pull/6**（base `main`，open，未合并）

全部为**新增文件**，无删除、无对现有文件的修改。回读校验：7 个配置/状态文件 + 2 个 Python 脚本的 git blob sha 与本地构建版本**逐字一致**。

## 2. WorkBuddy 自动化任务状态

| 项 | 值 |
|---|---|
| 自动化 ID | `fe517472-e9de-4251-88a1-44a29359143f` |
| 名称 | AI 团队方案 A｜每小时消费任务队列 |
| 状态 | **ACTIVE** |
| 类型 / 规则 | recurring / `FREQ=HOURLY;INTERVAL=1` |
| 首次计划运行 | `2026-11-30T04:39:24Z`（北京时间 12:39:24） |
| 绑定连接器 | `github` |
| 运行工作目录 | `C:\Users\85008\WorkBuddy\automation-2026-11-30-11-39-24`（系统自动分配） |
| **实际运行记录** | **无**。创建于 03:39 UTC，首次触发前不可能有运行证据，此项不得标记为已验证 |

自动化 prompt 已自包含全部安全边界：只消费 `main` 上的 `queue.json`；队列不存在或为空时零写入直接结束；负责人/状态严格匹配；CAS 抢占；结果只新增；终点为「待审核」；失败不重试且 3 次熔断；敏感词与额外授权需求暂停等待人工确认；禁止删除、付费、部署、权限变更、外部发送、改 workflow。

## 3. GitHub Actions 运行证据

`GET /repos/.../actions/workflows` 返回 `total_count=2`，新增的 `AI team task poll (plan A)` 状态 `active`，工作流已被 GitHub 识别。

| run | 事件 | 时间 (UTC) | 结论 | 说明 |
|---|---|---|---|---|
| [46347484821](https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46347484821) | push | 03:30:22 | failure | 分批提交期间 `Offline simulation tests` 步骤找不到尚未推送的测试脚本 |
| [46347910288](https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46347910288) | push | 03:34:28 | failure | 同上，测试脚本仍未推送 |
| [46348117017](https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46348117017) | push | 03:36:28 | **success** | `Offline simulation tests` 与 `Dry-run scan against real tasks` 两步均成功 |
| [46348264530](https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46348264530) | pull_request | 03:37:50 | **success** | PR 检查通过，两步均成功 |

前两次失败原因已通过作业步骤明细核实，属于**分批提交造成的暂时性缺文件**，在第三个提交补齐后消除，未做任何掩盖或重试伪装。四次运行的 `queue` 作业均为 `skipped`（事件非 `schedule`，符合 `if: github.event_name == 'schedule'` 设计）——**写队列作业至今未运行过**。

按 GitHub 官方规则，scheduled workflow 只在默认分支生效，因此 **PR 合并前不会产生任何 schedule run**，每 10 分钟的检查节拍尚未实际发生。

## 4. 测试结果

| 项目 | 结果 |
|---|---|
| 离线模拟测试（本地，Python 3.13） | **16/16 通过** |
| 用 GitHub 分支回读的脚本重跑测试（Python 3.13） | **16/16 通过** |
| GitHub Actions `verify` 作业（Python 3.11，ubuntu-latest） | **2 次成功**（含 16 项测试 + 真实 tasks dry-run） |
| 真实 3 个任务文件的 git blob SHA-1 与 Contents API `sha` 比对 | **3/3 MATCH** |
| 对真实 `tasks/` 的 dry-run | `items=[]`、`blocked=[]`，**历史任务 0 入队**；跳过原因分别为 `owner_not_workbuddy`（Grok）、`owner_not_workbuddy`（无负责人字段）、`readme_not_a_task` |
| 端到端模拟新增任务 | 入队 `version 0→1`；重跑 version 不变（幂等）；`--expect-revision 0` 冲突返回 `2` 且不写文件 |
| 覆盖点 | 负责人严格匹配、状态严格匹配、`执行者`/`文件整理与提交` 不冒充负责人、README 排除、历史基线排除与显式 opt-in、已处理台账去重、敏感词拦截、CAS 冲突放弃、幂等、dry-run 零写入、失败 3 次熔断、暂停跳过 |

测试脚本已移除任何显式删除语义，失败路径改用 `unittest.mock.patch` 注入模拟异常。

## 5. 验证状态矩阵（严格区分已验证与未验证）

| 机制 | 状态 | 依据 |
|---|---|---|
| 字段筛选 / 历史基线 / 台账去重 / 幂等 / 失败熔断 / 敏感词 | 已验证（逻辑层） | 16 项离线测试 + Actions 真实运行 |
| CAS 抢占函数 `claim()`、队列 revision 冲突放弃 | 已验证（逻辑层） | 离线测试 |
| 配置文件与脚本传输一致性 | 已验证 | 9 个文件 blob sha 回读 MATCH |
| workflow 语法、`verify` 作业可运行 | 已验证 | 4 次真实 Actions run（2 成功） |
| GitHub API 层 `create_or_update_file` 带 sha 的 409 行为 | 未实测 | 仅离线函数验证，无真实并发写入测试 |
| `schedule` 每 10 分钟定时触发 | **未验证** | 只在默认分支生效，PR 未合并 |
| `queue` 作业写队列 + 自动提交 | **未验证** | 4 次运行均 skipped |
| WorkBuddy 每小时自动化实际执行 | **未验证** | 刚创建，无运行记录 |
| 任务真实执行 → 结果写回 → 状态置待审核 | **未验证** | 当前无符合条件的新任务；按设计不应自动重跑历史任务 |

**结论：部分启用。** 检查层配置就绪但定时节拍待 PR 合并；执行层自动化已 ACTIVE 但待首次触发；全链路端到端执行尚未验证。以上未验证项一律不标记为通过。

## 6. 安全边界落实情况

- 未删除任何仓库文件；未修改 `main`；未修改任何现有文件。
- 未修改仓库设置、协作权限、分支保护、Secrets；未变更连接器授权；未创建任何令牌或密钥；未调用付费 API；未部署、发布、对外发送。
- 未重跑任何历史任务；`tasks/` 下 3 个现有文件状态未改动。
- 未执行分配给 Grok / DeepSeek / Muse 的任务。
- GITHUB_TOKEN 权限：检查作业 `contents: read`，排队作业 `contents: write`（最小集，仅作业级声明）。

## 7. 后续步骤（需人工执行 / 授权）

1. 审阅并合并 PR #6 到 `main`，检查层才可能开始按 cron 运行。
2. 合并后在 Actions 页手动 `workflow_dispatch` 触发一次 `verify` 作业复核。
3. 等待 UTC 每小时第 03/13/23/33/43/53 分的 `schedule` run，确认 `queue` 作业首次执行与 `automation/state/queue.json` 行为。
4. 北京时间 12:39 之后核对 WorkBuddy 自动化 `fe517472-...` 的首次运行记录。
5. 若要验证完整执行链路，需另行新建一个 `负责人: WorkBuddy` + `状态: 待办` 的新任务文件并明确授权写入测试；本轮未创建任何测试任务，以免污染仓库。

## 8. 补充修订：重复扫描幂等修复（2026-11-30 04:04 UTC）

### 8.1 问题与根因

`scripts/ai_team_poll.py` 的 `scan()` 每次都给队列条目写入当前时间 `detected_at`。`run()` 用 `old.items == result.items` 判断 payload 是否变化，因此即使任务文件一字未改，两次扫描的 `detected_at` 也不同 → `same_payload=false` → 每轮都 `changed=true` → 队列 `version` 自增并触发一次空提交。以 cron 每 10 分钟的节拍计算，会产生持续的无意义提交噪声。

原有 `test_idempotent_rerun_does_not_bump_version` 未能发现该问题：两次扫描在同一秒内完成，`now_iso()` 秒级精度恰好返回相同字符串，属于**假通过**。

### 8.2 修复方式

- 新增 `stabilize_detected_at(entries, previous, fallback)`：以 `(path, blob_sha)` 为键，把队列中已有的 `detected_at` 沿用给未变化任务；只有新任务或任务内容变化（blob sha 改变）才取新的首次发现时间。
- `run()` 在 CAS revision 检查之后、payload 比较之前，对 `items` 与 `blocked` 都执行该稳定化。
- `detected_at` 语义明确为「首次发现时间」，不改变任何筛选条件、状态机或安全限制。
- workflow 未作改动：其提交步骤仍由 `if: steps.poll.outputs.changed == 'true'` 与 `git diff --cached --quiet` 双重把关。修复后重复扫描 `changed=false` 且 `queue.json` 字节不变，两个条件都不会触发提交。

### 8.3 新增测试（5 项，累计 21 项）

| 用例 | 断言 |
|---|---|
| `test_scan_clock_drift_is_reproduced_by_fake_clock` | 用可控递增时钟证明未稳定化时两次 `scan()` 的 `detected_at` 确实不同（回归用例的前提守卫） |
| `test_repeated_scan_of_same_pending_task_is_change_free` | **核心要求**：同一 `待执行` 任务连续扫描两次，第二次 `changed=false`、`version` 不增、`detected_at` 保持首次值、`generated_at` 不变、队列文件字节完全一致、`GITHUB_OUTPUT` 为 `changed=false`，因而不产生新提交 |
| `test_blocked_tasks_also_do_not_churn_on_repeated_scan` | `blocked` 列表同样不因时间戳变化而反复更新 |
| `test_real_change_still_bumps_version_once` | 稳态后新增一个任务仍恰好 `version 1→2` 且 `changed=true`，修复不会吞掉真实变更 |
| `test_stabilize_only_reuses_matching_path_and_sha` | 仅 `(path, blob_sha)` 完全匹配才沿用旧时间戳；文件被编辑后取新值 |

### 8.4 验证结果

| 项目 | 结果 |
|---|---|
| 本地离线测试（Python 3.13） | **21/21 通过** |
| 反向对照（禁用 `stabilize_detected_at` 模拟修复前） | 新增回归用例失败 `version 2 != 1`，旧幂等用例仍通过 → 证实测试确实能抓到该缺陷、且旧用例是假通过 |
| 强制时间漂移的双次扫描演示 | 第 1 次 `version=1 changed=true`；第 2 次 `version=1 changed=false` |
| 真实 3 个任务文件 dry-run 回归 | `items=[]`、`blocked=[]`；跳过原因仍为 Grok 任务、无负责人字段记录、README → 安全筛选未受影响 |
| GitHub Actions `verify` 作业 | 本修订提交触发的 push / pull_request 两次运行结论见 PR #6 评论与 Actions 页 |

### 8.5 安全边界与未验证项

本次修订只改 `scripts/ai_team_poll.py`、`scripts/ai_team_poll_test.py` 与两份文档；**未修改 `.github/workflows/`、未改筛选/权限/失败处理规则、未合并 PR、未改 `main`、未删除任何文件、未创建令牌或密钥**。

第 5 节的未验证项全部保持原状：`schedule` 定时触发、`queue` 作业写队列、WorkBuddy 自动化首次实际执行、端到端任务执行，仍为**未验证**；总体结论仍是**部分启用**。

## 9. 补充修订：生产者 / 消费者并发测试（2026-11-30 04:53 UTC）

### 9.1 本轮要验证的问题

用户要求「队列生产者与消费者并发测试，重点验证任务领取、状态变更和队列更新互不覆盖」。核对第 8 节后的分支状态，发现一个真实缺口：

- `queue.json` 只有 `version` / `items` / `blocked`，**没有记录「谁领了哪个任务」的落盘位置**。`claim()` 只是布尔判定函数，领取结果不写回队列。
- 生产者 `run()` 用 `write_json()` **全量重写**队列。若消费者同时写入领取信息，生产者下一轮扫描会把该信息整段抹掉；反过来，消费者若基于旧队列快照写回，也会把生产者新入队的任务抹掉（丢失更新）。
- 领取与改状态之间存在窗口：任务文件此时仍是 `待办`，生产者重扫会把它重新放进 `items`，第二个消费者可能重复领取同一任务。

因此本轮先补齐最小必要的并发协议，再用真实线程并发测试验证它，而不是只跑一次串行的「看起来没问题」的演示。

### 9.2 代码修订（2 个脚本 + 2 份文档）

| 新增 | 作用 |
|---|---|
| `set_status(text, status)` | 纯文本变换，只替换状态字段；消费者在 CAS 写入前生成新内容 |
| `active_claims(queue)` | 领取列表快照 |
| `claim_task(queue, path, blob_sha, worker)` | 消费者领取：任务仍在 `items`、`blob_sha` 匹配、未被他人领取才成功；返回**新**队列（version +1），不修改入参 |
| `complete_task(...)` | 只允许领取者本人清除自己的 claim |
| `preserve_claims(previous, result)` | 生产者合并：保留 `claims`，把已领取任务从 `items`/`blocked` 移出并记 `claimed_in_progress` |

`run()` 相应改动：CAS revision 检查之后调用 `preserve_claims()`；payload 比较纳入 `claims`；写队列时带上 `claims` 字段。**筛选条件、状态机、敏感词、失败熔断、dry-run 零写入、`detected_at` 稳定化全部保持原样**，21 项旧测试无一项改动、无一项失败。

### 9.3 并发测试设计

`SharedRepo` 在真实临时目录上模拟 GitHub Contents API 的乐观并发：每次写入必须提交它读到的 git blob sha，sha 过期抛 `Conflict`（等价 HTTP 409）且**不写任何字节**；短锁只覆盖单次读 / 单次比较写入，快照在写入临界区之外读取，因此线程确实交错、冲突确实发生。

- 生产者调用**真实的 `poll.run()`**，用 `--expect-revision` 做队列 CAS。
- 消费者调用 `claim_task()` 领取、`set_status()` + blob sha CAS 改状态、`append_ledger()` 写台账。
- 用 `threading.Barrier` 分「同时读快照 → 同时写」两阶段，制造确定性的真实竞态；另有多轮混合竞争用例。

新增 9 项测试（21 → **30 项**）：

| 用例 | 验证点 |
|---|---|
| `test_set_status_changes_only_the_status_line` | 状态变更只改状态行，正文与行数不变，blob sha 变化 |
| `test_claim_task_is_pure_exclusive_and_version_safe` | 领取不修改入参、version +1、重复领取 / 过期 sha / 不存在任务均拒绝、他人不能清 claim |
| `test_producer_preserve_claims_keeps_new_tasks_and_inflight_claim` | 生产者合并后新任务入队 + 旧 claim 保留 + 已领取任务被移出 |
| `test_concurrent_consumers_only_one_wins_the_claim` | **3 个真实线程读同一快照后争抢同一任务**：恰好 1 个成功、2 个 409，version 只 +1，`items` 一字未变 |
| `test_producer_scan_never_overwrites_an_inflight_claim` | 生产者持过期 revision 放弃且队列字节不变；状态改为「进行中」+ 新增任务后，生产者收敛轮保留 claim、加入新任务；再扫一轮仍 `changed=false` |
| `test_stale_blob_sha_blocks_status_overwrite` | 第二个消费者持过期 blob sha 改状态被拒，任务文件与其他任务文件字节均不被覆盖 |
| `test_mixed_concurrent_rounds_preserve_all_invariants` | 多轮竞争：无丢失更新、无重复领取、每次成功写入 version 恰好 +1、transition 数 == 最终 version |
| `test_concurrent_processed_ledger_writes_do_not_lose_entries` | 台账并发追加，冲突方下一轮补写后两条记录都在 |
| `test_concurrency_never_deletes_files` | 并发路径只新增文件，无任何删除 |

### 9.4 验证结果

| 项目 | 结果 |
|---|---|
| 本地全套离线 + 并发测试（Python 3.13） | **30/30 通过**（0.50s） |
| **反向对照**：把 `preserve_claims` 临时替换成「丢弃 claims」以模拟修订前行为 | `test_producer_scan_never_overwrites_an_inflight_claim` 与 `test_mixed_concurrent_rounds_preserve_all_invariants` **2 项失败** → 证明新测试确实能抓到「生产者覆盖消费者领取」的缺陷，不是空跑 |
| 真实 3 个任务文件 dry-run 回归 | `items=[]`、`blocked=[]`、`claims=[]`，跳过原因仍为 Grok 任务 / 无负责人字段 / README，**历史任务 0 入队** |
| 21 项旧用例 | 全部通过，幂等与 `detected_at` 稳定化未被破坏 |
| GitHub Actions `verify` 作业 | 本轮提交触发的 PR #6 检查，结果见 PR 评论 |

关键并发结论：**领取、状态变更、队列更新三者在真实线程竞态下互不覆盖**；所有冲突方放弃本轮、不重试，由下一调度周期用新快照收敛；没有任何一次成功写入被后续写入静默丢弃。

### 9.5 安全边界与未验证项

- 本轮只改 `scripts/ai_team_poll.py`、`scripts/ai_team_poll_test.py`、`automation/CONFIG.md`、`automation/DEPLOYMENT_REPORT.md`；**未改 `.github/workflows/`、未改筛选 / 权限 / 失败处理规则、未合并 PR、未改 `main`、未删除任何文件、未创建令牌或密钥、未调用付费 API、未对外发送**。
- 并发测试是**离线仿真**：用真实线程和 git blob sha 模拟 GitHub 409，但没有对 GitHub API 发起真实并发写入。第 5 节「GitHub API 层 `create_or_update_file` 带 sha 的 409 行为」仍为**未实测**。
- 第 5 节其余未验证项全部保持原状：`schedule` 定时触发、`queue` 作业写队列 + 自动提交、WorkBuddy 自动化首次实际执行、端到端任务执行，仍为**未验证**。
- **总体结论仍是「部分启用」**，不得因并发测试通过而标为已上线。本轮并发验证只是逻辑层证据，等待用户的最终上线审核。

## 10. 消费者指令 v2 与失败持久化（2026-11-30 08:55 UTC 追加，不追溯改写第 1-9 节）

- 新增 `automation/AUTOMATION_PROMPT.md` v2 指令：claims 领取与清理、队列/任务/台账三类 blob sha CAS、状态终点「待审核」、结果只新增、失败分支与 10 条不变式。**未部署**，自动化仍跑 v1、仍只读 main。
- 新增 `automation/PROTOCOL_FIXES.md`：9 项协议不一致及修复；其中 F5 是真实缺陷——失败时 `run()` 退出 1 导致 `errors.md` / `health.json` 无法提交，3 次熔断在生产中永远不会达成。workflow 新增 `if: failure()` 的持久化步骤（本轮唯一一处 workflow 改动，需所有者单独复核）。
- 脚本：`run()` 在 `baseline.json` / `processed.json` 缺失时拒绝扫描；新增 `--reset-failures` 与 `paused_at`；离线测试 30 → 33，全部通过。
- PR 测试分支真实 API 验证：模拟任务完成领取 → 进行中 → 结果 → 待审核 → 台账 → 清 claim 全链路；3 次过期 sha 写入被 GitHub 真实 409 拒绝；队列 v0→…→12，最终 `items/blocked/claims` 全空；无删除、无对 main 已有文件的修改。
- 失败持久化语义由 `breaker_harness.py` 在真实 git + bare origin 上回放 workflow 原步骤验证：旧行为丢失，新行为 3 次失败、暂停与重置均可在重克隆后读到。
- **总体仍为「部分启用」**：schedule、queue 作业、v2 自动化真实驱动、真实业务任务链路仍未验证。完整证据与未验证清单见 `automation/PROMPT_V2_TEST_REPORT.md`。
