# dispatch/ — Grok 派单隔离通道（W1-A，GPT-20261203-24-WB-03；修订：GPT-20261203-24-WB-05 F1–F6、GPT-20261203-24-WB-11 队列与日志安全、GPT-20261203-24-WB-13 WB-12 FAIL 整改）

> 状态：**dry-run 隔离验证环境**。本分支不是生产通道；正式上线仍被 **R-CAS-01 阻断**；F3（并发跨提交实测）、F4（合成文件实推）、WB-11 队列可靠性（连续三次以上实跑）在 W1-C 验证前**保持未闭合**。WB-13 仅恢复工作树 checkout、文件名/msg_id 一致性校验，并补齐本地端到端回归；**不宣称并发、防重或任务可靠性已经解决**。

## 1. 本分支定位

- 基点：main `24b59e4c`，独立分支 `dispatch/trigger`，**不改 main、不合并 PR**。
- 触发：仅当 `dispatch/outbox/*.json` 有 push 时触发 `.github/workflows/grok-dispatch.yml`。
- **当前工作流处于 dry-run 模式**（`DRY_RUN: 'true'` 硬编码）：只做载荷校验，**不发出任何指向外部端点（Grok Webhook）的请求**。dry-run 下唯一网络活动是步骤 1 对 GitHub 仓库的只读 `git fetch` 与 `git checkout --detach`（GitHub 平台读取，不含 Grok 凭据）——**GitHub 侧读取与外部 Webhook 请求是两类不同网络活动**（F5 订正）。发送步骤被 `if: env.DRY_RUN == 'false'` 门禁，启用需要可审计的 commit 变更 + 新的 GPT 授权。
- 初始化提交**不含任何 outbox 载荷文件**（避免触发真实派单）。
- **WB-13 恢复**：fetch 之后执行 `git checkout -q --detach "${HEAD_SHA}"`，使载荷文件与可选 `dispatch/ledger.json` 从真实工作树读取；`GIT_REMOTE_URL` 仅作为纯 env 测试接缝（GitHub Actions 中由 `github.repository` 派生），不改变线上远端。`DRY_RUN` 与日志安全修复保持不变。
- **WB-13 选择路径订正**：`BEFORE_SHA` 为零（分支创建）时，`git ls-tree` 不展开 `'dispatch/outbox/*.json'` 路径通配；改为列出 `dispatch/outbox` 目录后用 `sed` 过滤直接子级 `.json`，与推送触发路径 `dispatch/outbox/*.json` 对齐。该订正由本地零基线端到端场景发现并回归覆盖。
- 并发控制（WB-11 订正）：**并发组按 `github.run_id` 唯一化**（`grok-dispatch-${{ github.run_id }}`），不再使用固定组——固定组下等待中的任务可能被后续入队运行替换。`cancel-in-progress: false` 保留每一次运行；每个运行只处理**自身 push 范围**（`github.event.before..github.sha`）内的 outbox 文件（多 commit 推送不漏），并通过 ledger / replay guard 防重复。

## 2. 载荷 schema v1（严格校验）

文件名必须是 `<msg_id>.json`（与 `msg_id` 字段一致）。**WB-13 已恢复该一致性校验**：文件名与 `msg_id` 不符时失败关闭，日志仅记录 `E_MSG_ID_FILENAME_MISMATCH`，不输出原始文件名。顶层键**恰好**为：

| 字段 | 约束 |
|---|---|
| `msg_id` | `^[A-Za-z0-9][A-Za-z0-9._-]{7,63}$`，全局唯一幂等键 |
| `task_id` | `^GPT-\d{8}-[A-Z0-9]+(-[A-Z0-9]+)*-\d{2,4}$` |
| `authority` | 字符串，1–64 字符，**且必须命中工作流内钉定的可信授权清单**（见下），自声明无效 |
| `created_at` | ISO-8601 UTC：`YYYY-MM-DDTHH:MM:SSZ` |
| `attempt` | 整数 1–99 |
| `target` | 固定字面量 `"grok"` |
| `action` | 固定字面量 `"task_dispatch"` |
| `payload` | 对象，键 ∈ {`title`,`summary`,`ref_branch`,`ref_commit`,`notes`}，值均为字符串 ≤2000 字符；**必含 `ref_branch`**（安全分支名 `^[A-Za-z0-9._/-]{1,120}$`，禁止 `..`）**与 `ref_commit`**（40 位小写 SHA-1）（F1） |

