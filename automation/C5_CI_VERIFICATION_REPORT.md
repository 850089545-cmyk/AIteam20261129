# C5｜CI 验证与最终审核准备报告（第四阶段）

> **结论**：C5 已执行，PR #6 验证对象 HEAD `8e1a9cc9…` 在 GitHub Actions / Python 3.11 上取得真实 `verify=success`（`push` 与 `pull_request` 两个 run 均为 success）。
>
> **但本轮不宣告 C1–C5 全部验收通过**：按 GPT 总负责人指令，C4 仅为阶段性交付、不得标记为最终通过；C3 参数保留并交 Muse 独立审核；须等待 **Muse 第三轮独立审核结论**与 **GPT 最终上线裁决**。
>
> **写入状态**：本报告与证据落库后停止一切写入。

## 0. 元信息

| 项 | 值 |
|---|---|
| 授权依据 | GPT 总负责人「第四阶段 CI 验证与最终审核准备」指令 |
| 仓库 | `850089545-cmyk/AIteam20261129` |
| 唯一可写分支 | `automation/plan-a-poll`（PR #6 head） |
| PR #6 | `open` / `merged=false` / base `main` = `f119c49e7a36ab9dbfa41d2d98373e05701b945c` |
| 验证对象 HEAD | `8e1a9cc9ef0b08a0134ee1adb0f5ef4e21e3c2f7` |
| 执行日期 | 2026-12-01（UTC） |
| 写入会话 | 单一会话；写入前后均校验分支 tip，未发现其他会话并行写入 |

## 1. 授权范围逐条对照

| # | 授权事项 | 落实 |
|---|---|---|
| 1 | 仅允许在 `automation/plan-a-poll` 修改 CI workflow | 已遵守：只改 `.github/workflows/ai-team-poll.yml`，提交在该分支；`main` 零改动 |
| 2 | 使用 Python 3.11 执行全部 6 个测试模块、覆盖 153 项 | 已达成：`setup-python@v5` 保持 `python-version: '3.11'`，新增 `python --version` 回显 step，verify 改为 `python scripts/run_all_tests.py` |
| 3 | 确保 PR #6 最新 HEAD 的 verify 检查真实通过 | 已达成：验证对象 HEAD 两个 run 均 `verify=success`；报告落库后最终 HEAD 的只读复核见 §8 |
| 4 | 保存 Run ID、运行链接、提交 SHA、测试数量、退出码及完整验证证据 | 已达成：见 §4、§7 与 `automation/state/c5-logs/*`；CI 日志正文的能力边界如实说明于 §4.4 |
| 5 | C4 暂时接受 `CONFIG_V23_DRAFT.md`，不改生产 `CONFIG.md`，不得标记最终通过 | 已遵守：生产 `CONFIG.md` 逐字未改；C4 状态为「阶段性交付」，见 §5 |
| 6 | C3 保留现有参数，交 Muse 审核心跳 / 续租 / 最大租期的逻辑关系 | 已遵守：参数零改动，见 §5 |
| 7 | 只允许一个执行会话写入；发现并行写入立即停止并报告 | 已遵守：写入前 `list_commits` 校验 tip，写入后字节级回读；无并行写入 |
| 8 | 最终验证报告及证据落库，提交 Muse 第三轮独立审核 | 已达成：本报告 + 3 份证据文件落库，§8 为 Muse 移交说明 |

| 严格禁止 | 状态 |
|---|---|
| 合并 PR #6 | 未做，`merged=false` |
| 修改 `main` | 未做，仍 `f119c49…` |
| 切换生产配置 | 未做，`automation/CONFIG.md` 未改 |
| 恢复已暂停的自动化 | 未做，`fe517472-…` 仍 `PAUSED`、prompt 仍 v2 |
| 执行真实业务任务 | 未做，全部为离线测试与文档 |
| 未经 Muse 审核宣告全部验收通过 | 未做，本报告明确不宣告 |

## 2. CI 接线改动（仅测试分支 workflow）

- 文件：`.github/workflows/ai-team-poll.yml`
- blob sha：`2090a2bdc12f201014a609243f552b549f595f97` → `209dfc7e59d945f2d5e932abba59b90420778351`
- 接线提交：`bdff0429a89fd41e2cdfe2cbd2130e299a956716`
- 改动为 4 行（verify job 内），其余字节逐字不变：

