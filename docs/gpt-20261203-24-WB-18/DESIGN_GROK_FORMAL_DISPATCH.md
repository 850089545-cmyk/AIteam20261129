# Grok 正式自动派单安全实施方案（GPT-20261203-24-WB-18，设计稿 v1.0）

## 0. 范围与结论定位

- 本轮**仅设计**，不修改代码、不配置 Secrets、不触发 Webhook、不修改 main、不新增 outbox 文件、不创建 ledger、不触发任何工作流。
- 目标：在 GitHub 云端内完成 Grok 正式自动派单的安全实施方案，**不新增服务器、不新增外部服务、不产生额外费用**。
- 本方案为后续实施与验收的蓝本；任何实施动作都必须在 GPT 后续单独授权下进行。
- 首次云端模拟派单已通过条件验收、GPT 与 Muse 自动审核通信测试已通过，**但这不等于 R-CAS-01 已闭合，也不等于真实 Webhook 已安全启用**。

## 1. 当前基线（只读核验）

| 项目 | 状态 |
|---|---|
| 分支 | `dispatch/trigger` |
| 当前 HEAD | `10e638638ca0c60ba80480b90b3839fbb19cc3d9` |
| workflow blob | `dc388591d3cfc1fbc6c49c1c330712af3dd53762` |
| README blob | `54153aaf9bea3e991fe5656cc9fc0310ae14b90d` |
| main | `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`（未变） |
| 工作流状态 | `DRY_RUN: 'true'`，`permissions: contents: read` |
| outbox | `dispatch/outbox/w1c-test-0001.json`（WB-15 测试文件，仅测试用途） |
| ledger | `dispatch/ledger.json` 尚不存在 |
| R-CAS-01 | **仍为上线阻断项** |

基线说明：现有 outbox 文件是模拟派单测试材料，不应直接复用为正式生产冒烟测试。

## 2. 总体架构（GitHub 云端，无额外服务器）

```
dispatch/outbox/<msg_id>.json push
        |
        v
  grok-dispatch workflow (validate)
        |
        v
  CAS claim on dispatch/state/ledger.json
        |
        v
  curl -> Grok webhook (single attempt)
        |
        v
  CAS outcome -> sent / failed / unknown
        |
        v
  audit + Muse review
```

- `dispatch/trigger`：任务输入分支，保持严格校验与最小权限。
- `dispatch/state`：新增持久化状态分支，**只用于 ledger 写入**，与任务输入分支隔离。
- `dispatch/outbox/<msg_id>.json`：任务意图文件，文件名必须等于 `<msg_id>.json`。
- `dispatch/state/ledger.json`：唯一权威任务状态来源。
- Grok 接收端：**按 `msg_id` 注册表去重**，是防重发的权威层。
- GitHub Actions：唯一执行通道，不引入第三方 Action、不引入外部队列服务。

## 3. 持久化任务队列与原子防重

### 3.1 outbox 任务语义

- 文件名必须等于 `<msg_id>.json`。
- 同一 `msg_id` 是幂等键；`attempt` 只表示授权重发次数，不用于自动重试。
- 同一文件在 `attempt` 递增时**通过新的可审计 commit 覆盖同一路径**，不做静默改写；历史内容保留在 git 历史中。
- 任务内容只作为数据被校验，绝不执行。

### 3.2 ledger 状态机

新增 `dispatch/state/ledger.json`：

```json
{
  "version": 1,
  "entries": {
    "<sha256(msg_id)[:16]>": {
      "msg_id": "grok-prod-smoke-0001",
      "attempt": 1,
      "status": "pending|claiming|sending|sent|failed|unknown|needs_gpt_decision|cancelled",
      "updated_at": "2026-12-03T00:00:00Z",
      "run_id": "1234567890",
      "commit_sha": "<dispatch/trigger HEAD>",
      "reason_code": "HTTP_2XX | HTTP_NON_2XX | RESULT_UNKNOWN | ...",
      "http_status_class": "2XX | NON_2XX | UNKNOWN"
    }
  },
  "history": [
    {
      "digest": "<sha256(msg_id)[:16]>",
      "from": "pending",
      "to": "sending",
      "attempt": 1,
      "run_id": "1234567890",
      "updated_at": "2026-12-03T00:00:00Z"
    }
  ]
}
```

状态机规则：

