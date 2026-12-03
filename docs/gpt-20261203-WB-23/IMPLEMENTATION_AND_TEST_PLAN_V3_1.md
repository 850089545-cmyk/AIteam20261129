# Grok 正式自动派单 V3.1 实施及测试方案（GPT-20261203-WB-23，方案准备稿）

> 依据：Muse 已完成 MUSE-16 + MUSE-17 合并审核，V3.1 **设计层面通过**（结论由 GPT 指令转述，原文未独立取得）。
> 本轮**仅授权方案准备**；不授权正式实施、真实业务执行或生产部署。
> **R-CAS-01 与 P-D3-BLOCK 必须保持未关闭**；正式业务暂不启用。
> 目标：把 V3.1 的设计结论转化为可执行的实施计划、测试矩阵、验收条件与回滚方案，供 GPT 审批后另行授权实施。

---

## 0. 本轮边界与诚实原则（硬约束）

| 项目 | 本轮状态 |
|---|---|
| 方案准备 | ✅ 本轮唯一产出 |
| 代码实施 | ❌ 未授权，本轮不执行 |
| 真实业务执行 / 生产部署 | ❌ 未授权，本轮不执行 |
| 修改运行代码 / main / 工作流配置 | ❌ 本轮不执行 |
| 配置 Secrets / 密钥 | ❌ 本轮不执行 |
| 调用真实 Webhook / 触发工作流 | ❌ 本轮不执行 |
| 上传 GitHub | ⚠️ 本指令未指定目标分支与路径，按“仅授权方案准备”**本轮不上传**，仅本地产出并呈现，等待 GPT 审批或明确上传授权 |
| R-CAS-01 | **OPEN（未关闭）** |
| P-D3-BLOCK | **OPEN（未关闭）** |

**证据诚实原则**：凡未取得独立证据的能力，一律标注“未验证/暂不支持/待锚定”，不得假设可用，不得据此宣称并发安全、防重、任务可靠性或结果判定已解决。

---

## 1. 基线与事实依据

### 1.1 设计基线

| 项目 | 状态 |
|---|---|
| V3.1 设计文档 | `docs/gpt-20261203-24-WB-22/DESIGN_GROK_FORMAL_DISPATCH_V3_1.md`，commit `1d1d007e12aa21d01614947415075c8d1c46056a`，blob `25ef751f46fedf45e52daf25ee852e8131fac204`，SHA-256 `f37e0f7196364ae076fd1d126fd078c4f6c9c1802be076b21dc78c1b407eb739` |
| `design/cloud-hub-grok` HEAD | `4de6d0257584dadf67e67b6abb2a8db32d9d8088`（GROK-22 能力核查报告归档，父提交 `1d1d007e`） |
| main HEAD | `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`（未变） |
| 运行分支 | `dispatch/trigger`，`grok-dispatch.yml`，`DRY_RUN: 'true'`，`permissions: contents: read`（未变） |
| MUSE-16/17 | 原文未独立取得；“V3.1 设计层通过”按 GPT 指令转述 |

### 1.2 关键事实来源：GROK-22 云端能力核查报告（已归档 `4de6d025`）

该报告直接决定本方案的测试可达性与阻断项状态，必须作为实施前置事实基准：

