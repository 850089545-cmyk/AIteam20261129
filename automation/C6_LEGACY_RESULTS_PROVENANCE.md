# C6 历史结果文件来源与状态补记（原文逐字保留）

- 决定时间：2026-12-01T13:05:00Z
- 依据：GPT 总负责人「上线前最终整改指令」第 3 项；Muse 第三轮 `automation/AUDIT_ROUND3_MUSE.md` §3 C6 与放行条件 2。
- 审核基线：Muse 指出 `results/zz-selftest-e2e-20261130T061200Z.md` 与 `results/zz-selftest-prompt-v2-20261130T081300Z.md` **缺 `task=` / `blob_sha=` 独立两行标记**，只靠台账兜底；补写需授权。

## 1. GPT 的书面决定（本档案即该决定的落库记录）

> 核查两份历史结果文件，**保留原始内容及历史记录**，**补充真实来源和状态标记**，**不得伪造历史验收结果**。

据此选择 Muse 放行条件 2 的「批准补标记」路径，但采取**只追加**方式：两份结果文件的原始正文作为**逐字节不变的前缀**保留，仅在文件尾部追加一段明确分隔的「C6 补记」块。**没有覆盖、没有删除、没有改写任何历史结论，也没有新建第二份同名结果文件。**

## 2. 真实来源（不推测、不重算）

| 结果文件 | `task=` | `blob_sha=` | 原始正文出处 | 独立佐证 |
|---|---|---|---|---|
| `results/zz-selftest-e2e-20261130T061200Z.md` | `tasks/zz-selftest-e2e.md` | `1ba104f554b3e2fd7631a99252e60742e7100a9c` | 本文件原始正文「- 任务：`tasks/zz-selftest-e2e.md`」；本文件原始正文「- 任务原始 blob sha：`1ba104f554b3e2fd7631a99252e60742e7100a9c`」 | automation/state/processed.json items[0]（path / blob_sha 完全一致，status=executed） |
| `results/zz-selftest-prompt-v2-20261130T081300Z.md` | `tasks/zz-selftest-prompt-v2.md` | `563fd3cf1f84d5efb5be874f4642affdaa362777` | 本文件原始正文「- 任务路径：tasks/zz-selftest-prompt-v2.md」；本文件原始正文「- 执行前 blob sha：563fd3cf1f84d5efb5be874f4642affdaa362777」 | automation/state/processed.json items[1]（path / blob_sha 一致，result 字段直接指向本文件，status=executed） |

- 两份自测报告还分别记载了结果文件的原始 blob sha：`E2E_SELFTEST.md` 第 8 步写 `08dd96b1`，`PROMPT_V2_TEST_REPORT.md` A9 写 `57ad6474`，与下方逐字节验算的 git blob sha 前缀一致。
- **未把当前 `tasks/*.md` 的 blob sha 当作执行前 sha**：任务状态在 2026-11-30 已被改为「待审核」，当前 sha 与执行前 sha 不同；这里只沿用原始记录值，不重新计算、不伪造。
- 生成者、生成时间均取自原始正文；`results/` 中另两份较新自测结果原本就有 `task=` / `blob_sha=` 两行，本轮**未改动**。

## 3. 状态标记（补记块中逐行写明）

| 标记 | 值 | 含义 |
|---|---|---|
| `status` | `historical_selftest_artifact` | 历史自测产物，不是验收记录 |
| `acceptance_result` | `not_asserted` | 不主张、不追认任何历史验收结论 |
| `not_a_formal_acceptance_record` | `true` | 明确排除「正式验收结果」解释 |
| `marker_policy` | `append_only_provenance_not_a_new_result` | 仅追加补记，不构成新结果文件 |
| `marker_added_at` | 2026-12-01 | 补记时间，与原始生成时间分开记录 |

## 4. 逐字节核验

| 结果文件 | 原始字节 | 原始 git blob sha | 原始 SHA-256 | 补记后字节 | 补记后 git blob sha |
|---|---:|---|---|---:|---|
| `results/zz-selftest-e2e-20261130T061200Z.md` | 906 | `08dd96b1bf7caf747e9365f92ff31fc6d7c49e0d` | `17c353524534e3cd22f43ed8229f7e0a47f440921e1157186ca6a3ef719a8f9b` | 2348 | `b451757665e88f6042fbb8dcd98a0d4dc7f9012b` |
| `results/zz-selftest-prompt-v2-20261130T081300Z.md` | 630 | `57ad6474211a74bdf41ca324555805bf03e00d60` | `6cef62fb941ec317a0302950fec8a07e93790b4e44011baeaa9f871cc7a8fe03` | 2116 | `a6a9b258ee6d1fc2fd010326799dabb3e1f1467c` |

机器可读台账：`automation/state/c6-legacy-results.json`（含两份原文逐字副本与补记块全文）。
自动校验：`scripts/pr6_offline_audit_test.py::ShippedContract` 的 C6 契约组断言原文字节为补记后文件的严格前缀、`task=` / `blob_sha=` 与台账一致、补记块含全部状态标记且不含伪造的验收结论。

## 5. 影响与边界

- 补记后 `find_prior_result()` 可以通过 `task=` / `blob_sha=` 两行定位这两份结果，去重不再**只**靠台账；但它们是 `zz-selftest-*` 模拟产物，仍被 `is_selftest_path()` 与 `baseline.json` 永久隔离，永不进入生产队列。
- 未触碰 `automation/state/processed.json`、`baseline.json`、`queue.json`、`health.json`、`errors.md`；未改 `main`；未合并 PR #6；未恢复自动化；未执行真实业务任务。
- **本档案不构成对任何一轮审核的验收判定**；Muse 第三轮定向复核可据此逐项核对 C6。

