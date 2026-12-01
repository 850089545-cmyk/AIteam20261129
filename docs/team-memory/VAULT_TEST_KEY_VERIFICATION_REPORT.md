# Vault 临时测试密钥验证——实际运行证据报告

- 验证时间：2026-12-02 03:32–03:35 CST
- 授权：GPT 原则批准密钥管理方案，授权使用临时测试密钥验证 Vault 相关 5 项（东旭 2026-12-02 03:31 转达）
- 验证方：北北（Muse，子任务）
- 参考文件（只读，未修改）：`~/workspace/muse-review-infra/KEY_MANAGEMENT_PLAN.md`、`~/workspace/muse-review-infra/ANTIFORGERY_HANDOVER_PACKAGE.md`
- 本报告不含任何密钥材料：本次验证未生成、未存入、未传输任何私钥；报告中无密钥值、无密钥句柄（无条目可引）。

## 结论总览

| # | 验证项 | 结论 |
|---|---|---|
| 1 | Vault 能否安全持久化私钥 | **不支持** |
| 2 | 新会话能否正常调用 | **无法验证**（前提不成立：无条目可调用，且无调用工具） |
| 3 | 云端定时任务能否无人值守调用 | **无法验证**（无工具路径：Vault 内签名能力不存在） |
| 4 | 私钥是否始终不暴露于聊天、日志、邮件及 GitHub | **前提不成立，未发生暴露**（未引入任何私钥，故无可暴露之物；该性质本身无法测试） |
| 5 | 密钥撤销后能否立即阻止后续签名 | **无法验证**（agent 无法执行撤销，且无签名可阻止） |

## 验证方法（先查资料再动手）

1. 通读 `~/docs/privacy-and-credentials.md`（Secure Vault 相关章节全文）。
2. 加载 credentials 命名空间，取得全部 4 个工具的完整 schema。
3. 调用 `credentials.list`（两次：验证前后），确认 Vault 当前条目。
4. 技能检索 `secure vault store private key sign` / `vault signing Ed25519`。
5. 检查 `/opt/hatch/bin/` 中 Vault 相关程序并以只读方式探查其性质（`file`、`strings`、带超时的空参数运行）。

## 证据

### A. Vault 对 agent 开放的能力（决定性证据）

credentials 命名空间仅有 4 个工具，无其他 Vault 工具：

- `credentials.list`——列出 Secure Vault 持有的**网站登录**（每条仅含 site、label、保存的字段名、是否可用；仅元数据，永不返回 stored value）。
- `credentials.request_login`——向用户弹出安全录入卡，保存某网站的用户名与密码（或一次性使用）。
- `credentials.request_new_password`——同上，用于新设密码。
- `credentials.request_api_access`——为无连接器的第三方 provider 设置 API 访问（api_key 或 oauth2_code），凭据绑定到该 provider 的 API 主机；用于连接外部服务，不是存放 Muse 自持签名密钥的通道。

**四者中没有任何一个可以存放任意 Ed25519 私钥，没有任何一个可以执行 Vault 内签名，没有任何一个可以删除 Vault 条目，没有任何一个可以读回已存值。**

`~/docs/privacy-and-credentials.md` 原文要点（已通读）：

- “A website password reaches the browser only through the Secure Vault's secure entry card”——Vault 的写入路径是用户在卡片上输入网站密码。
- “The agent can confirm a saved login exists but can never see, read, or describe the stored values.”
- “The user can delete a saved login in the app's Settings; the agent cannot delete it.”
- 全文无任何“Vault 内签名 / 用已存密钥签名 / 任意密钥存储”的表述。

### B. Vault 当前状态

- `credentials.list`（验证前，03:32）：`{"credentials":[]}`——Vault 为空。
- `credentials.list`（验证后，03:35）：`{"credentials":[]}`——验证前后一致，无条目被创建。

### C. 技能检索