| 能力 | 结论标签 | 对方案的影响 |
|---|---|---|
| Authorization Bearer 入站鉴权 | **已经实测通过** | 当前入站鉴权沿用 Bearer；密钥在 Grok 安全面板、可轮换、轮换后旧密钥立即失效 |
| Stripe 风格 HMAC-SHA256（`t=`/`v1=`，`set_sender_secret`） | **平台支持但尚未验证** | HMAC 验签测试须先授权实测；不得假设可用 |
| Ed25519 | **暂不支持** | 不得规划 Ed25519 路径 |
| 通用/出站密钥无人值守调用 | **暂不支持** | 不能假设 Grok 运行可持有 HMAC secret 无人值守签名/验签 |
| nonce 接收（Webhook JSON `nonce`，UUID 格式） | **已经实测通过** | 测试可复用已验证的接收路径 |
| nonce 持久化防重 | **部分**：已测去重键是 Issue 标题 `task_id`，**不是 nonce**；平台原生幂等键**暂不支持**；重复 POST 跳过创建**尚未验证**；并发竞态仍存 | V3.1 §5.5 的“nonce 已验证去重主键”须重新定位为**应用层目标能力**，实施时必须以强互斥/ledger CAS 实现，不得依赖 Issue 搜索 |
| GitHub Issue 自动回传（Issue #8） | **已经实测通过**（JOINT-04 验收） | 回传通道可用；但当前为共享账号，不满足 V3.1 §5.2 专用账号白名单 |
| HTTP 200 ≠ 执行成功 | **平台支持但尚未验证**（成功以运行记录/Issue 读回为准） | 强化 B-2：2xx 仅代表请求已接收，与 V3.1 一致 |
| 异常恢复演练（停止/不重试/不绕过） | **平台支持但尚未验证**；被平滑处理的鉴权失败仍可能把运行标为成功 | 崩溃/超时测试须显式验证“停止不重发”，并警惕“假成功” |
| 新建 Issue 唤醒现有 Webhook 任务 | **暂不支持**（现有任务仅响应 Webhook POST，无 issue-opened/created 监听） | 不得设计“靠 Issue 唤醒”的巡检补偿路径 |
| 现行回调任务承接正式派单 | **暂不能**（只接受固定测试编号） | 正式业务需另行授权与改造 |
| 是否需额外服务器 | **已经实测通过**（无需用户自备） | 沿用 GitHub 云端方案，不新增服务器 |
| 每周用量 | 报告时点 Premium 套餐已用 61.2%，额外余额 0 美元 | 压测规模须受控，避免耗尽配额 |

### 1.3 对 V3.1 设计假设的修正提示（实施前必须处理）

1. **P-D3-BLOCK 不因 GROK-22 报告而关闭**：报告明确“通用或出站密钥无人值守调用暂不支持”“HMAC 尚未验证”。V3.1 §5.6 要求 Grok 侧用 HMAC secret 签名回传、WB 侧验签——该能力**未被证明可用**，阻断项保持 OPEN。
2. **共享账号与 R-C4-1 冲突**：Issue #8（云端运行）与 Issue #10（手机端会话）均由账户 `850089545-cmyk` 创建，属共享账号。按 V3.1 R-C4-1，共享账号 Issue **不得作为可信执行完成证据**。过渡期须以 T18 人工裁决兜底（见 §8）。
3. **nonce 防重实现路径调整**：不能以“Issue 标题 task_id 去重”或平台幂等键作为 V3.1 §5.5 的持久化防重实现；必须以 ledger CAS 的 nonce `issued→consumed` 原子迁移实现，并在测试中验证并发竞态（见 §7）。
4. **“假成功”风险**：鉴权失败被平滑处理时运行记录仍可能标为成功，测试须以“可信回传 + ledger 终态”为准，不以运行记录标称成功为准（与 B-2 一致）。

---

## 2. 任务 1：V3.1 代码实施计划

### 2.1 实施阶段与门禁（与 V3.1 §4 三阶段对齐）

| 阶段 | 名称 | 门禁（全部满足方可进入下一阶段） | 本方案对应章节 |
|---|---|---|---|
| S0 | 实施前置 | GPT 单独授权实施；R-CAS-01 与 P-D3-BLOCK 处置裁决；Secrets 配置方案批准；专用账号方案裁决 | §2.2 |
| S1 | 本地实现与单元验证 | 组件实现完成；§3–§7 本地测试全绿；证据完整 | §2.3、§3–§7 |
| S2 | 云端模拟验证（隔离分支、`DRY_RUN=true`） | claim-only 并发、T30 超时、nonce/HMAC 合成测试全绿；无真实 Webhook；日志安全 | §3–§7 |
| S3 | 受控真实通信验证（需单独授权） | S1/S2 全绿 + Muse 复审 + GPT 单独编号授权 + P-D3-BLOCK 闭合 + 权限矩阵落地 | §8、§9 |
| S4 | 上线评审 | S3 全绿 + R-CAS-01 关闭 + GPT 批准正式业务 | §9 |

**实施顺序硬规则**：S0→S1→S2→S3→S4 单向推进；任一步门禁未过即停止，不得跳级；S3 未授权前 `DRY_RUN` 恒 `true`。

### 2.2 S0 实施前置条件清单

