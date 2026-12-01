# GPT-WB-20261202-09 最小化 CI 整改方案（待批准，未提交远端）

- 状态：**方案稿 / 等待 GPT 批准**
- 适用分支：`automation/v24-review-integration`（远端 HEAD 锁定 `8bdc69a060257ea06a905ba7781e9fd5f7c34205`）
- 目标：补齐最终版本 `8bdc69a0` 的**第三轮 Python 3.11 完整回归**，并把**独立压力测试**接入 CI。
- 硬约束：仅涉及"三轮回归接线"与"独立压力测试接线"；不重复开发、不修改功能代码、不改 main、不合并 PR #7、不启动 D4。**本文件为本地方案，未对远端做任何写操作。**

## 一、为什么需要方案（重运行权限阻塞事实）

已按裁决第 2 条优先尝试 GitHub Actions 合法重运行，确认阻塞如下（逐项实测，未绕过）：

| 通道 | 实测结果 |
|---|---|
| `gh` CLI | `GH_NOT_FOUND`；`gh auth status` → `command not found` |
| 环境变量 `GITHUB_TOKEN` / `GH_TOKEN` | 均未设置 |
| `~/.config/gh/hosts.yml` | 不存在 |
| 当前 GitHub MCP 工具集 | 无 workflow rerun / workflow_dispatch / check-run rerun 接口（已按工具名与语义检索确认） |
| WebFetch / 只读 API | 仅 GET，不可触发 POST 重运行 |
| `git push` 空提交触发 | 会修改远端且未获授权；裁决第 3 条要求"提交方案等待批准，不得擅自修改远端"——**未执行** |
| 本机 Python 3.11 | 不存在（仅 3.13.14），不能替代 3.11 验收 |

结论：在不修改远端的前提下，**无法**为已存在的 `8bdc69a0` 触发第三次 CI 运行。故按裁决第 3 条转入最小化 CI 整改方案。

## 二、现状证据（Python 3.11，诚实边界）

针对最终 commit `8bdc69a0`，GitHub Actions `verify` job（run `46735346520` push、`46735360830` PR）各有 1 次 `conclusion=success`，共 **2 次**独立完整回归，每次 `170 + 45 = 215` 项、0 failed。
中间 commit `a9f54af4`、`cfaef6eb` 另有 4 次同类成功运行。
**针对 `8bdc69a0` 的第三次 Python 3.11 完整回归目前不存在。**

Python 3.13.14 本地显式三轮 215 项全绿、压力 `concurrency=100/0`、`regression=10/0` 属于**辅助交叉证据**，不并入 3.11 计数。

## 三、方案范围（仅两个接线点）

唯一拟修改文件：`.github/workflows/ai-team-poll.yml`。功能代码（`scripts/*`、`automation/*`）**零改动**。

### 3.1 接线点 A —— verify job 显式三轮回归

现状（`verify` job）：

```yaml
    timeout-minutes: 5
    ...
      - name: Full offline regression (all 6 modules via run_all_tests.py)
        run: python scripts/run_all_tests.py
      - name: v2.4 review-integration suite (separate runner, Python 3.11)
        run: python scripts/run_v24_tests.py
```

拟改为（**仅在 workflow 内循环，不新增、不改写任何测试脚本**）：

```yaml
    timeout-minutes: 20
    ...
      - name: Three consecutive full regressions (170 + 45 = 215 per round, Python 3.11)
        shell: bash
        run: |
          set -euo pipefail
          for round in 1 2 3; do
            echo "===== regression round ${round}/3 (Python 3.11) ====="
            python --version
            python scripts/run_all_tests.py
            python scripts/run_v24_tests.py
          done
```

- 每轮 `run_all_tests.py`（170 项）+ `run_v24_tests.py`（45 项）= 215 项；三轮共 645 项，均在同一 Python 3.11 runner 上。
- `set -euo pipefail` 保证任一轮任一脚本非零退出即整步失败。
- `timeout-minutes` 由 5 → 20 是三轮接线的必要配套（见 §五），不属功能变更。

### 3.2 接线点 B —— 独立压力测试（独立 job）

保留 `verify` job 的 5→20 分钟调整外，新增一个**独立 job**，与 verify 并行、互不阻塞：

```yaml
  stress:
    if: github.event_name != 'schedule'
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Confirm Python 3.11 runtime
        run: python --version
      - name: Independent stress validation (Python 3.11, 100/10)
        run: |
          python scripts/run_stress_validation.py \
            --concurrency-runs 100 \
            --regression-runs 10 \
            --out-dir "${RUNNER_TEMP}/round3-stress-ci"
```

- 复用现有 `scripts/run_stress_validation.py`（零改动）；该脚本任何失败轮次返回非零。
- `--out-dir` 指向 runner 临时目录，避免污染仓库工作树 / 不产生需要提交的证据文件。
- 阈值保持 `concurrency >= 100`、`regression >= 10`，脚本自身拒绝降低阈值。

### 3.3 备选（若 GPT 不允许新增 job）

可把 §3.2 的步骤并入 `verify` job（同样 `timeout-minutes: 20`）。差别：verify 变长、压力与回归不再并行。**推荐独立 job 方案**，理由：失败信号隔离、不拖累 verify 的 5 分钟既有语义之外的部分。

## 四、验收判据（方案获批并执行后）

1. `verify` job 单次运行日志含 `round 1/3`、`2/3`、`3/3` 三段，每段 215 项、0 failed。
2. `stress` job conclusion=success，摘要 `concurrency=100/0 failed, regression=10/0 failed, zero_failures=True`。
3. 两 job 均显示 Python 3.11（`python --version` step 输出）。
4. main 仍 `24b59e4c`；PR #7 仍 open/未合并；无功能代码变更。
5. 若任一 job 非 success，不得宣布通过，须如实报告失败 step。

## 五、必要配套与风险说明

| 项 | 说明 |
|---|---|
| `timeout-minutes` 5 → 20 | 本地 3.13.14 压力实测 `elapsed_seconds=189.625`（约 3.2 分钟），加三轮 215 项后 5 分钟不足；20 分钟为保守余量。属接线配套，需一并批准。 |
| 不改变测试内容 | 不新增/删除/改写任何测试用例；不降低任何阈值。 |
| 日志正文权限 | 既有 403 边界不变；只能提供 step-level conclusion + 运行元数据，不能提供逐行日志。方案不尝试绕过。 |
| 触发方式 | 方案获批后，由授权方决定如何触发（新提交到测试分支 / 有权限者点 rerun / dispatch）。本方案不自行触发。 |
| 远端写入 | 本次**未**向远端提交任何内容；获批前不创建分支、不 push、不改 workflow。 |

## 六、待批准事项（请 GPT 明示）

1. 是否批准 §3.1 + §3.2（独立 job 方案）？
2. 是否批准 `timeout-minutes` 5 → 20？
3. 获批后由谁执行远端写入与触发（本执行方在获得明确授权前不操作）？
4. 是否要求第三轮必须在 `8bdc69a0` 上重跑，还是接受"获批后新 workflow commit"产生的 3.11 三轮证据？

等待 GPT 批准；未经批准不实施。
