# Grok 正式自动派单安全实施方案 V2（GPT-20261203-24-WB-20，设计修订稿）

> 本稿根据 Muse MUSE-12/13 审核结论对 WB-18 v1.0 设计退回修订而成。
> 目标文件：`docs/gpt-20261203-24-WB-20/DESIGN_GROK_FORMAL_DISPATCH_V2.md`
> 目标分支：`design/cloud-hub-grok`（仅文档归档，不改运行代码、main、Secrets、工作流配置，不触发 Webhook）。
> R-CAS-01 继续保持**未关闭**。本轮**仅设计修订及文档归档**。

---

## 0. 修订结论摘要（供 Muse / GPT 快速定位）

| 编号 | Muse 结论 | V2 处置 | 对应章节 |
|---|---|---|---|
| B-1 | 任务丢失：仅依赖 push 范围，等待运行被替换后任务不可发现 | 以持久化队列 + **全量未完成任务扫描**为权威发现机制，push 仅作加速提示 | §2、§3 |
| B-2 | 执行状态：HTTP 2xx 被当作任务完成 | 拆分五态；**HTTP 2xx 仅代表请求已接收，不代表执行完成**；以 Grok 回传报告作为结果证据 | §4 |
| B-3 | 异常恢复：缺 sending 超时、巡检、人工裁决；未知结果风险 | 增加 sending 超时上限、定时巡检、明确人工裁决通道；**未知结果绝不自动重发** | §5 |
| B-4 | 权限隔离：误把 `contents: write` 当成分支级权限 | 明确其为**仓库级**权限；设计最小权限矩阵、分支保护、隔离方案；评估独立私有状态仓库可行性 | §6 |

保留项（v1 已通过部分）见 §8；R-CAS-01 关闭标准见 §7，状态仍为**未关闭**。

---

## 1. 范围、定位与基线

### 1.1 本轮边界（硬约束）

- **仅设计修订 + 文档归档**，不修改任何运行代码、不修改 main、不配置 Secrets、不修改工作流配置、不触发 Webhook、不创建 ledger、不新增 outbox 文件。
- 目标：产出一份可被 Muse 独立复审、GPT 最终裁决的 V2 设计文档，仅写入 `design/cloud-hub-grok` 分支的指定路径。
- 目标仍是 GitHub 云端方案，**不新增服务器、不新增外部付费服务**。§6.4 评估的独立私有状态仓库是 GitHub 原生能力，不额外付费。

### 1.2 只读核验基线

| 项目 | 状态（本轮核验） |
|---|---|
| 归档分支 | `design/cloud-hub-grok` |
| 分支 HEAD | `97596f4ba1b96651db64ebcb6d0d89d995e6110e`（WB-19 上传 WB-18 v1 设计） |
| 目标文件 | `docs/gpt-20261203-24-WB-20/DESIGN_GROK_FORMAL_DISPATCH_V2.md`（上传前不存在） |
| 运行分支 | `dispatch/trigger`，HEAD `10e638638ca0c60ba80480b90b3839fbb19cc3d9` |
| 运行工作流 | `DRY_RUN: 'true'`，`permissions: contents: read`（v1 状态，本轮不改） |
| main | `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`（未变，本轮不改） |
| R-CAS-01 | **未关闭**（上线阻断项，继续保留） |

### 1.3 关键术语（全文统一）

- **任务（task）**：`dispatch/outbox/<msg_id>.json` 声明的一次派单意图，`<msg_id>.json` 文件名与 `msg_id` 字段必须一致。
- **队列（queue）**：持久化的、权威的“待处理任务集合”，由 outbox 文件集合 + ledger 状态共同定义。**不是**内存中或某次 run 内的临时列表。
- **ledger**：持久化任务状态台账（单一状态来源），记录每个 `msg_id` 的当前状态、迁移历史、证据引用。
- **请求（request）**：向 Grok Webhook 发出的一次 HTTP POST。
- **回传报告（result report）**：Grok 侧对某 `msg_id` 执行结果的**独立反馈**，是判定执行结果的权威证据（详见 §4.3）。