| 编号 | 前置条件 | 状态 |
|---|---|---|
| PRE-01 | GPT 下发实施授权（单独编号，明确范围与分支） | 未授权 |
| PRE-02 | R-CAS-01 处置裁决（本方案不关闭） | OPEN |
| PRE-03 | P-D3-BLOCK 裁决：Grok 侧 HMAC 签名/验签能力实测或替代方案 | OPEN |
| PRE-04 | 专用机器人账号（回传 Issue 作者白名单）裁决与创建 | 未裁决 |
| PRE-05 | Secrets 配置责任人与流程（`GROK_WEBHOOK_TOKEN`、`GROK_RESULT_HMAC_SECRET`） | 未配置 |
| PRE-06 | 权限矩阵落地（最小权限 + 分支保护 + PAT/私有状态仓裁决） | 未实施 |
| PRE-07 | 用量预算（避免压测耗尽每周配额） | 未评估 |
| PRE-08 | 回滚方案批准（§10） | 未批准 |

### 2.3 组件实施清单（设计层，非本轮实施）

| 组件 | 职责 | 关键约束 |
|---|---|---|
| `ledger` 状态库 | 任务状态机、claim_epoch、nonce 状态、timeout_at、巡检心跳 | CAS 写；终态不可覆盖；SHA 快照 |
| `full_scan` 扫描器 | 全量未完成任务发现 + 超时推进 + push 仅排序 | 触发源无关；§3.5 伪代码唯一版本 |
| `claim/fence` 模块 | T2 claim、claim_epoch 单调递增、发送前 fence CAS | 旧 epoch 必然失败；§3.7 |
| `result_verifier` | HMAC 验签、任务绑定、nonce 一次性消费、作者白名单 | 四要素全过才可用于终态迁移；§5 |
| `timeout_engine` | CLAIMING/SENDING/REQUEST_ACCEPTED/EXECUTING/RESULT_UNKNOWN 超时推进 | 只迁移+停止，绝不重发 |
| `safe_logger` | 预定义状态/原因码/计数/摘要输出 | 无原始载荷、路径、凭据、msg_id 明文 |
| `human_adjudication` | T18 人工裁决过渡入口（§8） | 人工显式裁决，不自动信任不可信来文 |

### 2.4 实施期日志安全与 DRY_RUN 约束

- 所有实施与测试阶段 `DRY_RUN` 恒 `true`，除 S3 单独授权下临时切换并立即恢复。
- 日志仅输出预定义状态/原因码/计数/摘要；msg_id 仅以 SHA-256 前 16 位表示。
- 测试用例中凡涉及“发送”，在 S1/S2 均为 claim-only 或 dry-run，不产生真实外部请求。

---

## 3. 任务 2：原子 CAS 与 fencing token 并发验证方案

### 3.1 CAS 原语定义（验证对象）

- **CAS 语义**：对 ledger 中某 `msg_id` 记录，写入时携带读到的原始 snapshot SHA；仅当远端当前 SHA 仍等于该值时写入成功，否则失败（409 语义，单次不重试）。
- **fencing token（claim_epoch）**：每次 T2 claim 生成单调递增 epoch，写入 ledger；发送前 fence 检查与 `CLAIMING→SENDING` 置于同一 CAS；旧 epoch 持有者 CAS 必失败。

### 3.2 验证目标

| 目标 | 断言 |
|---|---|
| CAS 原子性 | 并发写同一记录，仅一个成功；其余失败且不重试、不覆盖 |
| stale SHA 拒绝 | 使用过期 SHA 写入必失败 |
| fencing 有效性 | 旧 epoch 无法进入 `SENDING`，无法发送 |
| 终态不可覆盖 | 终态记录不接受任何写回（除显式裁决且留痕） |
| 单次不重试 | 409 后不自动重试，停止并输出安全原因码 |

### 3.3 并发验证矩阵

