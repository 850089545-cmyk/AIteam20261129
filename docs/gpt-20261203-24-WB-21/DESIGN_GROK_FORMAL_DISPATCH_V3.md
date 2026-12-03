# Grok 正式自动派单安全实施方案 V3（GPT-20261203-24-WB-21，设计修订稿）

> 本稿根据 Muse MUSE-14 复审结论对 V2 设计退回修订而成。
> 目标文件：`docs/gpt-20261203-24-WB-21/DESIGN_GROK_FORMAL_DISPATCH_V3.md`
> 目标分支：`design/cloud-hub-grok`（仅文档归档；不改运行代码、main、工作流配置、Secrets；不创建私有仓库；不触发真实 Webhook）。
> **保留已通过的 B-2、B-4**。R-CAS-01 继续保持**未关闭**，但按 C-3 拆分为三阶段验收路径。
> 本轮**仅设计修订及文档归档**。

---

## 0. 修订结论摘要（供 Muse / GPT 快速定位）

| 编号 | Muse 结论（GPT 转述） | V3 处置 | 章节 |
|---|---|---|---|
| C-1 | 巡检可靠性：需默认分支部署方案，考虑调度延迟/丢弃/自动停用，需漏跑检测+补偿扫描+告警，不得承诺绝对可靠 | 给出默认分支部署约束、三重风险分析、漏跑检测算法、补偿扫描、安全告警；明确 best-effort 不承诺 | §2 |
| C-2 | 状态机一致性：统一状态名/迁移/伪代码/超时，明确 4xx/5xx/超时/未知分类，补完整迁移表+测试用例 | 单一权威状态枚举 + 统一分类依据 + 完整迁移表 + 统一扫描伪代码 + 测试用例表 | §3 |
| C-3 | 解除循环依赖：R-CAS-01 拆三阶段，允许单独授权受控测试，全通过才关闭，正式业务仍禁开 | 本地/云端模拟/受控真实通信三阶段；明确各阶段授权与门禁；解除 V2 循环；正式业务另授权 | §4、§8 |
| C-4 | 回传通道：优先复用已验证的 Grok GitHub Issue 通道；签名/任务绑定/nonce/身份验证；共享账号和未签名 Issue 不可信 | Issue 回传来信可信性四要素 + 验签/nonce/绑定/作者白名单；共享账号与未签名一律不置信 | §5 |
| 附1 | 保留 B-2、B-4 | 原样保留并映射到统一状态表与权限矩阵 | §6.1、§6.2 |
| 附2 | 私有状态仓库实施条件 + 权限矩阵 | 补实施前置条件清单 + 操作级权限矩阵 | §6.3 |
| 附3 | 阻断项-修订-测试用例-验收证据逐项对应表 | 建立全覆盖对应表 | §7 |

R-CAS-01：状态**未关闭**；关闭路径见 §8；正式业务开启是独立授权，不在本轮、也不在 R-CAS-01 关闭范围内。

---

## 1. 范围、定位与基线

### 1.1 本轮边界（硬约束）

- **仅设计修订 + 文档归档**。不修改运行代码、不修改 main、不修改工作流配置、不配置 Secrets、不创建私有仓库、不触发真实 Webhook、不触发任何工作流。
- 唯一写入：`design/cloud-hub-grok` 分支的 `docs/gpt-20261203-24-WB-21/DESIGN_GROK_FORMAL_DISPATCH_V3.md`。
- 目标仍是 GitHub 云端方案，不新增服务器、不新增付费服务。
- **证据诚实原则**：凡本轮未取得独立证据的事实（如“Grok GitHub Issue 回传通道已验证”），一律显式标注其来源与待锚定状态，不据此豁免任何安全前置条件。

### 1.2 只读核验基线

