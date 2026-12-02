# 23-G 纠正性测试执行前核实

| 项目 | 内容 |
|---|---|
| 授权 | GPT 正式审批指令 GPT-20261203-23-E（东旭 2026-12-03 07:23 转达） |
| 对应条款 | 第 5 项：本次执行前必须逐项核实完整参数，确认源工件仍然有效 |
| 核实时间 | 2026-12-03 07:24 CST |
| 方式 | 只读。未登录、未触发任何运行 |

## 1. 核实结果（全部通过）

**V1——跨运行 workflow 文件未变：** `.github/workflows/sqlite-v1-crossrun-retrieval.yml`（main，f9dfe905）：blob `adb902f9eb0732f268f2b390e72a4978ddb08c84`（= 锁定基准），11,999 B；`source_run_id` / `expected_head_sha` / `expected_workflow_name` 均为必填、无默认值；`expected_snapshot_sha256` 为选填；仅 `workflow_dispatch` 触发（文件中“schedule / push”字样仅见于头注释第 34 行的说明文字，非触发器）；权限 contents: read + actions: read 只读。

**V2——源运行状态正常：** 运行 `46845777884`：head_sha `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`，status completed，conclusion success，name `sqlite-v1-validation (isolated, manual only)`，分支 main，事件 workflow_dispatch。

**V3——源工件仍然有效：** artifact 列表 total_count=1；唯一 artifact id `15586381605`，name `sqlite-v1-synthetic-artifacts`，1,503 B，expired=false，created_at 2026-12-02T08:55:02Z，expires_at **2026-12-09T08:55:02Z**（仍有约 6 天有效期）。

**V4——main 分支头未变：** 最新提交 sha `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`（"Initialize SQLite V1 validation"，2026-12-02T06:34:18Z），与锁定基准一致。

**V5——运行总数未变：** total_count=3（验证运行 #1 成功 + 跨运行 #1 07:08 失败 + 跨运行 #2 07:10 失败）。自 07:10:28 之后无新增运行；前两次失败及超额执行记录完整保留，未被覆盖。

## 2. 完整参数逐项确认

| 字段 | 本次提交值 | 核对依据 |
|---|---|---|
| source_run_id | `46845777884` | V2：源运行存在且成功 |
| expected_head_sha | `f9dfe9059a0f48129c00990f60bd0202ff8e68e5` | V2 源运行 head_sha；V4 main 分支头 |
| expected_workflow_name | `sqlite-v1-validation (isolated, manual only)` | V2 源运行 name |
| expected_snapshot_sha256 | `87f4b4966cee203331f631cbd80f7e270b53ae029ea1414e2f1f15693363b928`（可填；留空亦可） | 23-C 核实的 snapshot.db 真实 SHA-256 |

## 3. 结论

执行前核实全部通过，纠正性测试可以执行。执行条件：仅允许新增**一次**运行，不允许自动重试（第 7 项）；优先使用电脑操作（第 6 项），按 23-F 第 4 节操作方案填写并逐项验尾；运行结束后由 Muse 独立审核 Gate 1–4 的完整结果，并提交 GPT 最终验收（第 8 项）。禁止修改 main、修改代码、降低安全校验标准或启动正式业务任务（第 9 项）。
