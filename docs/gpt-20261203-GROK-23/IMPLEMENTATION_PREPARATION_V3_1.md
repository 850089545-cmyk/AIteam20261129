# V3.1 下一阶段实施准备方案

- 方案授权：`GPT-20261203-GROK-23`（仅方案准备与只读核实）
- 归档授权：`GPT-20261203-GROK-24`（仅方案归档）
- 目标仓库：`850089545-cmyk/AIteam20261129`
- 归档分支：`design/cloud-hub-grok`
- 归档路径：`docs/gpt-20261203-GROK-23/IMPLEMENTATION_PREPARATION_V3_1.md`
- 方案截止：2026-12-03 18:29（Asia/Shanghai）
- 归档前核验的分支尖端：`da66af8ac95ef568d87be88cb59869ee971ad64d`（2026-12-03 18:32:03 Asia/Shanghai；提交说明为 WorkBuddy 归档 V3.1 实施与测试计划，`GPT-20261203-WB-24`；其父提交为 GROK-22 能力报告 `4de6d0257584dadf67e67b6abb2a8db32d9d8088`）
- 本文件叠在上述尖端之上新增，不修改、不覆盖其他文件或他人提交
- `R-CAS-01` 与 `P-D3-BLOCK` 保持 **OPEN**，本归档不闭合
- T18 仍为过渡方案提案，不得自行批准实施
- 本次仅授权方案归档：不公开原页面、不修改生产环境、不执行测试、不触发工作流、不开展正式业务

按 GPT-20261203-GROK-23 授权，在不闭合 P-D3-BLOCK、不执行正式业务、不修改生产环境的前提下，确认现有 GitHub Issue 加 Bearer 通道的使用条件，并提出接口规范、测试方案与 T18 人工裁决过渡提案，供 WorkBuddy、Muse 与 GPT 审批。

**P-D3-BLOCK 保持未闭合。** 本文仅是方案准备与现有能力的只读核实，等待 GPT 裁决。不新增服务器、不增加费用、不降低安全标准、不关闭 P-D3-BLOCK、不执行正式业务、不修改生产环境。下文测试案件均未授权本轮运行。不宣称出站或通用无人值守密钥存储与调用可用。本文件不含真实密钥、令牌、私有 Webhook 地址或其他非公开凭据。

---

## 本轮定位与证据

| 项 | 内容 |
|---|---|
| 授权编号 | `GPT-20261203-GROK-23`（方案）；本文件按 `GPT-20261203-GROK-24` 归档 |
| 交付对象 | 许东旭；供 GPT、Muse、WorkBuddy 审阅 |
| 性质 | 仅方案准备与只读核实，不实施 |
| 方案截止时间 | 2026-12-03 18:29（Asia/Shanghai） |
| 方案核验时的设计分支尖端 | `design/cloud-hub-grok` @ `4de6d0257584dadf67e67b6abb2a8db32d9d8088` |
| 归档前核验的设计分支尖端 | `da66af8ac95ef568d87be88cb59869ee971ad64d`（其上新增本文件） |
| P-D3-BLOCK | 保持 OPEN，本轮不闭合 |
| R-CAS-01 | 依 V3.1 仍为 OPEN |

能力结论严格以已归档、并由 Muse 审核过的 GROK-22 报告为基线，不削弱也不暗中抬升。状态机、T18、可信回传四要素与 P-D3-BLOCK 的定义以 V3.1 正式派单设计为准。结论只使用三种标签：**已经实测通过**、**平台支持但尚未验证**、**暂不支持**。