| 项目 | 状态（本轮核验） |
|---|---|
| 归档分支 | `design/cloud-hub-grok` |
| 分支 HEAD | `030e8eff7cccae51a7d50026c6a4a3bf6409c8d6`（WB-20 上传 V2 设计） |
| 目标文件 | `docs/gpt-20261203-24-WB-21/DESIGN_GROK_FORMAL_DISPATCH_V3.md`（上传前不存在） |
| 运行分支 | `dispatch/trigger`，HEAD `10e638638ca0c60ba80480b90b3839fbb19cc3d9` |
| 运行工作流 | `DRY_RUN: 'true'`，`permissions: contents: read`（本轮不改） |
| main | `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`（未变，本轮不改） |
| R-CAS-01 | **未关闭**（上线硬阻断项，继续保留） |

### 1.3 关于“已验证的 Grok GitHub Issue 回传通道”的证据定位

- GPT-20261203-24-WB-21 指令陈述该通道“已经验证”。本轮对本地工作区与历史会话做只读检索，**未找到该验证的独立证据原文**（无报告编号、无时间点、无哈希锚点）。
- 因此 V3 将其列为**首选候选回传通道**，但其“已验证”结论**需由 Muse / GPT 在复审时锚定具体证据**；在证据锚定前，§5 定义的签名、任务编号绑定、nonce 防重、身份验证机制**仍是上线硬前置**，不得以“已验证”为由豁免。
- 同理，MUSE-14 复审结论原文本轮亦未独立取得，按指令转述的 C-1~C-4 逐项落实。

---

## 2. C-1：巡检可靠性 —— 默认分支部署、漏跑检测、补偿扫描与告警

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
| 可信回传 success | §5 四项可信性全通过且 `status=success` | `REQUEST_ACCEPTED|EXECUTING → EXECUTED_SUCCESS` | `RESULT_REPORT_SUCCESS` | 是 |
| 可信回传 failed | 同上 `status=failed` | `→ EXECUTED_FAILED` | `RESULT_REPORT_FAILED` | 是 |
| 可信回传 executing | 同上 `status=executing` | `REQUEST_ACCEPTED → EXECUTING` | `RESULT_REPORT_EXECUTING` | 否 |

- **关键规则 R-C2-1**：4xx/5xx 仅为“请求层被拒”，**不等于业务执行失败**；业务终态只能由可信回传决定。4xx/5xx 下不自动重发（防重），需人工裁决。
- **关键规则 R-C2-2**：有状态码（2xx/4xx/5xx）与无状态码（超时/网络失败）是不同类别；后者直接进 `RESULT_UNKNOWN`，不进 `REQUEST_REJECTED`。

### 3.3 完整状态迁移表

| # | 当前状态 | 触发事件 | 目标状态 | 证据/字段写入 |
|---|---|---|---|---|
| T1 | （无记录） | 全量扫描发现有效 outbox | `QUEUED` | entry 初始化 |
| T2 | `QUEUED` | CAS claim 成功 | `CLAIMING` | run_id, nonce, claim_time |
| T3 | `CLAIMING` | 进入发送 | `SENDING` | send_time, timeout_at |
| T4 | `SENDING` | HTTP 2xx | `REQUEST_ACCEPTED` | reason=HTTP_2XX, timeout_at 重置 |
| T5 | `SENDING` | HTTP 4xx | `REQUEST_REJECTED` | reason=HTTP_4XX |
| T6 | `SENDING` | HTTP 5xx | `REQUEST_REJECTED` | reason=HTTP_5XX |
| T7 | `SENDING` | 网络超时/失败 | `RESULT_UNKNOWN` | reason=NETWORK_TIMEOUT/ERROR |
| T8 | `REQUEST_ACCEPTED` | 可信回传 executing | `EXECUTING` | result_evidence, timeout_at 重置 |
| T9 | `REQUEST_ACCEPTED` | 可信回传 success | `EXECUTED_SUCCESS` | result_evidence | 
| T10 | `REQUEST_ACCEPTED` | 可信回传 failed | `EXECUTED_FAILED` | result_evidence |
| T11 | `EXECUTING` | 可信回传 success | `EXECUTED_SUCCESS` | result_evidence |
| T12 | `EXECUTING` | 可信回传 failed | `EXECUTED_FAILED` | result_evidence |
| T13 | `REQUEST_ACCEPTED` | 回传超时（§3.4） | `RESULT_UNKNOWN` | reason=NO_RESULT_TIMEOUT |
| T14 | `EXECUTING` | 回传超时（§3.4） | `RESULT_UNKNOWN` | reason=NO_RESULT_TIMEOUT |
| T15 | `RESULT_UNKNOWN` | 超时升级（§3.4） | `NEEDS_GPT_DECISION` | 告警标记 |
| T16 | `REQUEST_REJECTED` | 超时升级 | `NEEDS_GPT_DECISION` | 告警标记 |
| T17 | 任一非终态 | GPT 显式取消 | `CANCELLED` | 裁决记录 |
| T18 | `NEEDS_GPT_DECISION` | GPT 裁决补录可信回传 success | `EXECUTED_SUCCESS` | 裁决记录+证据 |
| T19 | `NEEDS_GPT_DECISION` | GPT 授权 attempt+1 | `QUEUED`（新 attempt 文件） | 授权记录 |
| T20 | 任一终态 | 再次出现同 msg_id outbox | 跳过（不发） | 无 |