---

## 2. B-1：任务丢失 —— 持久化队列 + 全量未完成任务扫描

### 2.1 问题根因（v1 缺陷）

v1 §4.2 以 `github.event.before..github.sha` 的 push 范围作为任务发现的**主要/唯一**入口。存在三类丢失：

1. **运行被替换/取消**：并发或手动 cancel 导致某次 run 未处理完其 push 范围内的任务，后续没有 run 覆盖该范围，任务永久沉没。
2. **事件未送达**：GitHub Actions push 事件偶发延迟或丢弃（项目历史已观察到 schedule run 长期为 0 的现象），依赖事件即依赖不保证送达的通道。
3. **失败 run 的范围孤岛**：某次 run 在校验/发送中途失败，其范围内其余任务无后续扫描者。

### 2.2 V2 权威原则

> **push 事件只是“加速提示”，不是“发现依据”。任务的权威发现机制是：对工作树中全部 outbox 文件做全量扫描，并与 ledger 状态比对，筛选出所有“未达终态”的任务。**

任何一次派单 run（无论由 push、schedule 还是人工 `workflow_dispatch` 触发）在启动时都执行同一套全量扫描算法。因此即便等待中的 run 被替换，只要还有任意一次后续 run（定时巡检保证其存在，见 §5.2），沉没任务一定会被重新发现。

### 2.3 持久化队列定义

队列不是新建的独立服务，而是由两类已持久化对象共同定义的**逻辑队列**：

- **意图集合**：工作树中 `dispatch/outbox/*.json` 的全部文件（文件名 == `msg_id.json` 且通过 §2.5 校验）。这是“应该被处理的任务全集”。
- **状态集合**：`dispatch/state/ledger.json` 中的 `entries`。这是“已经处理到什么程度”。

全量扫描算法（伪代码，纯函数化，可本地单测）：

```
FULL_SCAN(outbox_files, ledger):
    tasks = []
    for f in outbox_files:
        if not validate(f):              # schema/authority/ref 校验失败
            emit SAFE_STATUS=VALIDATION_FAILED, reason_code
            continue                     # 不进入队列，但留痕
        mid = f.msg_id
        rec = ledger.entries.get(digest(mid))
        if rec is None:
            tasks.append({mid, state: "PENDING"})          # 未入账=待处理
        elif rec.state in TERMINAL_STATES:                  # sent/failed/cancelled
            continue                                       # 终态，跳过
        elif rec.state in NONTERMINAL_STATES:               # claiming/sending/unknown/needs_gpt_decision
            tasks.append({mid, state: rec.state})          # 未达终态=需重新发现
    return tasks
```

不变量（invariants）：

- **I-B1-1**：`validate` 失败的文件不进入队列，但必须产生一条安全原因码留痕，不允许静默忽略。
- **I-B1-2**：终态任务（`sent` / `failed` / `cancelled`）在全量扫描中恒被跳过，杜绝重复。
- **I-B1-3**：所有非终态任务（含 `sending`、`unknown`、`needs_gpt_decision`）在每次扫描中都重新出现，直到迁移到终态或被人工裁决。
- **I-B1-4**：全量扫描结果与触发来源无关；push / schedule / 人工触发得到相同集合（push 范围仅用于**优先排序/加速**，不改变集合内容）。

### 2.4 push 范围的降级定位

- `github.event.before..github.sha` **仅用于**在已计算出的全量待处理集合中标记“本次新增/变更优先处理”，缩短端到端延迟。
- 即便 push 范围为空或错误，全量扫描仍独立产出完整待处理集合。
- 分支创建（`before == 0`）时不再依赖 ls-tree 路径展开技巧作为唯一入口，统一走全量扫描。

### 2.5 发现与校验顺序

