# v2.4 F1 整改事实台账（GPT-WB-20261202-07 §三）

- 任务编号：GPT-WB-20261202-07 §三
- 执行方：WorkBuddy（PR #7 原测试分支内）
- 工作基线：`automation/v24-review-integration` HEAD `ebbc2f5a5bf6be00919b804928f5b035adfd1be6`
- 时间：2026-12-02 03:48–03:55 CST
- 环境：Python 3.13.14（Windows 11）、git 2.55.0.windows.3
- 边界：不修改 main、不合并 PR #7、不部署 v2.4、不启动 D4、不执行真实业务

## 1. F1 缺陷修复

### 1.1 缺陷与根因

- 缺陷（Muse 独立审核报告 §3，P1 阻塞）：补写路径 `backfill_needed` 对 `returned_for_fix`（尚未整改）条目返回 True，导致下一轮把同一份未整改结果当作"索引丢失"重新入队为 round 2，烧掉一轮审核并可能误升级 GPT。
- 根因（已核实源码）：`scripts/review_queue.py::backfill_needed` 原第 201 行
  `return current.get("status") not in (REVIEW_PENDING, REVIEW_CLAIMED, REVIEWED)`
  把 `returned_for_fix` 与 `escalated` 误判为"索引未反映事实"。
- F2（P3）：同一谓词对 `escalated`（终态）返回 True，但 `enqueue_plan` 对终态跳过，谓词与 planner 不一致。

### 1.2 修复

采用 Muse 审核报告建议方向 (a)：**仅当该键无任何条目时返回 True**（有条目即说明索引未丢失）。同时对齐 F2——终态一律 False。

- 修改文件：`scripts/review_queue.py`
- 修复后 blob：`b7d9313f46aee5c7b5b95cc3742e3a7ae924a492`
- 真整改后的正常重新送审仍走 `enqueue_plan`（新 run_id），不经补写判据——已由测试 `test_f1_genuine_rework_with_new_run_id_opens_next_round` 保护。

## 2. 测试补充

- 修改文件：`scripts/ai_team_v24_test.py`，修复后 blob `669dead00e23c4def6113a5a972a21bd0be1c944`
- v2.4 用例数：原 38 → **45**（新增 7 项 F1/F2 回归）
- 新增测试覆盖：
  1. `test_backfill_predicate_matrix` 扩展：`returned_for_fix`/`escalated` 均为 False；
  2. `V24F1BackfillRegression` 新增 7 项：
     - returned_for_fix 不被当作索引丢失
     - 补写路径不开 round 2（端到端零写入）
     - 连续两次 resume 不耗尽轮次上限
     - escalated 终态不补写（F2）
     - 真实缺失索引仍能补写（防过度修正）
     - 8 线程并发 resume 后 returned_for_fix 仍零写入
     - 真整改 + 新 run_id 仍能正常开 round 2（防过度修正）

## 3. CI 接线（Python 3.11）

- 修改文件：`.github/workflows/ai-team-poll.yml`，修复后 blob `9fecbf255a546fc90e43449b7d7da11523d044f8`
- 在 `verify` job（已设 `python-version: '3.11'`）新增一步：
  `python scripts/run_v24_tests.py`（独立 runner，不混入 170 总数）
- 授权依据：GPT-WB-20261202-07 §三.3 明确要求"将新增测试接入 Python 3.11 CI"（覆盖原 D8"改 workflow 须单独授权"边界）。
- 本地无 Python 3.11（仅 3.13.14）；3.11 实际运行将由 GitHub Actions 在 PR/独立分支 CI 中验证，本台账如实记录版本差异，不声称本地已跑 3.11。

## 4. 测试结果（实际运行证据）