### 3.4 统一超时处理

| 状态 | 超时上限（实施时钉定，V3 给建议值） | 超时后迁移 | 不变量 |
|---|---|---|---|
| `SENDING` | 2 min | T7 `RESULT_UNKNOWN` | 只迁移+停止 |
| `REQUEST_ACCEPTED` | 30 min | T13 `RESULT_UNKNOWN` | 只迁移+停止 |
| `EXECUTING` | 4 h | T14 `RESULT_UNKNOWN` | 只迁移+停止 |
| `RESULT_UNKNOWN` | 24 h | T15 `NEEDS_GPT_DECISION` | 不自动重发 |
| `REQUEST_REJECTED` | 24 h | T16 `NEEDS_GPT_DECISION` | 不自动重发 |

- 超时只触发状态迁移与停止，**绝不触发重新发送**；`timeout_at` 为写入 ledger 的绝对时刻。
- 收到可信回传时重置 `timeout_at`（T8/T9/T10/T11/T12），避免误判。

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

### 3.6 C-2 测试用例（迁移全覆盖）

| 用例 | 覆盖迁移 | 输入 | 预期 |
|---|---|---|---|
| TC-C2-01 | T1 | 有效 outbox、无 ledger 记录 | `QUEUED` |
| TC-C2-02 | T2 | `QUEUED` + CAS 成功 | `CLAIMING`，写入 nonce |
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
| TC-C2-15 | T19 | 授权 attempt+1 | 新 `QUEUED`，旧终态不变 |
| TC-C2-16 | T20 | 终态 msg_id 再现 | 跳过，`SENT_COUNT` 不增 |
| TC-C2-17 | R-C2-1 | 4xx + 回传 success | 先 `REQUEST_REJECTED`，回传后 `EXECUTED_SUCCESS`，不重发 |
| TC-C2-18 | R-C2-2 | 超时（无状态码） | 落 `RESULT_UNKNOWN` 而非 `REQUEST_REJECTED` |
| TC-C2-19 | I-C2-2 | 重复扫描 | 不重复发送 |
| TC-C2-20 | I-C2-3 | 修改 timeout_at | 迁移随绝对时刻变化，无隐式时钟 |

---

## 4. C-3：解除循环依赖 —— R-CAS-01 三阶段验收

### 4.1 V2 的循环依赖（问题根因）

V2 中：关闭 R-CAS-01 需要“云端真实并发冒烟”（V2 §7.2 第 3 项），而真实冒烟又被列为上线前置条件 P1“R-CAS-01 已闭合”——形成“要先关闭才能测试、要先测试才能关闭”的死锁。V3 以三阶段路径解除：把“受控真实通信验证”定义为 R-CAS-01 关闭**过程中的一个阶段**，其执行依据是单独授权，而非 R-CAS-01 预先关闭。

### 4.2 三阶段验收路径

**阶段 1 — 本地验证（无需云端、无需额外授权、零外部风险）**