| 用例 | 场景 | 注入方式 | 预期 |
|---|---|---|---|
| TC-CAS-01 | 两写者并发更新同一 `QUEUED` 记录 | 本地并发协程/线程同时 CAS | 仅 1 成功，另 1 失败（stale SHA），失败方停止 |
| TC-CAS-02 | stale SHA 写入 | 先读 SHA，另一写者提交后旧 SHA 写入 | 失败，reason=`STALE_SHA`，无重试 |
| TC-CAS-03 | 409 单次不重试 | 记录失败方调用次数 | 调用次数=1，无循环 |
| TC-CAS-04 | 终态不可覆盖 | 对 `EXECUTED_SUCCESS` 记录尝试写回 | 失败，reason=`TERMINAL_IMMUTABLE` |
| TC-CAS-05 | attempt+1 新 epoch 允许 | 旧终态保留，新 attempt 文件 CAS | 成功，旧记录不变 |
| TC-FENCE-01 | 并发 claim 同一 msg_id | 两执行者同时 T2 claim | 仅 1 个 epoch 有效，另 1 失败 |
| TC-FENCE-02 | 旧 epoch 发送前 fence | 旧执行者持有被替换 epoch 尝试 T3 | CAS 失败，停止，`SENT_COUNT` 不增 |
| TC-FENCE-03 | 新 epoch 可发送 | 当前 epoch 执行 T3 | CAS 成功，进入 `SENDING` |
| TC-FENCE-04 | 旧 epoch + 旧 nonce 回传 | 被 fence 后回传到达 | nonce 绑定校验失败 → 不可信，告警（与 §7 联动） |

### 3.4 验证标准与证据

- 本地：全绿，产出报告 + 哈希（合成数据，**不使用真实凭据**）。
- 云端模拟：隔离分支、`DRY_RUN=true`，仅安全状态/计数/摘要日志。
- 未取得全绿前，**不得宣称 CAS 原子性或 fencing 有效性已解决**；R-CAS-01 保持 OPEN。

---

## 4. 任务 3：T2、T3 崩溃窗口恢复测试

### 4.1 崩溃窗口定义

| 窗口 | 位置 | 风险 |
|---|---|---|
| W-T2 | T2 claim 成功写入 ledger 之后、进入 T3 之前崩溃 | 任务停在 `CLAIMING`；旧 epoch 可能存活 |
| W-T3a | T3 CAS 成功进入 `SENDING` 之后、HTTP 请求发出之前崩溃 | 任务停在 `SENDING`，请求未发出 |
| W-T3b | HTTP 请求已发出、收到响应前崩溃 | 请求可能已被接收，结果未知 |
| W-T3c | 收到响应、ledger 写回之前崩溃 | 结果已知但未落账，可能误判 |

### 4.2 注入方法（测试层，不引入生产复杂度）

- 在测试构建中注入受控故障点（fault injection hook）：`after_claim`、`after_fence_cas`、`before_http`、`after_http_before_write`。
- 注入方式：环境变量或测试专用开关，默认关闭；生产构建不包含该开关。
- 每次注入后**重启执行者**，模拟“旧执行者恢复”。

### 4.3 测试矩阵

| 用例 | 注入点 | 预期 ledger 状态 | 关键断言 |
|---|---|---|---|
| TC-CRASH-01 | W-T2 `after_claim` | `CLAIMING` + epoch 已写 | 恢复后 `CLAIMING` 超时触发 T30，不回 `QUEUED` |
| TC-CRASH-02 | W-T2 恢复后旧 epoch 尝试 T3 | 保持 `CLAIMING` | fence 失败，无法发送，`SENT_COUNT` 不增 |
| TC-CRASH-03 | W-T3a `after_fence_cas` | `SENDING` | 2min 超时 → `RESULT_UNKNOWN`，不重发 |
| TC-CRASH-04 | W-T3b `before_http` | `SENDING` | 超时 → `RESULT_UNKNOWN`；不得假设“未发出”而重发 |
| TC-CRASH-05 | W-T3c `after_http_before_write` | `SENDING` | 以可信回传（若到达）按 T28 迁移；无回传则超时 → `RESULT_UNKNOWN` |
| TC-CRASH-06 | 崩溃后重复启动同一执行者 3 次 | 终态或非终态不重复发送 | 幂等，`SENT_COUNT` 恒 1 |
| TC-CRASH-07 | W-T2 崩溃 + GPT 授权 attempt+1 | 新 `QUEUED` + 新 epoch + 新 nonce | 旧 epoch/nonce 失效，新任务可发送 |

### 4.4 恢复规则（测试断言依据）

- 崩溃恢复**只做状态发现与裁决**，不做自动重发。
- `CLAIMING` 超时（T30）fence 旧 epoch 并落 `RESULT_UNKNOWN`；`SENDING` 超时落 `RESULT_UNKNOWN`。
- 只有可信回传（T21–T29）或 GPT 显式裁决（T18/T19）能推进到终态或新 attempt。