文件 ≤65536 字节；多余/缺失键即校验失败退出 1。**载荷内容只作为数据被校验，绝不执行**。

### 发送端去重台账（WB-11）

- 可选仓库内文件 `dispatch/ledger.json`，格式 `{"processed_msg_digests": ["<16–64 位小写 hex>", ...]}`；条目为 `msg_id` 的 SHA-256 摘要前缀（16 位），由 GPT 侧维护（本轮不创建该文件）。
- 命中台账的 `msg_id` 在被选中阶段即跳过（`SKIPPED_COUNT`），不进入待发清单；台账格式非法则失败关闭（`E_LEDGER_FORMAT`）。
- 台账缺失视为空集；真实发送启用前必须建立并维护台账（且 Grok 端 `msg_id` 去重须经实测验证）。

### 可信授权来源（F2）

- **`authority` 字段的自声明不构成有效授权**。工作流内置钉定清单 `TRUSTED_AUTHORITIES`（当前仅含 `GPT-20261203-24-WB-05`）；载荷 `authority` 必须精确命中清单内条目，否则校验失败退出 1。
- 清单只能通过**可审计的 commit 变更**追加，每一条新增须对应其自身的 GPT 授权编号。
- 密码学校验（HMAC/Ed25519 签名）**在 W3 阶段实施，且是启用真实发送的先决条件**；在此之前清单机制是唯一的授权校验层。

## 3. 鉴权（W1-A 口径）

- 首轮采用 Grok 已实测验证的 `Authorization: Bearer <GROK_WEBHOOK_TOKEN>`。
- HMAC 兼容性尚未验证，**暂不实施**（24-WB-03 第 4 条）。

## 4. Secrets（用户经手，WB 不接触明文）

| 名称 | 用途 |
|---|---|
| `GROK_WEBHOOK_URL` | Grok Webhook 端点 |
| `GROK_WEBHOOK_TOKEN` | Bearer 令牌 |

由 GPT 带外交付用户，**用户本人在 GitHub UI 录入**；不得出现在代码、日志或公开报告中。工作流日志白名单纪律：仅输出 `msg_id`/`task_id`/`attempt`/`created_at`/HTTP 状态码，不输出载荷值。

### 日志安全（WB-11，满足 Muse 第六项验收条件）

- **禁止输出**：实际载荷值、文件路径、凭据明文、未经校验的用户输入、curl 原始错误文本、原始 HTTP 状态码。
- **仅允许输出**：预定义安全状态（`VALIDATION_PASSED` / `VALIDATION_FAILED` / `NO_TASKS` / `SKIPPED_REPLAY` / `NO_EXTERNAL_EGRESS` / `HTTP_2XX` / `HTTP_NON_2XX` / `RESULT_UNKNOWN` / `STOPPED_NO_RETRY`）、预定义原因码（`E_KEY_SET` / `E_AUTHORITY_UNTRUSTED` / `E_REF_BRANCH_FORMAT` / `E_MSG_ID_FILENAME_MISMATCH` 等）、计数（`TASK_COUNT` / `SKIPPED_COUNT` / `READY_COUNT` / `SENT_COUNT`）以及 `msg_id` 的 SHA-256 前 16 位摘要（单向派生，非原始值）。
- 校验器与 shell 步骤均按此纪律输出；job summary 亦仅含上述字段。

## 5. 防重复与失败处理

四层防重设计：