- CAS 单元：stale SHA 失败、并发单写者、终态跳过、`attempt+1` 允许。
- 状态机单元：§3.6 全部 20 个用例。
- 扫描器单元：§2.6、§3.6 不变量。
- 回传可信性单元（合成密钥/合成 Issue，**不用真实凭据**）：§5 验签、绑定、nonce、作者白名单。
- 通过标准：全绿；产出本地证据（报告 + 哈希）。

**阶段 2 — 云端模拟验证（隔离分支、`DRY_RUN=true`、不调真实 Webhook）**

- claim-only 并发：两个 `workflow_dispatch` 并发同一 `msg_id`，仅一个 `CLAIMING` 成功，另一个安全跳过。
- 全量扫描与漏跑检测在隔离分支运行（只读 + 安全告警）。
- 回传通道模拟：用**合成签名**的模拟 Issue 验证验签/nonce/绑定失败分支，不触发真实 Grok、不使用共享账号。
- 通过标准：全绿；产出云端日志证据（仅安全状态/计数/摘要）。

**阶段 3 — 受控真实通信验证（需 GPT 单独授权 + 安全条件满足）**

- 前置：阶段 1、2 全绿；Muse 复审通过；GPT 下发**单独编号授权**；Secrets 由用户配置；§6 权限矩阵落地；§6.3 私有状态仓库裁决完成（若采用）；§5 回传可信机制实测通过；证据锚定完成。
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

---

## 5. C-4：回传通道 —— 优先复用 Grok GitHub Issue 通道与可信性机制

### 5.1 通道选择（优先复用，证据待锚定）

- **首选**：复用 GPT 指令所述“已经验证”的 Grok GitHub Issue 回传通道——Grok 侧执行完毕后，以 Issue（评论或新 Issue）回传结构化结果。
- 证据定位见 §1.3：该“已验证”结论本轮未独立取得证据原文，**待 Muse/GPT 复审锚定**；在锚定前，下列可信性机制均为上线硬前置，不因“已验证”而豁免。
- 备选（仅在 Issue 通道不可用时评估，本轮不实施）：只读查询 Grok 状态 API / 带签名回执文件。**不使用**共享账号、不使用未签名 Issue、不使用邮件正文自然语言作为执行结果证据。

### 5.2 来文可信性四要素（全部满足才可用于状态迁移）

1. **作者身份验证**：回传 Issue 作者必须是 Grok 侧**专用机器人账号**（白名单钉定），且该账号不得是多人共用的共享账号。共享账号发布的 Issue **一律不可信**。
2. **任务编号绑定**：Issue 必须携带 `msg_id`，且该 `msg_id` 与 ledger 中处于 `SENDING`/`REQUEST_ACCEPTED`/`EXECUTING` 的记录精确匹配；标题/正文还要绑定 `task_id` 与 `ref_commit`。绑定不符 → 不可信。
3. **nonce 防重**：任务在 T2 claim 时生成一次性 `nonce` 写入 ledger；回传 Issue 必须携带同一 `nonce`。nonce 一次性消费，重复 nonce 判为重放并拒绝。
4. **签名验证**：回传内容按规范化 JSON（键排序、UTF-8、无冗余空白）计算 `HMAC-SHA256(secret, canonical_json)`，密钥为专用回传验签 secret（`GROK_RESULT_HMAC_SECRET`，用户配置，不入代码/日志）；签名缺失或不匹配 → 不可信。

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

---

## 6. 保留项与附加要求

### 6.1 保留 B-2（执行状态）—— 已通过，不退化

- HTTP 2xx 只代表“请求已接收”，绝不作为任务完成依据；执行结果以可信回传为证据。
- 该原则在 V3 中由 §3.1 状态枚举、§3.2 分类依据、R-C2-1/R-C2-2 完整继承并强化。

### 6.2 保留 B-4（权限隔离）—— 已通过，不退化