## 6. 两份结果文件原文（逐字副本，补记前状态）

### `results/zz-selftest-e2e-20261130T061200Z.md`

```text
# 方案 A 端到端联调自检结果（模拟任务，无实际业务影响）

- 任务：`tasks/zz-selftest-e2e.md`
- 消费者：`selftest-worker-1`
- 生成时间：2026-11-30T06:12:00Z
- 分支：`automation/plan-a-poll`（PR #6 测试分支）

## 结论

本文件是本次链路自检的唯一执行产物。模拟任务不含真实业务动作，仅用于验证
任务入队、领取、状态更新、结果回传与防重复执行。任务状态终点为「待审核」。

## 证据

- 任务原始 blob sha：`1ba104f554b3e2fd7631a99252e60742e7100a9c`
- 队列 version：0 → 1（入队）→ 2（领取）→ 3（生产者重扫）→ 4（清理 claim）
- 状态变化：待办 → 进行中 → 待审核
- 防重复：台账记录 `(path, 执行前 blob_sha)`；收敛后重复扫描 `changed=false`、version 不增

完整运行记录与每步提交见 `automation/E2E_SELFTEST.md`。
```

### 追加到 `results/zz-selftest-e2e-20261130T061200Z.md` 的 C6 补记块（逐字）

```text
---

## C6 补记（2026-12-01T13:05:00Z，非原始正文｜仅追加，不改写上文）

> 本块由 GPT 上线前最终整改指令 C6 授权追加；上方全部内容为 2026-11-30 原始正文，**逐字节未改**。
> 本文件是历史自测产物，**不是任何一轮审核结论**；本补记不追加、不追认、不改写任何验收判定。
> 下列 `task=` / `blob_sha=` 逐字取自本文件原始正文，并与 `automation/state/processed.json` 台账条目核对一致；**未重新计算、未推测、未伪造**。

task=tasks/zz-selftest-e2e.md
blob_sha=1ba104f554b3e2fd7631a99252e60742e7100a9c
status=historical_selftest_artifact
acceptance_result=not_asserted
not_a_formal_acceptance_record=true
marker_policy=append_only_provenance_not_a_new_result
source=automation/E2E_SELFTEST.md 第 8 步（结果回传，原文记载本文件名与原始 blob sha 08dd96b1）
task_source=本文件原始正文「- 任务：`tasks/zz-selftest-e2e.md`」
sha_source=本文件原始正文「- 任务原始 blob sha：`1ba104f554b3e2fd7631a99252e60742e7100a9c`」
ledger_corroboration=automation/state/processed.json items[0]（path / blob_sha 完全一致，status=executed）
produced_by=selftest-worker-1
generated_at=2026-11-30T06:12:00Z
marker_added_at=2026-12-01T13:05:00Z
original_bytes=906
original_git_blob_sha=08dd96b1bf7caf747e9365f92ff31fc6d7c49e0d
provenance_archive=automation/C6_LEGACY_RESULTS_PROVENANCE.md
```

### `results/zz-selftest-prompt-v2-20261130T081300Z.md`

```text
# 自检任务结果：状态机文档一致性

- 任务路径：tasks/zz-selftest-prompt-v2.md
- 执行前 blob sha：563fd3cf1f84d5efb5be874f4642affdaa362777
- 执行者：workbuddy-hourly-01
- 开始：2026-11-30T08:12:30Z
- 结束：2026-11-30T08:13:00Z

## 核对清单

1. tasks/README.md 定义：待办 → 进行中 → 待审核 → 已完成。
2. automation/CONFIG.md 第 5 节定义同一顺序，并明确自动化终点为「待审核」。
3. 差异：无。终态「已完成」只允许人工验收后设置。

## 未做/未验证

- 未修改任何任务文件以外的内容；未执行任何业务动作。
```

### 追加到 `results/zz-selftest-prompt-v2-20261130T081300Z.md` 的 C6 补记块（逐字）

```text
---

## C6 补记（2026-12-01T13:05:00Z，非原始正文｜仅追加，不改写上文）

> 本块由 GPT 上线前最终整改指令 C6 授权追加；上方全部内容为 2026-11-30 原始正文，**逐字节未改**。
> 本文件是历史自测产物，**不是任何一轮审核结论**；本补记不追加、不追认、不改写任何验收判定。
> 下列 `task=` / `blob_sha=` 逐字取自本文件原始正文，并与 `automation/state/processed.json` 台账条目核对一致；**未重新计算、未推测、未伪造**。

task=tasks/zz-selftest-prompt-v2.md
blob_sha=563fd3cf1f84d5efb5be874f4642affdaa362777
status=historical_selftest_artifact
acceptance_result=not_asserted
not_a_formal_acceptance_record=true
marker_policy=append_only_provenance_not_a_new_result
source=automation/PROMPT_V2_TEST_REPORT.md A9（结果文件只新增，原文记载本文件名与 sha 57ad6474）
task_source=本文件原始正文「- 任务路径：tasks/zz-selftest-prompt-v2.md」
sha_source=本文件原始正文「- 执行前 blob sha：563fd3cf1f84d5efb5be874f4642affdaa362777」
ledger_corroboration=automation/state/processed.json items[1]（path / blob_sha 一致，result 字段直接指向本文件，status=executed）
produced_by=workbuddy-hourly-01
generated_at=2026-11-30T08:13:00Z
marker_added_at=2026-12-01T13:05:00Z
original_bytes=630
original_git_blob_sha=57ad6474211a74bdf41ca324555805bf03e00d60
provenance_archive=automation/C6_LEGACY_RESULTS_PROVENANCE.md
```