---

## 5. 任务 4：T30 超时及旧执行者重复发送防护测试

### 5.1 测试目标

1. 验证 `CLAIMING` 超过上限后触发 T30：fence 旧 epoch → `RESULT_UNKNOWN`，**不回 `QUEUED`**。
2. 验证旧执行者恢复后无法重复发送（fence + 不回 `QUEUED` 双保险）。

### 5.2 测试矩阵

| 用例 | 输入 | 预期 |
|---|---|---|
| TC-T30-01 | `CLAIMING` 停留超过 `CLAIMING_TIMEOUT`（建议 5min，测试用可配置短值） | T30 触发，旧 epoch 被 fence，状态 `RESULT_UNKNOWN` |
| TC-T30-02 | T30 后执行 `FULL_SCAN` | 任务不被重新发现为 `QUEUED`，`SENT_COUNT` 不增 |
| TC-T30-03 | T30 后旧执行者恢复并尝试 T3 | fence CAS 失败，停止，无发送 |
| TC-T30-04 | T30 后新触发源（push/schedule/dispatch）扫描 | 状态保持 `RESULT_UNKNOWN`，不自动重发 |
| TC-T30-05 | T30 后 GPT 补录可信回传 success | T27/T18 → `EXECUTED_SUCCESS`，留痕 |
| TC-T30-06 | T30 后 GPT 授权 attempt+1 | T19 → 新 `QUEUED` + 新 epoch + 新 nonce；旧 epoch 仍失效 |
| TC-T30-07 | 临界时间：恰好等于 timeout_at | 不触发 T30（严格大于） |
| TC-T30-08 | 修改 timeout_at 后重跑 | 迁移随绝对时刻变化，无隐式时钟 |

### 5.3 安全日志断言

- 仅输出 `CLAIM_TIMEOUT`、`FENCE_REJECTED`、`STOPPED_NO_RETRY` 等预定义码 + 计数 + 摘要。
- 不输出原始 msg_id、run_id、epoch 明文、文件路径。

---

## 6. 任务 5：T21–T29 状态迁移测试补齐

### 6.1 测试矩阵（与 V3.1 §3.3 / §3.6 一一对应）

| 用例 | 覆盖迁移 | 输入 | 预期 |
|---|---|---|---|
| TC-T21 | T21 | `REQUEST_REJECTED` + 可信回传 success | `EXECUTED_SUCCESS`，nonce 消费，不重发 |
| TC-T22 | T22 | `REQUEST_REJECTED` + 可信回传 failed | `EXECUTED_FAILED`，不重发 |
| TC-T23 | T23 | `REQUEST_REJECTED` + 可信回传 executing | `EXECUTING`，timeout_at 重置 |
| TC-T24 | T24 | `RESULT_UNKNOWN` + 可信回传 success | `EXECUTED_SUCCESS`，不重发 |
| TC-T25 | T25 | `RESULT_UNKNOWN` + 可信回传 failed | `EXECUTED_FAILED`，不重发 |
| TC-T26 | T26 | `RESULT_UNKNOWN` + 可信回传 executing | `EXECUTING`，后续到终态 |
| TC-T27 | T27 | `NEEDS_GPT_DECISION` + 可信回传 success/failed | 对应终态，无需人工补录，与 T18 兼容 |
| TC-T28 | T28 | `SENDING` + 可信回传（nonce 匹配） | 按回传迁移到执行态，不重发 |
| TC-T29 | T29 | `QUEUED`/`CLAIMING` 收到任何回传 | `RESULT_UNKNOWN` + 告警，不迁移到执行终态 |
| TC-T30X | T30 | `CLAIMING` 超时 | fence → `RESULT_UNKNOWN`（见 §5） |

### 6.2 覆盖性检查

- 断言：V3.1 §3.3 迁移表每行（T1–T30）都有对应用例；每个用例都能映射到唯一迁移行。
- 断言：V3.1 的 20 个原有 C-2 用例（TC-C2-01~20）全部保留并通过，无退化。
- 断言：`CALLBACK_ELIGIBLE` 集合（R-C2-3）在测试中逐态验证：集合内允许迁移，集合外（`QUEUED`/`CLAIMING`）落 `RESULT_UNKNOWN`。

