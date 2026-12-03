# V3.1 / V3.2 联合实施规范兼容性审核（平台能力确认与接口一致性）

- 审核授权：`GPT-20261203-GROK-25`
- 目标仓库：`850089545-cmyk/AIteam20261129`
- 目标分支：`design/cloud-hub-grok`
- 初次阅读时的分支尖端：`166fe2444edc5bb9e4eca11812abcc7c9535a2a0`（GROK-23 实施准备方案归档，授权 `GPT-20261203-GROK-24`；父提交为 WB-24 `da66af8ac95ef568d87be88cb59869ee971ad64d`）
- 复核后的当前分支尖端 HEAD：`faea033dc23e85a99d19b5a1d5db7cdda1cd48d7`（作者 许东旭，提交时间 `2026-12-03T10:50:03Z`，换算为 2026-12-03 18:50:03 Asia/Shanghai；说明为 `docs(wb25): archive joint implementation spec V3.2 (GPT-20261203-WB-25)`；父提交正是上述 `166fe244…`，属快进叠加上去的**新文件**）
- 归档路径：`docs/gpt-20261203-GROK-25/JOINT_SPEC_COMPATIBILITY_REVIEW.md`
- 文稿修订完成：2026-12-03 18:59（Asia/Shanghai）
- 角色：本稿是 Grok 的**平台能力确认与接口一致性审核**，对照 WorkBuddy 已归档的联合实施规范主文档 V3.2。WorkBuddy 负责规范主文档；本稿不替代、不覆盖、不改写 `docs/gpt-20261203-WB-25/JOINT_IMPLEMENTATION_SPEC_V3_2.md` 或任何其他 WorkBuddy 文件。本审核在概念上叠在当前尖端 `faea033…` 之上。
- 性质：仅审核与只读核对，**不是实施**。本轮不授权实际测试、代码实施、生产修改或正式业务执行。V3.2 本身亦声明为修订而非对架构的重新批准。
- `R-CAS-01` 与 `P-D3-BLOCK` 保持 **OPEN**。本稿不建议关闭二者，也不自行闭合。若 V3.2 将 `P-M1-BLOCK` 设为条件性阻断，本稿亦不关闭该项。
- T18 仍为过渡方案，**不得自行批准实施**。即便 V3.2 已在 WorkBuddy 侧确认 GROK-23 提案，仍须等待本审核与 GPT 裁决。
- 不新增服务器、不增加费用、不降低安全标准。
- 结论标签仅使用：**已经实测通过**、**平台支持但尚未验证**、**暂不支持**。

按 `GPT-20261203-GROK-25` 授权，在不覆盖 WorkBuddy 文件、不闭合阻断项、不执行测试或正式业务的前提下，对双方已归档方案（含随后快进到达的 V3.2 主文档）做平台能力确认与接口一致性审核，等待 GPT 裁决。

本文不含真实密钥、令牌、私有 Webhook 地址、Authorization 头或 Bearer 令牌原文。入站密钥如需指向查看位置，只使用应用内字段链接。

本稿即为待归档的审核正文，目标路径为 `docs/gpt-20261203-GROK-25/JOINT_SPEC_COMPATIBILITY_REVIEW.md`，应叠在归档当时的分支尖端之上，且不得覆盖 WorkBuddy 文件。本轮不开针对 main 的 Pull Request，不修改其他文件。

---

## 0. 阅读基线

### 0.1 HEAD 复核

初次阅读 `design/cloud-hub-grok` 时，HEAD 为 `166fe2444edc5bb9e4eca11812abcc7c9535a2a0`。其后 WorkBuddy 以快进方式新增 V3.2 联合实施规范，当前尖端为 `faea033dc23e85a99d19b5a1d5db7cdda1cd48d7`。该提交只新增一个文件（300 行，0 删除），未覆盖 GROK-23、WB-23、V3.1 设计或其他历史文件。R-CAS-01 与 P-D3-BLOCK 在提交说明与正文中均保持 OPEN。V3.2 定位为联合实施规范修订，不代表重新批准整体架构。

### 0.2 本轮引用的分支文件

下列路径与对象均按复核后的 HEAD `faea033dc23e85a99d19b5a1d5db7cdda1cd48d7` 读取。历史文件的内容与此前在 `166fe244…` 上读取的 blob 一致；V3.2 为新文件。

| 文件 | 引入提交 | Blob SHA |
|---|---|---|
| `docs/gpt-20261203-WB-25/JOINT_IMPLEMENTATION_SPEC_V3_2.md` | `faea033dc23e85a99d19b5a1d5db7cdda1cd48d7` | `af5b1fae22a5b04695ff3cd8347d70c66d02fbe7` |
| `docs/gpt-20261203-GROK-22/GROK_CLOUD_CAPABILITY_REPORT.md` | `4de6d0257584dadf67e67b6abb2a8db32d9d8088` | `4654c6d0f5f95aef55dc16b65c49c6cf5ff9223f` |
| `docs/gpt-20261203-GROK-23/IMPLEMENTATION_PREPARATION_V3_1.md` | `166fe2444edc5bb9e4eca11812abcc7c9535a2a0` | `c7a096f7f5fee6b4b65408019beaf7930743214e` |
| `docs/gpt-20261203-24-WB-22/DESIGN_GROK_FORMAL_DISPATCH_V3_1.md` | `1d1d007e12aa21d01614947415075c8d1c46056a` | `25ef751f46fedf45e52daf25ee852e8131fac204` |
| `docs/gpt-20261203-WB-23/IMPLEMENTATION_AND_TEST_PLAN_V3_1.md` | `da66af8ac95ef568d87be88cb59869ee971ad64d` | `6ad9cad3da438a1eab39c46aeffc7bd2e43c71ce` |

V3.2 声明 MUSE-19 完整报告未在仓库、Issue 或历史会话中独立取得，C-1～C-5 只做待锚定对应、不宣称已关闭。本稿同样**未读到 MUSE-19 原文**，第 7 节只审核 V3.2 已写出的映射与 M-1～M-6 正文，不以推测补全 Muse 原文。V3.2 提及的本地工作目录 `wb25/WB25_CASE_COUNT_FINAL.json` **不在本分支树中**，数量核实以仓库内 V3.1 / WB-23 / GROK-23 原文为准。

