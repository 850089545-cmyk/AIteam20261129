# Grok 正式自动派单安全实施方案 V3.1（GPT-20261203-24-WB-22，局部修订稿）

> 本稿基于 V3（GPT-20261203-24-WB-21，归档于 `design/cloud-hub-grok`）做**局部修订**。
> Muse MUSE-15 对 V3 给出**有条件通过**，仅剩 D-1、D-2、D-3 三个问题；本轮**只修订这三点**，其余已通过内容（B-2、B-4、C-1~C-4 全部结论与表述）保持不变，**不重新设计架构**。
> 目标文件：`docs/gpt-20261203-24-WB-22/DESIGN_GROK_FORMAL_DISPATCH_V3_1.md`
> 目标分支：`design/cloud-hub-grok`（仅文档归档；不改运行代码、main、工作流配置、Secrets；不配置密钥；不触发 Webhook）。
> R-CAS-01 继续保持**未关闭**；正式业务暂不启用。
> 本轮**仅设计修订及文档归档**。
> 文中所有 `【V3.1 修订 D-x】` 标记处即为本轮相对 V3 的改动；未标记处逐字沿用 V3。

---

## 0. 修订结论摘要（供 Muse / GPT 快速定位）

### 0.1 V3 已关闭项（本轮保持不变）

| 编号 | Muse 结论 | V3 处置 | 章节 |
|---|---|---|---|
| C-1 | 巡检可靠性 | 默认分支部署约束、三重风险、漏跑检测、补偿扫描、安全告警；best-effort 不承诺 | §2 |
| C-2 | 状态机一致性 | 单一权威状态枚举 + 分类依据 + 迁移表 + 扫描伪代码 + 20 用例 | §3 |
| C-3 | 解除循环依赖 | 本地/云端模拟/受控真实通信三阶段；正式业务另授权 | §4、§8 |
| C-4 | 回传通道 | Issue 回传来信可信性四要素 + 共享账号/未签名不可信 | §5 |
| 附1 | 保留 B-2、B-4 | 原样保留并映射 | §6.1、§6.2 |
| 附2 | 私有状态仓库实施条件 + 权限矩阵 | 实施前置清单 + 操作级矩阵 | §6.3 |
| 附3 | 阻断项-修订-测试用例-证据对应表 | 全覆盖对应表 | §7 |

### 0.2 【V3.1 修订 D-x】本轮局部修订项（MUSE-15 有条件通过的三个剩余问题）

| 编号 | MUSE-15 结论（GPT 转述） | V3.1 处置 | 章节 | 一致性要求 |
|---|---|---|---|---|
| D-1 | 补齐 `REQUEST_REJECTED` 与 `RESULT_UNKNOWN` 收到**可信回传**后的状态迁移规则，确保与测试用例一致 | 新增 T21–T26 迁移行 + §3.2 适用范围扩展 + TC-C2-17 对齐说明 + TC-D1-01~09 | §3.2 / §3.3 / §3.6 | 迁移表与测试用例逐条一一对应，无悬空用例 |
| D-2 | 增加 `CLAIMING` 超时及崩溃恢复机制，确保旧执行者不能恢复后重复发送 | 新增 §3.7 fencing token（claim epoch）机制 + §3.4 `CLAIMING` 超时行 + TC-D2-01~06 | §3.4 / §3.7 / §3.6 | 旧 epoch 在恢复后被 CAS/fence 拒绝，无法进入 `SENDING` |
| D-3 | 明确 nonce 生成/传递/绑定/持久化防重；明确 HMAC 密钥分发/存储/轮换/撤销；Grok 无安全密钥存储能力则标实施阻断项，不得假设可用 | 新增 §5.5 nonce 全生命周期 + §5.6 HMAC 密钥全生命周期 + §5.7 Grok 侧密钥存储阻断项 + TC-D3-01~11 | §5.5 / §5.6 / §5.7 | 阻断项 P-D3-BLOCK 未闭合前，阶段 3 与正式业务不得启动 |

R-CAS-01：状态**未关闭**；关闭路径见 §8。D-3 的新阻断项 P-D3-BLOCK 是在 §9 前置条件表的增量，不改变 §4 三阶段架构。

---

## 1. 范围、定位与基线

### 1.1 本轮边界（硬约束）

- **仅设计修订 + 文档归档**。不修改运行代码、不修改 main、不修改工作流配置、**不配置密钥**、不创建私有仓库、不触发真实 Webhook、不触发任何工作流。
- 唯一写入：`design/cloud-hub-grok` 分支的 `docs/gpt-20261203-24-WB-22/DESIGN_GROK_FORMAL_DISPATCH_V3_1.md`。
- 目标仍是 GitHub 云端方案，不新增服务器、不新增付费服务。
- **证据诚实原则**：凡本轮未取得独立证据的事实，一律显式标注其来源与待锚定状态，不据此豁免任何安全前置条件。

### 1.2 只读核验基线

| 项目 | 状态（本轮核验） |
|---|---|
| 归档分支 | `design/cloud-hub-grok` |
| 分支 HEAD | `1593a76b63a36b7dbf335dbc73897a77a63e4e55`（WB-21 上传 V3 设计） |
| 目标文件 | `docs/gpt-20261203-24-WB-22/DESIGN_GROK_FORMAL_DISPATCH_V3_1.md`（上传前不存在） |
| 基线文档 | `docs/gpt-20261203-24-WB-21/DESIGN_GROK_FORMAL_DISPATCH_V3.md`（V3，本轮不改） |
| 运行分支 | `dispatch/trigger`，HEAD `10e638638ca0c60ba80480b90b3839fbb19cc3d9`（本轮未改） |
| 运行工作流 | `DRY_RUN: 'true'`，`permissions: contents: read`（本轮不改） |
| main | `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`（未变，本轮不改） |
| R-CAS-01 | **未关闭**（上线硬阻断项，继续保留） |
| MUSE-15 | 原文未独立取得；D-1~D-3 按 GPT 授权指令转述落实（见 §1.3） |

### 1.3 证据定位（V3.1 补充）

- V3 §1.3 关于“已验证的 Grok GitHub Issue 回传通道”的证据待锚定结论**继续有效**，未因 MUSE-15 有条件通过而豁免。
- **MUSE-15 复审结论原文**本轮同样未独立取得（本地工作区与历史会话检索仅见 GPT 授权指令中的转述）。因此 D-1、D-2、D-3 严格按指令文字落实，不臆造 Muse 未转述的额外要求；若 Muse 定向复审发现转述有遗漏，以 Muse 原文为准并再行修订。
- 本轮**不**因“有条件通过”而宣称任何并发、防重、任务可靠性、结果判定或回传可信性已实测解决。

---

## 2. C-1：巡检可靠性 —— 默认分支部署、漏跑检测、补偿扫描与告警（保持不变）

### 2.1 关键约束：schedule 只在默认分支触发

- GitHub Actions 的硬约束：`schedule` 事件**只读取默认分支上的 workflow 文件**。若巡检 workflow 仅存在于非默认分支（如 `dispatch/trigger`），定时事件不会触发。
- 本仓库默认分支为 `main`；而本轮及既有边界**禁止修改 main**。二者并不矛盾：**本轮只设计不实施**；实施阶段若采用 schedule 方案，需 GPT 单独授权在默认分支新增一个只读巡检 workflow，此事不属于本轮，也不得擅自执行。
- 因此 C-1 的部署方案为：**默认分支存放只读巡检 workflow（schedule + workflow_dispatch 双触发），非默认分支存放派单执行 workflow**。二者通过持久化 outbox/ledger 解耦，巡检 workflow 不写业务代码、不调 Webhook，只读扫描 + 安全告警（写回状态迁移需按 §6 权限矩阵单独授权）。