1. 读取工作树全部 outbox 文件（依赖 §2.6 的 checkout 恢复）。
2. 逐个校验 schema（`TOP_KEYS` / `PAYLOAD_KEYS` 精确集合）、authority 白名单、`ref_branch`/`ref_commit` 必填、文件名 == `msg_id.json`。
3. 通过校验者进入全量扫描比对，产出待处理集合。
4. 待处理集合按 `created_at` 或 push 提示优先排序，逐项进入 §4 状态机。

### 2.6 与 WB-13 修复的衔接

WB-13 已恢复 fetch 后的 `git checkout --detach "${HEAD_SHA}"`，使载荷与 ledger 从真实工作树读取——这是全量扫描得以实现的前提。V2 保留该修复，不改其实现。

---

## 3. B-1（续）：全量扫描的触发与收敛

### 3.1 触发源矩阵

| 触发源 | 作用 | 是否权威发现依据 |
|---|---|---|
| push 到 `dispatch/trigger` 的 outbox 变更 | 加速：尽快处理新任务 | 否（仅提示） |
| 定时 `schedule`（巡检） | 保证“始终有后续 run”，发现沉没任务 | 是（与全量扫描共同构成权威） |
| 人工 `workflow_dispatch` | 兜底：GPT/Muse 主动发起全量扫描 | 是 |

### 3.2 收敛性证明（为何不会重复、不会遗漏）

- **不重复**：终态任务被 I-B1-2 恒跳过；重复扫描只会对非终态任务重新走 CAS claim，而 CAS（§4.5）保证同一 `msg_id` 至多一个 `sending`。
- **不遗漏**：任一任务从入队到终态之间，其状态恒为非终态（I-B1-3），任何一次全量扫描都会重新发现它；定时巡检（§5.2）保证扫描必然周期性发生。
- **终止性**：每个任务最终只能落在 `sent` / `failed` / `unknown` / `needs_gpt_decision` 之一；后两者进入人工裁决，不构成“自动循环”。

### 3.3 明确不采用的设计

- 不以“内存/单次 run 内列表”作为队列。
- 不依赖 push 事件送达作为任务存在的证明。
- 不在 run 崩溃时尝试“从上一次范围断点续传”（改用全量扫描重新发现，更健壮）。

---

## 4. B-2：执行状态 —— 五态模型与结果证据

### 4.1 问题根因（v1 缺陷）

v1 §3.4 / §5.2 将 `HTTP 2xx` 直接映射为 `sent`（任务完成）。这是错误的：**HTTP 2xx 只证明“请求已被 Webhook 端点接收”，不证明 Grok 已成功执行任务**（可能接收后执行失败、超时、排队未处理、处理异常）。缺少独立的结果证据与状态细分。

### 4.2 V2 五态模型（请求态与执行态分离）

状态字段分为两组：**请求层状态**（HTTP 是否送达）与**执行层状态**（Grok 是否完成）。对外统一暴露为下列五态（外加两个管理态）：

| 状态 | 归属 | 含义 | 判定依据 | 是否终态 |
|---|---|---|---|---|
| `REQUEST_ACCEPTED` | 请求层 | Webhook 已接收请求（HTTP 2xx） | HTTP 2xx 响应 | 否 |
| `EXECUTING` | 执行层 | Grok 已确认接收任务、正在执行 | Grok 回传报告 `status=executing` | 否 |
| `EXECUTED_SUCCESS` | 执行层 | 任务执行成功 | Grok 回传报告 `status=success` | 是 |
| `EXECUTED_FAILED` | 执行层 | 任务执行失败（Grok 明确回报） | Grok 回传报告 `status=failed` | 是 |
| `RESULT_UNKNOWN` | 执行层 | 无法判定执行结果 | 超时 / 无回传 / 网络异常 / 回传不可信 | 否（转人工） |
| `needs_gpt_decision` | 管理态 | 需人工裁决 | 巡检/人工标记 | 否（转人工） |
| `cancelled` | 管理态 | GPT 显式取消 | 人工裁决 | 是 |