| 当前状态 | 新请求 | 行为 |
|---|---|---|
| 无记录 / `pending` | attempt 1 | 允许 CAS claim |
| `sending` | 任何 attempt | 跳过，不并发发送 |
| `sent` | 任何 attempt | 永久跳过 |
| `unknown` | 任何 attempt | 跳过，等待 GPT 裁决 |
| `failed` | attempt+1 | 允许重新 CAS claim |
| `failed` | 相同或更小 attempt | 跳过 |
| `needs_gpt_decision` | 任何 attempt | 跳过，等待人工裁决 |

### 3.3 原子 CAS claim

1. workflow 读取 `dispatch/state/ledger.json` 当前 blob SHA。
2. 校验目标 `msg_id` 当前是否可进入 `sending`。
3. 通过 GitHub contents API **单次 PUT** 更新 `dispatch/state/ledger.json`，以 `sha` 做 CAS。
4. CAS 成功才进入真实 curl 发送。
5. CAS 冲突（409 / SHA mismatch）→ 重新读取，若他人已 claim/sent，则跳过；否则停止，不覆盖。
6. 不使用自动重试覆盖，不使用“先发送后记录”。

### 3.4 发送结果 CAS 落账

| curl 结果 | ledger 迁移 | 说明 |
|---|---|---|
| HTTP 2xx | `sending -> sent` | 确定已送达 |
| HTTP 4xx/5xx | `sending -> failed` | 确定失败，不重试 |
| curl 失败/超时/空状态码 | `sending -> unknown` | 未知结果，停止 |
| 2xx 但 ledger 写入失败 | `sent_unverified_ledger` / `needs_gpt_decision` | 不得自动重发 |

### 3.5 权限隔离

- 任务输入分支 `dispatch/trigger` 保持 `contents: read`。
- 若启用 ledger 写入，需要**单独授权**将 workflow 权限提升为 `contents: write`，并只用于 `dispatch/state` 分支。
- 不将 `contents: write` 用于 `main` 或 `dispatch/trigger`。
- 不引入第三方 Action。

## 4. 并发派单与任务丢失风险

### 4.1 全局串行

将现有 per-run_id 并发组替换为：

```yaml
concurrency:
  group: grok-dispatch-global
  cancel-in-progress: false
```

- `cancel-in-progress: false`：后续 push 排队，不取消前序运行。
- 全局串行降低并发冲突概率。
- `timeout-minutes` 建议提升到 10 分钟，避免长任务阻塞队列。
- 不使用 cron 自动重发。

### 4.2 push 范围选择保持不变

- 继续使用 `github.event.before..github.sha` 选取 outbox 文件。
- 分支创建（`before == 0`）时使用目录列出 + 直接 `.json` 过滤。
- 不跨运行重复处理已 sent 的任务。

### 4.3 任务丢失防护

1. outbox 文件持久在 git 中，不依赖内存队列。
2. ledger 状态持久，任务不因 run 崩溃而丢失。
3. run 崩溃后若任务停留在 `sending`，由审计流程标记为 `needs_gpt_decision`，**不自动重发**。
4. 新增只读审计 workflow（设计项，不在本轮实施）：
   - 定期扫描 outbox 与 ledger。
   - 检测“outbox 存在但 ledger 无终态”的任务。
   - 只生成审计告警，不自动派单、不自动重试。
5. 恢复路径固定为：**审计发现 → GPT 裁决 → 授权新 attempt 文件**。

### 4.4 不做的设计

- 不做自动重试。
- 不做自动 attempt 递增。
- 不做跨仓库队列。
- 不引入外部服务、消息队列或服务器。

## 5. Webhook 超时、失败与未知发送结果

### 5.1 curl 行为

```bash
curl -sS \
  --max-time 30 \
  --connect-timeout 5 \
  --retry 0 \
  -X POST \
  -H "Authorization: Bearer ${GROK_WEBHOOK_TOKEN}" \
  -H "Idempotency-Key: <msg_id>" \
  -H "Content-Type: application/json" \
  --data-binary "@<payload>" \
  "${GROK_WEBHOOK_URL}"
```

- `Idempotency-Key` 为建议字段，需在真实 Webhook 测试中确认 Grok 是否支持。
- 不支持时，仍依赖 `msg_id` 与接收端注册表去重。

### 5.2 结局分类

| 结局 | 判定 | 处理 |
|---|---|---|
| 确定成功 | HTTP 2xx | ledger `sent` |
| 确定失败 | HTTP 4xx/5xx | ledger `failed`，不重试 |
| 未知 | curl 失败、超时、DNS 失败、空状态码 | ledger `unknown`，停止 |
| 记录失败但请求可能成功 | ledger CAS 写入失败 | `sent_unverified_ledger` / `needs_gpt_decision`，不重发 |

### 5.3 日志安全