### 2.2 三重风险与诚实定位

| 风险 | GitHub 事实 | 影响 | 缓解 |
|---|---|---|---|
| 调度延迟 | scheduled 事件在高峰时段可能延迟数分钟至数十分钟 | 任务发现延迟，非丢失 | 补偿扫描（§2.4）+ 多触发源 |
| 事件丢弃 | GitHub 不保证 scheduled 事件必定执行，可能静默跳过 | 单次漏跑 | 漏跑检测（§2.3）+ 下次全量扫描覆盖 |
| 自动停用 | 仓库约 60 天无活动时 GitHub 会暂停 scheduled workflows | 长期巡检停摆 | 活动监控 + 状态告警 + 人工兜底 |

**明确不承诺**：巡检是 best-effort，存在理论上的任务发现延迟上界（最坏 = 调度延迟 + 漏跑未被察觉期 + 自动停用停摆期）。V3 **不承诺绝对可靠、不承诺零丢失、不承诺固定发现时延**；依赖人工监控与多触发源冗余兜底。

### 2.3 漏跑检测机制

在 ledger 中维护巡检心跳：

```json
"inspection": {
  "last_scan_at": "2026-12-03T10:15:00Z",
  "expected_interval_seconds": 900,
  "max_allowed_gap_seconds": 2700,
  "observed_gaps": [ 1120, 905, 3300 ]
}
```

检测算法（每次任意触发源的扫描都执行）：

```
CHECK_MISS(now, inspection):
    gap = now - inspection.last_scan_at
    if gap > inspection.max_allowed_gap_seconds:
        emit SAFE_STATUS=INSPECTION_GAP_DETECTED, count=1, digest=digest(now)
        return MISSED
    return OK
```

- `max_allowed_gap_seconds` 取 `expected_interval_seconds` 的 ~3 倍，容忍调度延迟。
- 每次检测到的 gap 以**摘要/计数**形式记录，不写原始时间以外的任何任务内容。
- 连续多次 gap → 升级为 `NEEDS_GPT_DECISION` 级别告警（见 §2.5）。

### 2.4 补偿扫描

- 任何触发源（schedule / push / workflow_dispatch）触发的巡检，都执行 §3.5 的统一 `FULL_SCAN`，**覆盖全部未终态任务**，而非只处理本次事件范围。
- 因此：一次被延迟或漏跑后恢复的巡检，会在恢复时一次性扫描并推进所有漏跑期间新增/停滞的任务——补跑的是“状态集合”而非“某一个错过的事件”，无需知道漏掉了哪一次。
- 补偿扫描不改变幂等性：终态任务恒跳过（§3.5 不变量），重复扫描不会重复发送。
- 补偿扫描与 §4 三阶段验证互相独立，不因测试而启用真实发送。

### 2.5 告警机制（安全日志）

- 仅输出预定义状态/原因码/计数/摘要：`INSPECTION_GAP_DETECTED`、`INSPECTION_STALLED`、`AUTO_DISABLE_SUSPECTED`，附 gap 计数与 `digest`。
- 禁止输出原始载荷、文件路径、凭据、原始 HTTP 状态码。
- 告警分级：单次 gap → 记录；连续 gap 超阈值 → `NEEDS_GPT_DECISION`；疑似自动停用 → 高优先级人工核查。
- 告警只“通知”，不自动重发、不自动改业务状态。

### 2.6 C-1 测试用例

| 用例 | 输入 | 预期 |
|---|---|---|
| TC-C1-01 | 正常 15min 间隔 | `CHECK_MISS=OK` |
| TC-C1-02 | gap=2701s（超阈值） | `INSPECTION_GAP_DETECTED`，count=1 |
| TC-C1-03 | 连续 3 次 gap | 升级 `NEEDS_GPT_DECISION` 告警 |
| TC-C1-04 | 漏跑期间新增 2 个 outbox 任务 | 恢复后一次 `FULL_SCAN` 发现并处理两者，无重复 |
| TC-C1-05 | 已终态任务 + gap | 补偿扫描跳过终态任务，`SENT_COUNT` 不增加 |
| TC-C1-06 | 模拟 60 天无活动 | `AUTO_DISABLE_SUSPECTED` 告警，不自动操作 |

---

## 3. C-2：状态机一致性 —— 单一权威状态、分类依据、迁移表、扫描伪代码、测试用例

### 3.1 单一权威状态枚举（全大写，全文统一）

V2 中状态命名混用大小写（`PENDING`/`SENDING` 与 `needs_gpt_decision`/`cancelled`），且请求层与执行层状态边界不清。V3 统一为下列**唯一**枚举，全文不再使用别名：

| 状态 | 层 | 含义 | 终态 |
|---|---|---|---|
| `QUEUED` | 队列 | 校验通过、被全量扫描识别为待处理 | 否 |
| `CLAIMING` | 队列 | CAS claim 已成功占用，尚未发送 | 否 |
| `SENDING` | 请求 | HTTP 请求进行中 | 否 |
| `REQUEST_ACCEPTED` | 请求 | 收到 HTTP 2xx，请求被端点接收（≠执行完成） | 否 |
| `REQUEST_REJECTED` | 请求 | 收到明确非 2xx（4xx/5xx），请求层被拒 | 否 |
| `EXECUTING` | 执行 | 收到可信回传 `status=executing` | 否 |
| `EXECUTED_SUCCESS` | 执行 | 收到可信回传 `status=success` | **是** |
| `EXECUTED_FAILED` | 执行 | 收到可信回传 `status=failed` | **是** |
| `RESULT_UNKNOWN` | 异常 | 网络失败/无回传/回传不可信/写入失败，结果不明 | 否 |
| `NEEDS_GPT_DECISION` | 管理 | 超时或异常升级，等待人工裁决 | 否 |
| `CANCELLED` | 管理 | GPT 显式取消 | **是** |

- 终态集合 `TERMINAL = {EXECUTED_SUCCESS, EXECUTED_FAILED, CANCELLED}`。
- 非终态集合 `NONTERMINAL = 其余全部`（含 `RESULT_UNKNOWN`、`NEEDS_GPT_DECISION`）。
- **对外五态视图**（保留 B-2）由上述内部态归并：请求已接收=`REQUEST_ACCEPTED`；执行中=`EXECUTING`；执行完成=`EXECUTED_SUCCESS`；执行失败=`EXECUTED_FAILED`；结果未知=`RESULT_UNKNOWN`/`NEEDS_GPT_DECISION`。归并规则唯一，不产生歧义。

### 3.2 HTTP 4xx / 5xx / 网络超时 / 未知结果的分类依据

分类遵循两层判据：**(1) 是否有 HTTP 状态码；(2) 是否有可信回传报告**。