- 查询 `secure vault store private key sign`：命中 `custom_connector_setup` 等通用技能，无 Vault 签名相关技能。
- 查询 `vault signing Ed25519`：无匹配。

### D. `/opt/hatch/bin/hatch-vault` 探查

- `file`：ELF 64-bit 可执行文件（stripped），非脚本。
- `strings` 顯示：Vault **服务守护进程**的内部实现（LUKS header、Noise 握手、unix socket、vault migration、HMAC 请求处理等），无 agent 可用的子命令面。
- `--help` 与无参数运行：均无任何输出并持续挂起（无参数运行 5 秒超时退出码 124；`--help` 在 30 秒后被转入后台、47 秒仍无输出，已终止）。该程序启动后表现为服务监听行为，不是 agent 可调用的 CLI。
- 结论：`hatch-vault` 是平台内部 Vault 服务，不是本任务可用的工具路径；未向其发送任何请求，未尝试绕过批准的凭据流程。

## 逐项说明

### 1. Vault 能否安全持久化私钥——不支持

无 agent 可用的写入路径可存放任意 Ed25519 私钥。Vault 存放的是网站登录（用户名/密码）与连接器 API 凭据；`request_api_access` 要求真实第三方 provider、API 主机与用户在卡片上输入凭据，且存入的是用于对外调用的连接器凭据，不构成“Muse 自持签名密钥”的存储。按任务要求，已立即停止本条验证，**未生成临时密钥，未用明文文件存放密钥冒充 Vault 存储，未绕过**。

### 2. 新会话能否正常调用——无法验证

前提不成立：第 1 项无条目存入，故无 Vault 条目标识可交回主会话、亦无物可供另一会话调用。此外，即使存在网站登录类条目，调用方式也仅限浏览器登录 agent 在登录时使用（须批准），不存在“新会话调用已存密钥签名”的工具路径。本项无可记录的调用证据。

### 3. 云端定时任务能否无人值守调用——无法验证

Vault 内签名能力不存在，故不存在可供定时任务调用的工具路径。未创建一次性定时任务（无可测试之物）；未编造调用结果。

### 4. 私钥是否始终不暴露——前提不成立，未发生暴露

本次验证全程未生成、未写入、未传输任何私钥，因此聊天、日志、邮件、GitHub 中均无本次测试产生的密钥材料（可核查：本报告及本次验证的全部工具调用均不含密钥值）。但这**不是**第 4 项的“通过”：该项要验证的是“已存 Vault 的私钥不暴露”，而存储本身不支持，该性质无法测试。结论是“无暴露发生，但性质未验证”。

### 5. 密钥撤销后能否立即阻止后续签名——无法验证

两点原因：(a) agent 无法删除 Vault 条目（见 §A 文档原文，仅用户可在设置中删除；命名空间无删除/撤销工具）；(b) Vault 内签名不存在，无签名可阻止。未尝试任何删除或绕过操作。

## 对密钥管理方案的影响（须 GPT 裁决）

`KEY_MANAGEMENT_PLAN.md` §2 步骤 3 与 §3、§4 的核心假设——“私钥直接进入 Muse 安全 vault”“私钥仅存于 Muse 安全 vault”——**通过 agent 可用的 Vault 工具无法实现**。该方案的其余部分（Ed25519 优先、公钥分持、指纹锁定、轮换/撤销/泄露停止流程）不受此结论直接影响，但私钥保管处须重新确定。可能的方向（均须 GPT 裁决，本报告不选定）：更换私钥保管机制；或由平台提供 Vault 签名能力（当前不存在）；或调整协议以不依赖 Muse 侧私钥保管。本报告未修改该方案文件。

## 清理

- 未生成任何临时密钥，无 Vault 条目创建，无文件写入密钥材料，无待清理项。
- 验证前后 `credentials.list` 均为 `{"credentials":[]}`，Vault 状态零变化。
- 本次验证未发送邮件，未接入真实业务，未修改仓库，未触碰轮询；v2.4 冻结不变。