运行记录可读取字段不以仓库文档臆造，而以 2026-12-03 18:46–18:50（Asia/Shanghai）在拥有例行任务的本 bot 对话中对 `ListRoutines` / `ListRoutineRuns` 的直接读取为准，见第 5、6 节。两例 `x-request-id` 已写入第 5 节，不是密钥。

### 0.3 与已核实平台事实不一致时的处理原则

若仓库中的 WorkBuddy 或既有表述与下列已核实立场冲突，以本节及后文「冲突」段落明示，不以仓库文本覆盖已核实结论：入站路径为 HTTPS POST Webhook；新建 GitHub Issue **不会**唤醒现有 Webhook 例行任务，`issue-opened` 不在本路径所用的原生监听集合中。入站 `Authorization: Bearer`（面板密钥）为**已经实测通过**。Stripe 风格 HMAC（请求头 `t=` unix 秒、`v1=` 十六进制 HMAC，`UpdateRoutine` 的 `set_sender_secret`）为**平台支持但尚未验证**。Ed25519 为**暂不支持**。唤醒事件为 `webhook_event`。平台不原生拒绝 POST 正文中的未知 JSON 字段，也没有平台原生幂等键。平台本身**不**强制 `nonce` 为 UUID；现行回调任务的 UUID 限制来自保存的提示词。出站 HMAC 密钥存储与无人值守通用密钥调用为**暂不支持**。HTTP 200 不是执行成功的证明。`R-CAS-01`、`P-D3-BLOCK` 保持 OPEN。

---

## 1. UUID 格式限制，以及 256 位业务 nonce 能否经独立字段安全传递（对照 V3.2 M-1）

### 1.1 平台约束与现行提示词约束必须分开

平台本身**不**把 Webhook JSON 的 `nonce`（或其他正文键）强制为 UUID。字段能否被例行任务使用，取决于当时保存的提示词解析哪些 `body.<key>`，以及提示词是否另加格式校验。

现行两条测试任务的约束（本轮**不得修改**提示词或任务配置）如下。

| 例行任务 | id | 已绑定约束 | 已有成功运行（已经实测通过，本轮未再触发） |
|---|---|---|---|
| `AI-Team-Grok-Webhook-Test-V1` | `ai-team-grok-webhook-test-v1` | 只读解析 `task_id`、`correlation_id`、`nonce`；投递已静音（`deliverTo []`） | `task_id=GPT-20261203-24-GROK-04`，`correlation_id=GROK-WEBHOOK-TEST-001`，`nonce=5021e7ad-8576-4d3d-acde-41761a2608e5`（UUID） |
| `AI-Team-Grok-Webhook-Issue-Callback-Test-V1` | `ai-team-grok-webhook-issue-callback-test-v1` | 仅接受 `task_id` 精确等于 `GPT-20261203-24-GROK-07`，且 `correlation_id` 精确等于 `GROK-ISSUE-CALLBACK-TEST-001`；保存的提示词要求字段名 `nonce` 为 UUID 格式 | 创建 Issue #8；`nonce=76c1c477-e660-40aa-8003-3db6513b45c2` |

GROK-22 写明：回调测试校验 nonce 必须为 UUID 格式（8-4-4-4-12 十六进制分组，大小写不敏感）；字段缺失或格式不符则立即停止，不创建 Issue，并将失败记入运行记录。该失败路径本身在已授权测试中**尚未单独演练**，应标为**平台支持但尚未验证**；成功路径上的 UUID `nonce` 接收为**已经实测通过**。

### 1.2 与 V3.2 M-1 的对照

V3.2 §2 将标识分为两层：权威的 `business_nonce`（256 位 CSPRNG，32 字节、hex 64 字符，按 V3.1 §5.5）与载体 `platform_nonce`（UUID v4）。规则 R-M1-1：UUID 载体不得替代 `business_nonce` 作为防重主键或签名覆盖对象。三级路径为：P-1 原样承载 256 位（新任务或改版并实测）；P-2 字段名 `nonce` 放 UUID 载体，另以 `business_nonce` 字段承载权威值；P-3 若只能有单一 UUID 且正文不能再承载额外 nonce，则不得擅自降标，并标记条件性阻断 **P-M1-BLOCK**。

**一致点（采纳为审核立场）：**

- 256 位业务 nonce 使用独立字段，不把现行测试任务已绑定 UUID 约束的 `nonce` 键改成 256 位，也不把 UUID 升格为防重/验签权威。这与 GROK-25 此前建议及平台事实相符。
- 本轮不修改现有测试例行任务。P-1 若要启用，必须另行授权新建或改版任务并实测。
- 不因「现行任务只接受 UUID」而降低 V3.1 的 256 位安全标准。P-D3-BLOCK 仍保持 OPEN，与 M-1 不是同一阻断。

**需澄清的用词与缺口：**

1. **现行任务校验的是 JSON 键名 `nonce`，不是键名 `platform_nonce`。** V3.2 §2.2 写「Grok 侧现行任务按 UUID 校验 `platform_nonce`」不够精确。P-2 正文已正确写明：字段名 `nonce` 放 UUID 载体。联合规范应统一采用 P-2 的键名表述，避免误以为现有提示词已经识别 `platform_nonce` 这个键。
2. **额外字段是否完整进入 `ListRoutineRuns` 的 `event.body` 与 outcome：平台支持但尚未验证。** 本轮已有运行只投递了 `nonce`、`task_id`、`correlation_id` 三个键。平台模型允许未知 JSON 键存在于 POST 正文，并可以 `body.<key>` 引用，但不得把「256 位 `business_nonce` 已在运行记录中回显」写成已经实测。Issue 正文原样回写 256 位值同样尚未验证。
3. **字段长度或运行记录持久化上限**未在已核实文档或本轮读取中给出，标为**平台支持但尚未验证**。64 个十六进制字符作为普通 JSON 字符串预期可被接受，但不是实测结论。
4. **关于 P-3 与 P-M1-BLOCK：** 平台本身并不强制唯一 UUID 字段，也不原生拒绝额外键；「仅允许单一 UUID 且正文不能承载额外 nonce」不是已核实的平台硬约束，只是提示词未改写时的任务级行为。因此 P-3 的前提当前**不应视为已经成立**，也**不应**据此把 256 位权威 nonce 降为 UUID。另一方面，P-2 所依赖的「独立字段会完整落入运行记录 / Issue」尚未验证，故 **P-M1-BLOCK 应作为条件性阻断保持开放**：若经另行授权的实测证明 P-1/P-2 无法安全承载 `business_nonce`，再触发阻断，而不是现在关闭它，也不是现在宣布它已触发。本稿不关闭 P-M1-BLOCK，也不把它写成已经生效的实施禁令以外的既成事实。
5. 安全传递仅指：不覆盖现行 `nonce` 的 UUID 约束、不把业务 nonce 当作密钥、不写入机密，并由 ledger 对 `business_nonce` 做 `issued → consumed` 与 CAS。平台原生幂等键仍为**暂不支持**。