- `contents: write` 是**仓库级**权限，不能当作分支级权限；默认 `GITHUB_TOKEN` 恒 `contents: read`。
- 写操作使用最小范围 fine-grained PAT；分支保护为防御纵深而非权限替代。
- V3 在 §6.3 以权限矩阵形式固化，未做任何放宽。

### 6.3 独立私有状态仓库：实施条件 + 权限矩阵（新增）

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
| C-4 回传通道 | §5 Issue 通道 + 四要素 + R-C4-1 | TC-C4-01~10 | 验签/nonce/绑定/作者白名单单测报告、合成 Issue 证据（复核后） |
| 附1 保留 B-2 | §3.1/§3.2/R-C2-1/R-C2-2 | TC-C2-03~09 | V2 既有通过项 + 本轮未退化核验 |
| 附1 保留 B-4 | §6.2/§6.3 权限矩阵 | 权限矩阵核验 | V2 既有通过项 + 矩阵逐行核验 |
| 附2 私有仓实施条件+权限矩阵 | §6.3 | 矩阵逐行核验 | 实施条件清单勾稽表 |
| 附3 逐项对应表 | §7（本表） | — | 本表完整性由 Muse 复核 |
| R-CAS-01 关闭 | §4.2/§8 | TC-C3-01~05 | 三阶段全绿证据 + Muse + GPT 批准 |

---

## 8. R-CAS-01 状态与关闭路径

- **当前状态：未关闭（OPEN）**。本轮不执行任何验证、不提升权限、不触发 Webhook。
- **关闭路径**：阶段 1 全绿 → 阶段 2 全绿 →（单独授权 + 安全条件）阶段 3 全绿 → Muse 复核 → GPT 批准。见 §4.2。
- **不宣称**：未取得三阶段证据前，不宣称并发安全、原子防重、任务可靠性或结果判定已解决。
- **正式业务**：R-CAS-01 关闭后仍需 GPT 另行授权方可开启；本轮及 R-CAS-01 关闭本身均不开启正式业务。

---

## 9. 上线前置条件总表（V3 更新）

| 编号 | 前置条件 | 状态 |
|---|---|---|
| P0 | Muse MUSE-14 问题 C-1~C-4 全部关闭 | 待复审 |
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

---

## 10. 本轮边界确认

- 本轮**未修改任何运行代码**。
- 本轮**未修改 main**。
- 本轮**未修改任何工作流配置**。
- 本轮**未配置任何 Secrets**。
- 本轮**未创建私有仓库**、未创建 ledger、未新增 outbox 文件。
- 本轮**未调用真实 Webhook**、未触发任何工作流。
- 本轮**仅写入一个文档**：`docs/gpt-20261203-24-WB-21/DESIGN_GROK_FORMAL_DISPATCH_V3.md`，目标分支 `design/cloud-hub-grok`。
- 保留 B-2、B-4；R-CAS-01 继续保持未关闭。
- **不宣称**任何并发、防重、任务可靠性、结果判定或巡检可靠性已解决——均为设计，待实施与验证。

---

## 11. 交付与后续审阅建议

- 交付物：本 V3 设计文档（归档于 `design/cloud-hub-grok`）。
- 请 Muse 重点复核：
  1. §2 默认分支巡检部署是否与“禁止改 main”边界自洽（本轮只设计、实施另授权）；
  2. §2 是否如实不承诺绝对可靠，漏跑检测/补偿扫描/告警是否可执行；
  3. §3 状态枚举是否唯一、分类依据是否明确、迁移表与 20 个用例是否闭合；
  4. §4 三阶段是否真正解除 V2 循环依赖，正式业务是否仍禁止；
  5. §5 四要素是否足以使共享账号/未签名 Issue 不可信；“证据待锚定”标注是否恰当；
  6. §6.3 权限矩阵是否与 B-4 一致、私有仓实施条件是否完备；
  7. §7 对应表是否全覆盖四项阻断 + 三项附加要求；
  8. 全文是否严守“仅设计、未实施、未宣称可靠性已解决”。

**提交 Muse 独立复审，GPT 最终裁决。在此之前不进入任何实施动作。**
