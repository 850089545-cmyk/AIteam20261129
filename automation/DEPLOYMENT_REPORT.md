# 方案 A 部署与验证报告

- 生成时间：2026-11-30 03:42 UTC（北京时间 11:42）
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
| 配置文件与脚本传输一致性 | | 已验证 | 9 个文件 blob sha 回读 MATCH |
| workflow 语法、`verify` 作业可运行 | | 已验证 | 4 次真实 Actions run（2 成功） |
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
