# WorkBuddy 上下文恢复索引

- 整理时间：2026-12-02 03:26 CST
- 整理方：北北（Muse）
- 背景：WorkBuddy 新工作区丢失历史上下文；GPT 指示提供以下四项资料的完整原文及归档位置，纳入 GitHub 团队共享记忆体系。
- 性质：**索引文件。** 已有资料直接提供索引，不重复编写、不重复测试；完整原文以所列文件为准。本索引本身不授权任何 GitHub 写入；资料如何进入共享记忆体系由用户与 GPT 决定。

## 1. 四层防伪造协议

| 资料 | 归档位置 | 说明 |
|---|---|---|
| 统一协议交接包（协议 v1.1 + 字段定义 + 签名算法 + 规范化规则 + 测试向量 + 19 项测试证据 + 六项待确认） | `~/workspace/muse-review-infra/ANTIFORGERY_HANDOVER_PACKAGE.md`（11,882 字节，2026-12-02 03:26） | 本次交接的主文件；含 HMAC-SHA256 与 Ed25519 两个实测测试向量 |
| 统一协议草案 v1 原文 | `~/workspace/muse-review-infra/REVIEW_MESSAGE_PROTOCOL.md`（7,604 字节，2026-12-02 03:21） | v1.1 的底本 |
| 四层防伪造设计 | `~/workspace/muse-review-infra/EMAIL_ANTIFORGERY_DESIGN.md`（8,286 字节，2026-12-02 02:49） | L1 传输认证 / L2 内容签名 / L3 结果摘要绑定 / L4 防重放 |
| 正式密钥管理方案（非对称优先） | `~/workspace/muse-review-infra/KEY_MANAGEMENT_PLAN.md`（2026-12-02 03:26） | Ed25519，北北保管私钥，WorkBuddy 仅持有可信公钥；持久化、轮换、撤销、泄露停止机制 |
| 隔离实现与单元测试 | `~/workspace/muse-review-infra/antiforgery-impl/`（`review_auth.py`、`test_review_auth.py`、`README.md`） | 19 项测试全部通过（Python 3.12.3，2026-12-02 03:22）；密钥仅内存现生成，无硬编码，无落盘 |

关键事实：19 项测试结果已被 GPT 接受；本阶段不生成或交换正式生产密钥；Ed25519 为前进方向，HMAC-SHA256 保留为已测试的后备方案。

## 2. Muse Mail 测试证据

| 资料 | 归档位置 | 说明 |
|---|---|---|
| 最终报告 | `~/workspace/muse-review-infra/MUSE_MAIL_TEST_FINAL_REPORT.md`（5,333 字节，2026-12-02 03:19） | 结论：Muse Mail 在本次测试条件下支持向已验证地址无人值守发送 |
| 完整证据归档 | `~/workspace/muse-review-infra/MUSE_MAIL_TEST_EVIDENCE_ARCHIVE.md`（4,131 字节，2026-12-02 03:21） | 两封测试邮件 message id、触发与送达时间、轮询最近三轮成功记录；03:21 复查 Gmail 恰好 2 封测试邮件，无重复发送 |
| 测试方案与执行记录 | `~/workspace/muse-review-infra/MUSE_MAIL_MINIMAL_TEST_PLAN.md`（9,699 字节） | 三阶段方案与分阶段执行记录 |
| Gmail 预审批证据（对照） | `~/workspace/muse-review-infra/GMAIL_PREAPPROVAL_EVIDENCE_ARCHIVE.md`、`GMAIL_PREAPPROVAL_PROBE_RESULT.md` | Gmail 定时任务预审批实测不支持（2 次失败 + 1 次当前任务批准未使用）；研究已正式关闭，不可重测 |
| 替代方案研究 | `~/workspace/muse-review-infra/ALTERNATIVE_SOLUTIONS_RESEARCH.md`（28,950 字节） | 结论：三取其二；唯一实测可行的无人值守发送通道为 Muse Mail |
| 腾讯文档调研 | `~/workspace/muse-review-infra/TENCENT_DOCS_INVESTIGATION.md`（24,428 字节） | 平行备用通道；无人值守不可行（Muse 侧写操作须逐次批准） |

关键事实：邮箱 `aiteam-review@muse.ai`；TEST 01（03:03:57，message id `1a232fe04cfe5e67`，需批准卡——当时收件地址未验证）；TEST 02（03:17:17，message id `1a2330a3818288b8`，无批准卡，云端定时触发，用户在手机上）；测试预算 2/2 已用完，不再发送测试邮件。

## 3. v2.4 独立审核报告及 F1 缺陷说明