```diff
       - uses: actions/setup-python@v5
         with:
           python-version: '3.11'
-      - name: Offline simulation tests (no writes, no API calls)
-        run: python scripts/ai_team_poll_test.py
+      - name: Confirm Python 3.11 runtime
+        run: python --version
+      - name: Full offline regression (all 6 modules via run_all_tests.py)
+        run: python scripts/run_all_tests.py
       - name: Dry-run scan against real tasks
         run: python scripts/ai_team_poll.py --root . --dry-run
```

**逐字未改**：`on.schedule` cron、`workflow_dispatch`、`push` / `pull_request` 的 branches 与 paths、`permissions`、`concurrency`、`queue` job（`if: github.event_name == 'schedule'`、`ref: main`、`git add -- automation/state/queue.json automation/state/health.json`、`if: failure()`、`persist_failure.py`）、verify 的 dry-run step。

`run_all_tests.py` 的 `MODULES` 元组含 6 个模块，用例数由 `suite.countTestCases()` 动态统计；workflow **不硬编码任何单个模块**，新增测试会被自动计入。

## 3. 首次接线后 CI 失败、诊断与修复（如实披露）

接线提交 `bdff0429` 推送后，两个 run 的 `verify` 均为 **failure**：

| Run ID | event | verify |
|---|---|---|
| `46643106175` | push | failure |
| `46643116281` | pull_request | failure |

**根因**：4 个静态契约断言是在「禁止改 workflow」的旧纪律下写死的，它们要求 workflow 含 `python scripts/ai_team_poll_test.py` 且不含 `run_all_tests.py`。C5 授权后要求的接线与这些断言正好相反，因此必然失败——这是**授权状态变更**，不是被测代码缺陷。

| 模块 | 原断言 |
|---|---|
| `ai_team_acceptance_test.py` | `test_production_config_and_workflow_are_unchanged`：`assertIn("python scripts/ai_team_poll_test.py", wf)` / `assertNotIn("run_all_tests.py", wf)` |
| `ai_team_round3_test.py` | `test_workflow_is_untouched`：同上，另加 `assertNotIn("ai_team_round3_test.py", wf)` |
| `pr6_offline_audit_test.py` | `test_workflow_static_safety_contract_unchanged`：含旧命令断言 |
| `pr6_offline_audit_test.py` | `test_PENDING_offline_suites_await_workflow_approval`：断言 workflow 不含任何测试模块名 / `run_all_tests.py` |

**修复**（提交 `8e1a9cc9ef0b08a0134ee1adb0f5ef4e21e3c2f7`）：把 4 个断言更新为校验「已授权的 C5 接线」，并**保留 / 加强**原有全部安全边界：

- 必须存在 `python-version: '3.11'`、`python scripts/run_all_tests.py`、`python --version`；必须不再存在旧的单模块命令。
- 仍逐项断言 `contents: read` / `contents: write`、`group: ai-team-poll`、`cancel-in-progress: false`、两类 `if: github.event_name`、`ref: main`、`git add -- ...`、`if: failure()`、`persist_failure.py`、cron 与 dry-run，且 `secrets.` 仍禁止。
- 新增约束：workflow **不得硬编码任何单个测试模块**；`run_all_tests.py` 的 `MODULES` 必须包含全部 6 个模块。
- 同步更新 `run_all_tests.py` 的 docstring（原写「需批准、workflow 未改」已过时）。

**未删任何测试、未跳过任何断言、未降低任何标准**；用例总数仍为 **153**。本地全套 153/153 通过后才落库。

## 4. 最终 CI 验证证据（核心交付）

### 4.1 Actions Run

| Actions Run ID | 触发事件 | head SHA | conclusion | run_attempt | 运行链接 | 起止（UTC） |
|---|---|---|---|---:|---|---|
| `46644024593` | `push` | `8e1a9cc9ef0b08a0134ee1adb0f5ef4e21e3c2f7` | **success** | 1 | https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46644024593 | 12:13:38Z → 12:13:56Z |
| `46644031999` | `pull_request` | `8e1a9cc9ef0b08a0134ee1adb0f5ef4e21e3c2f7` | **success** | 1 | https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46644031999 | 12:13:41Z → 12:14:09Z |

| verify job | Run | 链接 | 起止（UTC） | 结论 |
|---|---|---|---|---|
| `142630369258` | `46644024593` | https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46644024593/job/142630369258 | 12:13:41Z → 12:13:56Z | **success** |
| `142630533893` | `46644031999` | https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46644031999/job/142630533893 | 12:13:59Z → 12:14:08Z | **success** |