**核心规则 R-B2-1**：`HTTP 2xx` **只**将状态推进到 `REQUEST_ACCEPTED`，**绝不**直接写入 `EXECUTED_SUCCESS`。任务是否完成，只能由 Grok 回传报告决定。

### 4.3 结果证据：Grok 回传报告

- **权威来源**：任务执行结果以 Grok 侧**独立回传**的报告为证据，而非发送方对自身 HTTP 行为的推断。
- 回传通道（需 GPT/Grok 侧确认其一，V2 不擅自假定）：
  1. Grok 主动调用我方约定的状态回调端点（写入 `dispatch/state/results/<msg_id>.json` 或等价机制）；或
  2. 我方定期**只读查询** Grok 提供的任务状态 API（`GET /tasks/<msg_id>`），拉取结果落账；或
  3. 若 Grok 无 API，则定义带签名的回执文件约定，由 Grok 侧写入隔离路径。
- 回传报告最小字段：`msg_id`、`status ∈ {executing, success, failed}`、`task_ref`（对应 task_id/ref_commit）、`completed_at`、`evidence`（可选执行摘要/签名）。
- **可信性要求**：回传报告必须能校验来源（HMAC 签名或独立只读通道），且 `msg_id` 与 ledger 记录一致；不可信回传一律归为 `RESULT_UNKNOWN`，不得据此判定成功。

### 4.4 状态迁移表

| 当前状态 | 触发事件 | 迁移到 | 证据写入 |
|---|---|---|---|
| `PENDING` | CAS claim 成功 | `SENDING` | claim 记录（run_id, time） |
| `SENDING` | HTTP 2xx | `REQUEST_ACCEPTED` | 请求层接收凭据（不含原始响应体） |
| `SENDING` | HTTP 4xx/5xx/超时/网络错 | `RESULT_UNKNOWN` | 原因码，停止，不重试 |
| `REQUEST_ACCEPTED` | 回传 `executing` | `EXECUTING` | 回传报告引用 |
| `REQUEST_ACCEPTED` | 回传 `success` | `EXECUTED_SUCCESS` | 回传报告引用 |
| `REQUEST_ACCEPTED` | 回传 `failed` | `EXECUTED_FAILED` | 回传报告引用 |
| `EXECUTING` | 回传 `success` | `EXECUTED_SUCCESS` | 回传报告引用 |
| `EXECUTING` | 回传 `failed` | `EXECUTED_FAILED` | 回传报告引用 |
| `REQUEST_ACCEPTED`/`EXECUTING` | 超 §5.1 时限未获回传 | `RESULT_UNKNOWN` | 超时原因码 |
| `RESULT_UNKNOWN` | 巡检超时 | `needs_gpt_decision` | 告警标记 |
| 任一非终态 | GPT 显式取消 | `cancelled` | 裁决记录 |

注：`SENDING` / `PENDING` 为 ledger 内部执行态，对外汇总时归入“非终态”。五态是对外结果视图，内部状态机更细。

### 4.5 CAS 落账（保留 v1 机制，扩展字段）

- 每次状态迁移仍以 GitHub contents API 单次 PUT + blob SHA 做 CAS；冲突不覆盖、不重试。
- ledger entry 扩展字段：`request_state`（请求层）、`execution_state`（执行层）、`result_evidence`（回传报告引用/摘要）、`timeout_at`（§5.1 写入的绝对超时时刻）。
- 日志安全保持不变：仅输出预定义状态码/原因码/计数与 `msg_id` 的 SHA-256 前 16 位摘要。

---

## 5. B-3：异常恢复 —— 超时、巡检、人工裁决

### 5.1 sending 状态超时上限

- **请求超时**：`curl --max-time 30 --connect-timeout 5 --retry 0`（沿用 v1）。
- **状态机超时上限**（写入 ledger 的绝对时刻 `timeout_at`，均为可配置常量，需在实施授权时钉定具体值）：