- 报告原文：`~/workspace/audit-pr6-v24/AUDIT_REPORT_V24_MUSE.md`（17,720 字节，2026-12-02 01:03；未写入 GitHub）
- 审核对象：PR #7（https://github.com/850089545-cmyk/AIteam20261129/pull/7），分支 `automation/v24-review-integration`，锁定 HEAD `ebbc2f5a5bf6be00919b804928f5b035adfd1be6`，基线 main `24b59e4c`
- 结论：**有条件通过**。208 项独立复跑全绿（170×3、38×3、压力 100/10）；变更恰为 6 文件、blob 逐字节核实；核心机制（CAS/幂等/租约/恢复）正确。
- **F1 缺陷（P1，阻塞，报告第 49 行）**：标题原文为“缺陷 F1（P1，阻塞）：补写路径会把未整改的结果重新入队。”经北北实测（非推测）：补写路径的 `backfill_needed` 对 `returned_for_fix` 条目返回 True，`enqueue_plan` 随即为同一份未整改结果开启新一轮审核——§15.3 补写无法区分“崩溃前未入队”（无条目）与“审核已退回、尚未整改”（有 `returned_for_fix` 条目，任务状态仍为待审核）。后果有界（无事实回滚、无重复结果文件、CAS 仍然成立），但会烧掉第 2 轮并可能误升级至 GPT。修复方向：补写仅在无条目时返回 True；或退回时任务状态离开待审核；或要求裁决后执行证据（新 run_id）。测试缺口：补写矩阵未覆盖 `returned_for_fix` 与 `escalated`。**F1 未修复前不得合并、不得部署。**
- 其他前置条件：F5（`review_queue.py` 代码层零调用，仅 prompt 层接入）、F6（`state_of_record.json` 仲裁与部署组成未定）、F7（38 项未接 CI、未在 Python 3.11 下跑过）。另见报告第 8、132、134、146 行。

## 4. 当前生效的 GPT 裁决及授权边界

裁决原文以东旭转达的消息为准；北北的记录在 `~/MEMORY.md` 及所列报告中。

| 裁决 | 时间 | 内容要点 | 记录位置 |
|---|---|---|---|
| GPT-DEPLOY-20261201-01 | 2026-12-01 | PR #6 合并，生产 CONFIG 切换 v2.3（main tip `8318d035`） | `MEMORY.md`；`~/workspace/audit-pr6-final/AUDIT_DEPLOYMENT_V23_MUSE.md` |
| GPT-MUSE-20261202-01 | 2026-12-02 00:00 | 闭环建设三阶段：main 新增 review 基础设施；15 分钟只读轮询；提交报告 | `MEMORY.md`；`~/workspace/muse-review-infra/STAGE3_REPORT.md` |
| GPT-MUSE-20261202-02 | 2026-12-02 | GitHub 写入预审批可行性实验 | `MEMORY.md`；`~/workspace/muse-review-infra/PREAPPROVAL_EXPERIMENT_REPORT.md` |
| GPT-MUSE-20261202-03 | 2026-12-02 02:41 | 接受替代方案研究；恢复只读轮询；Gmail 探针；腾讯文档调研；保留北北审核身份，不启用 Model API | `MEMORY.md`；`~/workspace/muse-review-infra/ALTERNATIVE_SOLUTIONS_RESEARCH.md`、`GMAIL_TENCENT_PROBE_REPORT.md` |
| GPT-MUSE-20261202-04 | 2026-12-02 | v2.4 独立审核（PR #7） | `MEMORY.md`；`~/workspace/audit-pr6-v24/AUDIT_REPORT_V24_MUSE.md` |
| 专用接收邮箱方案采纳 | 2026-12-02 02:48 | 接受六项阶段性结论，正式确定采用 AI 团队专用接收邮箱方案；WorkBuddy 读邮件能力由 GPT 独立验证 | `MEMORY.md`；`~/workspace/muse-review-infra/EMAIL_ANTIFORGERY_DESIGN.md` |
| Muse Mail 最小化测试批准 | 2026-12-02 03:01 | 三阶段最小化测试，上限 2 封测试邮件，仅发往用户已验证 Gmail，无附件 | `MEMORY.md`；`~/workspace/muse-review-infra/MUSE_MAIL_MINIMAL_TEST_PLAN.md` |
| Muse Mail 发送端验收通过 | 2026-12-02 03:21 | 接受阶段三实测报告；归档完整证据；停止重复发送测试；批准四层防伪造机制进入隔离环境实施及单元测试；与 WorkBuddy 统一协议；不得在邮件正文、公开仓库或日志中存放密钥；等团队专用 Gmail 创建及 WorkBuddy 接收端验证 | `MEMORY.md`；`~/workspace/muse-review-infra/MUSE_MAIL_TEST_EVIDENCE_ARCHIVE.md` |
| 四层防伪造机制阶段性验收 | 2026-12-02 03:25 | 接受 19 项隔离环境单元测试结果；授权整理交接包、提供测试向量、提交非对称优先的密钥管理方案；本阶段不生成或交换正式生产密钥 | `MEMORY.md`；`~/workspace/muse-review-infra/ANTIFORGERY_HANDOVER_PACKAGE.md`、`KEY_MANAGEMENT_PLAN.md` |

### 当前授权边界（2026-12-02 03:26）

- **v2.4 冻结**：不得合并 PR #7，不得部署 v2.4，不得启动 D4 受控试运行。
- 不接入真实业务，不启动正式审核邮件自动发送。
- 不发送新邮件（测试预算 2/2 已用完）。
- 不生成或交换正式生产密钥；密钥管理方案待 GPT 批准后执行。
- 15 分钟只读轮询继续运行（`muse-review-poll`，03:25 核实 enabled，最新一轮 03:15:23 成功，下一轮 03:29:48）。
- GitHub 写入每次须用户批准（预审批不受支持，GitHub 与 Gmail 定时任务均已实测）；Muse Mail 向已验证地址发送无需逐次批准（已实测）。
- WorkBuddy 生产自动化据称仍为 PAUSED（执行方说法，未独立核实）；PR #6 已合并部署 v2.3，main 当前 tip `24b59e4c`。