- 仅输出：
  - 预定义状态码/原因码；
  - 计数；
  - `msg_id` 的 SHA-256 前 16 位摘要。
- 禁止输出：
  - 原始载荷；
  - 文件路径；
  - 凭据；
  - curl 原始错误文本；
  - 原始 HTTP 状态码。

### 5.4 未知结果处理

- 不自动重试。
- 不自动递增 `attempt`。
- 唯一恢复路径：
  1. 查询 Grok 接收端 `msg_id` 注册表；
  2. GPT 显式裁决；
  3. 授权生成 `attempt+1` 文件。

## 6. R-CAS-01 并发安全验证方案

R-CAS-01 是并发写入原子性验证，**不能仅靠本地 E2E 或单次云端模拟关闭**。

### 6.1 本地 CAS 单元验证

验证目标：

1. stale blob SHA → CAS 失败，不覆盖。
2. 两个写者争抢同一 `msg_id` → 只有一个成功。
3. `sent` 后再次 claim → 跳过。
4. `unknown` 后再次 claim → 跳过。
5. `failed` + attempt+1 → 允许重新 claim。
6. `failed` + 相同 attempt → 跳过。

### 6.2 云端 dry-run 并发验证

在隔离分支（非 `dispatch/trigger`）构造一个 CAS claim-only 测试工作流：

- `DRY_RUN=true`
- 不调用真实 Webhook
- 两个 `workflow_dispatch` 并发运行同一 `msg_id`
- 验证：
  - 只有一个 `sending` claim 成功；
  - 另一个识别冲突或已 claim，安全跳过；
  - 无重复发送；
  - ledger 无双重写入。

### 6.3 云端真实并发冒烟

在满足所有上线前置条件后：

1. 两个不同 `msg_id` 的合成任务快速连续 push。
2. 全局并发组串行执行。
3. 预期：
   - 两个任务各发送一次；
   - ledger 各自 `sent`；
   - 无任务丢失；
   - 无重复发送。
4. 对已 `sent` 的 `msg_id` 生成 `attempt+1` 文件，预期被 ledger 跳过。
5. 手动 re-run 被 replay guard 拒绝。

### 6.4 R-CAS-01 关闭标准

- 本地 CAS 单元验证全绿；
- 云端 dry-run 并发验证全绿；
- 云端真实并发冒烟全绿；
- 接收端 `msg_id` 去重实测通过；
- Muse 独立复核通过；
- GPT 最终批准。

## 7. GitHub Secrets 安全配置步骤

本轮不配置任何 Secrets。以下为用户后续在 GitHub UI 中执行的安全配置步骤。

### 7.1 Secret 定义

| 名称 | 用途 |
|---|---|
| `GROK_WEBHOOK_URL` | Grok Webhook 端点 |
| `GROK_WEBHOOK_TOKEN` | Bearer 令牌 |

### 7.2 配置原则

1. 仅使用 **Repository secrets**，不使用 Organization secrets。
2. 不写入代码、日志、issue、PR、文档或报告中。
3. 不放入 workflow 文件明文。
4. 不使用第三方 Action。
5. Workflow 仅在发送步骤引用 `secrets.GROK_WEBHOOK_URL` / `secrets.GROK_WEBHOOK_TOKEN`。

### 7.3 分支保护

在 `dispatch/trigger` 上启用：

1. Restrict pushes：仅允许 `850089545-cmyk` 账号推送；
2. 禁止 force push；
3. 禁止分支删除；
4. 可选：启用 required status check，要求 `grok-dispatch` 通过；
5. main 分支保护保持不变。

### 7.4 权限演进

- 当前 workflow 保持 `contents: read`。
- 后续若实施 ledger 写入，需单独授权将权限提升为 `contents: write`。
- 若采用 `dispatch/state` 分支隔离，`contents: write` 仅用于该分支，不用于 `main` 或 `dispatch/trigger`。
- 若使用专用 token，而非默认 `GITHUB_TOKEN`，该 token 必须按最小权限生成，并由用户配置为 Secret。

### 7.5 轮换与撤销

- `GROK_WEBHOOK_TOKEN` 按 90 天轮换。
- 泄露立即撤销并重发。
- 撤销后暂停派单，待新 token 配置完成并复核后恢复。

## 8. 单次真实 Webhook 合成任务测试与验收标准

### 8.1 前置条件