| 状态 | 超时上限（建议） | 超时后动作 |
|---|---|---|
| `SENDING` | 2 分钟 | 迁移 `RESULT_UNKNOWN`，停止 |
| `REQUEST_ACCEPTED` | 30 分钟 | 迁移 `RESULT_UNKNOWN`，停止 |
| `EXECUTING` | 4 小时 | 迁移 `RESULT_UNKNOWN`，停止 |
| `RESULT_UNKNOWN` | 24 小时 | 迁移 `needs_gpt_decision`，告警 |

- 超时只触发**状态迁移 + 停止**，**绝不触发重新发送**。

### 5.2 定期巡检

- 新增只读巡检 workflow（设计项，实施需单独授权）：
  - 触发：`schedule`（如每 15 分钟）+ 人工 `workflow_dispatch`。
  - 动作：执行 §2.3 全量扫描 → 对所有非终态任务检查 `timeout_at` 与回传报告 → 按 §4.4 迁移超时状态 → 产出安全审计告警（计数 + 摘要，无原始值）。
  - 权限：`contents: read`（读扫描）；若需写回超时迁移，则按 §6 的隔离方案单独授权最小写权限。
- 巡检是 §3.2 收敛性证明中“保证后续 run 必然存在”的关键，也是发现沉没任务的主通道。

### 5.3 异常恢复机制

恢复分三类，均**不自动重发**：

1. **请求层可判定失败**（4xx/5xx/明确网络错）：落 `RESULT_UNKNOWN` 或按约定落 `EXECUTED_FAILED`（若错误码语义明确表示业务失败），停止。
2. **结果未知**（超时/无回传/回传不可信）：落 `RESULT_UNKNOWN` → 巡检超时后 `needs_gpt_decision`，等待人工。
3. **ledger 写入失败但请求可能已送达**：落 `needs_gpt_decision`（本地记录失败事实），**不得**因“不确定是否已发送”而重试。

### 5.4 人工裁决通道

- 唯一恢复路径固定为：**巡检/审计发现（needs_gpt_decision）→ GPT 裁决 → 授权新 attempt 文件或显式取消**。
- 裁决选项：
  - 查证 Grok 侧实际执行结果并补录可信回传报告 → 迁移到对应终态；
  - 判定未送达 → GPT 授权 `attempt+1` 的新可审计 commit（沿用 v1 §3.1 覆盖路径规则）；
  - 判定已送达但无回执 → 人工确认后落 `EXECUTED_SUCCESS` 并附裁决记录；
  - 取消任务 → `cancelled`。
- 任何裁决都必须产生可审计记录（谁、何时、依据），且不修改历史 ledger 条目（只追加迁移历史）。
- **硬规则 R-B3-1**：`RESULT_UNKNOWN` 与 `needs_gpt_decision` 状态下，任何自动化逻辑都不得发起新的 Webhook 请求。

---

## 6. B-4：权限隔离 —— 纠正仓库级权限认知与最小权限设计

### 6.1 问题根因（v1 缺陷）与事实纠正

v1 §3.5 / §7.4 表述为“将 `contents: write` 仅用于 `dispatch/state` 分支”。这是**错误的权限模型**：

- GitHub Actions 的 `permissions: contents: write` 是 **repository-level（仓库级）**权限，作用于 `GITHUB_TOKEN` 对整个仓库 contents 的读写，**无法在 workflow 层面限定为“只对某分支可写”**。
- 同一 workflow 中，一旦 `contents: write`，该 token 即可写 main、`dispatch/trigger` 以及仓库内任意分支的 contents（除非另有分支保护或 token 范围限制）。
- 因此“分支隔离 = 权限隔离”的假设不成立。V2 必须显式纠正。

### 6.2 最小权限矩阵（V2 方案 A：单仓库 + 分层 token）