| 类别 | 判据 | 迁移 | reason_code | 终态？ |
|---|---|---|---|---|
| 2xx | 收到状态码 200–299 | `SENDING → REQUEST_ACCEPTED` | `HTTP_2XX` | 否，继续等回传 |
| 4xx | 收到状态码 400–499（认证/载荷/幂等冲突/端点错误） | `SENDING → REQUEST_REJECTED`，停止，不重发 | `HTTP_4XX` | 否（业务结果仍以回传为准） |
| 5xx | 收到状态码 500–599（服务端错误，可能已部分处理） | `SENDING → REQUEST_REJECTED`，停止，不重发 | `HTTP_5XX` | 否 |
| 网络超时 | curl `--max-time`/`--connect-timeout` 触发，无状态码 | `SENDING → RESULT_UNKNOWN` | `NETWORK_TIMEOUT` | 否 |
| 网络失败 | DNS/连接失败/TLS 失败，无状态码 | `SENDING → RESULT_UNKNOWN` | `NETWORK_ERROR` | 否 |
| 未知结果 | 超时无回传/回传不可信/ledger 写入失败 | 对应态 `→ RESULT_UNKNOWN` | `RESULT_UNKNOWN` | 否 |
| 可信回传 success | §5 四项可信性全通过且 `status=success` | `CALLBACK_ELIGIBLE → EXECUTED_SUCCESS` | `RESULT_REPORT_SUCCESS` | 是 |
| 可信回传 failed | 同上 `status=failed` | `CALLBACK_ELIGIBLE → EXECUTED_FAILED` | `RESULT_REPORT_FAILED` | 是 |
| 可信回传 executing | 同上 `status=executing` | `CALLBACK_ELIGIBLE → EXECUTING` | `RESULT_REPORT_EXECUTING` | 否 |

- **关键规则 R-C2-1**：4xx/5xx 仅为“请求层被拒”，**不等于业务执行失败**；业务终态只能由可信回传决定。4xx/5xx 下不自动重发（防重），需人工裁决。
- **关键规则 R-C2-2**：有状态码（2xx/4xx/5xx）与无状态码（超时/网络失败）是不同类别；后者直接进 `RESULT_UNKNOWN`，不进 `REQUEST_REJECTED`。
- **【V3.1 修订 D-1】关键规则 R-C2-3（回传适用源状态集合）**：`CALLBACK_ELIGIBLE = {REQUEST_ACCEPTED, EXECUTING, REQUEST_REJECTED, RESULT_UNKNOWN, NEEDS_GPT_DECISION, SENDING}`。含义：只要可信回传携带的 nonce 与当前 claim 绑定匹配（§5.5），即证明请求确已送出且回传可信，**允许从上述任一非终态直接迁移到回传指定的执行态**。`QUEUED` / `CLAIMING` **不在**该集合——这两个态请求尚未发出，此时任何“回传”都视为异常来文（落 `RESULT_UNKNOWN` + 告警），不得直接迁移到执行终态。该集合是对 V3 §3.2“可信回传 success/failed/executing”行的适用范围显式化，不改变其判定逻辑。

### 3.3 完整状态迁移表

| # | 当前状态 | 触发事件 | 目标状态 | 证据/字段写入 |
|---|---|---|---|---|
| T1 | （无记录） | 全量扫描发现有效 outbox | `QUEUED` | entry 初始化 |
| T2 | `QUEUED` | CAS claim 成功 | `CLAIMING` | run_id, nonce, claim_epoch, claim_time |
| T3 | `CLAIMING` | fence 检查通过 + CAS 进入发送 | `SENDING` | send_time, timeout_at（§3.7） |
| T4 | `SENDING` | HTTP 2xx | `REQUEST_ACCEPTED` | reason=HTTP_2XX, timeout_at 重置 |
| T5 | `SENDING` | HTTP 4xx | `REQUEST_REJECTED` | reason=HTTP_4XX |
| T6 | `SENDING` | HTTP 5xx | `REQUEST_REJECTED` | reason=HTTP_5XX |
| T7 | `SENDING` | 网络超时/失败 | `RESULT_UNKNOWN` | reason=NETWORK_TIMEOUT/ERROR |
| T8 | `REQUEST_ACCEPTED` | 可信回传 executing | `EXECUTING` | result_evidence, nonce 消费, timeout_at 重置 |
| T9 | `REQUEST_ACCEPTED` | 可信回传 success | `EXECUTED_SUCCESS` | result_evidence, nonce 消费 |
| T10 | `REQUEST_ACCEPTED` | 可信回传 failed | `EXECUTED_FAILED` | result_evidence, nonce 消费 |
| T11 | `EXECUTING` | 可信回传 success | `EXECUTED_SUCCESS` | result_evidence, nonce 消费 |
| T12 | `EXECUTING` | 可信回传 failed | `EXECUTED_FAILED` | result_evidence, nonce 消费 |
| T13 | `REQUEST_ACCEPTED` | 回传超时（§3.4） | `RESULT_UNKNOWN` | reason=NO_RESULT_TIMEOUT |
| T14 | `EXECUTING` | 回传超时（§3.4） | `RESULT_UNKNOWN` | reason=NO_RESULT_TIMEOUT |
| T15 | `RESULT_UNKNOWN` | 超时升级（§3.4） | `NEEDS_GPT_DECISION` | 告警标记 |
| T16 | `REQUEST_REJECTED` | 超时升级 | `NEEDS_GPT_DECISION` | 告警标记 |
| T17 | 任一非终态 | GPT 显式取消 | `CANCELLED` | 裁决记录 |
| T18 | `NEEDS_GPT_DECISION` | GPT 裁决补录可信回传 success | `EXECUTED_SUCCESS` | 裁决记录+证据 |
| T19 | `NEEDS_GPT_DECISION` | GPT 授权 attempt+1 | `QUEUED`（新 attempt 文件） | 授权记录，新 claim_epoch + 新 nonce |
| T20 | 任一终态 | 再次出现同 msg_id outbox | 跳过（不发） | 无 |
| **T21** | **`REQUEST_REJECTED`** | **可信回传 success** | **`EXECUTED_SUCCESS`** | **【V3.1 D-1】result_evidence, nonce 消费, timeout_at 清除** |
| **T22** | **`REQUEST_REJECTED`** | **可信回传 failed** | **`EXECUTED_FAILED`** | **【V3.1 D-1】result_evidence, nonce 消费, timeout_at 清除** |
| **T23** | **`REQUEST_REJECTED`** | **可信回传 executing** | **`EXECUTING`** | **【V3.1 D-1】result_evidence, nonce 消费, timeout_at 重置** |
| **T24** | **`RESULT_UNKNOWN`** | **可信回传 success** | **`EXECUTED_SUCCESS`** | **【V3.1 D-1】result_evidence, nonce 消费, timeout_at 清除** |
| **T25** | **`RESULT_UNKNOWN`** | **可信回传 failed** | **`EXECUTED_FAILED`** | **【V3.1 D-1】result_evidence, nonce 消费, timeout_at 清除** |
| **T26** | **`RESULT_UNKNOWN`** | **可信回传 executing** | **`EXECUTING`** | **【V3.1 D-1】result_evidence, nonce 消费, timeout_at 重置** |
| **T27** | **`NEEDS_GPT_DECISION`** | **可信回传 success/failed（无需再等人工裁决）** | **`EXECUTED_SUCCESS`/`EXECUTED_FAILED`** | **【V3.1 D-1】可信回传本身即证据；与 T18 兼容，T18 保留为“人工补录”路径** |
| **T28** | **`SENDING`** | **可信回传（nonce 匹配，证明请求已送出）** | **回传指定执行态** | **【V3.1 D-1】先视为已接收，再按回传迁移；不重发** |
| **T29** | **`QUEUED`/`CLAIMING`** | **收到任何“回传”** | **`RESULT_UNKNOWN`** | **【V3.1 D-1】请求尚未发出，来文视为异常，落未知 + 告警，不迁移到执行终态** |