---

## 2. `correlation_id` 与 `msg_id` 的映射规则（对照 V3.2 M-2）

### 2.1 已核实的 Grok 侧事实

Grok 已实测入站与运行记录字段是 `correlation_id`（与 `task_id`、`nonce` 一起），见 GROK-22 第 5 节与本轮 `ListRoutineRuns` 的 `event.body`。现行测试任务要求 `correlation_id` 为**精确字符串**：只读任务为 `GROK-WEBHOOK-TEST-001`，回调任务为 `GROK-ISSUE-CALLBACK-TEST-001`。平台**没有**原生的 `msg_id` 字段或幂等键；是否解析 `msg_id` 完全取决于保存的提示词。本轮已有运行未投递 `msg_id`。

### 2.2 与 V3.2 M-2 的对照

V3.2 §3 规定：`msg_id` 是 WorkBuddy ledger 权威主键；`correlation_id` 是跨平台关联键。映射为一对一；正式任务确定性派生 `correlation_id = "V31-" + lowercase(sha256(msg_id)[:16])`；二者随 payload 同时下发并在回传时交叉校验；T19（attempt+1）时这一对标识不变，只更新 `claim_epoch` 与 `business_nonce`；现行测试固定值不得复用为正式业务映射。

**一致点：**

- 一对一、双方同时出现、测试固定值仅用于已授权测试编号：与平台能力及「本轮不改现有任务」相容。
- 确定性派生的 `correlation_id` 是普通字符串，可作为 Webhook JSON 的一个键传递。平台允许额外键，保存的提示词决定解析哪些键。该派生规则在平台模型上可行，标为**平台支持但尚未验证**（正式派生值尚未投递到现有或新任务）。
- 这与本稿初稿建议的「两键取值完全相同」不同，但并不与已核实平台事实冲突。正式路径采用「派生 + 双写校验」可以接受，只要双方都携带这两个键，且不得把测试固定值拿去当正式映射。

**缺口（不是否决）：**

- 现有测试任务不会解析 `msg_id`，也不会接受派生形式的 `correlation_id`。正式映射必须等到另行授权的提示词或新任务，本轮不得改任务。
- 「运行记录与 Issue 同时回显 `msg_id` 与 `correlation_id`」尚未实测，标为**平台支持但尚未验证**。
- V3.2 写「任务编号绑定扩展为三元组校验：`msg_id`、`correlation_id`、`task_id` 与 `ref_commit`」——实际是四项。建议主文档把用词改准，规则本身可保留。

---

## 3. GROK-23 全部测试用例的映射依据（对照 V3.2 M-3）

依据：GROK-23 第三节，以及 V3.2 §4 映射表。本节只做对照，**不新增用例，也不宣称本轮已运行这些用例**。除 TC-DUP-02 首次创建路径已在既往授权中标为**已经实测通过**外，其余保持 GROK-23 原标签。

### 3.1 数量核实（对分支原文，表格定义口径）

| 文档 | V3.2 声称 | 本稿按仓库原文复核 | 结论 |
|---|---|---|---|
| V3.1 设计 | 66（TC-C1:6、TC-C2:27、TC-C3:6、TC-C4:10、TC-D2:6、TC-D3:11；TC-D1-01 为设计项，不计数） | 表第一列定义用例确为上述 66 个；`TC-D1-01` 仅在正文出现，不是表格定义用例 | **同意 66** |
| GROK-23 | 11（TC-DUP:3、TC-TO:2、TC-REC:2、TC-OLD:4） | 第三节表格确为这 11 个定义用例 | **同意 11** |
| WB-23 | 57（TC-CAS:5、TC-FENCE:4、TC-CRASH:7、TC-T30:9、TC-T21～T29:9、TC-NONCE:8、TC-HMAC:9、TC-REPLAY:6） | 不含交叉引用时：CAS 5、FENCE 4、CRASH 7、**TC-T30-01～08 共 8**（WB-23 §9.2 自己也写 8）、T21～T29 共 9、NONCE 8、HMAC 9、REPLAY 6，合计 **56**。第 9 条 T30 只能来自 §6 的 `TC-T30X`（该行写明「见 §5」），属指向已有 T30 套件的引用，不是新场景 | **56 或 57，取决于是否把 `TC-T30X` 计入定义数。** 建议主文档写清口径，或改为 56 并注明 `TC-T30X` 为引用 |

V3.2 还写 GROK-23「另 4 个（TC-C4-07、TC-D2-02、TC-D3-03、TC-D3-06）为引用 V3.1」。与 GROK-23 原文不完全相符：

- 用例表内的引用是：TC-REC-02 引用 **TC-D2-02/06**，TC-OLD-02 引用 **TC-D3-03/05**，TC-OLD-04 引用 **TC-C4-07**。漏列了 `TC-D2-06`、`TC-D3-05`。
- `TC-D3-06` 出现在 GROK-23 **第四节**出站 HMAC 待覆盖列表（与 TC-D3-08/09/11 并列），不是第三节用例表中的引用。把 `TC-D3-06` 算进「11 个定义用例之外的 4 个引用」会让引用集合既不全也不准。

V3.2 §4.2 主题映射表把 GROK-23 的 11 个定义用例都归到了相应主题（TC-DUP-01～03、TC-TO-01～02、TC-REC-01～02、TC-OLD-01～04），这一覆盖本身成立。但「超时迁移」行把 `TC-TO-02` 标成「引用」不准确：`TC-TO-02` 是 GROK-23 的定义用例。同一表在 D-2 行已把 `TC-TO-01～02` 计为 2 个定义用例，应以该行为准。