1. **发送端**：outbox 内同 `msg_id` 文件不重复存在（GPT 生成侧纪律）；仅处理**本 push 范围新增/修改**的文件；`dispatch/ledger.json` 命中摘要即跳过；
2. **调度层**：一次性派单，无 cron 自动重发；**每个 run 独立并发组**（不被后续运行替换）；`github.run_attempt > 1` 由 replay guard 直接跳过（禁止手动重跑造成重复）；
3. **执行层**：`attempt` 递增 + 同 `msg_id` 复用（重发 = GPT 指令生成新文件，`attempt+1`）；
4. **接收端（设计权威层）**：Grok 端按 `msg_id` 注册表去重 —— **设计要求，尚未经实测验证**；验证通过前不得启用真实发送（不得宣称 Grok 端防重已验证）。

**明示限制（24-WB-03 第 8 条）**：`sent` 记录（后续版本写入 `dispatch/sent/`）是 best-effort，**不能单独作为绝对防重保证** —— 请求可能成功而记录写入失败。因此接收端 `msg_id` 去重为强制要求，缺它不得启用真实发送。

**失败策略（F3 订正：三种结局）**：无自动重试（`curl --retry 0`，单次 attempt）。发送请求结局分三类：

| 结局 | 判定 | 处置 |
|---|---|---|
| **确定已送达** | curl 退出 0 且 HTTP 2xx | 记录后继续 |
| **确定失败** | curl 退出 0 且非 2xx | 立即退出 1，停止，不重试 |
| **结局未知** | curl 自身失败（超时 28s、网络错误、DNS 失败） | **对该 `msg_id` 永久停止**：不重试、不自动递增 `attempt`；唯一解决途径 = 接收端 `msg_id` 注册表查询 + GPT 显式裁决 |

重发必须由 GPT 显式授权并生成 `attempt+1` 新文件。

## 6. R-CAS-01 与未闭合项

- **R-CAS-01（正式上线阻断项，维持）**：真实派单上线前必须先闭合 R-CAS-01（并发写入原子性）验收。本分支全部验证均为隔离验证，不构成上线依据。
- **F3 未闭合**：并发跨提交串行与「结局未知」停止机制已实现，但须待 W1-C 真实跨提交运行验证后方可闭合。
- **F4 未闭合**：合成测试文件已本地备妥（未推送、未触发），须待 W1-C 授权推送并实跑验证后方可闭合。

- **WB-11 未闭合**：队列可靠性（唯一并发组 + push 范围选取 + ledger + replay guard）已实现，但须按 §9 连续三次以上实跑验证后方可闭合。
- **WB-13 本地回归已完成**：从空工作目录模拟 fetch → checkout → push 范围选取 → 载荷校验 → 摘要输出，覆盖单文件、多文件、台账去重、文件名不一致、授权/引用字段负例、日志安全与 `DRY_RUN=true` 静态契约；证据仅本地，**未推送合成 outbox、未触发云端工作流**。该项不替代 §9 云端三次以上实跑。

## 7. 边界

- 不使用第三方 Action（含 `actions/checkout`，用原生 git fetch）；
- 最小权限 `permissions: contents: read`；
- 不执行载荷中的任何命令；不触发云端验证；不改 main；不部署 Worker；零费用。

## 8. 仓库设置方案（F6，仅提案，暂不修改任何仓库设置）

**分支保护（`dispatch/trigger`）建议**：

1. Restrict pushes：仅允许 `850089545-cmyk` 账号推送（阻止其他协作者/未知写入源）；
2. 后续（W1-C 后）启用 required status checks：要求 `grok-dispatch` 校验作业通过才可合入/推进；
3. 禁止 force push 与删除（防历史篡改，保 CAS 证据链）；
4. main 分支维持现有保护不变。

**Secrets 访问限制建议**：