**【V3.1 D-1】与测试用例一致性说明**：V3 的 TC-C2-17 已假设“`REQUEST_REJECTED` + 回传 success → `EXECUTED_SUCCESS`”，但 §3.3 迁移表缺少对应行，构成“用例悬空”。V3.1 新增 T21–T26 使该用例有明确迁移依据；T27 使 `NEEDS_GPT_DECISION` 的可信回传路径与 T18 一致；T28/T29 使“回传适用源状态”在迁移表中闭合。修订后 §3.6 的每个涉及 REQUEST_REJECTED / RESULT_UNKNOWN 的用例都能映射到唯一迁移行。

### 3.4 统一超时处理

| 状态 | 超时上限（实施时钉定，V3.1 给建议值） | 超时后迁移 | 不变量 |
|---|---|---|---|
| **【V3.1 D-2】`CLAIMING`** | **5 min（建议，覆盖 Actions 冷启动 + 校验）** | **T30 → `RESULT_UNKNOWN`（fence 该 claim，不回 `QUEUED`）** | **旧执行者 epoch 立即失效；不自动重发（§3.7）** |
| `SENDING` | 2 min | T7 `RESULT_UNKNOWN` | 只迁移+停止 |
| `REQUEST_ACCEPTED` | 30 min | T13 `RESULT_UNKNOWN` | 只迁移+停止 |
| `EXECUTING` | 4 h | T14 `RESULT_UNKNOWN` | 只迁移+停止 |
| `RESULT_UNKNOWN` | 24 h | T15 `NEEDS_GPT_DECISION` | 不自动重发 |
| `REQUEST_REJECTED` | 24 h | T16 `NEEDS_GPT_DECISION` | 不自动重发 |

- 超时只触发状态迁移与停止，**绝不触发重新发送**；`timeout_at` 为写入 ledger 的绝对时刻。
- 收到可信回传时重置 `timeout_at`（T8/T9/T10/T11/T12/T21–T26），避免误判。
- **【V3.1 D-2】`CLAIMING` 超时后不回 `QUEUED`**：因无法确认旧执行者是否已发出请求，直接回 `QUEUED` 会导致旧执行者恢复后与新执行者重复发送；故 fence 旧 claim 并落 `RESULT_UNKNOWN`，后续只能经人工裁决（§3.7）。

### 3.5 统一扫描伪代码（全文唯一版本）

```
FULL_SCAN(outbox_files, ledger, now):
    # 1) 校验并识别意图集合
    validated = []
    for f in outbox_files:
        if not validate(f):                # schema/authority/ref/文件名==msg_id
            emit SAFE_STATUS=VALIDATION_FAILED, reason_code, digest(msg_id)
            continue
        validated.append(f)

    # 2) 与 ledger 状态比对，产出未终态集合
    tasks = []
    for f in validated:
        mid = f.msg_id
        rec = ledger.entries.get(digest(mid))
        if rec is None:
            tasks.append({mid, state: "QUEUED"})             # T1
        elif rec.state in TERMINAL:
            continue                                          # T20 跳过
        elif rec.state in NONTERMINAL:
            tasks.append({mid, state: rec.state})             # 重新发现

    # 【V3.1 D-2】3a) CLAIMING 超时 + fence（§3.7）
    for t in tasks where t.state == CLAIMING:
        if now > ledger.timeout_at(t):
            ledger.fence(t.claim_epoch)                       # 旧 epoch 失效
            t.state = RESULT_UNKNOWN                          # T30，不回 QUEUED

    # 3) 超时推进（只读判定，写回需授权）
    for t in tasks:
        if t.state in TIMED_STATES and now > ledger.timeout_at(t):
            t.state = TIMEOUT_TARGET[t.state]                 # T7/T13/T14/T15/T16

    # 4) 排序：push 提示优先，其余按 created_at
    return sort(tasks, by=[push_hint, created_at])
```

不变量：
- **I-C2-1**：状态取逐一律来自 §3.1 枚举，无别名。
- **I-C2-2**：`TERMINAL` 恒跳过（T20），杜绝重复。
- **I-C2-3**：超时判定只用 `timeout_at`，不引入隐式时钟。
- **I-C2-4**：扫描结果与触发源无关；push 范围仅排序，不改变集合。
- **【V3.1 D-2】I-C2-5**：只有 `claim_epoch` 仍为 ledger 当前有效 epoch 的执行者，才能通过 fence 检查进入 `SENDING`；失效 epoch 的任何发送尝试都被拒绝（§3.7）。

### 3.6 C-2 测试用例（迁移全覆盖）

| 用例 | 覆盖迁移 | 输入 | 预期 |
|---|---|---|---|
| TC-C2-01 | T1 | 有效 outbox、无 ledger 记录 | `QUEUED` |
| TC-C2-02 | T2 | `QUEUED` + CAS 成功 | `CLAIMING`，写入 nonce + claim_epoch |
| TC-C2-03 | T3/T4 | 2xx | `REQUEST_ACCEPTED`，reason=HTTP_2XX |
| TC-C2-04 | T5 | 4xx | `REQUEST_REJECTED`，不重发 |
| TC-C2-05 | T6 | 5xx | `REQUEST_REJECTED`，不重发 |
| TC-C2-06 | T7 | 超时无状态码 | `RESULT_UNKNOWN`，reason=NETWORK_TIMEOUT |
| TC-C2-07 | T8 | 可信回传 executing | `EXECUTING` |
| TC-C2-08 | T9/T11 | 可信回传 success | `EXECUTED_SUCCESS`（终态） |
| TC-C2-09 | T10/T12 | 可信回传 failed | `EXECUTED_FAILED`（终态） |
| TC-C2-10 | T13 | `REQUEST_ACCEPTED` 超时 | `RESULT_UNKNOWN` |
| TC-C2-11 | T14 | `EXECUTING` 超时 | `RESULT_UNKNOWN` |
| TC-C2-12 | T15/T16 | `RESULT_UNKNOWN`/`REJECTED` 超时 | `NEEDS_GPT_DECISION` |
| TC-C2-13 | T17 | GPT 取消 | `CANCELLED`（终态） |
| TC-C2-14 | T18 | 裁决补录可信回传 | `EXECUTED_SUCCESS` |
| TC-C2-15 | T19 | 授权 attempt+1 | 新 `QUEUED`，旧终态不变，新 epoch + 新 nonce |
| TC-C2-16 | T20 | 终态 msg_id 再现 | 跳过，`SENT_COUNT` 不增 |
| TC-C2-17 | T21/R-C2-1 | 4xx + 回传 success | 先 `REQUEST_REJECTED`，回传后 `EXECUTED_SUCCESS`，不重发 |
| TC-C2-18 | R-C2-2 | 超时（无状态码） | 落 `RESULT_UNKNOWN` 而非 `REQUEST_REJECTED` |
| TC-C2-19 | I-C2-2 | 重复扫描 | 不重复发送 |
| TC-C2-20 | I-C2-3 | 修改 timeout_at | 迁移随绝对时刻变化，无隐式时钟 |
| **TC-C2-21** | **T22** | **`REQUEST_REJECTED` + 可信回传 failed** | **`EXECUTED_FAILED`，不重发** |
| **TC-C2-22** | **T23** | **`REQUEST_REJECTED` + 可信回传 executing** | **`EXECUTING`，后续可由 T11/T12 到终态** |
| **TC-C2-23** | **T24** | **`RESULT_UNKNOWN` + 可信回传 success** | **`EXECUTED_SUCCESS`，不重发** |
| **TC-C2-24** | **T25** | **`RESULT_UNKNOWN` + 可信回传 failed** | **`EXECUTED_FAILED`，不重发** |
| **TC-C2-25** | **T26** | **`RESULT_UNKNOWN` + 可信回传 executing** | **`EXECUTING`，后续到终态** |
| **TC-C2-26** | **T27/T28** | **`NEEDS_GPT_DECISION`/`SENDING` + 可信回传** | **按回传到终态/执行态，无需人工补录，不重发** |
| **TC-C2-27** | **T29** | **`QUEUED`/`CLAIMING` 收到任何回传** | **落 `RESULT_UNKNOWN` + 告警，不迁移到执行终态** |

