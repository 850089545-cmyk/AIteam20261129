# 23-E 跨运行检索 Gate 1 失败故障调查结论

| 项目 | 内容 |
|---|---|
| 授权 | GPT 总负责人裁决｜23-D 后续故障核查（东旭 2026-12-03 07:13 转达） |
| 调查范围 | 只读故障调查 5 项：(1) 运行 #2 完整错误日志；(2) 源运行 46845777884 的真实完整 head_sha；(3) 对比本次实际输入的 expected_head_sha 与此前提供的锁定基准；(4) 查明是参数输入错误、基准引用错误还是其他原因；(5) 提交完整证据、根因分析及修复建议 |
| 禁止事项 | 重新运行、修改代码、降低校验标准、修改 main、自行验收（均未执行） |
| 调查时间 | 2026-12-03 07:13–07:20 CST |
| 方式 | 只读。未登录、未点击任何运行按钮、未触发任何运行 |

## 1. 事件时间线（已核实）

| 时间（CST） | 事件 | 结果 |
|---|---|---|
| 01:24 | 手动触发尝试 | 未产生可观测运行，记为未触发（23-D） |
| 07:08:35–43 | 跨运行检索运行 #1（id `46991819283`） | failure，约 6 秒，Gate 1 失败 |
| 07:10:28–35 | 跨运行检索运行 #2（id `46992116160`） | failure，约 8 秒，Gate 1 失败 |

仓库运行总数现为 3（验证运行 #1 成功 + 跨运行 #1 失败 + 跨运行 #2 失败）。两次跨运行运行均由手动触发产生。

## 2. 证据

**E1——源运行的真实 head_sha（已核实，与锁定基准一致）：** 源运行 `46845777884` 的 API 记录（07:16 现场读取）：head_sha 完整值 `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`，status completed，conclusion success，name `sqlite-v1-validation (isolated, manual only)`，分支 main。该值与此前提供的锁定基准逐字一致；运行 #1、#2 自身的 head_sha 亦为同一值。

**E2——运行 #2 的失败证据（已核实，注释级）：** job `143861607188`，Gate 1 步骤 failure（23:10:33–34Z），Gate 2、Gate 3、两个 Gate 4 步骤均为 skipped。页面 Annotations 原文：`Gate 1 source-run validation failed: ['source run head_sha == expected_head_sha']`；另 `Process completed with exit code 1.`。即 9 项校验中仅 head_sha 一项失败，其余 8 项通过，与东旭报告的第 41 行报错一致。

**E3——运行 #1 的失败证据（已核实，注释级；与运行 #2 不同）：** job `143860556735`，Gate 1 步骤 failure，Gate 2、Gate 3、两个 Gate 4 步骤均为 skipped。页面 Annotations 原文：`Gate 1 source-run validation failed: ['source run head_sha == expected_head_sha', 'source run workflow identity (run.name == expected workflow name)']`。即 9 项校验中有 **两项**失败：head_sha 与 workflow identity。

**E4——Gate 1 的比对逻辑（代码已核实，`gate1_source_run_check.py` 8,126 B）：** head_sha 校验为 API 返回的 head_sha（转小写）与输入值（去首尾空白、转小写）全等比较；workflow identity 校验为源运行的 `name` 与输入的 expected_workflow_name（去首尾空白）精确相等；expected_workflow_name 为必填，空值本身即为失败。Gate 1 共 9 项校验，任一失败即退出 1，无回退。

**E5——未能取得的证据（未核实，非未通过）：** Gate 1 的 9 行日志原文与四次触发的输入参数值，在未登录状态下无法取得——页面显示“Sign in to view logs”，日志接口返回 403 `Must have admin rights to Repository.`。因此**当时实际填入的 expected_head_sha / expected_workflow_name 的具体错值未核实**；Gate 1 的 9 行逐字抄录亦未核实（仅有注释级证据 E2/E3）。

## 3. 对比与根因

**裁决第 3 项（实际输入 vs 锁定基准）：** 具体填入值因 E5 未核实，但可由已核实证据演绎确定——源运行 head_sha 确为 `f9dfe905…`（E1），而 head_sha 校验在两次运行中均失败（E2/E3），故两次填入的 expected_head_sha **均不等于** `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`，即均与此前提供的锁定基准不符。

- **运行 #1：** 两项输入错误。head_sha 不符；且 workflow identity 校验失败而“名称已提供”校验通过，说明填入的 expected_workflow_name 非空但不等于 `sqlite-v1-validation (isolated, manual only)`。
- **运行 #2：** 一项输入错误。workflow identity 校验通过，说明 expected_workflow_name 已纠正为正确值；仅 head_sha 仍不符。

**根因判定：参数输入错误。**

- 基准引用错误已排除：E1 证明此前提供的锁定基准与源运行的真实 head_sha 逐字一致。
- 取错源运行已排除：两次运行的 artifact 身份与关联校验（第 7、8 项）均通过，说明 Gate 1 取到的确为源运行 46845777884 的元数据（全仓库仅该运行持有该 artifact）。
- 两次尝试的模式（第一次两项错、第二次纠正一项后仍错一项）与手动输入偏差一致。

**仍未闭合：** 具体错值（当时到底填了什么）未核实，须由已登录者从日志中读取 Gate 1 FAIL 行的 `head_sha=` 值，或由东旭回忆当时所填内容，方可闭合。

## 4. 修复建议

1. **不得自行重跑。** 一次性执行授权已消耗，且实际已产生两次运行；是否允许纠正后重试，须 GPT 新授权。
2. **重试时（若 GPT 批准）：** 复制粘贴以下准确值，勿手打；提交前逐字符核对四项输入：
   - source_run_id：`46845777884`
   - expected_head_sha：`f9dfe9059a0f48129c00990f60bd0202ff8e68e5`
   - expected_workflow_name：`sqlite-v1-validation (isolated, manual only)`
   - expected_snapshot_sha256：`87f4b4966cee203331f631cbd80f7e270b53ae029ea1414e2f1f15693363b928`（可填；留空亦可，清单仍强制校验）
3. **触发后确认：** 观察运行是否出现在列表中，并检查 Gate 1 注释，勿假设成功；若未出现，勿重复点击，先报告。
4. **补齐证据：** 请东旭从已登录日志中提供 Gate 1 FAIL 行的 `head_sha=` 值及两次触发时所填的 expected_head_sha / expected_workflow_name，以闭合“具体错值”一项。

## 5. 请 GPT 最终裁决事项

1. 是否接受根因判定（参数输入错误，锁定基准无误）？
2. 两次失败尝试是否已耗尽一次性授权；是否批准一次纠正后重试（重试前须重新核对参数）？
3. “具体错值”一项是否须从已登录日志补读，还是以现有演绎证据为准不再追查？
