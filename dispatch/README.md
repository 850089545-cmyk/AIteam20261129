# dispatch/ — Grok 派单隔离通道（W1-A，GPT-20261203-24-WB-03）

> 状态：**dry-run 隔离验证环境**。本分支不是生产通道；正式上线仍被 **R-CAS-01 阻断**。

## 1. 本分支定位

- 基点：main `24b59e4c`，独立分支 `dispatch/trigger`，**不改 main、不合并 PR**。
- 触发：仅当 `dispatch/outbox/*.json` 有 push 时触发 `.github/workflows/grok-dispatch.yml`。
- **当前工作流处于 dry-run 模式**（`DRY_RUN: 'true'` 硬编码）：只做载荷校验，**不发出任何 HTTPS 请求**。发送步骤被 `if: env.DRY_RUN == 'false'` 门禁，启用需要可审计的 commit 变更 + 新的 GPT 授权。
- 初始化提交**不含任何 outbox 载荷文件**（避免触发真实派单）。

## 2. 载荷 schema v1（严格校验）

文件名必须是 `<msg_id>.json`（与 `msg_id` 字段一致），顶层键**恰好**为：

| 字段 | 约束 |
|---|---|
| `msg_id` | `^[A-Za-z0-9][A-Za-z0-9._-]{7,63}$`，全局唯一幂等键 |
| `task_id` | `^GPT-\d{8}-[A-Z0-9]+(-[A-Z0-9]+)*-\d{2,4}$` |
| `authority` | 字符串，1–64 字符（GPT 授权编号） |
| `created_at` | ISO-8601 UTC：`YYYY-MM-DDTHH:MM:SSZ` |
| `attempt` | 整数 1–99 |
| `target` | 固定字面量 `"grok"` |
| `action` | 固定字面量 `"task_dispatch"` |
| `payload` | 对象，键 ∈ {`title`,`summary`,`ref_branch`,`ref_commit`,`notes`}，值均为字符串 ≤2000 字符 |

文件 ≤65536 字节；多余/缺失键即校验失败退出 1。**载荷内容只作为数据被校验，绝不执行**。

## 3. 鉴权（W1-A 口径）

- 首轮采用 Grok 已实测验证的 `Authorization: Bearer <GROK_WEBHOOK_TOKEN>`。
- HMAC 兼容性尚未验证，**暂不实施**（24-WB-03 第 4 条）。

## 4. Secrets（用户经手，WB 不接触明文）

| 名称 | 用途 |
|---|---|
| `GROK_WEBHOOK_URL` | Grok Webhook 端点 |
| `GROK_WEBHOOK_TOKEN` | Bearer 令牌 |

由 GPT 带外交付用户，**用户本人在 GitHub UI 录入**；不得出现在代码、日志或公开报告中。工作流日志白名单纪律：仅输出 `msg_id`/`task_id`/`attempt`/`created_at`/HTTP 状态码，不输出载荷值。

## 5. 防重复与失败处理

四层防重设计：

1. **发送端**：outbox 内同 `msg_id` 文件不重复存在（GPT 生成侧纪律）；
2. **调度层**：一次性派单，无 cron 自动重发；
3. **执行层**：`attempt` 递增 + 同 `msg_id` 复用（重发 = GPT 指令生成新文件，`attempt+1`）；
4. **接收端（权威层）**：Grok 端按 `msg_id` 注册表去重 —— **这是唯一可信的重复拒绝保证**。

**明示限制（24-WB-03 第 8 条）**：`sent` 记录（后续版本写入 `dispatch/sent/`）是 best-effort，**不能单独作为绝对防重保证** —— 请求可能成功而记录写入失败。因此接收端 `msg_id` 去重为强制要求，缺它不得启用真实发送。

**失败策略**：无自动重试（`curl --retry 0`，单次 attempt）；非 2xx 立即退出 1。重发必须由 GPT 显式授权并生成 `attempt+1` 新文件。

## 6. R-CAS-01（正式上线阻断项，维持）

真实派单上线前必须先闭合 R-CAS-01（并发写入原子性）验收。本分支全部验证均为隔离验证，不构成上线依据。

## 7. 边界

- 不使用第三方 Action（含 `actions/checkout`，用原生 git fetch）；
- 最小权限 `permissions: contents: read`；
- 不执行载荷中的任何命令；不触发云端验证；不改 main；不部署 Worker；零费用。