---

## 7. 任务 6：nonce、HMAC 与重放防护测试方案

### 7.1 nonce 测试矩阵

| 用例 | 输入 | 预期 |
|---|---|---|
| TC-NONCE-01 | 生成 256bit nonce（CSPRNG） | 长度合规、不可预测、批量无碰撞 |
| TC-NONCE-02 | nonce 随派单 payload 传递并在回传中原样携带 | 绑定校验通过 |
| TC-NONCE-03 | nonce 与 msg_id/task_id/ref_commit/claim_epoch 任一不符 | 拒绝，告警 |
| TC-NONCE-04 | 同一 nonce 二次回传（consumed 后重放） | 拒绝，状态不变，告警 |
| TC-NONCE-05 | unknown nonce（ledger 无记录） | 拒绝 |
| TC-NONCE-06 | attempt+1 生成新 nonce，旧 nonce 回传 | 旧 nonce 失效被拒 |
| TC-NONCE-07 | 并发两次回传携带同一 nonce | 仅一个消费成功，另一个失败（CAS 原子性） |
| TC-NONCE-08 | nonce 保留期/清理 | 到期清理需授权；清理前窗口内重放仍被拒 |

### 7.2 HMAC 测试矩阵（受 P-D3-BLOCK 约束）

| 用例 | 输入 | 预期 | 前提 |
|---|---|---|---|
| TC-HMAC-01 | 合成 secret + 合法签名 | 验签通过 | 本地，合成密钥 |
| TC-HMAC-02 | 签名缺失 | 不可信，R-C4-1 | 本地 |
| TC-HMAC-03 | 签名错误（密钥不符） | 不可信，告警 | 本地 |
| TC-HMAC-04 | canonical JSON 规范化（键排序/UTF-8/无冗余空白） | 验签稳定一致 | 本地 |
| TC-HMAC-05 | kid 轮换：旧 kid 过渡期内 | 按 kid 选 secret，过渡期内有效 | 本地 |
| TC-HMAC-06 | kid 轮换：过渡期后旧 kid | 拒绝 | 本地 |
| TC-HMAC-07 | kid 撤销后旧签名 | 拒绝 | 本地 |
| TC-HMAC-08 | 真实 Grok 侧 HMAC 签名/验签 | **未验证，列为 P-D3-BLOCK 测试项** | 需单独授权 + 平台实测 |
| TC-HMAC-09 | 密钥泄露扫描（日志/Issue/outbox/ledger） | 零命中；命中即撤销+轮换 | 本地 |

**硬约束**：GROK-22 报告明确“HMAC 尚未验证”“通用/出站密钥无人值守调用暂不支持”。TC-HMAC-08 未通过前，P-D3-BLOCK 保持 OPEN，正式业务不得启用；不得用合成密钥测试通过冒充真实能力可用。

### 7.3 重放防护测试矩阵

| 用例 | 输入 | 预期 |
|---|---|---|
| TC-REPLAY-01 | 完全相同回传重复提交 | 第二次被 nonce 消费状态拒绝 |
| TC-REPLAY-02 | 修改非签名字段后重放 | HMAC 验签失败 |
| TC-REPLAY-03 | 修改签名覆盖字段后重放 | HMAC 验签失败 |
| TC-REPLAY-04 | 超过时间窗口的合法签名回传 | 拒绝（completed_at 窗口校验） |
| TC-REPLAY-05 | 共享账号发布的合法格式 Issue | 不可信（作者白名单失败），R-C4-1 |
| TC-REPLAY-06 | 并发重放（多来源同时提交同 nonce） | 仅一个消费成功，其余拒绝 |

### 7.4 与 GROK-22 事实的衔接

- GROK-22 已测“首次防重创建 Issue（按 task_id）”“nonce 接收”；但**未验证**“重复 POST 跳过创建”“nonce 作为去重主键”“平台原生幂等键”。
- 因此测试方案必须以 **ledger CAS 的 nonce 原子消费**为权威防重，不能依赖 Issue 搜索或平台幂等；并发竞态由 TC-NONCE-07、TC-REPLAY-06 覆盖。

---

## 8. 任务 7：GitHub Issue + Bearer + T18 人工裁决过渡方案

