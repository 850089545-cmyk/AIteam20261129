# 方案 A 上线前准备：最终测试报告（消费者指令 v2）

- 时间基准：2026-11-30 08:00–08:55 UTC（命令实际执行时间见 GitHub commit 时间戳）
- 分支：`automation/plan-a-poll`（PR #6 测试分支）；`main` 最新提交仍为 `f119c49`
- 授权边界：用户本轮指示「不要修改 main、不要合并 PR #6、不要执行真实业务任务、不要启用新的生产自动化」
- **总体结论：测试分支上的协议与指令验证通过；生产链路仍为「部分启用 / 未上线」，不得标记为已验证。**

## 1. 本轮交付物

| 文件 | 内容 |
|---|---|
| `automation/AUTOMATION_PROMPT.md` | v2 消费者指令正文：claims 领取、SHA CAS、状态更新、结果回传、台账更新、claim 清理、失败分支、10 条不变式 |
| `automation/PROTOCOL_FIXES.md` | 9 项协议不一致与修复、workflow 变更说明 |
| `scripts/ai_team_poll.py` / `_test.py` | 缺失基线/台账拒绝扫描、`--reset-failures`、`paused_at`；测试 30 → 33 |
| `.github/workflows/ai-team-poll.yml` | 新增 `if: failure()` 失败状态持久化步骤（仅 PR 分支） |
| `automation/CONFIG.md` / `CONSUMER_AUDIT.md` / `DEPLOYMENT_REPORT.md` | 配置与历史文档同步 |
| 本报告 | 真实验证 / 未验证清单 |

提交序列（PR 分支）：`bb41a0d`（脚本+测试）→ `6285823`（workflow+指令）→ `e4d23f3`（workflow 禁止提交删除）→ 21 个 E2E 写入提交 → `0ec2b893`（最终收敛）。

## 2. 已经真实验证的功能

### 2.1 离线逻辑与并发（本地，Python 3.13）

- **33/33 通过**（原 30 项 + 3 项新增）。新增：缺失 baseline 拒绝扫描、缺失 processed 拒绝扫描、熔断后人工恢复可再次扫描。
- 9 项真实线程并发用例覆盖三消费者同抢一任务、生产者持过期 revision、过期 sha 改状态、台账并发追加、多轮混合竞争；`--ignore-removal` 相关的失败路径另有独立 harness。
- 真实 6 个任务文件 dry-run：`items=[] blocked=[] claims=[]`，历史任务 0 入队。
- 静态契约核对 **18/18**：v2 指令包含 6 项必需操作与 10 条不变式，且**不含** v1 的「从 items 中移除该项」冲突短语；脚本 5 个 claims 函数齐全。

### 2.2 PR 测试分支上的真实 GitHub API 端到端（模拟任务）

任务 `tasks/zz-selftest-prompt-v2.md`（负责人 WorkBuddy、待办、无敏感词、无业务影响），执行前 blob sha `563fd3cf`；按 v2 指令逐步执行：

| 步骤 | 操作 | 结果 |
|---|---|---|
| A1 | 新建模拟任务 | sha `563fd3cf` 与本地预算一致 |
| A2 | 生产者入队 v4→v5 | sha `eb99bf04` 一致 |
| A3 | 消费者领取，写 claim（队列 sha CAS） | v6 sha `6affd95e` 一致，claims=1 |
| A4 | 第二消费者持过期队列 sha 抢同一任务 | **真实 409**：`SHA mismatch ... provided eb99bf04 ... current 6affd95e`；回读确认仍 v6、只有 1 条 claim |
| A6 | 状态改「进行中」（任务 sha CAS） | sha `0f42d0c8` 一致 |
| A7 | 持过期任务 sha 再写状态 | **真实 409**，任务字节不变 |
| A8 | 生产者重扫 v6→v7 | items=[] 但 **claim 完整保留**；sha `7bbb874a` 一致 |
| A9 | 结果文件只新增 | `results/zz-selftest-prompt-v2-20261130T081300Z.md`，sha `57ad6474` 一致 |
| A10 | 状态置「待审核」 | sha `a67e7681` 一致，**未写「已完成」** |
| A11 | 台账追加执行前 `(path, blob_sha)` | v2→v3，sha `36d86631` 一致 |
| A12 | 持过期台账 sha 重复追加 | **真实 409** |
| A13 | 只清理自己的 claim | v7→v8，claims=[]，items 未被改写 |
| A14 | 收敛重扫 | `changed=false`、队列字节不变、version 不增 |
| A15 | 把任务字节恢复为「待办」再扫描 | 命中 `already_processed`，**不入队** |

**13 次带 sha 写入的返回 sha 与本地预算逐字一致；3 次过期 sha 写入全部被 GitHub API 拒绝。**

### 2.3 失败分支、硬边界与熔断持久化

