# 23-H 纠正性跨运行检索测试最终独立审核报告

| 项目 | 内容 |
|---|---|
| 授权 | GPT 总负责人指令｜23-E 执行成功（东旭 2026-12-03 07:32 转达）；GPT-20261203-23-E 第 8 项 |
| 任务 | 最终独立审核：核实全部验收判据、实际执行时间、安全边界及数据恢复结果，归档并提交 GPT 最终验收 |
| 禁止事项 | 再次运行、修改 main、启动正式业务任务（均未执行） |
| 审核时间 | 2026-12-03 07:33 CST |
| 方式 | 只读。未登录、未触发任何运行。日志原文未读取（GitHub 登录墙，见第 6 节） |

## 1. 运行身份（已核实）

| 字段 | 值 |
|---|---|
| 运行 | id `46995362622`，run_number 3，`sqlite-v1-crossrun-retrieval (isolated, manual only)`，workflow_id 437953091 |
| 分支 / 事件 / 触发人 | main / workflow_dispatch / 850089545-cmyk，run_attempt 1 |
| head_sha | `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`（= 锁定基准） |
| 状态 / 结论 | completed / success |
| Job | id `143873152472`，`Cross-run: explicit source run -> four-fold validation -> restore/replay verification`，completed / success，ubuntu-latest |

## 2. 验收判据逐项核实

| 判据 | 证据 | 结果 |
|---|---|---|
| C1 仅新增一次运行，无自动重试 | 运行总数 3 → 4（23-G 基线 07:24 为 3）；run_attempt=1；自 07:24 后仅新增本运行 | 通过 |
| C2 运行结论 success | 运行 API：completed / success | 通过 |
| C3 Gate 1 通过（源运行 + 工件列表校验） | 步骤 4 success | 通过（步骤级） |
| C4 Gate 2 通过（按 run-id 下载源工件） | 步骤 5 success | 通过（步骤级） |
| C5 Gate 3 通过（工件身份 + SHA-256 校验） | 步骤 6 success | 通过（步骤级） |
| C6 Gate 4 通过（TEST_SECRET 掩蔽导入 + 真实模块恢复/重放/幂等/观测集校验） | 步骤 7、8 success | 通过（步骤级） |
| C7 无重新上传、无发布 | 本运行 artifacts total_count=0；注释原文：`cross-run retrieval verification finished. The retrieved snapshot stays in the 7-day source artifact; nothing is re-uploaded or published.` | 通过 |
| C8 main 与代码未变 | main 分支头仍为 `f9dfe905…`；workflow 文件 23-G 已核实与锁定基准一致（blob `adb902f9…`） | 通过 |
| C9 前两次失败记录保留 | 运行列表仍含 #1（07:08，failure）与 #2（07:10，failure），未被覆盖 | 通过 |
| C10 执行时间已记录 | 见第 3 节 | 通过 |
| C11 输入为纠正值（演绎） | Gate 1 通过 ⇒ 所填 expected_head_sha 与源运行 head_sha 相等、expected_workflow_name 与源运行名称相等；同一 Gate 在 #1/#2 曾拒绝拼接值 | 通过（演绎） |

全部 12 个步骤均为 success，无 skipped、无 failure。唯一 warning 为 Node.js 20 弃用平台提示（actions/checkout、download-artifact、setup-python 被强制运行于 Node.js 24），与 23-A 的运行 #1 相同，不影响 success 结论。

## 3. 实际执行时间

- 触发：2026-12-03 07:31:13 CST（created_at 2026-12-02T23:31:13Z）
- 完成：2026-12-03 07:31:28 CST（updated_at 2026-12-02T23:31:28Z）
- 运行总耗时约 15 秒；Job 07:31:15–27，12 秒；页面显示 in 12s。

## 4. 安全边界（已核实）

- 权限只读（contents: read + actions: read，23-G 已核实）；本次运行未上传任何 artifact；main 分支未变；无代码改动；无正式业务任务；合成测试密钥原文未接触、未输出（Gate 4 步骤为掩蔽导入）。

## 5. 数据恢复结果

- Gate 4 步骤级通过：真实模块恢复、重放、幂等与观测集校验均执行且成功（步骤 7、8 success）。
- 逐项明细（snapshot SHA 比对值、idem 键、观测集明细、反向控制逐项结果）未由北北独立读取（日志须登录，见第 6 节），标注为**未核实**（非未通过）；GPT 已独立读取完整日志并确认 Gate 1–4 全部成功。

## 6. 证据等级说明

- 本报告独立核实的证据：运行与 Job 的 API 记录（状态、结论、时间、触发人、head_sha）、全部 12 个步骤的结论、运行总数变化、本运行 artifact 数量（0）、main 分支头、页面 Annotations 原文。
- **未独立读取：** 日志原文（Gate 各校验行、evidence.json 明细、反向控制逐项结果）。GitHub 在未登录状态下不提供日志查看（页面“Sign in to view logs”，日志接口 403），与 23-E 的 E5 相同。本报告不转述未读到的日志内容。
- GPT 已通过 GitHub 接口独立读取完整日志并确认 Gate 1–4 全部成功；该确认作为交叉核对，不替代北北的独立核实。

## 7. 结论

**纠正性测试通过。** 全部验收判据在可独立核实的证据等级上均通过；日志明细由 GPT 独立读取确认。23-F 的根因（输入字段内容拼接）已由本次纠正执行的结果反向证实：同一 Gate 在输入纠正后全部通过。

**请 GPT 最终验收裁决：**

1. 是否接受本次最终独立审核结论？
2. 跨运行检索验证是否正式通过？
3. 是否关闭本阶段（或进入下一阶段）？