| 项目 | 命令 | 结果 |
|---|---|---|
| 原 170 项回归 第 1 轮 | `python scripts/run_all_tests.py` | 170/170，failed modules: none |
| 原 170 项回归 第 2 轮 | 同上 | 170/170，failed modules: none |
| 原 170 项回归 第 3 轮 | 同上 | 170/170，failed modules: none |
| v2.4 套件（45 项） | `python scripts/run_v24_tests.py` | 45/45，0 failed |
| 压力测试 | `python scripts/run_stress_validation.py` | concurrency=100/0 failed，regression=10/0 failed，zero_failures=True，sha256=39c1c0db20341ccc |
| 机器可读压力日志 | `automation/state/round3-logs/round3_stress.json` | started 19:51:55Z，finished 19:55:12Z，python 3.13.14 |
| 文本压力日志 | `automation/state/round3-logs/ROUND3_STRESS_LOG.md` | 同上 |

### 4.1 一次已解释的失败（非代码回归）

- 首轮回归 170 项中 `pr6_offline_audit_test::test_c6_original_result_bytes_are_preserved_verbatim` 失败：`AssertionError: the 2026-11-30 original must be an untouched prefix`。
- 根因：Windows 克隆默认 `core.autocrlf=true`，把两个历史结果文件（`results/zz-selftest-e2e-20261130T061200Z.md`、`results/zz-selftest-prompt-v2-20261130T081300Z.md`）从 LF 转成 CRLF（45/42 处），破坏逐字节前缀校验。与 Muse 审核报告 §8 记录的同类现象一致。
- 处理：从 git 对象库按原始 LF 字节恢复这两个文件（未修改其逻辑内容），随后三轮回归全绿。
- 结论：非代码回归；系 Windows 检出换行符伪差。部署/复跑时须在 `core.autocrlf=false` 下进行（与审核报告建议一致）。

## 5. 真实运行入口与 review_queue 接入关系核查（F5）

- 全仓 grep（`scripts/`、`automation/`、`dispatcher.js`、`.github/`）：`review_queue`/`enqueue_plan`/`claim_lease_plan`/`verdict_plan`/`backfill_needed` 的**代码层引用为 0**（仅测试文件自身 import 与文档/prompt 提及）。
- `scripts/ai_team_poll.py` 无 `import review_queue`、无 `rq.` 调用。
- `automation/AUTOMATION_PROMPT_V24.md` §15 把 `review_queue.py::enqueue_plan` / `backfill_needed` 写为"参考实现"，由执行体（AI）按 prompt 在运行时手动 import/call。
- 结论：与 Muse 审核报告 §4 一致——**仅 prompt 层接入，代码层零接入**；"运行时真实接入"尚未验证，只能由 D4 受控试运行验证（本阶段不启动 D4）。

## 6. 变更文件清单（相对基线 ebbc2f5）

| 文件 | 用途 | 当前 blob |
|---|---|---|
| `scripts/review_queue.py` | F1/F2 修复 | `b7d9313f46aee5c7b5b95cc3742e3a7ae924a492` |
| `scripts/ai_team_v24_test.py` | 新增 7 项回归测试 | `669dead00e23c4def6113a5a972a21bd0be1c944` |
| `.github/workflows/ai-team-poll.yml` | CI 接线（Python 3.11） | `9fecbf255a546fc90e43449b7d7da11523d044f8` |
| `automation/F1_REMEDIATION_FACT_LEDGER.md` | 本事实台账 | （新增） |
| `automation/state/round3-logs/round3_stress.json` | 压力测试机器证据 | 本次运行覆盖 |
| `automation/state/round3-logs/ROUND3_STRESS_LOG.md` | 压力测试文本证据 | 本次运行覆盖 |
| `results/zz-selftest-e2e-20261130T061200Z.md` | C6 换行符伪差恢复（LF） | `b451757665e88f6042fbb8dcd98a0d4dc7f9012b` |
| `results/zz-selftest-prompt-v2-20261130T081300Z.md` | C6 换行符伪差恢复（LF） | `a6a9b258ee6d1fc2fd010326799dabb3e1f1467c` |

> 注：两个 results 文件的 blob 与 baseline 内容一致，仅在 Windows 工作区从 CRLF 恢复为 LF 以通过字节校验；提交时须确保 `core.autocrlf=false`，避免再次转换。