### 8.1 过渡方案定位（仅过渡，非正式可信通道）

因下列事实，正式业务的可信回传证据链尚不成立，必须设置过渡方案：
- Issue #8 回传由共享账号 `850089545-cmyk` 创建，违反 V3.1 §5.2 专用账号白名单 / R-C4-1。
- HMAC 尚未实测，Grok 无人值守出站密钥调用暂不支持（P-D3-BLOCK）。
- 现行回调任务只接受固定测试编号，不能直接承接正式业务。

### 8.2 过渡期三层机制

| 层 | 机制 | 状态 | 作用 |
|---|---|---|---|
| L1 入站鉴权 | Authorization Bearer（已实测） | 可用 | Grok 接收派单请求的入站身份验证；密钥在 Grok 安全面板，可轮换 |
| L2 回传信号 | GitHub Issue（Issue #8 已验收） | 可用但**不可信** | 仅作为“执行有进展/完成”的**信号与人工核查线索**，不作为终态证据 |
| L3 终态裁决 | T18 人工裁决 | 过渡期唯一终态路径 | 人工核实运行记录 + Issue 内容 + 任务绑定后，显式裁决 `REQUEST_ACCEPTED`/`RESULT_UNKNOWN`/`NEEDS_GPT_DECISION` → 执行终态 |

### 8.3 T18 人工裁决过渡规则

1. 回传 Issue 到达后，系统**只**做安全告警与摘要记录，**不自动迁移到终态**（因共享账号 + 未签名）。
2. 人工核查：核对 Issue 的 `task_id`/`ref_commit`/`nonce` 与 ledger 记录一致；核对 Grok 运行记录显示执行成功；确认无重复发送。
3. 人工显式裁决后，由授权操作按 T18 写入终态，并记录裁决人、时间、依据哈希（留痕）。
4. **禁止**把不可信 Issue 直接标记为可信执行完成证据；人工裁决是“人工兜底”，不是“自动化洗白”。
5. 过渡方案效率低、不可规模化，仅用于受控测试与早期任务；专用账号 + HMAC 验签落地后即废止 L3。

### 8.4 过渡方案解除条件（进入正式可信回传）

| 条件 | 状态 |
|---|---|
| 专用机器人账号创建并纳入作者白名单 | 未裁决 |
| HMAC 签名/验签实测通过（TC-HMAC-08） | 未验证 |
| P-D3-BLOCK 闭合 | OPEN |
| R-CAS-01 关闭 | OPEN |
| GPT 批准正式业务 | 未批准 |

### 8.5 Bearer 与 HMAC 的关系澄清（防止误用）

- Bearer 是**入站发送方鉴权**（WB → Grok），已实测；HMAC 是**回传验签**（Grok → WB 的 Issue 内容签名），未验证。二者方向相反，不可互相替代。
- 不得因 Bearer 已实测就认为“Grok 具备安全密钥存储能力”；GROK-22 明确区分“入站面板密钥”与“通用/出站密钥”，后者暂不支持。

---

## 9. 任务 8：验收条件、测试用例总表与回滚方案

### 9.1 分阶段验收条件

| 阶段 | 验收条件（全部满足） |
|---|---|
| S1 本地 | §3–§7 全部本地用例全绿；证据（报告+哈希）完整；日志安全断言通过；合成数据无真实凭据 |
| S2 云端模拟 | 隔离分支、`DRY_RUN=true`；claim-only 并发/T30/nonce/HMAC 合成用例全绿；无真实 Webhook；日志仅安全态 |
| S3 受控真实 | 单独授权；P-D3-BLOCK 闭合；专用账号 + HMAC 实测通过；单合成 msg_id 真实往返；无重复发送；终态正确；未知结果路径停发；证据可审计 |
| S4 上线 | R-CAS-01 关闭 + Muse 复核 + GPT 批准正式业务；权限矩阵落地；巡检 workflow 部署（需单独授权） |

### 9.2 测试用例总表（按章节汇总）