| 操作 | 所需权限 | 载体 | 隔离手段 |
|---|---|---|---|
| 读取工作流文件 / 校验载荷 | `contents: read` | 默认 `GITHUB_TOKEN` | 派单主 workflow 恒定 read |
| 读取 outbox / 全量扫描 | `contents: read` | 默认 `GITHUB_TOKEN` | 同上 |
| CAS 写 ledger（若实施） | `contents: write` | **专用 fine-grained PAT**（Repo secret） | token 仅授予目标仓库 contents 写，且仅用于写 ledger 步骤；不复用默认 token |
| 调用 Grok Webhook | 无 GitHub 权限 | `GROK_WEBHOOK_TOKEN` | 独立 secret，与 GitHub 权限无关 |
| 巡检只读扫描 | `contents: read` | 默认 `GITHUB_TOKEN` | 巡检 workflow 恒定 read |

原则：

- **默认 `GITHUB_TOKEN` 永远 `contents: read`**，工作流中显式声明 `permissions: contents: read`。
- 需要写 ledger 时，不使用提升默认 token 权限的方式，改用**最小范围的 fine-grained PAT**（仅 contents:write、仅目标仓库、短有效期、可审计），作为独立 secret 注入，仅在 CAS 写步骤的环境中使用。
- 不使用 `workflow` 级 `permissions: write-all`；不引入第三方 Action；不使用 PAT 做读取。

### 6.3 分支保护（配合而非替代权限模型）

在 `dispatch/trigger` 与（若建立）`dispatch/state` 上启用：

1. Restrict pushes / require pull request：仅允许授权账号推送，禁止直接 push。
2. 禁止 force push、禁止分支删除。
3. Require status checks：派单校验 workflow 通过后方可合并。
4. Require review / signed commits（建议）：增加审计链。
5. main 分支保护保持不变，且不作为任何派单写入目标。

说明：分支保护是**防御纵深**，不是权限隔离的替代品；`contents: write` 的仓库级本质必须靠 §6.2 的 token 范围来解决。

### 6.4 独立私有状态仓库可行性评估（方案 B）

针对“是否用独立私有仓库承载 ledger/results”的评估（仅评估，本轮不实施、不创建仓库）：

| 维度 | 结论 |
|---|---|
| 技术可行性 | 可行：新建私有仓库（如 `grok-dispatch-state`），仅存 `ledger.json` 与 `results/<msg_id>.json`，派单主仓库保持只读 |
| 权限隔离强度 | **高**：主仓库 workflow 恒定 `contents: read`；写状态使用仅授予该私有仓库的 fine-grained PAT，写入能力与主仓库完全解耦，杜绝误写 main/trigger |
| 费用 | GitHub 私有仓库免费额度内，**不增加服务器、不额外付费**，满足“优先云端、零新增成本” |
| Secrets 增加 | 需新增一个指向私有仓库的 fine-grained PAT（独立 secret），轮换周期与 GROK token 分开管理 |
| 复杂度 | 中：跨仓库 contents API 写、双仓库 token 管理、回传报告落账位置需明确 |
| 审计性 | 更好：状态变更历史集中在独立仓库，与主仓库代码提交解耦 |
| 推荐结论 | **倾向方案 B（独立私有状态仓库）**作为正式上线形态，但需 GPT 裁决：(a) 建仓与授权单独下发；(b) 明确 PAT 保管/轮换/撤销责任；(c) 明确回传报告落账到底在私有仓还是主仓。在裁决前，方案 A 作为过渡设计保留 |

### 6.5 权限落地硬约束

- 本轮**不提升任何权限、不配置任何 secret、不创建任何仓库**。
- 任何 `contents: write` 的启用都必须在 GPT 单独授权下进行，且附带：token 范围、有效期限、审计要求、撤销流程。
- R-CAS-01 未在正式并发环境验证通过前，不启用真实写入。

---

## 7. R-CAS-01 方案（保持未关闭）