1. 两个 Secrets 仅存于**本仓库级别**（Repository secrets），不使用 Organization 级别（缩小泄露半径）；
2. 不引入 Environment 级 Secrets（避免扩大配置面）；如未来需要审批门禁，改用 Environment protection rules 并在新授权下实施；
3. `GROK_WEBHOOK_TOKEN` 按 90 天轮换；泄露即按既定撤销流程作废重发；
4. Actions 默认 `GITHUB_TOKEN` 保持 `contents: read` 最小权限（工作流已声明）；
5. 仓库公开 ⇒ Actions 日志公开：维持日志白名单纪律（不输出载荷值与凭据），Secrets 由 GitHub 自动掩蔽。

以上均为提案；**任何实际修改仓库设置的操作须待 GPT 单独授权**（分支保护建议由用户本人在 GitHub UI 实施）。

## 9. 连续三次以上派单验证方案（WB-11，待 W1-C 授权后执行）

**目的**：证明不存在「等待任务被后续运行替换 / 静默丢失 / 重复执行」。

1. 在 GPT 明确授权下，向 `dispatch/trigger` **分三次独立 push**（每次一个 commit）：`w1c-seq-0001.json`、`w1c-seq-0002.json`、`w1c-seq-0003.json`（各自 `msg_id` 合规、`attempt=1`、白名单 authority）；
2. 每次 push 后只读核查 Actions：应产生 **3 个独立 run**（各自 `run_id` 不同、并发组不同、无 `cancelled`、无 `superseded`），总运行数 +3；
3. 每个 run 的 job summary：`TASK_COUNT=1`、`READY_COUNT=1`、`SKIPPED_COUNT=0`、`SAFE_STATUS=VALIDATION_PASSED`、`MSG_DIGEST_PREFIXES` 三者互不相同（仅摘要，无原始值）；
4. 追加一次**双文件 commit**（`w1c-seq-0004/0005.json`）验证多 commit 推送范围内文件不漏：`TASK_COUNT=2`、`READY_COUNT=2`，单次运行覆盖两个文件；
5. 对某次 run 执行手动 re-run：replay guard 应输出 `SAFE_STATUS=SKIPPED_REPLAY`、`READY_COUNT=0`，证明不重复执行；
6. 将已处理摘要写入 `dispatch/ledger.json` 后再推送同 `msg_id`（`attempt+1` 新文件）：`SKIPPED_COUNT=1`、`READY_COUNT=0`，证明台账去重生效；
7. 全程无载荷值/路径/凭据出现在日志与 job summary；main 未变；`DRY_RUN=true`。

闭合标准：1–7 全部实测通过，且 R-CAS-01 另行闭合后方可申请正式上线。

## 10. WB-13 统一设计方案（仅设计，本轮不实施）

本轮只恢复已被证明必要且低风险的两项行为（工作树 checkout、文件名/msg_id 一致性），并补本地端到端回归。下列四项属于**统一设计方向**，尚未实施；本轮不新增队列服务、不引入第三方 Action、不扩大 Actions 权限、不把 `DRY_RUN` 改为 false，也不宣称这些问题已经解决。

### 10.1 不变目标与不变量

1. 对同一 `msg_id`，外部 Webhook 的**可观察发送次数最多一次**（确定 2xx 计为已送达；非 2xx 与结果未知均不得自动重试）。
2. 任务状态由**可审计的仓库提交**承载；任何运行崩溃、超时或手动重跑都不能造成静默丢失或重复发送。
3. 发送的**权威去重方是接收端 `msg_id` 注册表**；发送端台账只是快速过滤层，不能单独作为绝对保证。
4. `DRY_RUN=true` 期间不存在外部 egress；任何真实发送启用都需新的 GPT 授权、R-CAS-01 闭合、接收端去重实测通过和用户配置 Secrets。

### 10.2 当前已存在但尚未云端闭环的机制