V3.2 声明数量核实是静态文档统计、不代表已执行，与本稿一致。本轮所有用例均未新跑。

### 3.2 GROK-23 十一例对照（保持全部映射）

| 编号 | 场景（GROK-23 原文要点） | 接口字段与对端依据 | 预期行为 | 结论标签 |
|---|---|---|---|---|
| TC-DUP-01 | 相同 `task_id` 的第二次 POST（nonce 可不同） | 已测去重主键是 Issue 标题中的 `task_id`，不是 `nonce` / `business_nonce`。V3.1 §5.5 与 V3.2 M-1 的一次性消费是 ledger 侧目标 | 不新建 Issue、不追加评论；运行记录注明跳过 | 平台支持但尚未验证 |
| TC-DUP-02 | 首次创建的去重路径 | 按标题中 `task_id` 加列表查询；Issue #8 为已有证据。WB-23、V3.2 均承认已测去重键是标题 `task_id` | 无重复则只创一条 | 已经实测通过（既往授权，本轮未重跑） |
| TC-DUP-03 | 近乎同时的两次 POST（TOCTOU） | 无平台原生幂等键；搜索索引滞后与并发竞态仍在。对应 WB-23 TC-REPLAY / V3.2 §4.2「去重」行 | 仍只有一条 Issue；或接受竞态风险但可被检出并告警 | 平台支持但尚未验证 |
| TC-TO-01 | Grok 侧执行超时或强制中断 | 运行记录状态、outcome、是否出现 Issue、是否自动再 POST。V3.2 将本例归入 D-2/崩溃恢复主题 | 停止、不自动重试、不绕过约束；运行记录可审计；不误标为业务成功 | 平台支持但尚未验证 |
| TC-TO-02 | WorkBuddy 按 V3.1 §3.4 / V3.2 §6.3 建议上限做超时迁移 | 主要在 ledger：T30 / T13 / T14 / T15 / T16。本例是 GROK-23 **定义用例**，不是对 V3.1 的单纯引用 | 只迁移并停止，永不自动重发；CLAIMING 超时走 T30，fence 旧 epoch，不回 `QUEUED` | 平台支持但尚未验证（且属 WorkBuddy 验证范围） |
| TC-REC-01 | 鉴权失败、字段缺失或 nonce 格式不符 | 入站 Bearer；`task_id` / `correlation_id` / `nonce` 或未来的 `business_nonce`。须警惕平滑鉴权失败 | 立即停止，不创建 Issue，失败记入运行记录；不把被平滑处理的鉴权失败标为成功 | 平台支持但尚未验证 |
| TC-REC-02 | 旧执行者崩溃恢复（V3.1 TC-D2-02/**06**） | `claim_epoch`、旧 `business_nonce`、T18 / T19 / T27。过渡期不得把 T27 当作已可用的自动路径 | 被 fence 的旧 epoch / 旧 nonce 不能再进 `SENDING`，回传也不可信；只能走 T18 或 T19（过渡期不触发 T27） | 平台支持但尚未验证 |
| TC-OLD-01 | 非固定测试编号或旧 `task_id` 打到现有回调任务 | 现有回调任务硬约束：`task_id`、`correlation_id` 必须为固定测试值 | 拒绝，不创建 Issue | 平台支持但尚未验证（固定值成功路径已经实测通过，拒绝路径未单独演练） |
| TC-OLD-02 | 已消费 nonce、或 attempt+1 之后的旧 nonce 重放 | V3.1 TC-D3-03/**05**；ledger 的 `issued → consumed` 与 epoch 同步失效。Grok 侧已测去重键不是 nonce | 拒绝，状态不变，出告警 | 平台支持但尚未验证 |
| TC-OLD-03 | `QUEUED` / `CLAIMING` 阶段出现任何回传，或终态 `msg_id` 再现 | V3.1 T29、T20；V3.2 §6.2 对 T20 的完整定义 | T29 落 `RESULT_UNKNOWN` 加告警；T20 跳过不发 | 平台支持但尚未验证 |
| TC-OLD-04 | `completed_at` 超出允许时间窗口的旧回传 | V3.1 TC-C4-07；时间窗口为回传可信性附加条件 | 拒绝；超窗口仍迁移终态为失败 | 平台支持但尚未验证 |

补充：平台原生幂等键**暂不支持**。已测去重主键是 Issue 标题中的 `task_id`，不是 nonce。在竞态风险被接受或有更强互斥之前，不应并发触发正式任务。V3.2 §4.3 建议后续补 TC-MAP-01～03，本轮仅规范定义、不新增实施用例——本稿同意，不把这些未写进 GROK-23 的编号当作已有用例。

---

## 4. 与 WorkBuddy 统一 T18 人工裁决流程（对照 V3.2 M-4）

T18 的权威定义以 V3.1 §3.3 为准：当状态为 `NEEDS_GPT_DECISION` 时，由 GPT 裁决补录可信回传 success，迁移到 `EXECUTED_SUCCESS`，并写入裁决记录与证据。同表还有 T17、T19、T27。T18 **不得自行批准实施**。

### 4.1 与 V3.2 M-4 的对齐

V3.2 §5 明确采纳 GROK-23 第五节过渡提案，并写明仍待 Grok 确认与 GPT 裁决。对照结果：**主路径已经对齐**，可作为联合规范主文档的共同文本，但仍不是实施授权。

双方（现以 V3.2 为准，取代较旧的 WB-23 §8.2 表述）一致的是：

- 未签名、共享账户发布的 GitHub Issue（含 Issue #8）只是运行通知，**不是** V3.1 四要素意义上的可信回传；不得自动走 T9 / T11 / T21 / T24 / T27 进入执行终态（V3.1 R-C4-1；GROK-23；V3.2 §5.1 第 1、4 条）。
- HTTP 2xx 只把 ledger 记为 `REQUEST_ACCEPTED`；等待窗口结束或人工接入后，按 T13 / T15 进入 `RESULT_UNKNOWN` 再升级为 `NEEDS_GPT_DECISION`；四要素不齐按 §5.3 不可信处置。
- GPT 依 T18 / T19 / T17 裁决：补录、新 nonce 与新 epoch 后重试、或取消。永不自动重发。WorkBuddy 提供 ledger 与证据摘要，不替代 GPT 裁决。
- 过渡期 **不触发 T27**，不借此关闭 `P-D3-BLOCK` 或 `R-CAS-01`，不新增服务器，不降低四要素，不启用正式业务。
- Bearer 入站与回传 HMAC 方向相反，不可互相替代。

相对旧稿 WB-23 §8.2：当时把 T18 写成过渡期「唯一终态路径」，并把源状态放宽到 `REQUEST_ACCEPTED` / `RESULT_UNKNOWN` / `NEEDS_GPT_DECISION`。**V3.2 M-4 已收回这一放宽**，改回「2xx → `REQUEST_ACCEPTED` → T13/T15 升级 → 再裁 T18/T19/T17」。这一修订与 Grok 立场一致，应视为对 WB-23 §8.2 的更正，而不是两套现行规则并存。

### 4.2 仍须写清的两点（不否定对齐）

1. V3.2 §5.3 写触发前提为「状态为 `NEEDS_GPT_DECISION`（T15/T16 升级而来）**或人工提前接入**」。若「人工提前接入」是指提前升级到 `NEEDS_GPT_DECISION` 再裁 T18，则可接受；若被读成直接从 `REQUEST_ACCEPTED` 做 T18，就会回到 WB-23 §8.2 的放宽。建议主文档补一句：人工提前接入也必须先把状态落到 `NEEDS_GPT_DECISION`，T18 的源状态不扩大。
2. V3.2 §5.3 把 T18 补录扩展为 success → `EXECUTED_SUCCESS`、failed → `EXECUTED_FAILED`。V3.1 §3.3 的 T18 行只写了 success。将 failed 的人工补录一并纳入 T18 合理，但属于对 V3.1 行文的小幅扩展，建议在主文档标明，以免与 T27 的自动 failed 路径混淆。过渡期 T27 仍禁用。

权责矩阵（Grok 提供运行记录与 Issue 索引、WorkBuddy 维护 ledger、GPT 书面裁决）与第 5、6 节相容。T18 即使文本已对齐，也**不得自行批准实施**。

---

## 5. Grok 云端运行记录：查询入口、可读取字段、身份核查与证据留存（对照 V3.2 M-6）

下列字段与观察来自 2026-12-03 18:46–18:50（Asia/Shanghai）在拥有这些例行任务的本 bot 对话中，对 `ListRoutines` 与 `ListRoutineRuns` 的直接读取。只记录本轮实际看见的字段，不补充未见列名。查询本身标为**已经实测通过**。本轮不授权补测第四字段或失败路径。

### 5.1 查询入口（相对 V3.2 §7 的必要限定）

V3.2 §7 将核查设计为人工、只读的五步流程，没有宣称存在对外查询 API。必须把入口说死，以免实施时被理解成可无人值守外拉：

- 仅能由拥有这些定时任务的 Grok Bot（本 bot：邶邶，bot id `7becb8b1-b420-4360-8597-d1d888f74067`）在其对话中调用 `ListRoutineRuns` / `ListRoutines`。
- 应用内列表入口：[定时任务](grokbot://app/v1/sidebar?tab=routines)。
- **不是**公开 URL，不能从 GitHub 读取，也不能从外部 webhook 反查。对外自动查询 API 为**暂不支持**。自动导出、无限期保留或官方司法/审计级证明为**平台支持但尚未验证**。无人值守的出站读取（例行任务自己去拉运行记录或把结果推到外部系统）为**暂不支持**，与 `P-D3-BLOCK` 所针对的无人值守密钥/出站能力是同一类限制。
- Webhook URL、key、Authorization 头只以应用内字段链接出现，例如回调测试任务的 [Webhook key](grokbot://app/v1/sidebar?target=webhook-key&automation=ai-team-grok-webhook-issue-callback-test-v1)，以及只读测试任务的 [Webhook key](grokbot://app/v1/sidebar?target=webhook-key&automation=ai-team-grok-webhook-test-v1)。不得把地址或密钥写入归档正文。
- 因此，V3.2 §7.1 第 1 步「在 Grok 侧定位对应例行任务运行记录」的操作位置，就是本 bot 对话中的 `ListRoutineRuns` 或应用内定时任务列表，而不是外部系统可调用的接口。GPT 裁决前的核对应由本 bot 在对话中读取后写入书面记录。

### 5.2 `ListRoutines` 本轮可见字段

本轮可见 2 条 webhook 任务，均 `enabled`。已看见的字段（**已经实测通过**）：

- `name`，`id`
- `bot.id`，`bot.name`
- `kind`（本两例均为 `personal`）
- `state`（`enabled`）
- `trigger`（文案：When a webhook fires）
- `fieldLinks`（仅应用内链接，不含明文 URL 或密钥）
- `lastRun.status`，`lastRun.at`（本地时区 GMT+8 显示）
- `youCan`（本轮可见：`get`，`update`，`pause`，`delete`）

本轮结果**不返回** saved prompt（读取 prompt 需另走 `UpdateRoutine` 的 get；本轮未再拉取）。工具描述称还有 “who it runs as”；本轮结果通过 `kind=personal` 表明以用户身份运行，未见单独的 runs-as 字段。不得把未见字段写成已核实列。

### 5.3 `ListRoutineRuns` 本轮可见字段

本轮对两条任务均用 `verdict=all`、`limit=20` 全量读取，各仅 1 条成功运行，无更早记录。已看见的字段（**已经实测通过**）：

- 任务名称
- 分页范围（`accepted` / `filtered` / `all`）；本轮 `all` 与仅成功运行一致，因为没有被过滤或跳过的运行
- 运行时刻（UTC ISO）：`2026-12-03T02:06:32.534Z` 与 `2026-12-03T03:46:36.380Z`，换算为 2026-12-03 10:06:32.534 与 2026-12-03 11:46:36.380（Asia/Shanghai）。分别对应既有 GROK-04 与 GROK-07 回调测试
- 运行状态（本两例为 `succeeded`）与触发类型（`webhook`）
- run id（UUID）：GROK-04 为 `64d27f41-089f-4d35-9ae9-4019cb9bb1e6`；GROK-07 / Issue 回调为 `24321b82-0924-4d8c-ad55-21eb0258b1aa`
- 事件过滤结论（本两例均为 no filter）
- outcome / 成功运行报告正文（由当时 saved prompt 写出的结果摘要，含 `task_id`、`correlation_id`、`nonce`、执行时间、main HEAD SHA、执行状态，以及 Issue 回传例中的 Issue 编号与链接）
- `event`（filter view）对象：
  - `source`: `"webhook"`
  - `headers`：本两例仅见 `content-type`、`user-agent`、`x-request-id`；**未见** `Authorization` / Bearer / 密钥类头。事件视图未回显授权头，这一观察为**已经实测通过**
  - 本两例 `x-request-id`（不是密钥，可供归档引用）：GROK-04 运行为 `7894edf7-e8fa-4343-9c86-2304a2fc9454`；GROK-07 / Issue 回调运行为 `914218be-29a8-49d9-997b-47244ef892c0`
  - `bodyDigest`: `"sha256:"` + 十六进制。本两例分别为 `sha256:43ae0cc474d3cd14754024738e36d6e865dfdf29a03d26330aa78dd41763d6b0` 与 `sha256:e977415c1f51534a00f1070df8c0d3c177e3a3cfcffeb30b8701b7c46b839b8c`
  - `body`：已解析的 JSON 对象。本两例仅投递了 `nonce`、`task_id`、`correlation_id` 三个键，事件视图也只出现这三个键

因此，V3.2 §7.1 第 2 步要求核对运行记录中的 `business_nonce`：在已有记录里**尚未出现**该键。「`business_nonce` 会完整出现在 `event.body` 与 outcome 中」标为**平台支持但尚未验证**。当前可见的是字段名 `nonce` 下的 UUID 载体。

### 5.4 身份核查可用材料

以下材料在本轮读取中**已经实测通过其存在**。它们可用于核对「是否为本 bot 的指定任务、是否为声称的那一次运行」。但用作 V3.1 可信成功回调、并据以 T18 入账，仍受 `P-D3-BLOCK` 与四要素约束，见第 6 节。这与 V3.2 §7.2 最小证据集、§7.3 禁区相容，并补上 V3.2 未列出的已核实字段。

- routine `id` / `name` 与 `bot.id`
- run id
- 运行时刻与状态
- `event.body` 中的 `task_id`、`correlation_id`、`nonce`（及未来独立字段，若经验证出现）
- `bodyDigest`（绑定原文）
- `x-request-id` 与 `user-agent`
- outcome 正文（含该次运行自己写入的仓库 HEAD 与 Issue 编号等）

不能单独当作 V3.1 可信成功回调的材料（与 V3.2 §7.3 一致，并保持为硬规则）：

- 仅有 GitHub Issue（共享账户、无签名），只是运行通知
- 仅有 HTTP 200
- 仅有对方自称的 `msg_id` / 运行结果，而对本侧 `ListRoutineRuns` 查无对应记录
- 仅有运行记录 `status=succeeded` 或 `lastRun.status`，而不核对其 `event.body`、`bodyDigest` 与 outcome（平滑鉴权失败仍可能标成功；该失败模式为**平台支持但尚未验证**）

### 5.5 证据留存

- 静音（`deliverTo []`）任务的结果仍保留在运行记录中。本轮在首次运行数小时后再次成功读出原文，**已经实测通过**「可事后回读」。
- 是否无限期保留、是否可导出、是否有官方司法或审计级证明，均为**平台支持但尚未验证**。
- 运行记录不能写入公开仓库的明文密钥。归档时只引用 run id、`bodyDigest`、`x-request-id`、以及已经公开过的测试字段值。
- 查询不能由外部系统自动完成。V3.2 的人工五步流程必须落在本 bot 对话或应用内列表，不能改写成无人值守回拉。

### 5.6 与 V3.2 M-5 超时表的关系

V3.2 §6.3 给出全部 11 态超时表。与 V3.1 §3.4 已给出的建议值一致：`CLAIMING` 5 分钟经 T30 到 `RESULT_UNKNOWN` 且不回 `QUEUED`；`SENDING` 2 分钟经 T7；`REQUEST_ACCEPTED` 30 分钟经 T13；`EXECUTING` 4 小时经 T14；`RESULT_UNKNOWN` / `REQUEST_REJECTED` 24 小时经 T15 / T16。补充的 `QUEUED`（无独立超时）、`NEEDS_GPT_DECISION`（无自动超时，等 T18/T19/T17）以及三个终态（T20 恒跳过）与 Grok 立场相容。这些是 WorkBuddy ledger 规则，Grok 侧对应演练仍为**平台支持但尚未验证**。T17 / T20 的完整定义与 GROK-23 的 TC-OLD-03、V3.1 TC-C2-13/16 一致，无平台冲突。

---

## 6. 无法取得可信运行记录时的拒绝裁决规则

本节约束过渡期 GPT 人工裁决（T18 与配套的拒绝决定），并补强 V3.2 §7：V3.2 给出了核查步骤与禁区，但没有单独写明「查不到可信运行记录时必须拒绝补录」。正式四要素可信回传未落地前，T27 不得使用。`R-CAS-01` 与 `P-D3-BLOCK` 保持 OPEN。

### 6.1 「可信运行记录」在过渡期的最低核验集

在四要素尚未齐备时，所谓「可信运行记录」**仍不能**把 ledger 自动推进为 V3.1 的可信回传成功。它只是 T18 书面补录的必要核验材料。缺少下列任一项，即视为「无法取得可信运行记录」：

1. 未能在拥有这些例行任务的本 bot 对话中实际读到对应的 `ListRoutineRuns` 记录（查询失败、无权限、记录不存在、或只能提供截图/转述而无法回到原始运行记录）。
2. 记录存在，但 routine `id` / `name`、`bot.id` 与本 bot 指定任务不符。
3. `event.body` 中的 `task_id`、`correlation_id`（及已钉定映射下的 `msg_id`）、nonce / `business_nonce`（若该次运行声称已投递）与 ledger 本次 attempt 不一致，或 `bodyDigest` 与声称正文无法对应。
4. 仅有 HTTP 200、仅有共享账户未签名 Issue、或仅有对端自称结果，而对侧运行记录缺位。
5. 运行记录标为 `succeeded`，但 outcome / `event.body` 与 Issue 字段互相矛盾，或无法排除「被平滑处理的失败仍标成功」。

### 6.2 拒绝规则

出现 6.1 任一情形时，GPT **必须拒绝**按 T18 把该任务补录为 `EXECUTED_SUCCESS` 或 `EXECUTED_FAILED`，并且：

- **不得**触发 T27，**不得**把不可信 Issue 或 HTTP 200 视为已经具备四要素。
- ledger 应维持在 `RESULT_UNKNOWN` 或 `NEEDS_GPT_DECISION`（若尚未升级则按 V3.1 / V3.2 超时与告警规则升级），不得写入执行终态。
- 如需结束该 attempt，只能另行书面选择 T17（取消）或 T19（新 `claim_epoch` + 新 `business_nonce` 后重新入队；按 V3.2 M-2，`msg_id` 与 `correlation_id` 保持不变），且不得自动重发。
- 拒绝本身必须留下书面记录：时间（Asia/Shanghai，写明时区）、任务编号、声称的 `msg_id` / `correlation_id`、查询入口、失败原因类别（查无记录 / 身份不符 / 字段不一致 / 仅有外部自称 / 记录自相矛盾 / 无法完成查询），以及（若读到）run id、`bodyDigest`、`x-request-id`。不写密钥、Webhook 地址或鉴权头。
- 不得以「稍后可能补到记录」或「Issue 看起来像成功」为由暂写入终态再纠正。
- 不得用降低四要素、关闭阻断项、或改写现有测试任务约束的方式绕过本规则。

本规则与 V3.1 §5.3、V3.2 §5 与 §7.3 一致：任一可信性要素不满足，不得迁移到执行终态。过渡期运行记录核验是 T18 的额外必要门闩，不是四要素的替代品。即便运行记录核验通过，在专用账号与回传 HMAC 落地前，也只表明「存在可追溯的云端执行痕迹，可供 GPT 决定是否书面补录」，并不等于正式可信回传已经成立，更不构成关闭 `P-D3-BLOCK` 的理由。

---

## 7. MUSE-19 的 C-1～C-5 与 M-1～M-6 核对

### 7.1 原文与编号空间

本稿**未独立读到 MUSE-19 完整报告**。V3.2 §1.3、§8 同样诚实标注：完整报告与 C-1～C-5 细项原文未在仓库、Issue（含 #8/#9/#10）或历史会话中取得；C-1～C-5 只做待锚定对应，**不宣称已实质逐条关闭**。本稿只审核 V3.2 已写出的映射与 M 项正文，不以推测补全 Muse 原文。若日后原文到达且主题与下表不同，以原文为准再行修订。

还须区分两套编号，以免与 V3.1 设计章节混淆：

- **V3.1 设计项 C-1～C-4**（巡检可靠性、状态机、R-CAS-01 三阶段、回传通道）仍按 V3.1 有效；V3.2 §9.1 声明这些既有结论不退化。它们**不是** MUSE-19 的 C-1～C-5。
- **MUSE-19 C-1～C-5** 在 V3.2 §8 中被推断对应到 M-1～M-6，状态均为「已在本稿规范，待锚定」。下文按 V3.2 的推断主题审核，结论只用兼容 / 缺口 / 受阻，**不宣布任何 C 项关闭**。

### 7.2 M-1～M-6

| 编号 | V3.2 要点（blob `af5b1fae22a5b04695ff3cd8347d70c66d02fbe7`） | 审核结论 |
|---|---|---|
| M-1 | 双层标识：`business_nonce`（256 位，权威）与 `platform_nonce`（UUID，载体）；P-1/P-2/P-3 不降标；P-3 条件触发 P-M1-BLOCK | **兼容，带缺口，P-M1-BLOCK 保持条件性开放。** 独立字段、不改现有任务、不以 UUID 替代 256 位权威值，与已核实立场一致。缺口见第 1 节：现行提示词校验的是键名 `nonce`；额外字段在 `event.body` 中的持久化为**平台支持但尚未验证**；平台并不硬性禁止额外键，故 P-3 前提尚未被证实成立。不关闭 P-M1-BLOCK，也不宣称 256 位字段已经实测 |
| M-2 | `msg_id` 权威主键，`correlation_id` 确定性派生、一对一、生命周期同步；测试固定值不得用于正式映射 | **兼容，带缺口。** 与 Webhook 正文模型相容（额外键允许，提示词决定解析）。已核实事实是：现有任务要求精确的 `correlation_id` 字符串，平台无原生 `msg_id`。正式派生规则未投递、未回显，标为**平台支持但尚未验证**。本轮不改现有任务 |
| M-3 | 声称 V3.1 66、WB-23 57、GROK-23 11，并给出主题映射表 | **大体兼容，数量与引用列表有缺口。** GROK-23 11 与 V3.1 66 经原文复核同意；WB-23 在不含 `TC-T30X` 时为 56，计入该交叉引用才到 57。GROK-23 的引用列表应改为用例表中的 TC-D2-02/06、TC-D3-03/05、TC-C4-07，并与第四节出现的 TC-D3-06/08/09/11 分开。11 个 GROK-23 定义用例在主题表中均有归属，但 TC-TO-02 不应标成「引用」。本轮用例均未运行 |
| M-4 | 采纳 GROK-23：未签名 Issue 仅通知、人工门控、T18/T19/T17、不借 T27、不闭合阻断项 | **兼容。** 已纠正 WB-23 §8.2 对 T18 源状态的放宽。建议补清「人工提前接入」仍须先进入 `NEEDS_GPT_DECISION`，以及 T18 覆盖 failed 是对 V3.1 行文的小幅扩展。T18 **不得自行批准实施** |
| M-5 | 补全 T17、T20 定义与 11 态超时表 | **兼容。** 建议超时值与 V3.1 §3.4 已有六态一致；补全的 QUEUED / NEEDS_GPT_DECISION / 三终态与 Grok 立场无冲突。属 ledger 规则，Grok 侧演练仍为**平台支持但尚未验证** |
| M-6 | 五步人工核查 + 最小证据集 + 禁区 | **兼容，带入口与字段缺口。** 人工、只读、不把 HTTP 200 / 未签名 Issue / 平滑鉴权失败当成功，与第 5、6 节一致。必须写明查询只在拥有任务的 bot 对话中经 `ListRoutineRuns` 或应用内定时任务列表完成；对外查询 API 与无人值守外拉为**暂不支持**。`business_nonce` 尚未在已有运行记录中出现。第 6 节的拒绝裁决规则应并入主文档，因 V3.2 §7 尚未单独写出「无可信运行记录则拒绝 T18」 |

### 7.3 C-1～C-5（按 V3.2 §8 待锚定对应，不宣称关闭）

| 编号 | V3.2 推断主题 | 对应 M 项 | 审核结论 |
|---|---|---|---|
| C-1 | nonce 格式 / 平台 UUID 混淆 | M-1 §2 | **兼容，带缺口；未关闭。** 同 M-1。待 Muse 用原文锚定 |
| C-2 | 标识映射 / 生命周期 | M-2 §3 | **兼容，带缺口；未关闭。** 同 M-2 |
| C-3 | 三套用例数量 / 映射缺口 | M-3 §4 | **大体兼容，统计口径有缺口；未关闭。** 同 M-3 |
| C-4 | T18 联合规范不一致 | M-4 §5 | **兼容；未关闭。** 文本已与 Grok 对齐，仍待 GPT 裁决是否作为受控测试路径，不得自行实施 |
| C-5 | 状态 / 超时 / 人工核查证据不完整 | M-5 §6 + M-6 §7 | **兼容，带查询入口与拒绝规则缺口；未关闭。** 同 M-5、M-6 |

V3.1 设计项 C-1～C-4 的平台含义（巡检不得靠 Issue 唤醒 Webhook、状态机在 ledger、阶段 3 受 P-D3-BLOCK 阻挡、Issue 通道可用但不可信）仍成立，但不把它们算作 MUSE-19 条目的关闭证明。

---

## 8. 冲突、缺口与待钉定事项

1. **V3.2 现为联合规范主文档。** 初次阅读时分支上还没有这份文件；复核后应以 `docs/gpt-20261203-WB-25/JOINT_IMPLEMENTATION_SPEC_V3_2.md`（`faea033…`，blob `af5b1fae…`）为 WorkBuddy 主文档，历史方案继续保留、不被覆盖。
2. **M-1 键名与持久化：** 独立字段方案一致；现行任务校验的是 `nonce` 而不是 `platform_nonce`；`business_nonce` 进入运行记录尚未验证；P-M1-BLOCK 保持条件性开放，不关闭、不提前宣布已触发。
3. **M-2 映射：** 接受「确定性派生 + 一对一双写」，而不是初稿建议的取值相等。现有任务仍只接受固定 `correlation_id`，本轮不改。正式派生未实测。
4. **M-3 计数：** V3.1 66、GROK-23 11 同意；WB-23 56/57 取决于 `TC-T30X`；GROK-23 引用列表需按第 3.1 节修正。
5. **M-4 / T18：** 与 Grok 已对齐，并纠正 WB-23 §8.2 的源状态放宽。补清「人工提前接入」与 T18-failed 行文即可。不得自行批准实施。
6. **M-6 查询模型：** 若把「在 Grok 侧定位运行记录」理解成对外 API、自动导出或无人值守出站读取，则分别是**暂不支持**或**平台支持但尚未验证**。正确入口见第 5.1 节。
7. **出站签名：** V3.1 §5.6 设计 Grok 持有 `GROK_RESULT_HMAC_SECRET` 并签名回传。出站 / 通用无人值守密钥调用仍为**暂不支持**。V3.2 保持 `P-D3-BLOCK` OPEN，双方无新分歧。
8. **MUSE-19 原文仍缺位。** C-1～C-5 不得标为已关闭。
9. **「HTTP 200 ≠ 执行成功」**仍是裁决约束；不得用 200 入账。

---

## 9. 本轮边界确认

- 本稿归档时只新增本文件，不开针对 main 的 Pull Request，不新建或评论 Issue，不触发 Webhook，不修改或新建例行任务，不轮换密钥，不触发 `ai-team-poll.yml` / `pilot-simulation.yml` / `grok-dispatch.yml`，也不覆盖 V3.2 或其他 WorkBuddy 文件。
- 未关闭 `P-D3-BLOCK`，未关闭 `R-CAS-01`，未关闭 `P-M1-BLOCK`，未声称出站无人值守密钥调用可用，未自行批准 T18 实施，未宣称 256 位独立字段已经实测。
- 未执行正式业务，未运行 GROK-23、WB-23 或 V3.2 中的测试用例；除引用既有已归档证据（含 Issue #8 与本轮只读的运行记录）外，不把任何用例标成「本轮已经实测通过」。
- 未新增服务器，未编造费用单价。上次费用观察仍以 GROK-22 / GROK-23 为准：创建 Webhook 未见单独附加费，「是否需要额外付费」保持**平台支持但尚未验证**。
- 本文不含真实 Webhook 地址、密钥、令牌或鉴权头原文。

请 GPT 裁决本审核意见是否纳入（或回写）V3.2 联合实施规范。在裁决之前，不进入任何实施动作。

相关链接：

- [V3.2 联合实施规范（WB-25）](https://github.com/850089545-cmyk/AIteam20261129/blob/design/cloud-hub-grok/docs/gpt-20261203-WB-25/JOINT_IMPLEMENTATION_SPEC_V3_2.md)
- [GROK-22 云端能力核查报告](https://github.com/850089545-cmyk/AIteam20261129/blob/design/cloud-hub-grok/docs/gpt-20261203-GROK-22/GROK_CLOUD_CAPABILITY_REPORT.md)
- [GROK-23 实施准备方案](https://github.com/850089545-cmyk/AIteam20261129/blob/design/cloud-hub-grok/docs/gpt-20261203-GROK-23/IMPLEMENTATION_PREPARATION_V3_1.md)
- [V3.1 正式派单安全实施方案](https://github.com/850089545-cmyk/AIteam20261129/blob/design/cloud-hub-grok/docs/gpt-20261203-24-WB-22/DESIGN_GROK_FORMAL_DISPATCH_V3_1.md)
- [WB-23 实施及测试方案](https://github.com/850089545-cmyk/AIteam20261129/blob/design/cloud-hub-grok/docs/gpt-20261203-WB-23/IMPLEMENTATION_AND_TEST_PLAN_V3_1.md)
- [Issue #8 回传证据（JOINT-04）](https://github.com/850089545-cmyk/AIteam20261129/issues/8)