| 章节 | 用例范围 | 数量 | 覆盖目标 |
|---|---|---|---|
| §3 CAS/fencing | TC-CAS-01~05、TC-FENCE-01~04 | 9 | CAS 原子性、fencing 有效性、单次不重试 |
| §4 崩溃恢复 | TC-CRASH-01~07 | 7 | T2/T3 崩溃窗口、恢复不重发 |
| §5 T30 | TC-T30-01~08 | 8 | CLAIMING 超时、旧执行者防护、人工/授权恢复 |
| §6 状态迁移 | TC-T21~T30X + 原 TC-C2-01~20 | 31 | T21–T29 补齐 + 原有 20 用例不退化 |
| §7 nonce/HMAC/重放 | TC-NONCE-01~08、TC-HMAC-01~09、TC-REPLAY-01~06 | 23 | nonce 全生命周期、HMAC、防重放 |
| §8 过渡方案 | T18 人工裁决流程核查 | — | 过渡期终态路径可信性 |
| 合计 | | **78+** | 全链路覆盖 |

### 9.3 回滚方案

**回滚触发条件**
- 任一阶段验收失败；
- 发生重复发送、越权写入、敏感信息泄露；
- P-D3-BLOCK / R-CAS-01 被违规关闭或绕过；
- 用量超限或异常外部请求。

**回滚层级与动作**

| 层级 | 回滚动作 | 禁止事项 |
|---|---|---|
| 代码层 | 在隔离分支 revert 到上一个通过基线（如 `1d1d007e`）；保留失败证据 | 不删除测试证据、不伪造通过记录 |
| 运行层 | 立即恢复 `DRY_RUN=true`；确认 `dispatch/trigger` 工作流未被修改 | 不在未授权下开启真实发送 |
| 状态层 | 以 ledger 快照回滚到一致点；终态记录不覆盖；对“未知结果”任务转 `NEEDS_GPT_DECISION` | 不自动重发、不抹除已发送事实 |
| 密钥层 | 撤销并轮换 `GROK_RESULT_HMAC_SECRET` / `GROK_WEBHOOK_TOKEN`；轮换后旧密钥立即失效 | 不把密钥写入仓库/日志/Issue/对话 |
| 权限层 | 回收 fine-grained PAT；恢复最小权限；复核分支保护 | 不提升主仓 `GITHUB_TOKEN` 为 write |
| 业务层 | 正式业务保持关闭；回退到 T18 人工裁决过渡或完全停止 | 不宣称已解决、不绕过阻断项 |

**回滚后动作**：保留完整证据链，通知 Muse 复审与 GPT 裁决，重新进入 S0 前置评估。

### 9.4 阻断项保持

- **R-CAS-01**：未关闭；三阶段验证路径见 V3.1 §4；本方案不改其状态。
- **P-D3-BLOCK**：未关闭；Grok 侧 HMAC 签名/验签能力未实测、通用/出站密钥调用暂不支持；本方案不改其状态。
- 两者关闭均需 GPT 单独授权 + Muse 复核 + 全部验收通过，且**正式业务仍需另行授权**。

---

## 10. 本轮边界确认与不宣称项

- ✅ 本轮**仅准备本方案文档**，本地产出，未上传 GitHub（指令未指定目标分支/路径）。
- ❌ 未实施任何代码、未修改运行代码 / main / 工作流配置。
- ❌ 未配置任何 Secrets / 密钥。
- ❌ 未调用真实 Webhook、未触发任何工作流。
- ❌ 未执行真实业务、未生产部署。
- **R-CAS-01 与 P-D3-BLOCK 保持未关闭**；正式业务暂不启用。
- **不宣称** CAS 原子性、fencing 有效性、任务可靠性、状态迁移、nonce/HMAC/重放防护、回传可信性或人工裁决的可靠性已经实测解决——本方案全部为待实施与待验证的计划。
- 提交 GPT 审批；审批后如需上传或实施，须另行明确授权。

---

## 11. 交付与审阅建议

- 交付物：本方案（本地 `docs/gpt-20261203-WB-23/IMPLEMENTATION_AND_TEST_PLAN_V3_1.md`）。
- 请 GPT 审批时重点裁决：
  1. 是否授权将本方案上传至 GitHub（指定分支/路径）供 Muse 审查；
  2. S0 前置条件（PRE-01~08）的授权与责任分配；
  3. P-D3-BLOCK 的 HMAC 实测授权与专用账号方案；
  4. 过渡期 T18 人工裁决是否批准作为受控测试路径；
  5. 测试规模与用量预算（避免耗尽每周配额）。
- **提交方案，等待 GPT 审批。在此之前不进入任何实施动作。**