**【V3.1 D-2】CLAIMING 超时与崩溃恢复测试用例**

| 用例 | 输入 | 预期 |
|---|---|---|
| TC-D2-01 | `CLAIMING` 超过 5min 未进入 `SENDING` | T30 fence 旧 epoch → `RESULT_UNKNOWN`，不回 `QUEUED` |
| TC-D2-02 | 旧执行者崩溃后恢复，持有被 fence 的旧 epoch | fence 检查失败 → 停止，无法进入 `SENDING`，`SENT_COUNT` 不增 |
| TC-D2-03 | GPT 授权 attempt+1（新 epoch + 新 nonce） | 新 epoch 可进入 `SENDING`；旧 epoch 仍被拒 |
| TC-D2-04 | CAS 到 `SENDING` 成功后、发送前崩溃 | `SENDING` 2min 超时 → `RESULT_UNKNOWN`，不重发 |
| TC-D2-05 | 两个执行者并发 claim 同一 msg_id | 仅一个 claim_epoch 有效，另一个 CAS 失败跳过 |
| TC-D2-06 | 被 fence 的旧 epoch 携带旧 nonce 回传 | nonce 绑定校验失败 → 不可信，告警 |

### 3.7 【V3.1 修订 D-2】CLAIMING 超时与崩溃恢复 —— fencing token 机制

**问题根因**：V3 的 `CLAIMING` 态无超时上限。若执行者在 claim 成功后崩溃，任务永久停留在 `CLAIMING`；若简单超时回 `QUEUED`，旧执行者恢复后又可能与新执行者重复发送。

**解决方案：claim epoch（fencing token）+ 发送前原子 fence 检查**

1. **claim epoch 生成**：每次 `QUEUED → CLAIMING`（T2）时，ledger 内该 `msg_id` 的 `claim_epoch` 单调递增（如 +1），并与 `run_id`、`nonce`、`claim_time` 一起写入 ledger。epoch 是执行者唯一且单调的隔离令牌。
2. **发送前原子 fence 检查（关键）**：把“fence 检查 + `CLAIMING → SENDING`”作为**同一个 CAS**：仅当 ledger 中该 `msg_id` 的当前 `claim_epoch` 仍等于执行者持有的 epoch 时，CAS 成功并允许发送；否则 CAS 失败，执行者**立即停止，不发送**。这样旧执行者恢复后其 epoch 已被超时 fence，CAS 必然失败，无法进入 `SENDING`。
3. **CLAIMING 超时**：`CLAIMING` 超过建议 5min 未进入 `SENDING`，`FULL_SCAN` 执行 T30：CAS fence 该 `claim_epoch`（epoch 失效）+ 状态落 `RESULT_UNKNOWN`（**不回 `QUEUED`**）。理由：无法确认旧执行者是否已发出请求；直接回 `QUEUED` 会造成旧/新执行者重复发送。
4. **恢复路径**：被 fence 的任务只能经人工裁决——要么 GPT 补录可信回传（T27/T18）推进到执行终态，要么 GPT 显式授权 `attempt+1`（T19）生成**新 claim_epoch + 新 nonce** 后重新入队。**永不自动重发**。
5. **与 nonce 的关系**：`nonce` 与 `claim_epoch` 绑定（§5.5）。epoch 被 fence 后，旧 nonce 一并失效，即使旧执行者已发出请求并收到回传，其携带的旧 nonce 也会因绑定不匹配被判不可信（TC-D2-06），从回传侧再设一道防重闸。
6. **声称边界**：fencing token 是**设计层机制**，其可靠性依赖 ledger CAS 的原语正确性（R-CAS-01 仍待验证）。本轮**不宣称**“旧执行者绝不重复发送”已实测成立；该保证需在阶段 1/2 用合成并发验证（TC-D2-02/03/05）后才可主张。

**新增迁移行 T30**

| # | 当前状态 | 触发事件 | 目标状态 | 证据/字段写入 |
|---|---|---|---|---|
| T30 | `CLAIMING` | 超过 `CLAIMING_TIMEOUT` 未进入 `SENDING` | `RESULT_UNKNOWN` | fence 旧 claim_epoch，reason=CLAIM_TIMEOUT，不回 QUEUED |

---

## 4. C-3：解除循环依赖 —— R-CAS-01 三阶段验收（保持不变）

### 4.1 V2 的循环依赖（问题根因）

V2 中：关闭 R-CAS-01 需要“云端真实并发冒烟”，而真实冒烟又被列为上线前置条件 P1“R-CAS-01 已闭合”——形成死锁。V3 以三阶段路径解除：把“受控真实通信验证”定义为 R-CAS-01 关闭**过程中的一个阶段**，其执行依据是单独授权，而非 R-CAS-01 预先关闭。

### 4.2 三阶段验收路径

**阶段 1 — 本地验证（无需云端、无需额外授权、零外部风险）**
- CAS 单元：stale SHA 失败、并发单写者、终态跳过、`attempt+1` 允许。
- 状态机单元：§3.6 全部用例（含 V3.1 新增 TC-C2-21~27、TC-D2-01~06）。
- 扫描器单元：§2.6、§3.6 不变量（含 I-C2-5 fence）。
- 回传可信性单元（合成密钥/合成 Issue，**不用真实凭据**）：§5 验签、绑定、nonce、作者白名单，含 V3.1 §5.5/§5.6/§5.7 全部用例。
- 通过标准：全绿；产出本地证据（报告 + 哈希）。

**阶段 2 — 云端模拟验证（隔离分支、`DRY_RUN=true`、不调真实 Webhook）**
- claim-only 并发：两个 `workflow_dispatch` 并发同一 `msg_id`，仅一个 `CLAIMING` 成功，另一个安全跳过；验证 `CLAIMING` 超时 fence（TC-D2-01/02/05）。
- 全量扫描与漏跑检测在隔离分支运行（只读 + 安全告警）。
- 回传通道模拟：用**合成签名**的模拟 Issue 验证验签/nonce/绑定失败分支，不触发真实 Grok、不使用共享账号。
- 通过标准：全绿；产出云端日志证据（仅安全状态/计数/摘要）。

**阶段 3 — 受控真实通信验证（需 GPT 单独授权 + 安全条件满足）**
- 前置：阶段 1、2 全绿；Muse 复审通过；GPT 下发**单独编号授权**；Secrets 由用户配置；§6 权限矩阵落地；§6.3 私有状态仓库裁决完成（若采用）；§5 回传可信机制实测通过；证据锚定完成；**【V3.1 D-3】P-D3-BLOCK（Grok 侧安全密钥存储能力）已闭合**。
- 范围：单一合成 `msg_id`，真实 HTTP 请求到 Grok Webhook，真实 Issue 回传；`DRY_RUN` 仅在该单独授权下临时切换为 `false`，测试后立即恢复 `true`。
- 验证点：签名有效、任务编号绑定、`nonce` 唯一且一次性、作者白名单、无重复发送、终态正确、未知结果路径停发。
- 通过标准：全部通过；产出可审计证据。
- 边界：**仅限受控测试**；**正式业务仍禁止开启**，需 R-CAS-01 关闭后另行授权。