### 7.1 定位

R-CAS-01 是并发写入原子性验证，是**上线硬阻断项**。V2 不改变其“未关闭”状态；§2~§6 的设计只有在 R-CAS-01 关闭后才允许进入真实启用流程。

### 7.2 关闭标准（四项全绿 + 独立复核 + 批准）

1. 本地 CAS 单元验证：stale SHA 失败、并发单写者、`sent` 后 claim 跳过、`unknown` 后 claim 跳过、`failed+attempt+1` 允许——全部通过。
2. 云端 dry-run 并发 CAS 验证（隔离分支，`DRY_RUN=true`，不调真实 Webhook）：两个并发运行同一 `msg_id`，仅一个 `sending` 成功，另一个安全跳过，无重复发送、无双重写入。
3. 云端真实并发冒烟（上线前置条件全部满足后）：两个不同 `msg_id` 快速连续 push，全局串行各发送一次；已 `sent` 的 `attempt+1` 被跳过；手动 re-run 被 replay guard 拒绝。
4. 接收端 `msg_id` 去重 + 回传报告可信性实测通过。
5. Muse 独立复核通过 + GPT 最终批准。

### 7.3 与本轮关系

本轮仅归档设计文档，**不执行任何 CAS 验证**，R-CAS-01 状态不变。

---

## 8. 保留的已通过项（不得退化）

v1 / WB-13 已通过或已实现的下列能力，V2 全部保留，不在本轮改动：

- **DRY_RUN=true 硬编码**：发送步骤受 `env.DRY_RUN == 'false'` 门禁，本轮不改。
- **日志安全修复**（WB-11/WB-13）：仅预定义状态/原因码/计数 + `msg_id` SHA-256 前 16 位摘要，无原始载荷/路径/凭据/状态码。
- **文件名 == msg_id 一致性校验**（WB-13 恢复）：不一致失败关闭，原因码 `E_MSG_ID_FILENAME_MISMATCH`。
- **fetch + checkout 恢复**（WB-13）：载荷与 ledger 从真实工作树读取。
- **replay guard**：`run_attempt > 1` 拒绝，防手动 re-run 重复派单。
- **单次发送、无重试**：curl `--retry 0`，未知结果停止（F3）。
- **per-run 并发组 + push 范围选择**（WB-11）：作为加速机制保留，但按 §2.4 降级为非权威提示。
- **载荷当作数据、绝不执行**：schema 精确集合校验保留。
- **不引入第三方 Action**：保留。
- **边界纪律**：不改 main、不配 Secrets、不触发 Webhook、不主动触发工作流——本轮延续。

---

## 9. 单次真实 Webhook 合成任务测试与验收（V2 调整）

### 9.1 前置条件（全部满足方可执行）

1. R-CAS-01 已关闭（§7）。
2. Grok 回传报告通道与可信性实测通过（§4.3）。
3. Secrets 已由用户配置（§6 方案 A/B 经 GPT 裁决后）。
4. 分支保护与最小权限已落地。
5. ledger 已初始化（方案 A 在 `dispatch/state`，方案 B 在私有仓）。
6. 存在可审计 commit 将 `DRY_RUN` 改为 `false` 并更新 authority 白名单，`ref_commit` 已固定。
7. GPT 下发单次测试授权（单独编号）。

### 9.2 合成任务样例

不复用 `w1c-test-0001.json`；新建 `grok-prod-smoke-0001`：

