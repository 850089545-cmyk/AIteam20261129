# SQLite V1 隔离验证 — 暂存材料（GPT-WB-20261202-17 第二项授权）

> **状态：仅暂存待审，未激活、未执行。**
> 本目录文件是 GPT-WB-20261202-17 授权的「先准备 workflow 与故障注入脚本，交 Muse 审核通过后执行」产物。
> **本目录不在 `.github/workflows/` 内，GitHub 不会注册或触发其中任何 workflow；执行须待 Muse 审核通过 + GPT 后续指令。**

## 1. 授权与裁决状态

- 授权链：GPT-WB-20261202-14（方案）→ Muse 审核（`AUDIT_PLAN_REVIEW_F5_F6_D1_SQLITE.md`）→ GPT-WB-20261202-16（修订）→ Muse 差异审核通过 → **GPT-WB-20261202-17 第一批正式执行授权（二、SQLite V1）**。
- 已裁决约束（本轮授权原文内化）：
  1. 仅允许**手动触发**（`workflow_dispatch`，无 push/schedule 触发器）；
  2. `permissions: contents: read`（顶层），V1 全程零仓库写入；
  3. artifacts 保留 **7 天**；
  4. **仅上传合成测试数据库及 SHA256 清单**（上传路径白名单，其余输出只进 runner 日志与 `$GITHUB_STEP_SUMMARY`）；
  5. 禁止真实业务数据、生产密钥、新增付费资源；
  6. E1/E2 必须**明确标注机制模拟验证**，不得冒充生产宿主验证；
  7. 生产快照规范**暂定**每小时一次、保留 31 份，不代表批准生产部署或接受重放风险。

## 2. workflow_dispatch 默认分支注册限制 — 核实结论与停止执行决定（授权第 4 点）

**已核实**：GitHub 对 `workflow_dispatch` 的注册规则是 **workflow 文件必须存在于默认分支（main）才会被注册**；仅存在于非默认分支的 workflow 文件不会出现在 workflow 列表，也无法通过 REST API dispatch。

**推论**：在**不修改 main** 的前提下，本验证 workflow **无法被注册与触发**。

**处置（严格按授权指令）**：**停止该执行环节并向 GPT 报告**，不擅自修改 main。本轮交付物为暂存材料本身（workflow + 注入脚本），执行等待以下任一 GPT 裁决：
- (a) 授权将 workflow 文件以单提交加入 main（新用途，独立于现有 `ai-team-poll.yml`，回滚 = 删除该文件）；或
- (b) 改用其他不触碰 main 的触发宿主（另行设计并重新送审）。

`ai-team-poll.yml` 虽已在 main 注册且含 `workflow_dispatch`，但它执行的是入队扫描逻辑，与本验证无关，**不得**借道复用。

## 3. 文件清单

| 文件 | 用途 | 激活后目标路径 |
|---|---|---|
| `sqlite-v1-validation.yml` | 验证 workflow（workflow_dispatch 仅手动；`contents: read`；Job A 注入+快照，Job B 恢复+重放验证） | `.github/workflows/sqlite-v1-validation.yml` |
| `sqlite_v1_inject.py` | 故障注入与验证脚本：合成 DB 构建、E1–E8 全覆盖、SHA256 清单、机器可读 JSON 证据、失败非零退出 | `automation/sqlite_v1_staging/sqlite_v1_inject.py`（随仓库检出） |
| `E1E2_SIMULATION_LABELING.md` | E1/E2 插桩副本与冻结参考实现的差异清单 + 证据效力分级标注（授权第 5 点的落地） | 同目录 |

## 4. 验证范围与诚实标注（授权第 5 点的 workflow 侧落实）

- **E1/E2 = 机制模拟验证（插桩副本）**：在测试专用副本的 `BEGIN IMMEDIATE`→`INSERT`、`INSERT`→`COMMIT` 之间注入可控延迟 hook，`kill -9` 宿主进程命中窗口。**效力低于 E3–E8**；workflow 名与步骤名、`$GITHUB_STEP_SUMMARY`、JSON 证据中的 `evidence_grade` 字段均显式标注 `mechanism-simulation`（E1/E2）与 `evidence-grade-frozen-reference`（E3–E8）。
- **V1 验证的是代码持久性语义 + 备份/恢复流程，不是生产宿主持久性**；「机制在云端隔离环境工作」≠「生产部署已验证」。此声明写死在 workflow 步骤名与证据 JSON 顶层。
- 注入覆盖：E3–E8 以冻结参考语义原样运行；**E7「大窗口场景」= 恢复到超过 24h 新鲜度窗口之前的旧快照**，验证窗口内 nonce 遗忘后果如实呈现、恢复后 fail-closed 并告警。
- 灾后重建演练：从 review.json 条目重建 idem 库（幂等键 `task|blob_sha|review_round`），nonce 不重建、损失窗口如实标注；重建后对秒级窗口内消息标记「未知」并重新走验证流程。

## 5. 安全约束核对表（Muse 审核检查点）

- [ ] 触发器仅 `workflow_dispatch`，无 push/schedule
- [ ] 顶层 `permissions: contents: read`；两个 job 均未提升权限
- [ ] `actions/upload-artifact`：`retention-days: 7`，path 白名单 = 合成 DB + SHA256SUMS，无其他路径
- [ ] 全程不使用 repository secrets、不生成生产密钥（仅测试密钥派生合成数据）
- [ ] 无付费资源调用（ubuntu-latest 免费额度，标准 actions）
- [ ] 不写入仓库任何文件（无 git add/commit/push 步骤）
- [ ] artifacts 公开可下载声明已写入步骤输出（内容仅合成数据）

## 6. 回滚

验证 workflow 为独立文件：删除 `.github/workflows/sqlite-v1-validation.yml` 即完全回滚；全部状态在 runner 内，零仓库写入、零生产影响。本暂存目录的删除亦零影响。