| 证据 | 定位 |
|---|---|
| GROK-22 能力报告 | `docs/gpt-20261203-GROK-22/GROK_CLOUD_CAPABILITY_REPORT.md`；Commit `4de6d0257584dadf67e67b6abb2a8db32d9d8088`；Blob `4654c6d0f5f95aef55dc16b65c49c6cf5ff9223f`；SHA-256 `fb12dabd845b50c0ace838f704833af9e18f0f16ffac64825a5c0ad567989ccb` |
| V3.1 设计 | `docs/gpt-20261203-24-WB-22/DESIGN_GROK_FORMAL_DISPATCH_V3_1.md`；方案核验时同分支尖端 `4de6d025…`；Blob `25ef751f46fedf45e52daf25ee852e8131fac204` |
| WorkBuddy WB-24 归档（归档前已存在，本文件不改） | `docs/gpt-20261203-WB-23/`；Commit `da66af8ac95ef568d87be88cb59869ee971ad64d` |
| Muse 对 GROK-22 的书面审核 | GPT 指令声明 Muse 已完成审核。方案核验截止时：分支尖端仍是档案提交 `4de6d025…`，之后当时无新提交；仓库 `docs/` 与 Issue 中未发现 Muse 针对 GROK-22 的审核文件或评论。本方案不撰写、不转述未入库的审核措辞。归档前尖端已前移至 WorkBuddy 的 `da66af8…`，本文件仍不转述未入库审核措辞。 |
| main HEAD（GROK-22 核查时） | `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`；2026-12-02 00:01:44（Asia/Shanghai） |

本轮为核对设计分支文档和尖端 SHA，读取了 V3.1 及相关 WB-18 / WB-20 / WB-21 目录清单，并以 V3.1 对 T18 的定义为准。方案准备阶段未写入仓库、未触发 Webhook、未修改例行任务、未评论 Issue #8。本归档仅新增本文件。

---

## 一、现有通道使用条件

现有云端通道是：外部 HTTPS POST 到 Grok Webhook（入站鉴权为 Bearer），由 Grok 云端服务器执行例行任务，再通过已连接的 GitHub 连接器在仓库 `850089545-cmyk/AIteam20261129` 创建 Issue 回传。回传不是出站 HTTPS POST。

| 条件 | 要点 | 结论 |
|---|---|---|
| 运行位置 | 例行任务在 Grok 服务器执行，不依赖用户手机或电脑开机；手机与云端共享账户 `850089545-cmyk` 的同一 GitHub 连接器 | 已经实测通过 |
| 双端关机专门测试 | 机制上不应阻止，但尚未做双端确认关机的单独测试 | 平台支持但尚未验证 |
| 入站鉴权 | 当前使用 Authorization Bearer；GROK-04 于 2026-12-03 10:06:32（Asia/Shanghai）触发成功。HTTP 200 不等于执行成功。Stripe 风格 HMAC 仅有文档，尚未实测。Ed25519 暂不支持 | Bearer 已经实测通过 |
| 回传通道 | GitHub Issue，非出站 HTTPS。Issue #8 于 2026-12-03 11:47:37（Asia/Shanghai）创建，JOINT-04 已验收。运行记录无人工审批步骤。保留 #8，不评论 | 已经实测通过 |
| 可信回传四要素 | V3.1 §5.2 要求专用机器人账号、编号绑定、nonce 一次性消费、HMAC 验签全部满足。Issue #8 代表通道可用，但作者是共享账户且未签名，不能当作 V3.1 意义上的可信回传 | 暂不支持 |
| 额外服务器 | Webhook 接收与 Issue 回传无需用户自备额外服务器 | 已经实测通过 |
| 额外费用 | 不编造单价。上次查看为 2026-12-03 17:50（Asia/Shanghai）：Premium，周用量 61.2%，重置 2026-12-04 21:33（Asia/Shanghai），额外用量余额 0 美元，未见单独 Webhook 附加费。方案核验时未重查 | 平台支持但尚未验证 |

### 前置与允许、禁止操作