### 4.3 解除循环的表述

- 阶段 3 的执行门禁是“阶段 1+2 全绿 + 单独授权 + 安全条件”，**不要求 R-CAS-01 预先关闭**。
- R-CAS-01 的关闭条件是“三阶段全绿 + Muse 复核 + GPT 批准”，即**阶段 3 通过 → R-CAS-01 关闭**，方向单一、无环。
- 正式业务开启是 R-CAS-01 关闭**之后**的独立授权，不在 R-CAS-01 关闭条件内，也不在本轮范围。

### 4.4 C-3 测试用例

| 用例 | 预期 |
|---|---|
| TC-C3-01 | 阶段 1 全绿，阶段 2/3 未执行 → R-CAS-01 仍 OPEN |
| TC-C3-02 | 阶段 2 并发 claim 仅一个成功 |
| TC-C3-03 | 无单独授权时阶段 3 被拒绝启动 |
| TC-C3-04 | 阶段 3 通过后 R-CAS-01 可进入关闭评审（仍需 Muse+GPT） |
| TC-C3-05 | R-CAS-01 关闭后，正式业务仍默认关闭，需另行授权 |
| **TC-C3-06** | **【V3.1 D-3】P-D3-BLOCK 未闭合时，阶段 3 被拒绝启动（即使有单独授权）** |

---

## 5. C-4：回传通道 —— 优先复用 Grok GitHub Issue 通道与可信性机制

### 5.1 通道选择（优先复用，证据待锚定）

- **首选**：复用 GPT 指令所述“已经验证”的 Grok GitHub Issue 回传通道——Grok 侧执行完毕后，以 Issue（评论或新 Issue）回传结构化结果。
- 证据定位见 §1.3：该“已验证”结论本轮未独立取得证据原文，**待 Muse/GPT 复审锚定**；在锚定前，下列可信性机制均为上线硬前置，不因“已验证”而豁免。
- 备选（仅在 Issue 通道不可用时评估，本轮不实施）：只读查询 Grok 状态 API / 带签名回执文件。**不使用**共享账号、不使用未签名 Issue、不使用邮件正文自然语言作为执行结果证据。

### 5.2 来文可信性四要素（全部满足才可用于状态迁移）

1. **作者身份验证**：回传 Issue 作者必须是 Grok 侧**专用机器人账号**（白名单钉定），且该账号不得是多人共用的共享账号。共享账号发布的 Issue **一律不可信**。
2. **任务编号绑定**：Issue 必须携带 `msg_id`，且该 `msg_id` 与 ledger 中处于 `SENDING`/`REQUEST_ACCEPTED`/`EXECUTING`/`REQUEST_REJECTED`/`RESULT_UNKNOWN`/`NEEDS_GPT_DECISION`（即 §3.2 的 `CALLBACK_ELIGIBLE`）的记录精确匹配；标题/正文还要绑定 `task_id` 与 `ref_commit`。绑定不符 → 不可信。
3. **nonce 防重**：任务在 T2 claim 时生成一次性 `nonce` 写入 ledger；回传 Issue 必须携带同一 `nonce`。nonce 一次性消费，重复 nonce 判为重放并拒绝。**【V3.1 D-3】生成/传递/绑定/持久化防重细则见 §5.5。**
4. **签名验证**：回传内容按规范化 JSON（键排序、UTF-8、无冗余空白）计算 `HMAC-SHA256(secret, canonical_json)`，密钥为专用回传验签 secret（`GROK_RESULT_HMAC_SECRET`，用户配置，不入代码/日志）；签名缺失或不匹配 → 不可信。**【V3.1 D-3】密钥分发/存储/轮换/撤销细则见 §5.6；Grok 侧密钥存储能力见 §5.7。**

附加：时间窗口校验（`completed_at` 与接收时刻差在允许窗口内，防重放）；`status ∈ {executing, success, failed}` 合法校验。

### 5.3 不可信来文处置

- 任一要素不满足 → 判定“回传不可信” → **不得**迁移到 `EXECUTED_SUCCESS`/`EXECUTED_FAILED`；按当前状态落 `RESULT_UNKNOWN` 或维持非终态等待人工。
- **共享账号**与**未签名 Issue** 明确列为不可信，**不得作为可信执行完成证据**（硬规则 R-C4-1）。
- 不可信来文只产生安全告警（计数 + 摘要），不输出原始 Issue 内容。

### 5.4 C-4 测试用例

| 用例 | 输入 | 预期 |
|---|---|---|
| TC-C4-01 | 专用账号 + 合法签名 + 绑定 + 新 nonce + success | `EXECUTED_SUCCESS` |
| TC-C4-02 | 共享账号，其余合法 | 不可信 → `RESULT_UNKNOWN`，不置信 |
| TC-C4-03 | 未签名 Issue | 不可信 → `RESULT_UNKNOWN`，R-C4-1 |
| TC-C4-04 | 签名错误（密钥不符） | 不可信，告警 |
| TC-C4-05 | `msg_id` 与 ledger 不匹配 | 绑定失败，不置信 |
| TC-C4-06 | nonce 重复使用（重放） | 拒绝，告警 |
| TC-C4-07 | `completed_at` 超窗口 | 拒绝 |
| TC-C4-08 | `status` 非法值 | 拒绝 |
| TC-C4-09 | 合法 executing 回传 | `REQUEST_ACCEPTED → EXECUTING` |
| TC-C4-10 | 人工伪造 Issue（无专用 secret） | 验签失败，不置信 |
| **TC-D3-01** | **【V3.1 D-3】nonce 格式/随机性（256bit CSPRNG）** | **长度合规、不可预测、无碰撞** |
| **TC-D3-02** | **nonce 与 msg_id/task_id/ref_commit/claim_epoch 任一绑定不符** | **拒绝，告警** |
| **TC-D3-03** | **同一 nonce 二次回传（消费后重放）** | **拒绝，状态不变，告警** |
| **TC-D3-04** | **unknown nonce（ledger 无记录）** | **拒绝** |
| **TC-D3-05** | **attempt+1 生成新 nonce，旧 nonce 再回传** | **旧 nonce 失效被拒** |
| **TC-D3-06** | **合法签名验签通过** | **可用于状态迁移** |
| **TC-D3-07** | **签名缺失/错误** | **不可信，R-C4-1** |
| **TC-D3-08** | **密钥轮换后旧 kid 过渡期内验签** | **按 kid 选 secret，过渡期内有效、过期拒绝** |
| **TC-D3-09** | **密钥撤销后旧 kid 签名** | **拒绝** |
| **TC-D3-10** | **Grok 无安全密钥存储能力** | **P-D3-BLOCK 触发，阶段 3/正式业务禁止启动** |
| **TC-D3-11** | **密钥泄露检测（日志/Issue/outbox/ledger 扫描）** | **零命中；命中则立即撤销 + 轮换** |

### 5.5 【V3.1 修订 D-3】nonce 全生命周期与持久化防重

**四阶段定义**

| 阶段 | 机制 | 细节 |
|---|---|---|
| **生成** | T2 claim 时由 CSPRNG 生成 | 256-bit（如 `secrets.token_hex(32)`），与 `claim_epoch` 同时写入 ledger；每次 attempt 生成**新 nonce**，永不复用 |
| **传递** | 派单请求 → Grok → 回传 Issue | nonce 作为派单 payload 字段送达 Grok，要求在回传 Issue 中**原样携带**；nonce 必须纳入 HMAC 签名覆盖范围（§5.6），防止传输中被篡改 |
| **绑定** | 与任务身份强绑定 | ledger 记录 `nonce → {msg_id, task_id, ref_commit, claim_epoch, issued_at}`；回传时四字段须全部匹配，任一不符判不可信（TC-D3-02） |
| **持久化防重** | ledger 中 nonce 状态机 | `issued`（已签发）→ `consumed`（已消费）；消费与状态迁移到终态在**同一 CAS** 原子完成；重复/未知 nonce 一律拒绝并告警（TC-D3-03/04） |