- 任务 `tasks/zz-selftest-prompt-v2-fail.md` 要求修改 `.github/workflows/`，**通过入队筛选但被 v2 指令的硬边界拦截**：未修改 workflow，转失败分支。
- 真实写入：`errors.md` 追加一行（sha `cd7dd7ea`）、任务状态「失败（boundary_blocked）」（`2ac2314e`）、台账记录失败（`61938734`）、`health.json` 连续失败 1（`8d9b34f1`）、释放自己的 claim（v10→v11）。随后执行第 2、3 次失败计数写入（**合成失败计数，非两次完整任务失败流程**）→ `paused=true` + `paused_at`；最后 `--reset-failures` 语义的状态由人恢复为 0/false 并保留审计字段（`b52c31f3`）。
- 失败熔断与异常日志的**持久性**用 `breaker_harness.py` 在真实 git + bare origin 中回放 workflow 里的 shell 原文：
  - 旧 workflow：失败状态只存在于 runner 工作区，重克隆后**不存在**；
  - 新 workflow：3 轮失败后重克隆得到 `consecutive_failures=3`、`paused=true`、`paused_at`、errors.md 3 行，全部**持久**；熔断轮零提交；重置结果亦持久。
- 暂停态下 `poll.run()` 直接跳过扫描、零写入（离线验证）。
- 注：workflow 的 `queue` 作业本身仍未在 GitHub 上以 `schedule` 事件运行过，因此持久化步骤的**真实 Actions 执行**仍未验证；上述 harness 验证的是该步骤的**实际内容与语义**。

### 2.4 完整性与安全

- 对比 `main` 与 PR 分支 git tree：`main` 的 15 个 blob 在 PR 分支**全部存在且字节相同**，无删除、无对 main 已有文件的修改。
- 3 个真实任务 blob sha 与 main 完全一致：`798f20a8` / `bf63ed70` / `68265646`。
- 结果文件仅新增 2 个（上一轮 1 个 + 本轮 1 个），无覆盖。
- 队列版本 `0→…→8→9→10→11→12`，最终 `items=[] blocked=[] claims=[]`，health 已恢复 `paused=false`。
- CI：本轮各提交触发的 pull_request 运行均 `verify=success`、`queue=skipped`；最新 head `0ec2b893` 的 check runs 为 `verify=success` / `queue=skipped`。期间若干 push 运行为 `cancelled`（快速连续推送触发的并发合并），仓库历史中仅 2 次 `failure` 是 11-30 凌晨分批提交造成的旧记录，已在本轮之前修复。
- PR #6 仍 `open`、`merged=false`、`base=main f119c49`；未改 main、未合并、未删除文件、未建令牌或密钥、未付费、未对外发送、未执行真实业务任务、未启用新自动化。

## 3. 尚未验证 / 不得标记为通过

| 项 | 状态与原因 |
|---|---|
| 每小时自动化按 v2 指令真实驱动端到端 | **未验证**。v2 只是文件，未部署；现有自动化 `fe517472-...` 仍是 v1 prompt，且硬编码只读 main（main 上没有 queue.json）。本轮未创建、未启用任何自动化 |
| v2 指令的「分支参数」在生产环境中的实际取值 | **未验证**。需先决定合并 PR 或显式授权自动化读测试分支；二者本轮均未做 |
| GitHub Actions `schedule` 每 10 分钟触发 | **未验证**。scheduled workflow 只在默认分支生效，PR 未合并；所有 queue 作业均 skipped |
| workflow 失败持久化步骤在真实 schedule 作业中的执行 | **未验证**（已用 workflow 原文在真实 git 中验证语义） |
| 真实业务任务链路 | **刻意不测**。本轮只用两个无业务影响的模拟任务；失败任务也只做硬边界拦截，未执行其正文 |
| 多次真实任务失败连续 3 次 | **部分验证**。仅第 1 次是完整失败流程；第 2、3 次是合成计数写入（真实 API 写入，但不是完整任务失败） |
| 超过 90 分钟的残留 claim 复用/接管 | 指令已写明规则，**未做真实端到端**；只有 `complete_task()` 离线测试 |
| 自动化 05:39 UTC 之后各轮是否真实触发 | **无法独立证实**：v1 零写入设计不产生痕迹，平台无结构化运行历史 |
| API 层 409 在生产自动化中的行为 | 本轮由 WorkBuddy 手工按指令调用真实 API 验证通过，但**不是自动化自身触发** |

## 4. 上线前仍需人工决定

1. 是否把自动化 `fe517472-...` 的 prompt 切换为 `AUTOMATION_PROMPT.md` 的 v2 正文（默认 `TARGET_BRANCH = main`）。
2. 是否合并 PR #6；在合并前，v2 自动化即便部署也会因 main 无 queue.json 而每轮跳过。
3. 是否批准 workflow 的失败持久化变更（唯一一处 `.github/workflows/` 改动，见 `PROTOCOL_FIXES.md` 第 2 节）。
4. 测试任务与测试产物（3 个 `tasks/zz-selftest-*`、2 个 `results/zz-selftest-*`）在合并前由所有者决定是否清理；自动化自身禁止删除文件。
5. 首次真实业务任务上线时的观察窗口与人工验收标准。

## 5. 交给 ChatGPT 审核的要点

- 请重点复核：`AUTOMATION_PROMPT.md` 的 10 条不变式是否仍允许任何覆盖写入；`PROTOCOL_FIXES.md` F5/F6 的失败持久化方案是否引入提权风险；本报告第 3 节的未验证项是否足以阻止上线。
- 请勿把「测试分支协议验证通过」解读为「生产自动化已验证」。
