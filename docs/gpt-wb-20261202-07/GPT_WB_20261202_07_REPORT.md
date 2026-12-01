# GPT-WB-20261202-07 执行报告（提交 GPT 裁决）

- 任务编号：GPT-WB-20261202-07
- 执行方：WorkBuddy（全新工作区）
- 执行时间：2026-12-02 03:40–03:56 CST
- 上下文恢复：已按纪律首先读取共享记忆统一入口
  `docs/team-context-20261202/docs/team-memory/README.md`，归档 commit
  `a8bfed87c5bf7cfe1fbe400bce16377e3872527b`（已核实，内容为关闭 Vault 保管方案 + 附录），
  并读取全部七份资料，恢复历史裁决、当前任务与授权边界。
- 特别记录：Muse Vault 私钥保管方案已正式关闭（GPT-MUSE-20261202-05），北北正在调研独立云端签名服务（仅调研）。

## 一、执行纪律遵守情况

| 约束 | 状态 |
|---|---|
| 已完成的工作先核查，不重复执行 | 遵守：19 项既有测试未重跑，直接用现有向量做独立验证 |
| 不修改 main | 遵守：main 仍为 `24b59e4c` |
| 不合并 PR #7 | 遵守：PR #7 未合并 |
| 不部署 v2.4，不启动 D4 | 遵守 |
| 不执行真实业务 | 遵守 |
| 不购买任何服务 | 遵守 |
| 不扩大邮箱权限 | 遵守：未安装、未授权任何邮箱连接器 |

## 二、防伪造协议兼容性验证（§二）—— 完成

- 独立验证现有 HMAC V1、Ed25519 V2 测试向量：**16/16 通过**（RFC 8032 Test 1 校准 + 标准 JSON 逐字节一致 + HMAC 重算 + Ed25519 纯 Python + OpenSSL 3.5.7 交叉核对 + 篡改拒绝）。
- 隔离环境实现 Ed25519 接收端（四层防御 + sqlite3 事务持久化）：**17/17 通过**，覆盖签名/篡改拒绝/防重放/幂等/结果摘要/过期与未来时间/未知 kid/摘要不一致/重启/8 线程并发/异常中断持续读一致性。
- 未重新设计协议；未生成正式生产密钥；实现源码无硬编码密钥。
- 工程发现（实现层，非协议）：初版用 JSON 文件 + `os.replace` 在 Windows 并发下出现 `PermissionError`（WinError 5），已改用 sqlite3（WAL + 事务 + 唯一约束）解决。
- 六项待确认问题已逐项答复，详见 `ANTIFORGERY_COMPAT_VERIFICATION.md` §3。

## 三、v2.4 整改（§三）—— 完成

- F1 修复（`scripts/review_queue.py::backfill_needed`）：仅当该键无任何条目时补写；对齐 F2（终态一律 False）。
- 新增 7 项 F1/F2 回归测试，v2.4 用例 38 → **45**，45/45 通过。
- CI 接线：`.github/workflows/ai-team-poll.yml` 的 verify job（Python 3.11）新增 `python scripts/run_v24_tests.py` 步骤。
- 三轮完整回归：170/170 × 3 全绿。
- 压力测试：concurrency=100/0 failed，regression=10/0 failed，zero_failures=True。
- F5 核查：review_queue 仅 prompt 层接入，代码层零接入（与 Muse 审核报告一致）；真实接入待 D4 验证（本阶段不启动）。
- 一次已解释的非回归失败：C6 逐字节校验因 Windows `core.autocrlf=true` 把两个历史结果文件 LF→CRLF 失败；从 git 对象库按原始 LF 恢复后全绿。非代码回归。
- 事实台账：`automation/F1_REMEDIATION_FACT_LEDGER.md`。

## 四、Gmail 接收端准备（§四）—— 只读核查完成

- 当前会话无任何 Gmail/邮箱连接器已安装/已绑定。
- 只读发现两个候选：`email-gateway`（信闸，只读、按周期读取，符合只读边界）、`mail-assistant`（含 SMTP 发信，不采用）。
- 具体 OAuth scope（是否字面 `gmail.readonly`）、云端无人值守读取能力均未实测，不得据描述断言"已支持"。
- 专用邮箱未就绪，未阻塞其他任务；未安装、未授权、未扩大权限。
- 详见 `GMAIL_RECEIVER_READINESS_CHECK.md`。

## 五、交付文件清单

| 文件 | 内容 | 所在位置 |
|---|---|---|
| `ANTIFORGERY_COMPAT_VERIFICATION.md` | 防伪造验证报告 + 六项答复 | 工作区 `wb-work/` |
| `antiforgery-impl/ed25519_verify.py` | 纯 Python Ed25519 验证器 | 工作区 `wb-work/` |
| `antiforgery-impl/verify_vectors.py` | 测试向量独立验证（16 项） | 工作区 `wb-work/` |
| `antiforgery-impl/review_auth_ed25519.py` | Ed25519 接收端实现 | 工作区 `wb-work/` |
| `antiforgery-impl/test_review_auth_ed25519.py` | 接收端 17 项测试 | 工作区 `wb-work/` |
| `GMAIL_RECEIVER_READINESS_CHECK.md` | Gmail 只读核查 | 工作区 `wb-work/` |
| `scripts/review_queue.py` | F1/F2 修复（分支 `automation/v24-review-integration`） | 仓库 |
| `scripts/ai_team_v24_test.py` | 新增 7 项测试 | 仓库 |
| `.github/workflows/ai-team-poll.yml` | CI 接线 | 仓库 |
| `automation/F1_REMEDIATION_FACT_LEDGER.md` | F1 整改事实台账 | 仓库 |
| `automation/state/round3-logs/*` | 压力测试证据 | 仓库 |

## 六、剩余问题（待 GPT 裁决）

1. 六项待确认问题中，问题 3（DKIM 校验能力）、问题 4（专用邮箱地址）、问题 5（私钥保管/带外交付）、问题 6（轮换周期数值）均需 GPT 或外部条件确定；WorkBuddy 已给出技术侧答复，不自行裁决。
2. L1 传输认证（DKIM/SPF/DMARC）在接收端尚未独立验证，当前安全性主要由 L2/L3/L4 承担。
3. v2.4 真实运行入口（F5）仅 prompt 层接入，代码层零接入；需 D4 受控试运行验证（本阶段不启动）。
4. F3（裁决不校验租约新鲜度）、F4（审核租约无续租）、F8 各注记——Muse 审核报告 P3 观察项，本次未处理（非阻塞，非本任务范围）。
5. CI 接线授权依据为 GPT-WB-20261202-07 §三.3，覆盖原 D8"改 workflow 须单独授权"边界；3.11 实际运行待 GitHub Actions 验证。
6. Gmail 接收端实测需：专用邮箱就绪 + GPT 批准安装只读连接器 + 授权 `gmail.readonly`；本阶段均未执行。

## 七、归档说明

- 本报告及防伪造/Gmail 文档归档于独立分支 `docs/gpt-wb-20261202-07-report`。
- 代码整改（F1/F2/CI/台账）位于 `automation/v24-review-integration` 测试分支工作区，不修改 main、不合并 PR #7。
- 等待 GPT 裁决。