```json
{
  "msg_id": "grok-prod-smoke-0001",
  "task_id": "GPT-20261203-24-WB-20",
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

### 9.3 V2 验收标准（关键变化：以回传报告为准）

| 检查项 | 通过标准 |
|---|---|
| 校验 | `SAFE_STATUS=VALIDATION_PASSED` |
| 请求接收 | 请求层状态 = `REQUEST_ACCEPTED`（HTTP 2xx），**不作为完成依据** |
| 执行结果 | 收到可信回传报告，执行层状态 = `EXECUTED_SUCCESS` |
| 发送次数 | `REQUEST_COUNT=1`，无第二次请求 |
| ledger | 一个终态记录，状态迁移历史完整，含回传报告引用 |
| 接收端 | 仅观察到一次任务 |
| 未知结果路径 | 若回传缺失→`RESULT_UNKNOWN`→停止，不自动重发（单独负例验证） |
| re-run | 被拒绝，`SKIPPED_REPLAY` |
| 日志 | 无凭据、无原始载荷、无原始路径、无原始状态码 |
| main | 未修改 |
| 权限 | 默认 token 仍为 read，写权限仅来自受控 PAT（若启用） |

### 9.4 回滚

触发即回滚：非 2xx 且判定业务失败、无回传且超时、ledger 写入失败、重复发送、接收端无法确认唯一性、Secret 泄露嫌疑、main 被误改。回滚动作：DRY_RUN 恢复 true、暂停后续 push、保留证据、交 Muse 复核、等待 GPT 裁决。

---

## 10. 上线前置条件总表（V2 更新）

| 编号 | 前置条件 | 状态 |
|---|---|---|
| P0 | Muse MUSE-12/13 问题 B-1~B-4 全部关闭 | 待复审 |
| P1 | R-CAS-01 闭合 | **未闭合** |
| P2 | 接收端 `msg_id` 去重 + 回传报告可信性实测通过 | 未实测 |
| P3 | 回传报告通道与格式确定 | 未确定 |
| P4 | GitHub Secrets 用户配置完成（方案 A/B 经裁决） | 未配置 |
| P5 | 权限方案（最小权限 + 分支保护 + 隔离）落地 | 未实施 |
| P6 | 独立私有状态仓库建仓裁决（方案 A/B） | 待裁决 |
| P7 | `dispatch/state/ledger.json` 建立 | 未创建 |
| P8 | `DRY_RUN=false` 授权 commit | 未创建 |
| P9 | authority 白名单更新 | 未更新 |
| P10 | 单次真实 Webhook 冒烟通过 | 未执行 |
| P11 | Muse 独立审核通过 | 待审 |
| P12 | GPT 最终批准 | 待批 |

---

## 11. 本轮边界确认

- 本轮**未修改任何运行代码**。
- 本轮**未修改 main**。
- 本轮**未配置任何 Secrets**。
- 本轮**未修改任何工作流配置**。
- 本轮**未调用 Webhook**、**未触发任何工作流**。
- 本轮**未创建 ledger / 私有仓库 / outbox 文件**。
- 本轮**仅写入一个文档**：`docs/gpt-20261203-24-WB-20/DESIGN_GROK_FORMAL_DISPATCH_V2.md`，目标分支 `design/cloud-hub-grok`。
- R-CAS-01 继续保持未关闭。
- **不宣称**并发安全、防重、任务可靠性、结果判定已解决——均为设计，待实施与验证。

---

## 12. 交付与后续审阅建议

- 交付物：本 V2 设计文档（归档于 `design/cloud-hub-grok`）。
- 请 Muse 重点复核：
  1. §2 全量扫描是否真正消除“运行被替换后任务不可发现”；
  2. §4 五态模型是否彻底剥离“HTTP 2xx == 完成”的错误等价；
  3. §4.3 回传报告作为结果证据是否形成完整可信链，缺口是否明确标注；
  4. §5 超时/巡检/人工裁决是否做到“未知结果绝不自动重发”；
  5. §6 是否纠正了 `contents: write` 仓库级权限认知，隔离方案是否可执行；
  6. §7 R-CAS-01 是否保持未关闭且未被本设计变相绕过；
  7. §8 保留项是否无退化；
  8. 全文是否严守“仅设计、未实施、未宣称可靠性已解决”。

**提交 Muse 独立复审，GPT 最终裁决。在此之前不进入任何实施动作。**