两个 run 的 `queue` job 均为 `skipped`（`if: github.event_name == 'schedule'` 未满足，符合预期）。

### 4.2 step 级证据（两个 run 一致）

| step | 名称 | conclusion |
|---:|---|---|
| 3 | `Run actions/setup-python@v5` | success |
| 4 | `Confirm Python 3.11 runtime` | **success** |
| 5 | `Full offline regression (all 6 modules via run_all_tests.py)` | **success** |
| 6 | `Dry-run scan against real tasks` | success |
| 12 / 13 | Post checkout / Complete job | success |

### 4.3 测试数量与退出码

- **6 模块 / 153 项**：45 + 24 + 16 + 18 + 33 + 17 = 153，逐模块 `0 failed`。
- CI 侧：step 5 的 `conclusion=success` 意味着 `python scripts/run_all_tests.py` **退出码为 0**（非 0 会使 step 与 job 失败）。
- 本地独立复跑（同一入口脚本）：`PYTHONPATH=scripts python scripts/run_all_tests.py` → **`EXIT=0`**，`TOTAL: 153 cases across 6 modules | failed modules: none`。环境为 Windows 11 / Python 3.13.14；CI 为 ubuntu-latest / Python 3.11，两者均通过。详见 `C5_LOCAL_SUITE_LOG.md`。

### 4.4 能力边界（如实说明，不虚报）

- 已连接的 GitHub 连接器共 46 个工具，**没有** Actions 日志读取工具（无 `list_workflow_runs` / `get_workflow_run` / job logs / dispatch）。
- 匿名 REST `GET /repos/{owner}/{repo}/actions/jobs/{job_id}/logs` 返回 **403 `Must have admin rights to Repository`**。
- 因此 **CI 的 stdout 正文（含 `TOTAL: 153` 那一行）未能下载**；本报告不声称读到了 CI 日志正文。
- CI 可核验的是 check run / run / job / **step 级 conclusion**；「153 项」的数值由同一入口脚本的 `MODULES` + `countTestCases()` 与本地复跑日志佐证。
- 若 Muse 要求 CI stdout 原文，需管理员授权下载 Actions 日志，或批准把 runner 输出写入 step summary / annotation——本轮未获此授权，未擅自改 workflow 输出结构。

## 5. C4 / C3 状态（严格按 GPT 指令）

- **C4：阶段性交付，未最终通过**。暂时接受 `automation/CONFIG_V23_DRAFT.md`；生产 `automation/CONFIG.md` **逐字未改**（仍「当前执行 v2，v2.2 未部署」，blob `8ab9a011…`）。本轮**不**将 C4 标记为最终通过。
- **C3：参数原样保留**，交 Muse 独立审核三者逻辑关系：

| 参数 | 值 | 位置 |
|---|---|---|
| `CLAIM_TTL_SECONDS` | 7200 | `scripts/ai_team_poll.py:55` |
| `HEARTBEAT_INTERVAL_SECONDS` | 600 | `scripts/ai_team_poll.py:81` |
| `MAX_LEASE_RENEWALS` | 12 | `scripts/ai_team_poll.py:85` |
| `MAX_TASK_RUNTIME_SECONDS` | 18000 | `scripts/ai_team_poll.py:89` |
| `TIMEOUT_REASON` | `lease_timeout_exit` | `scripts/ai_team_poll.py:91` |

本轮**不修改、不自评一致性**；心跳间隔 / 续租次数 / 最大租期之间的逻辑关系与是否与 V23 §4 正文一致，由 Muse 第三轮独立审核裁定。

- C1 / C2 维持上一批次（C1–C4 补正）结论，不因 C5 绿灯而改判。

## 6. 硬边界复核

| 检查项 | 结果 |
|---|---|
| `main` HEAD | `f119c49e7a36ab9dbfa41d2d98373e05701b945c`，零新增提交 |
| PR #6 | `open` / `merged=false` / base `main` |
| workflow 改动范围 | 仅 `automation/plan-a-poll` 的 `.github/workflows/ai-team-poll.yml` |
| 生产配置 | `automation/CONFIG.md` 未改 |
| 每小时自动化 | `fe517472-…` 仍 `PAUSED`，prompt 仍 v2 |
| 真实业务任务 / 队列 | 未执行，全部为离线测试与文档 |
| 并行写入会话 | 未发现；写入前后 tip 校验一致 |
| 删除文件 / 改权限 / Secrets | 无 |