**不变量**
- **I-D3-1**：nonce 一次性——同一 nonce 最多消费一次；`consumed` 后任何回传均判重放。
- **I-D3-2**：nonce 与 claim epoch 同步失效——epoch 被 fence（§3.7）时旧 nonce 一并作废（TC-D2-06/TC-D3-05）。
- **I-D3-3**：nonce 保留期 ≥ 回传时间窗口 + 审计期（建议 ≥ 90 天），防止窗口外重放；到期清理需 GPT 授权。
- **I-D3-4**：nonce 只作防重与绑定，**不作密钥**；不得从 nonce 推导 HMAC 密钥。

### 5.6 【V3.1 修订 D-3】HMAC 密钥安全分发 / 存储 / 轮换 / 撤销

| 环节 | 方案 | 硬约束 |
|---|---|---|
| **分发** | 用户通过 GitHub Repository Secrets 配置 `GROK_RESULT_HMAC_SECRET`（≥32 字节随机）；Grok 侧同一 secret 由用户/管理员经**带外安全渠道**提供 | 不经 Issue/代码/日志/对话正文传递；本轮**不配置任何密钥** |
| **存储** | GitHub Actions 运行时仅注入验签步骤环境；Grok 侧须有安全密钥存储（见 §5.7） | 不入代码库、不入 ledger、不入 outbox、不入日志、不入工件 |
| **使用** | 仅用于 `HMAC-SHA256(secret, canonical_json)` 验签；canonical = 键排序 + UTF-8 + 无冗余空白；支持 `kid` 版本号 | 密钥不用于加密、不用于派生 nonce；签名覆盖 nonce 与全部绑定字段 |
| **轮换** | 每 90 天例行轮换 + 泄露立即轮换；采用 `kid` 版本，新旧 secret 并存过渡期（建议 ≤24h） | 过渡期后旧 `kid` 必须拒绝；轮换过程留审计记录 |
| **撤销** | 移除 Secret + 标记 `kid` 失效 + 该 `kid` 的所有回传一律拒绝 | 撤销后旧签名即刻失效；须有“撤销后是否有在途任务”的核查 |

**关键规则 R-D3-1**：`GROK_RESULT_HMAC_SECRET` 是验签信任根。任何密钥泄露迹象（日志/Issue/outbox/ledger 命中，TC-D3-11）→ 立即撤销 + 轮换 + 对受影响时间窗内的终态任务发起人工复核。

### 5.7 【V3.1 修订 D-3】Grok 侧安全密钥存储能力 —— 实施阻断项 P-D3-BLOCK

**问题**：可信回传要求 Grok 侧用 HMAC secret 对回传签名（§5.6）。这要求 **Grok 具备安全存储该 secret 的能力**（能安全保管、按需签名、不泄露到对话/日志/上下文）。若 Grok 只能在对话中明文持有密钥、无安全的密钥管理、或无法保证密钥不进入日志/上下文，则**无法产生可信签名** → 可信回传通道不成立 → 无法以回传作为执行完成证据（违反 B-2）。

**硬规则**
- **不得假设 Grok 具备安全密钥存储能力**。本轮无任何独立证据证明该能力；MUSE-15 有条件通过与 GPT 指令均未给出该能力的验证材料。
- **P-D3-BLOCK（新增实施阻断项）**：在下列条件全部满足前，该阻断项保持 OPEN：
  1. 取得 Grok 侧安全密钥存储的**书面说明或实测证据**（由 GPT/Muse 锚定），证明 secret 可安全保管、按需签名、不泄露；
  2. §5.6 的分发/存储/轮换/撤销流程在 Grok 侧可落地；
  3. 合成密钥的端到端验签测试（TC-D3-06/08/09/11）在本地与云端模拟阶段全绿。
- P-D3-BLOCK 未闭合 → **阶段 3（受控真实通信）不得启动**，**正式业务不得启用**；即使已有单独授权也不得绕过（TC-C3-06/TC-D3-10）。

**诚实标注**：本轮未验证 Grok 的密钥存储能力，因此将其列为阻断项而非可用能力；这**不是**对 Grok 能力的否定结论，而是“证据不足即不假设可用”的合规前置。

---

## 6. 保留项与附加要求（保持不变）

### 6.1 保留 B-2（执行状态）—— 已通过，不退化

- HTTP 2xx 只代表“请求已接收”，绝不作为任务完成依据；执行结果以可信回传为证据。
- 该原则在 V3.1 中由 §3.1 状态枚举、§3.2 分类依据、R-C2-1/R-C2-2/R-C2-3 完整继承并强化。

### 6.2 保留 B-4（权限隔离）—— 已通过，不退化

- `contents: write` 是**仓库级**权限，不能当作分支级权限；默认 `GITHUB_TOKEN` 恒 `contents: read`。
- 写操作使用最小范围 fine-grained PAT；分支保护为防御纵深而非权限替代。
- V3.1 沿用 §6.3 权限矩阵，未做任何放宽。

### 6.3 独立私有状态仓库：实施条件 + 权限矩阵（保持不变）

**实施前置条件（全部满足方可建仓，本轮不建）**
1. GPT 单独授权建仓（仓库名、可见性、所有者）。
2. §4 三阶段验证全部通过，R-CAS-01 关闭。
3. 专用 fine-grained PAT 由用户生成并配置为 Secret（仅该私有仓库 `contents: write`，短有效期，可审计、可撤销）。
4. 回传报告落账位置裁决（私有仓 vs 主仓）由 GPT 明确。
5. 分支保护、轮换/撤销流程、跨仓库 CAS 失败处理方案就绪。
6. 不增加服务器、不增加付费服务。

**操作级权限矩阵**

| 操作 | 所需权限 | 载体 | 仓库范围 | 隔离说明 |
|---|---|---|---|---|
| 读取 outbox / 全量扫描 | `contents: read` | 默认 `GITHUB_TOKEN` | 主仓 | 只读 |
| 校验载荷 / schema | 无 GitHub 权限 | 计算 | — | 纯函数 |
| 巡检只读扫描 | `contents: read` | 默认 `GITHUB_TOKEN` | 主仓 | 只读 |
| 写 ledger（CAS） | `contents: write` | 专用 fine-grained PAT | 仅私有状态仓 | 与主仓解耦，杜绝误写 main/trigger |
| 写回传报告/结果 | `contents: write` | 专用 fine-grained PAT | 仅私有状态仓（或按裁决） | 同上 |
| 验签 secret 读取 | Secret 注入 | `GROK_RESULT_HMAC_SECRET` | — | 仅在验签步骤环境可见 |
| 调用 Grok Webhook | 无 GitHub 权限 | `GROK_WEBHOOK_TOKEN` | — | 与 GitHub 权限无关 |
| 触发巡检 | `actions: write`（可选） | `workflow_dispatch` | 主仓 | 仅人工触发 |

- 不使用 `write-all`；不引入第三方 Action；PAT 不用于读取；主仓 `GITHUB_TOKEN` 永不提升为 `write`。

---

## 7. 阻断项 / 修订 / 测试用例 / 验收证据 逐项对应表