| 关注点 | 当前机制（a8ae6ede 起，WB-13 保持） | 状态 |
|---|---|---|
| 并发串行化 | `concurrency.group = grok-dispatch-${{ github.run_id }}`，`cancel-in-progress:false`；每个 run 仅处理自身 push 范围 | **不串行，仅避免相互取消**；跨提交串行仍待 W1-C 实测 |
| 任务持久化 | outbox JSON 提交在 git 中，是持久任务意图；可选 `dispatch/ledger.json` 记录已处理摘要 | 仅“意图持久”，无运行态状态机 |
| 原子防重 | push 范围选取 + ledger 摘要跳过 + `run_attempt>1` replay guard + 单次 curl | 发送台账写入尚未原子化，接收端去重未实测 |
| 未知结果停止 | curl 非 0/空码 → `RESULT_UNKNOWN` + `STOPPED_NO_RETRY` + `exit 1` | 当前 run 内停止；未知状态未持久化 |

### 10.3 目标架构（分阶段）

**阶段 A — 可控串行（不加外部队列）**
- 在 W1-C 三次以上实跑中先验证当前 per-run 模型：记录每个 run 的 `run_id`、push 范围、选中文件数、摘要、结论；确认无覆盖、无丢失、无重复。
- 若需要跨提交串行，候选方案是固定并发组 + `cancel-in-progress:false` + 显式超时/排队监控；该方案必须重新评估“等待任务被替换/长期排队”风险，并以云端证据决定，**本轮不改**。
- 禁止以并发组替代幂等键；任何调度层变化都必须仍通过 push 范围与 ledger 双检查。

**阶段 B — 任务状态持久化**
- `dispatch/outbox/<msg_id>.json` 保持不可变任务意图（提交后不改写）。
- 新增（未来授权后）`dispatch/ledger.json` 状态机：`pending` → `sending` → `sent` / `failed` / `unknown`；键为 `msg_id` 的 SHA-256 摘要，值含 `attempt`、状态、时间、`run_id`、原因码。
- 每次状态迁移使用 CAS：读取 ledger blob SHA → 校验 → 单次提交；冲突即停止，不重试覆盖。Actions 权限需从 `contents:read` 单独评估并授权，当前不申请。
- `dispatch/sent/` 仅作证据归档，不作为权威状态；避免“请求已成功但证据写入失败”造成误判。

**阶段 C — 原子防重**
- 发送前原子写入 `sending`（CAS 成功才进入 curl）；命中 `sent`/`sending`/`unknown` 即跳过或停止，等待 GPT 裁决。
- 接收端必须按 `msg_id` 注册表去重并返回可判定结果；该能力实测通过前不得启用真实发送。
- 手动 re-run 仍由 replay guard 拒绝；`attempt+1` 只能由 GPT 显式生成新文件，不得由工作流自动递增。

**阶段 D — 未知结果停止**
- 当前代码已做到“不重试、不自动递增、run 内立即停止”。
- 目标补充：把 `unknown` 状态原子写入 ledger，并停止同 `msg_id` 的所有后续自动处理；恢复路径固定为“接收端注册表查询 → GPT 显式裁决 → 新 attempt 文件”，不接受单纯超时后重发。

### 10.4 本轮不得宣称的结论

- 未做云端三次以上连续派单，**并发串行化未验收**。
- 未实施 ledger 状态机/CAS 写入，**任务持久化与原子防重未实现**。
- 发送步骤仍被 `DRY_RUN=true` 禁用，**未知结果的真实网络行为未实测**。
- 所有正式上线阻断项（含 R-CAS-01）继续保留。

### 10.5 验证与解除条件

1. 本地：WB-13 端到端回归（空目录 → fetch → checkout → 选取 → 校验 → 摘要）已执行，证据见交付报告；该证据只证明本地脚本路径与静态契约。
2. 云端：W1-C 授权后按 §9 完成三次以上独立 push、双文件范围、手动 re-run、ledger 命中负例；全部通过才可闭合 WB-11。
3. 真实发送：需 R-CAS-01 闭合 + 接收端去重实测 + 用户配置 Secrets + 新的 GPT 授权 + 权限/Secrets 方案落实；缺一不可。