1. R-CAS-01 已闭合。
2. Grok 接收端 `msg_id` 去重已实测通过。
3. Secrets 已由用户配置完成。
4. 分支保护已启用。
5. `dispatch/state/ledger.json` 已初始化。
6. 已有可审计 commit 将 `DRY_RUN` 改为 `false`，并新增对应 authority 白名单条目。
7. 该 commit 的 `ref_commit` 已固定。
8. 若 GPT 维持 HMAC/W3 密码学校验为上线前置条件，则该能力已实测通过。

### 8.2 合成任务样例

```json
{
  "msg_id": "grok-prod-smoke-0001",
  "task_id": "GPT-20261203-24-WB-18",
  "authority": "<由 GPT 后续授权钉定>",
  "created_at": "<UTC ISO-8601>",
  "attempt": 1,
  "target": "grok",
  "action": "task_dispatch",
  "payload": {
    "title": "Grok production dispatch smoke test",
    "summary": "Single synthetic payload; no real task content.",
    "ref_branch": "dispatch/trigger",
    "ref_commit": "<启用真实发送的 commit SHA>",
    "notes": "Production smoke test under explicit GPT authorization."
  }
}
```

- 文件路径：`dispatch/outbox/grok-prod-smoke-0001.json`
- 不复用 `w1c-test-0001.json`。
- 不包含任何敏感内容。

### 8.3 执行流程

1. push 一个 outbox 文件；
2. workflow 校验通过；
3. CAS claim 成功；
4. curl 发送一次；
5. ledger 迁移到 `sent`；
6. 不出现第二次发送；
7. 手动 re-run 被 replay guard 拒绝。

### 8.4 验收标准

| 检查项 | 通过标准 |
|---|---|
| 校验 | `SAFE_STATUS=VALIDATION_PASSED` |
| 发送 | `SEND_RESULT=HTTP_2XX` |
| 发送次数 | `SENT_COUNT=1` |
| ledger | 一个 `sent` 记录，无重复 |
| 接收端 | 仅观察到一次任务 |
| re-run | 被拒绝，`SKIPPED_REPLAY` |
| 日志 | 无凭据、无原始载荷、无原始文件路径 |
| main | 未修改 |
| 未知/失败 | 立即停止，不自动重试 |

### 8.5 回滚

若出现以下任一情况，立即回滚：

- 非 2xx；
- 未知结果；
- ledger 写入失败；
- 重复发送；
- 接收端无法确认唯一性；
- Secrets 泄露嫌疑；
- main 被意外修改。

回滚动作：

1. 将 `DRY_RUN` 恢复为 `true`；
2. 暂停 `dispatch/trigger` 上的后续 push；
3. 保留 ledger 与日志证据；
4. 交 Muse 独立复核；
5. 等待 GPT 裁决。

## 9. 上线前置条件总表

| 编号 | 前置条件 | 状态 |
|---|---|---|
| P1 | R-CAS-01 闭合 | 未闭合 |
| P2 | 接收端 `msg_id` 去重实测通过 | 未实测 |
| P3 | GitHub Secrets 用户配置完成 | 未配置 |
| P4 | `dispatch/state/ledger.json` 建立 | 未创建 |
| P5 | `DRY_RUN=false` 授权 commit | 未创建 |
| P6 | authority 白名单更新 | 未更新 |
| P7 | 分支保护启用 | 未启用 |
| P8 | 单次真实 Webhook 冒烟通过 | 未执行 |
| P9 | Muse 独立审核通过 | 待审 |
| P10 | GPT 最终批准 | 待批 |

## 10. 本轮边界确认

- 本轮**未修改任何代码**。
- 本轮**未创建 ledger**。
- 本轮**未配置 Secrets**。
- 本轮**未调用 Webhook**。
- 本轮**未修改 main**。
- 本轮**未触发工作流**。
- 本轮**未新增 outbox 文件**。
- 本轮**未创建或修改任何分支**。

## 11. 交付物

- 本设计文档：`docs/gpt-20261203-24-WB-18/DESIGN_GROK_FORMAL_DISPATCH.md`
- 交付范围：仅本地文档，不推送远端、不修改仓库。

## 12. 后续审阅建议

请 Muse 重点复核：

1. ledger 状态机是否满足原子防重；
2. `dispatch/state` 分支隔离是否足够降低误写风险；
3. 全局并发组是否会造成任务丢失或长期排队；
4. 未知结果是否严格遵循“不自动重试、不自动递增 attempt”；
5. R-CAS-01 验证方案是否足以证明并发安全；
6. Secrets 配置与分支保护是否最小权限；
7. 单次真实 Webhook 冒烟验收标准是否可判定；
8. 本方案是否正确保留 R-CAS-01 与上线阻断项，未宣称可靠性已解决。

**等待 Muse 独立审核与 GPT 最终批准。**