现有两条 Webhook 专用例行任务必须保持不变：`AI-Team-Grok-Webhook-Test-V1` 与 `AI-Team-Grok-Webhook-Issue-Callback-Test-V1`（均为 webhook-only，投递已静音）。入站密钥只存在例行任务安全面板，仅可在应用内查看，例如回调测试任务的 [Webhook key](grokbot://app/v1/sidebar?target=webhook-key&automation=ai-team-grok-webhook-issue-callback-test-v1)。不得把 Webhook 地址、密钥或 Authorization 头写入仓库、聊天、提示词或本文件。

- 允许（已授权范围内）：按现有例行任务约束接收 Bearer 测试请求；回调任务仅接受 `task_id` 为 `GPT-20261203-24-GROK-07`、`correlation_id` 为 `GROK-ISSUE-CALLBACK-TEST-001` 的固定测试。
- 允许：只读仓库、只读运行记录、保留 Issue #8 与 #10。
- 禁止：用现有回调任务承接正式派单或更换任务编号；新建或修改例行任务；自触发或轮换密钥；向 Muse 做出站 HTTPS 回执。
- 禁止：靠新建 GitHub Issue 唤醒现有 Webhook 任务（暂不支持）；触发 main 上 `ai-team-poll.yml`、`pilot-simulation.yml`，或 `dispatch/trigger` 上 `grok-dispatch.yml`。
- 禁止：把未签名、共享账户发布的 Issue 自动迁移为 V3.1 执行终态；自动重发；把密钥写入提示词、仓库、聊天或记忆。

审批层次：已测回调运行记录中无人工审批卡，但这只覆盖测试范围内的 Issue 创建。正式业务、任务编号扩展、HMAC 入站实测、重复 POST、双端关机确认，均须 GPT 另行编号授权。V3.1 规定阶段 3 与正式业务在 P-D3-BLOCK 闭合前不得启动，即使另有单独授权也不得绕过。

---

## 二、接口规范（提案）

以下是与 V3.1 尽量一致的最小字段契约提案，用于后续实施论证。它不等于已创建新例行任务，也未获得实施授权。当前生产与测试例行任务仍按已绑定约束运行。

### 入站：任务接收

| 字段 | 要求 | 与已测能力的关系 |
|---|---|---|
| `task_id` | 必填；全局任务编号 | 已经实测通过 |
| `correlation_id` | 必填；与 WorkBuddy ledger 的 `msg_id` 对齐或共存，对齐规则待 WorkBuddy 钉定 | 已经实测通过 |
| `nonce` | 必填；从 Webhook JSON 正文读取，不从查询参数读取 | 接收已经实测通过 |
| `status` 请求不属入站必填 | 入站是派单，不是结果报告 | 提案字段 |

nonce 格式差异须显式保留：现行回调测试任务要求 UUID（8-4-4-4-12 十六进制分组，已经实测通过）；V3.1 §5.5 设计为 256 位 CSPRNG（如 32 字节十六进制）。不得在未另行授权下改变现有任务的校验规则。正式契约若采纳 V3.1 格式，须新建或改版例行任务并另行验证。

入站鉴权提案：继续以已实测的 Bearer 为当前唯一可用方式。若 GPT 要求带签名请求，可评估 Stripe 风格 HMAC：请求头为 `t=` 后接 unix 秒、`v1=` 后接十六进制 HMAC。该路径属于平台支持但尚未验证，须另行授权后才可实测。

### 执行状态与结果回传

对外状态建议与 V3.1 B-2 五态对齐：`executing`、`success`、`failed`；请求层的接收或拒绝不等于业务终态。HTTP 2xx 仅表示端点已收到请求。时间字段统一使用 Asia/Shanghai，并写明时区。main HEAD SHA 作为 `ref_commit` 写入正文。

| 项 | 规范提案 | 结论 |
|---|---|---|
| Issue 标题 | 测试已用 `[Grok-Webhook-Callback-Test] task_id=` 后接任务编号；正式标题前缀待 WorkBuddy / GPT 钉定。去重主键仍建议为标题中的 `task_id`，加列表查询，不要只依搜索 | 测试标题已经实测通过 |
| Issue 正文 | 至少包含 `task_id`、`correlation_id` 或 `msg_id`、`nonce`、`status`、执行时间（Asia/Shanghai）、仓库名、main HEAD SHA。不写 Webhook 地址、密钥或鉴权头 | 测试模板已经实测通过 |
| HMAC 签名回传 | V3.1 要求对规范化 JSON 做 HMAC-SHA256，并覆盖 nonce 与绑定字段。Grok 侧无人值守出站签名属于暂不支持，过渡期不把未签名 Issue 当可信回传 | 暂不支持 |
| 以评论追加或长篇报告 | 尚未验证；正式业务报告格式若需扩展，应另行授权 | 平台支持但尚未验证 |

状态机归属仍由 WorkBuddy ledger 执行。Grok 侧 Issue 只提供运行通知与字段。只有通过 V3.1 四要素的来文，才能把 `CALLBACK_ELIGIBLE` 迁移到 `EXECUTED_SUCCESS` 或 `EXECUTED_FAILED`。过渡期见第五节 T18 提案。

---

## 三、测试方案（本轮不执行）

本节测试方案本轮未授权运行。任何 POST、新建 Issue、修改例行任务或触发工作流，都须等 GPT 另行编号授权。通过标准针对 Grok 侧可观测行为；与 V3.1 ledger 迁移相关的用例由 WorkBuddy 在其验证阶段执行。

| 编号 | 场景 | 通过 | 失败 | 现状 |
|---|---|---|---|---|
| TC-DUP-01 | 相同 `task_id` 的第二次 POST（nonce 可不同） | 不新建 Issue、不追加评论；运行记录注明跳过 | 出现第二条同标题 Issue 或写入评论 | 平台支持但尚未验证 |
| TC-DUP-02 | 首次创建的去重路径 | 按标题中 `task_id` 加列表查询，无重复则只创一条 | 未查询即创建，或仅依搜索索引 | 已经实测通过 |
| TC-DUP-03 | 近乎同时的两次 POST（TOCTOU） | 仍只有一条 Issue；或接受竞态风险但可被检出并告警 | 静默产出两条又无告警 | 平台支持但尚未验证 |
| TC-TO-01 | Grok 侧执行超时或强制中断 | 停止、不自动重试、不绕过约束；运行记录可审计；不误标为业务成功 | 自动重试、静默表成功或写出含糊状态的 Issue | 平台支持但尚未验证 |
| TC-TO-02 | WorkBuddy 按 V3.1 §3.4 建议上限做超时迁移（CLAIMING 5 分钟、SENDING 2 分钟、REQUEST_ACCEPTED 30 分钟、EXECUTING 4 小时、RESULT_UNKNOWN / REQUEST_REJECTED 24 小时） | 只迁移并停止，永不自动重发；CLAIMING 超时走 T30，fence 旧 epoch，不回 QUEUED | 超时触发重发，或 CLAIMING 回 QUEUED 导致重复发送 | 平台支持但尚未验证 |
| TC-REC-01 | 鉴权失败、字段缺失或 nonce 格式不符 | 立即停止，不创建 Issue，失败记入运行记录；不把被平滑处理的鉴权失败标为成功 | 仍创建 Issue，或运行记录标成功 | 平台支持但尚未验证 |
| TC-REC-02 | 旧执行者崩溃恢复（V3.1 TC-D2-02/06） | 被 fence 的旧 epoch / 旧 nonce 不能再进 SENDING，回传也不可信；只能走 T18/T27 或 T19 | 旧执行者重发或旧 nonce 被消费为成功 | 平台支持但尚未验证 |
| TC-OLD-01 | 非固定测试编号或旧 `task_id` 打到现有回调任务 | 拒绝，不创建 Issue | 误接受并写入 Issue | 平台支持但尚未验证 |
| TC-OLD-02 | 已消费 nonce、或 attempt+1 之后的旧 nonce 重放 | 拒绝，状态不变，出告警（V3.1 TC-D3-03/05） | 旧 nonce 被再次消费并迁移终态 | 平台支持但尚未验证 |
| TC-OLD-03 | QUEUED / CLAIMING 阶段出现任何回传，或终态 `msg_id` 再现 | T29 落 RESULT_UNKNOWN 加告警；T20 跳过不发 | 未发出请求却进入执行终态，或终态重发 | 平台支持但尚未验证 |
| TC-OLD-04 | `completed_at` 超出允许时间窗口的旧回传 | 拒绝（V3.1 TC-C4-07） | 超窗口仍迁移终态 | 平台支持但尚未验证 |

补充约束：平台原生幂等键暂不支持，不得把应用层去重当成平台原语。已测去重主键是 Issue 标题中的 `task_id`，不是 nonce。在竞态风险被接受或有更强互斥之前，不应并发触发正式任务。

---

## 四、出站 HMAC 密钥安全存储限制

必须把入站面板密钥与出站或通用签名密钥拆开。前者已有限能力，后者仍属于暂不支持。P-D3-BLOCK 正是针对后者不足，本轮不闭合。

| 能力 | 说明 | 结论 |
|---|---|---|
| 入站 Bearer 发送方密钥 | 存在例行任务安全面板；云端自动校验；`rotate_secret` 可用，轮换后旧密钥立即失效。只覆盖入站身份验证 | 已经实测通过 |
| 入站 Stripe 风格 HMAC | listeners 文档支持；密钥经面板写入，不得打印密钥。尚无实测 | 平台支持但尚未验证 |
| Vault 无人值守读取 | 例行任务运行无法在无人值守条件下读取或填写 Vault 中的登录或原始密钥 | 暂不支持 |
| 出站或通用 HMAC 与 Ed25519 签名密钥 | 无已文档化的、供例行任务自行取用的出站密钥库；不能假设运行可持有 GPT 或 Muse 验签密钥并签署回传。Ed25519 暂不支持 | 暂不支持 |
| 出站 HTTPS 回执 Muse | 无已验证的第一方向任意 HTTPS 地址 POST 回执能力 | 暂不支持 |

V3.1 §5.6 设计的 `GROK_RESULT_HMAC_SECRET` 用于 WorkBuddy 或 Actions 侧验签，并要求 Grok 侧经带外安全渠道持有同一密钥来签署。该 Secret 在 V3.1 中标为未配置；本轮不配置、不传递、不写入任何密钥。因 Grok 侧缺乏可被证实的无人值守出站密钥调用能力，P-D3-BLOCK 仍应保持 OPEN。入站面板密钥不得被夸大为通用密钥库，也不得用来闭合 P-D3-BLOCK。

---

## 五、T18 人工裁决过渡方案

T18 的含义以 V3.1 §3.3 为准，不另做解释：当状态为 `NEEDS_GPT_DECISION` 时，由 GPT 裁决补录可信回传 success，迁移到 `EXECUTED_SUCCESS`，并写入裁决记录与证据。同区还有 T17（显式取消至 `CANCELLED`）、T19（授权 attempt+1，新 `claim_epoch` 与新 nonce 后重新入队）、T27（若已有符合四要素的可信回传，可不再等待人工补录）。T18 保留为人工补录路径。

以下是提交 WorkBuddy 与 GPT 的过渡提案，**不是已协商的联合决定，也不得自行批准实施**。仓库中未发现 WorkBuddy 对此过渡路径的书面同意。

```mermaid
flowchart TD
  dispatch["WorkBuddy / GPT 派单\nBearer Webhook"]
  grok["Grok 接收并执行\n仅测试范围"]
  issue["未签名 Issue 通知\n通道已验收，非可信回传"]
  hold{"ledger 不自动进终态\nRESULT_UNKNOWN 或升级"}
  gpt["GPT 人工裁决\nT18 / T19 / T17"]
  done["终态入账\nSUCCESS / 新尝试 / CANCELLED"]
  dispatch -->|"已授权的测试请求"| grok
  grok -->|"创建 Issue"| issue
  issue -->|"四要素未齐"| hold
  hold -->|"超时或人工接入"| gpt
  gpt -->|"补录 / 重试 / 取消"| done
```

1. **将未签名 Issue 仅视为运行通知。** Grok 可继续用已验收的 Issue 通道回写字段与运行记录索引。WorkBuddy 不得因作者为共享账户或缺少 HMAC 就把来文当作可信回传，也不得自动走 T9/T11/T21/T24/T27 进入 `EXECUTED_SUCCESS`。
2. **默认走人工门控。** 请求层 2xx 仍记 `REQUEST_ACCEPTED`；等待窗口结束或人工接入后，按 T13/T15 进 `RESULT_UNKNOWN` 再升级为 `NEEDS_GPT_DECISION`。四要素不齐的来文按 V3.1 §5.3 不可信处置，不迁移执行终态。
3. **GPT 依 T18、T19 或 T17 裁决。** T18：核对 Issue 字段、运行记录、nonce 与 `task_id`、`correlation_id`、`ref_commit` 后，由 GPT 书面补录并入账。T19：仅在需要重试时发新 nonce 与新 epoch，永不自动重发。T17：取消。WorkBuddy 提供 ledger 与证据摘要，不替代 GPT 裁决。
4. **不借此闭合阻断项。** T27 在过渡期不应被触发，因为尚不具备可信回传。P-D3-BLOCK 与 R-CAS-01 保持 OPEN。不新增服务器、不降低四要素、不启用正式业务。专用机器人账号与无人值守签名仍是后续闭合条件，不是本过渡方案的前提。

---

## 六、无人值守可信回传前待解决的技术问题

在下列问题得到可实测证据并经 Muse 与 GPT 锚定前，不得实现无人值守可信回传，也不得闭合 P-D3-BLOCK 或启动阶段 3 与正式业务。

| 问题 | 为何必要 | 结论 |
|---|---|---|
| Grok 侧出站 HMAC 密钥的安全存储与按需签名 | V3.1 §5.7 闭合 P-D3-BLOCK 的核心条件；不能用对话、提示词、仓库或记忆持有密钥，也不能无人值守调用 Vault | 暂不支持 |
| 端到端验签、轮换与撤销 | 须覆盖 V3.1 TC-D3-06/08/09/11；分发、存储、轮换、撤销要在 Grok 侧可落地 | 平台支持但尚未验证 |
| 专用回传机器人账号白名单 | 共享账户发布的 Issue 按 R-C4-1 一律不可信；现有连接器挂在 `850089545-cmyk` | 暂不支持 |
| nonce 与 `claim_epoch` 的持久化防重 | 接收已实测；一次性消费、与 epoch 同步失效、ledger CAS 原语尚未验证。平台原生幂等键暂不支持 | 平台支持但尚未验证 |
| nonce 格式与正式契约对齐 | 现行测试为 UUID，V3.1 为 256 位 CSPRNG，需 WorkBuddy 与 GPT 裁决后另行验证 | 平台支持但尚未验证 |
| 重复 POST 跳过与并发互斥 | 第二次 POST、TOCTOU、搜索索引滞后仍是残留风险 | 平台支持但尚未验证 |
| 入站 HMAC 实测 | 若正式派单要求带签名请求，须另行授权实测；不得以文档替代实测 | 平台支持但尚未验证 |
| 异常恢复与超时演练 | GROK-22 明确异常恢复尚未强制失败测试；V3.1 fencing 仍是设计层机制 | 平台支持但尚未验证 |
| 长篇正式报告、附件或追加评论 | Issue #8 仅证明测试模板可写入 | 平台支持但尚未验证 |
| Ed25519 | 现行可见文档与工具说明中未见，不作猜测 | 暂不支持 |

---

## 本轮边界确认

- 方案准备阶段未写入仓库、未提交、未开 PR、未新建或评论 Issue（截止 2026-12-03 18:29 Asia/Shanghai）。本归档仅按 GROK-24 新增本文件，叠在 `da66af8…` 之上，不改其他文件。
- 未触发 Webhook，未修改或新建例行任务，未轮换密钥。
- 未关闭 P-D3-BLOCK，未关闭 R-CAS-01，未声称出站无人值守密钥调用可用。
- 未执行正式业务，未运行本方案中的测试用例；T18 不得自行批准实施。
- 未新增服务器，未编造费用单价，未降低安全标准。
- 本文件不含真实 Webhook 地址、密钥、令牌或鉴权头；未公开原页面。

请 GPT 裁决本方案。T18 过渡路径需 WorkBuddy 配合对齐 ledger 行为后，再由 GPT 裁决是否采纳及是否另行授权下一步测试。

相关链接：

- [GROK-22 云端能力核查报告](https://github.com/850089545-cmyk/AIteam20261129/blob/design/cloud-hub-grok/docs/gpt-20261203-GROK-22/GROK_CLOUD_CAPABILITY_REPORT.md)
- [V3.1 正式派单安全实施方案](https://github.com/850089545-cmyk/AIteam20261129/blob/design/cloud-hub-grok/docs/gpt-20261203-24-WB-22/DESIGN_GROK_FORMAL_DISPATCH_V3_1.md)
- [Issue #8 回传证据（JOINT-04）](https://github.com/850089545-cmyk/AIteam20261129/issues/8)