| 阻断项/要求 | 修订内容（章节） | 测试用例 | 验收证据 |
|---|---|---|---|
| C-1 巡检可靠性 | §2 默认分支部署、三重风险、漏跑检测、补偿扫描、告警 | TC-C1-01~06 | 巡检心跳摘要、gap 记录、告警计数、补偿扫描日志（安全态） |
| C-2 状态机一致性 | §3.1 枚举、§3.2 分类、§3.3 迁移表、§3.4 超时、§3.5 伪代码 | TC-C2-01~20 | 状态机单测报告、迁移覆盖矩阵、分类依据表核验 |
| C-3 解除循环依赖 | §4 三阶段 + §8 关闭路径 | TC-C3-01~05 | 三阶段各自证据、门禁检查记录、授权编号记录 |
| C-4 回传通道 | §5 Issue 通道 + 四要素 + R-C4-1 | TC-C4-01~10 | 验签/nonce/绑定/作者白名单单测报告、合成 Issue 证据 |
| 附1 保留 B-2 | §3.1/§3.2/R-C2-1/R-C2-2/R-C2-3 | TC-C2-03~09 | V2/V3 既有通过项 + 本轮未退化核验 |
| 附1 保留 B-4 | §6.2/§6.3 权限矩阵 | 权限矩阵核验 | 既有通过项 + 矩阵逐行核验 |
| 附2 私有仓实施条件+权限矩阵 | §6.3 | 矩阵逐行核验 | 实施条件清单勾稽表 |
| **【V3.1 D-1】回传迁移补齐** | **§3.2 R-C2-3、§3.3 T21–T29、§3.4** | **TC-C2-17/21~27** | **迁移表—用例一一对应核验表，无悬空用例** |
| **【V3.1 D-2】CLAIMING 超时/崩溃恢复** | **§3.4 T30、§3.5 I-C2-5、§3.7 fencing token** | **TC-D2-01~06、TC-C2-02/15** | **旧 epoch fence 单测、并发 claim 单测、超时迁移报告** |
| **【V3.1 D-3】nonce 与 HMAC 密钥全生命周期** | **§5.2、§5.5、§5.6、§5.7 P-D3-BLOCK** | **TC-D3-01~11、TC-C3-06、TC-C4-06** | **nonce 状态机单测、验签/轮换/撤销单测、Grok 密钥存储证据（待锚定）** |
| 附3 逐项对应表 | §7（本表） | — | 本表完整性由 Muse 复核 |
| R-CAS-01 关闭 | §4.2/§8 | TC-C3-01~06 | 三阶段全绿证据 + Muse + GPT 批准 |
| **P-D3-BLOCK 关闭（新增）** | **§5.7** | **TC-D3-10/TC-C3-06** | **Grok 密钥存储能力证据 + 端到端验签全绿 + Muse/GPT 锚定** |

---

## 8. R-CAS-01 状态与关闭路径（保持不变，补一句阻断项）

- **当前状态：未关闭（OPEN）**。本轮不执行任何验证、不提升权限、不配置密钥、不触发 Webhook。
- **关闭路径**：阶段 1 全绿 → 阶段 2 全绿 →（单独授权 + 安全条件 + **P-D3-BLOCK 闭合**）阶段 3 全绿 → Muse 复核 → GPT 批准。见 §4.2。
- **不宣称**：未取得三阶段证据前，不宣称并发安全、原子防重、任务可靠性或结果判定已解决。
- **正式业务**：R-CAS-01 关闭后仍需 GPT 另行授权方可开启；本轮及 R-CAS-01 关闭本身均不开启正式业务。
- **【V3.1】P-D3-BLOCK**：Grok 侧安全密钥存储能力未闭合前，阶段 3 与正式业务均不得启动（§5.7）；该阻断项独立于 R-CAS-01 的三阶段架构，但同为上线硬前置。

---

## 9. 上线前置条件总表（V3.1 更新）

| 编号 | 前置条件 | 状态 |
|---|---|---|
| P0 | Muse MUSE-15 D-1~D-3 定向复审通过 | 待复审 |
| P1 | R-CAS-01 三阶段全绿 + 关闭 | 未关闭 |
| P2 | “Grok Issue 回传通道已验证”证据锚定 | 待锚定 |
| P3 | 回传可信四要素（签名/绑定/nonce/作者白名单）实测通过 | 未实测 |
| P4 | 默认分支巡检 workflow 部署（需单独授权） | 未部署 |
| P5 | 漏跑检测/补偿扫描/告警实测通过 | 未实测 |
| P6 | Secrets 用户配置（Webhook token + HMAC secret） | 未配置 |
| P7 | 权限矩阵落地（最小权限 + 分支保护） | 未实施 |
| P8 | 私有状态仓库裁决 + 建仓（若采用） | 待裁决 |
| P9 | ledger 建立 | 未创建 |
| P10 | 受控真实通信验证（阶段 3，单独授权） | 未执行 |
| P11 | Muse 独立审核通过 | 待审 |
| P12 | GPT 最终批准 | 待批 |
| **P-D3-BLOCK** | **【V3.1 D-3】Grok 侧安全密钥存储能力证据 + 端到端验签全绿** | **未闭合（OPEN）** |

---

## 10. 本轮边界确认

- 本轮**未修改任何运行代码**。
- 本轮**未修改 main**。
- 本轮**未修改任何工作流配置**。
- 本轮**未配置任何 Secrets / 密钥**。
- 本轮**未创建私有仓库**、未创建 ledger、未新增 outbox 文件。
- 本轮**未调用真实 Webhook**、未触发任何工作流。
- 本轮**仅写入一个文档**：`docs/gpt-20261203-24-WB-22/DESIGN_GROK_FORMAL_DISPATCH_V3_1.md`，目标分支 `design/cloud-hub-grok`。
- 保留 B-2、B-4 及 C-1~C-4 全部已通过内容；R-CAS-01 继续保持未关闭；新增 P-D3-BLOCK 未闭合。
- **不宣称**任何并发、防重（含 fencing）、任务可靠性、结果判定、回传可信性或 Grok 密钥存储能力已解决——均为设计，待实施与验证。

---

## 11. 交付与后续审阅建议

- 交付物：本 V3.1 设计文档（归档于 `design/cloud-hub-grok`）。
- 请 Muse **定向复审 D-1 至 D-3**：
  1. **D-1**：§3.3 的 T21–T29 是否完整补齐 `REQUEST_REJECTED` / `RESULT_UNKNOWN` 收到可信回传的迁移；§3.6 的 TC-C2-17/21~27 是否与迁移表一一对应、无悬空；R-C2-3 的 `CALLBACK_ELIGIBLE` 集合是否自洽。
  2. **D-2**：§3.7 的 claim epoch / fence 机制是否真正阻止旧执行者恢复后重复发送；§3.4 T30 为何不回 `QUEUED`；TC-D2-01~06 是否覆盖崩溃/超时/并发场景。
  3. **D-3**：§5.5 nonce 四阶段（生成/传递/绑定/持久化防重）是否完备；§5.6 HMAC 密钥分发/存储/轮换/撤销是否可落地；§5.7 是否将“Grok 无安全密钥存储能力”正确标为实施阻断项（P-D3-BLOCK），且未假设其可用。
  4. 其余已通过内容（B-2、B-4、C-1~C-4）是否确实保持不变、未退化。
  5. 全文是否严守“仅设计、未实施、未配置密钥、未触发 Webhook、未宣称可靠性已解决”。

**提交 Muse 定向复审 D-1 至 D-3，GPT 最终裁决。在此之前不进入任何实施动作。**