## 7. 证据清单与提交 SHA

| 证据 | 路径 / 标识 |
|---|---|
| 本报告 | `automation/C5_CI_VERIFICATION_REPORT.md` |
| PR check runs 原始证据 | `automation/state/c5-logs/c5_check_runs_evidence.json` |
| Actions run / job / step 原始证据 | `automation/state/c5-logs/c5_actions_rest_evidence.json` |
| 本地复跑日志（退出码 0 / 153 项） | `automation/state/c5-logs/C5_LOCAL_SUITE_LOG.md` |
| CI 接线提交 | `bdff0429a89fd41e2cdfe2cbd2130e299a956716` |
| 契约更新提交（验证对象 HEAD） | `8e1a9cc9ef0b08a0134ee1adb0f5ef4e21e3c2f7` |
| 上一批次 C1–C4 补正 | `b3cd8fbd…`、`3035841f…`、`ac965ea5…`、`ffa33211…` |
| Muse 审核原文归档 | `f85f3bed7e91af3acaedd27c0ae63cd56fadb158` |

**历史文档状态说明**：`ROUND3_ACCEPTANCE_REPORT_C1_C4.md`、`ROUND3_EVIDENCE_MAP.md`、`CONFIG_V23_DRAFT.md`、`CONFIG.md` 中关于「C5 待授权 / 未改 workflow / 尚未接入 CI」的表述，是 **C5 授权前的历史快照**，本轮按「不改生产配置、不回溯改写历史报告」原则**不回溯修改**；C5 的最新状态以本报告为准。其中 `CONFIG.md` 受静态契约测试保护（必须仍为 v2 口径），不得改动。

## 8. 提交 Muse 第三轮独立审核 + 停止写入

本报告与证据落库是本次任务的**最后一次写入**。由于 workflow 的 `push.paths` 含 `automation/**`，该提交会再次触发 CI；执行会话在提交后以**只读**方式复核最终 HEAD 的 `verify=success`，并把最终 HEAD SHA、Run ID 与运行链接写入交 GPT 的交付回复与 Muse 移交说明，**不再写入仓库**。复核方法：`pull_request_read(method="get_check_runs")`，或匿名 `GET /repos/{owner}/{repo}/commits/{sha}/check-runs`。

**请 Muse 第三轮独立审核**：

1. C5 的 CI 接线是否确为最小改动、且未触碰 schedule / queue / 权限 / `ref: main`。
2. 4 个契约断言的更新是否属于「随授权状态变更的合理修订」，而非弱化或删改测试。
3. §4.4 所述「CI 日志正文不可得」是否影响 C5 证据充分性；若影响，请提出可接受的补证方式。
4. C3 的 600s / 12 次 / 18000s 与 `CLAIM_TTL_SECONDS=7200` 之间的逻辑关系是否成立。
5. C4 阶段性交付（`CONFIG_V23_DRAFT.md`，生产 CONFIG 未改）是否可接受。
6. C1–C4 补正、P1–P7 与正式 C1–C5 的逐项证据是否齐备。

**明确声明**：在 Muse 第三轮独立审核结论产生前，**不宣告 C1–C5 全部验收通过**；不合并 PR #6、不部署、不切换生产配置、不恢复自动化、不执行真实业务任务。等待 Muse 审核及 GPT 最终上线裁决。

---

> **状态补记（2026-12-01，GPT 上线前最终整改指令；本文件为历史快照，正文与数字不回溯改写）**：C3 最大租期已按 Muse 第三轮 §4 建议收紧为 **14400**（保留 600 / 12，并补边界与并发实测）；C4 已获授权在**测试分支**把 `automation/CONFIG.md` 更新至 v2.3（`main` 生产配置未改、v2.3 未部署，**C4 未最终通过**）；C5 CI 接线已完成；C6 两份历史结果文件已保留原文并补真实来源/状态标记。当前口径以 `automation/CONFIG.md`、`automation/C4_CONFIG_CONSISTENCY_CHECK.md` 与 `automation/FINAL_REMEDIATION_REPORT_C3_C4_C6.md` 为准；Muse 原文见 `AUDIT_ROUND1_MUSE.md` / `AUDIT_ROUND2_MUSE.md` / `AUDIT_ROUND3_MUSE.md`（提交 `d1cfbbe2`）。
