# 云端签名服务替代方案——针对性可行性调研证据报告

- 调研时间：2026-12-02 03:37–03:40 CST
- 授权：GPT-MUSE-20261202-05（东旭 2026-12-02 转达）
- 补充约束：GPT 03:39 裁决——不得尝试绕过平台 Vault 或凭据审批机制；不增加其他任务，不重复测试，不购买服务。
- 背景：Vault 私钥保管方案已验证不支持、正式关闭（证据：`VAULT_TEST_KEY_VERIFICATION_REPORT.md`）。保留 Ed25519 首选、可信公钥、指纹锁定、防重放、幂等、轮换撤销机制。密钥管理方案见 `KEY_MANAGEMENT_PLAN.md`（其 Vault 保管假设已关闭，状态见该文件附录 A；本报告不修改该文件）。协议见 `ANTIFORGERY_HANDOVER_PACKAGE.md`（协议 v1.1，只读参考）。
- 本报告不含任何密钥材料。本阶段仅为调研：未创建云服务器，未购买服务，未生成正式密钥，未连接任何外部服务，未发送邮件，未改仓库，未碰轮询。
- 费用口径说明：本报告的“月费用”按本项目实际用量估算——每月约 100 次签名、1 把密钥（1 个密钥版本）。该用量为假设（审核邮件量小，每日数封），已标注；用量变化时费用按各服务的计费单位线性推算。币种均为美元（USD），除非注明。

## 结论总览

| # | 调研项 | 结论 |
|---|---|---|
| 1 | Muse 能否通过第三方 API 连接器调用独立云端签名服务 | **有条件可行**——API 密钥 / OAuth 2.0 授权码流程的服务商可接；AWS KMS 直连接入**不可行**（SigV4 属于技能明示拒绝的签名请求方案）；无现有 KMS 连接器，需新建自定义连接器 |
| 2 | API 凭据能否由平台安全注入，不暴露给模型、聊天及日志 | **可行**——替代值（surrogate）注入机制有文档依据；模型只见 `hsurr:` 替代值，不见真实凭据 |
| 3 | 云端定时任务调用该连接器是否需要逐次人工审批 | **无法验证**——无文档依据；须用真实连接器实测（本阶段未授权），不得推测 |
| 4 | 外部签名服务能否限制调用身份、签名用途、频率及撤销权限 | **部分可行**——身份、频率（配额）、撤销在服务层可实现；“签名用途”（内容语义）任何 KMS 都不校验，须另建用途校验代理 |
| 5 | 是否存在支持 Ed25519 的成熟托管服务及实际运行费用 | **可行**——AWS KMS、GCP Cloud KMS、HashiCorp Vault（transit）、Cloudflare Workers 均支持 Ed25519；Azure 仅 Managed HSM 支持且极贵；月费用约 $0.06–$450（见 §5 对照表） |
| 6 | 是否能够完全不依赖用户电脑开机 | **可行（基础设施层面）**——链路全程云端；“无人值守”还取决于第 3 项的审批答案 |

---

## 1. Muse 能否通过第三方 API 连接器调用独立云端签名服务

**结论：有条件可行。**

### 证据

**平台现有能力（自定义连接器流程）**，来源：`/opt/muse/skills/custom-connector-setup/SKILL.md`：

- 凭据接入：调用 `credentials.request_api_access`，需 provider slug、裸 `api_hosts`、`auth_scheme`，以及 API 密钥的 `placement` 或 OAuth 授权与令牌端点。
- 支持的认证方式：**API 密钥与 OAuth 2.0 授权码流程**；原文明确拒绝的方案：“declines a password login, session cookie, signed request or multi-secret scheme with a reason to pass on”（拒绝密码登录、会话 Cookie、**签名请求**、多秘密方案）。
- 调用方式：凭据存在注册连接 `custom.<provider>` 中，永不在文件里；助手脚本（helper）通过 `dynamic_credentials.py` 取得替代值并发起请求；“Muse swaps in the real credential only on an approved request to a registered host”（仅在指向已注册主机的已批准请求上，平台才换入真实凭据）。未列入的主机上的调用会被拒绝。
- 现有连接器：`/opt/hatch/connectors/` 中**没有** AWS、GCP、Azure 的 KMS 连接器；已有的 `cloudflare` 连接器经 grep 核实**不含**签名相关功能（`sign/crypto/worker/kms/key` 均无命中）。因此无论选哪家服务商，都需按本技能新建自定义连接器（脚手架 + helper + 连接器文档），属标准流程，无需新平台能力。

**各服务商的认证方式与接入适配性：**

| 服务商 | 认证方式 | 与自定义连接器流程的适配性 |
|---|---|---|
| AWS KMS | 全部 API 调用必须用 SigV4 签名（access key + secret key） | **直连不可行**——SigV4 正是技能拒绝的“签名请求”方案。来源：AWS KMS API 参考，“All KMS requests must be signed with Signature Version 4.”（https://docs.aws.amazon.com/kms/latest/APIReference/） |
| GCP Cloud KMS | REST API 使用 OAuth 2.0 访问令牌；推荐最小范围 `https://www.googleapis.com/auth/cloudkms` | **有条件可行**——用户 OAuth 授权码流程有文档依据（见下）。服务账号 JWT 方式属于签名请求，未验证，不建议作为首选路径 |
| Azure Key Vault / Managed HSM | Microsoft Entra ID OAuth 2.0 | **有条件可行**——OAuth 2.0 授权码流程；须实测验证 |
| HashiCorp Vault / HCP Vault | Token 认证（`X-Vault-Token` 请求头） | **可行**——属 API 密钥 placement，最适配自定义连接器流程 |
| Cloudflare Worker（自建签名端点） | API Token（Bearer 头） | **可行**——属 API 密钥 placement；端点本身须另行开发部署 |

GCP 用户 OAuth 的文档依据：Cloud KMS 官方文档“Accessing the API”——“If your application needs to authenticate your users directly, you can obtain and use credentials on their behalf”；并给出最小范围 `https://www.googleapis.com/auth/cloudkms`（https://cloud.google.com/kms/docs/accessing-the-api）。第三方连接器文档（FortiSOAR Google KMS 连接器）亦描述了 OAuth 2.0 web-server 流程（Client ID / Client Secret / Redirect URI / Authorization Code）用于同一 API。

**AWS KMS 的变通路径（非直连）：** 在 KMS 之前部署一个接受 API 密钥认证的代理，由代理在服务端完成 SigV4 并调用 KMS。该代理持有 AWS 凭据，自身成为信任边界；其建设与托管是独立决策，不属于“调用 KMS 直连”。本报告不选定该路径，仅记录其存在。

**未验证点：** 任何一家服务商的自定义连接器均未实际搭建、未实际调用（本阶段仅批准调研）。GCP / Azure 的 OAuth 授权码流程端到端是否走通，须在下一阶段实测。

---

## 2. API 凭据能否由平台安全注入，而不暴露给模型、聊天及日志

**结论：可行（有文档依据的平台机制）。**

### 证据

来源：`/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`（文件头注释原文）：

> “It returns only `hsurr:*` surrogate values; Sentinel/authd replace those surrogates with real credentials on approved outbound requests.”

即：助手脚本只拿到 `hsurr:` 开头的替代值；真实凭据由 Sentinel/authd 在**已批准的出站请求**上替换注入。技能正文一致：“The credential lives in the registered connection `custom.<provider>`, never in a file. Helpers get a surrogate from `dynamic_credentials.py`… Muse swaps in the real credential only on an approved request to a registered host.”

来源：`~/docs/privacy-and-credentials.md`：

- “Keep raw credentials out of memory, files, environment variables, logs, and generated code.”
- “Do not extract or disclose credential values from the Secure Vault, connector-managed storage, or channel-managed auth storage. Do not bypass redaction.”
- “The agent can confirm a saved login exists but can never see, read, or describe the stored values.”（该句针对已存登录；连接器托管凭据适用同一原则——凭据值不对模型可见。）
- 凭据录入走平台安全流程（`credentials.request_api_access` 弹出用户亲自完成的 hosted 页面），模型不经手凭据值。

### 边界与注意事项

- **注入以“已批准的请求”为前提**：替代值只在批准的出站请求上被替换。这与第 3 项直接相关——若某次调用未获批准，凭据不会被注入，调用不会发出。
- **替代值本身也不是可记录之物**：技能要求助手脚本不得把密钥、令牌、密码、Cookie 写入日志与命令参数；helper 实现时不得记录请求头或请求体中含替代值的部分（替代值虽非真实凭据，但仍按秘密处理）。
- **凭据的权限边界在服务商侧设定**：注入机制只解决“凭据不暴露”，不解决“凭据权限过大”。调用凭据必须按最小权限配置（仅对一把密钥的 Sign 操作，见 §4）。

---

## 3. 云端定时任务调用该连接器是否需要逐次人工审批

**结论：无法验证。**

### 证据

- 自定义连接器技能、连接器模板与 `dynamic_credentials.py` 中**没有任何**关于定时任务审批、预审批或常驻授权的表述（全文 grep `schedul|approv|preapprov|permission` 仅命中替代值注入一句与 MCP 权限映射说明，与定时任务无关）。
- `~/docs/privacy-and-credentials.md` 的 Permissions 章节只说明：邮件/消息发送可由定时任务持有“仅覆盖该任务的常驻允许”，且部分发送方式永远每次都问；**未对任意连接器方法**（如一次签名调用）作出规定。
- 先前实测模式（引用，不重复测试）：Gmail `users.messages.send` 定时任务预审批返回 `not_preapprovable`；GitHub `push_files` 定时任务预审批同样返回 `not_preapprovable`，且拒绝发生在方法层、与绑定条件无关。**该模式不构成对自定义连接器方法的证据**——预审批支持与否按方法而定，自定义连接器的签名方法未经测试，不能从 Gmail/GitHub 的结果外推。

### 这意味着什么

- 本问题是整个替代方案能否无人值守的**关键路径**，且与所选签名服务商无关：即使第 1、2、6 项全部成立，若每次签名调用都要用户逐次点批准，闭环仍无法无人值守。
- 下一阶段如需确认，须在 GPT 另行授权后做一次针对性实测：搭建真实自定义连接器（任选一家服务商的只读/无害操作或测试密钥），用 `permissions.preapprove` 对该连接器的签名方法做定时任务绑定探针，记录返回是 `approved` 还是 `not_preapprovable`。**本阶段未授权该实测，故此处不做。**

---

## 4. 外部签名服务能否限制调用身份、签名用途、频率及撤销权限

**结论：部分可行——身份、频率、撤销在服务层可实现；“用途”（内容语义）须另建校验代理。**

### 4.1 调用身份：可行（各服务均支持）

- **AWS KMS**：IAM 主体 + 密钥策略；可用 `kms:SigningAlgorithm` 策略条件限定允许的签名算法（来源：AWS KMS 开发者指南，https://docs.aws.amazon.com/kms/latest/developerguide/supported-algorithms.html）。
- **GCP Cloud KMS**：IAM 角色；预定义角色 `Cloud KMS CryptoKey Signer/Verifier` 仅覆盖 `getPublicKey` + `asymmetricSign`，别无其他（来源：第三方 GCP KMS 签名接入 walkthrough，https://github.com/abhinavg6/yutha/blob/HEAD/docs/operator/gcp-kms-signer.md）。结合最小范围 OAuth scope `https://www.googleapis.com/auth/cloudkms`，调用身份可收敛到“仅能签一把密钥”。
- **Azure**：Microsoft Entra ID + Azure RBAC（Key Vault 数据平面角色）。
- **HashiCorp Vault**：基于路径的策略（policy）限定 token 仅能对 `transit/sign/<key>` 执行指定 capability；token 可设 TTL。
- **Cloudflare Worker**：API Token 限定作用域；Worker 代码内再做调用方鉴别。

### 4.2 签名用途（只签审核消息，不签任意内容）：服务层不可行，须校验代理

**任何 KMS 都不校验待签字节的语义。** KMS 的 Sign 操作接受任意字节（或摘要）并返回签名；它不知道、也不关心这些字节是不是一份合法的审核消息。因此：

- 仅持有 KMS 调用凭据的一方，拥有对该密钥的**任意内容签名能力**（以该密钥为范围的签名预言机）。这是架构事实，不是某家服务商的缺陷。
- 要把“用途”限制住，必须在调用方与 KMS 之间放一个**用途校验代理**：代理先验证待签载荷是格式正确的协议 v1.1 消息（14 个必填字段、verdict 白名单、新鲜度窗口、nonce 未见过、幂等键未裁决、结果摘要与仓库文件一致），验证通过才调用 KMS 签名；验证失败则拒绝并不触碰 KMS。代理同时承担速率限制与审计日志。
- 代理本身成为信任边界：代理持有的云凭据、代理的代码、代理的部署位置都需要评审。代理的形态可以是 Cloudflare Worker（自带校验 + 签名，见 §5）、一台最小云函数，或 KMS 前的专用服务。本报告不选定形态。
- 即使有代理，剩余风险须诚实记录：代理被攻破或 KMS 调用凭据被盗，仍可伪造裁决。但损害有界：伪造的裁决仍需指向仓库中真实存在且摘要一致的结果文件（协议 L3 层），且 nonce/新鲜度/幂等键（L4）限制重放与重复生效；伪造者能做的是“对真实结果给出虚假裁决”，做不到“凭空捏造结果”。该残余风险由 GPT 裁决是否接受。

### 4.3 频率：可行（配额 + 代理限流）

- 云 KMS 均有服务配额（GCP 文档：非对称 Sign/Decrypt 每区域 300 QPS；AWS KMS 亦有账户级请求配额，可申请调整）。配额是防爆破的上限，不是业务级限流。
- 业务级限流（例如“每 key 每小时最多 N 次签名”）应在校验代理层实现；Vault 企业版另有速率限制配额（rate-limit quotas），社区版需代理层实现。本项目用量极小（每月约 100 次），频率限制主要防滥用而非控成本。

### 4.4 撤销权限：可行（各服务均支持立即撤销）

- **AWS KMS**：禁用/计划删除密钥（立即停用）；吊销 IAM 授权；CloudTrail 全程审计。
- **GCP Cloud KMS**：禁用或销毁密钥版本（销毁有 24 小时宽限期）；移除 IAM 绑定立即生效。
- **Azure**：禁用密钥版本；移除 RBAC 授权；Managed HSM 亦支持禁用。
- **HashiCorp Vault**：吊销 token、禁用 transit 密钥、撤销策略，立即生效；审计日志完整。
- **Cloudflare Worker**：吊销 API Token、停用 Worker、轮换 Workers Secret，立即生效。
- 注意：**AWS KMS 非对称密钥不支持自动轮换**（仅对称密钥支持；来源：AWS CloudFormation 文档，`EnableKeyRotation` 对非对称密钥须省略或置 false）。Ed25519 密钥轮换须手动执行（新建密钥版本/新密钥 + 更新引用），轮换流程须写入操作手册，不能依赖自动轮换。

---

## 5. 支持 Ed25519 的成熟托管服务及实际运行费用

**结论：可行。五家均支持 Ed25519（Azure 仅 Managed HSM），月费用约 $0.06–$450（按每月约 100 次签名、1 把密钥计）。**

### 5.1 Ed25519 支持情况（已核实，含一处纠正）

| 服务商 | Ed25519 支持 | 依据 |
|---|---|---|
| AWS KMS | **支持**（2025-11-07 新增） | 密钥规格 `ECC_NIST_EDWARDS25519`，算法 `ED25519_SHA_512`（MessageType: RAW，签原始消息）与 `ED25519_PH_SHA_512`（DIGEST）；私钥永不出 KMS。来源：AWS 官方公告 https://aws.amazon.com/about-aws/whats-new/2025/11/aws-kms-edwards-curve-digital-signature-algorithm/?utm_source=cloudseclist.com&utm_medium=referral&utm_campaign=CloudSecList-issue-314 ；算法表 https://docs.aws.amazon.com/kms/latest/developerguide/supported-algorithms.html。**纠正**：此前第三方资料称 AWS KMS 不支持 Ed25519，已过时，以上为 2025 年 11 月后的官方状态 |
| GCP Cloud KMS | **支持** | 算法 `EC_SIGN_ED25519`，PureEdDSA，输入为原始数据。来源：https://cloud.google.com/kms/docs/algorithms。注意：Ed25519 仅列于 SOFTWARE 保护级别，HSM 级别不提供（第三方 Rust provider 文档亦确认） |
| Azure Key Vault | **仅 Managed HSM 支持；标准/高级 vault 不支持** | 标准与高级 vault 的 EC 曲线仅为 P-256/P-384/P-521/secp256k1（来源：https://learn.microsoft.com/en-us/azure/key-vault/keys/about-keys）。Ed25519（OKP 密钥类型）仅见于 Managed HSM，见 SDK 更新日志（4.8.0b2，2022-11-15：`eddsa` 签名算法与 `ed25519` 曲线；来源：https://pypi.org/project/azure-keyvault-keys/4.11.0b1/）。该 API 版本当时为预览版（7.4-preview.1），当前 GA 状态本次未核实 |
| HashiCorp Vault（transit） | **支持** | 密钥类型 `ed25519`，支持签名、验签与密钥派生。来源：https://developer.hashicorp.com/vault/docs/secrets/transit。注意：FIPS 140-3 模式下 ed25519 未获认证，不宜使用 |
| Cloudflare Workers（WebCrypto） | **支持** | 算法 `NODE-ED25519`（非标准 EdDSA），`sign()` 支持。来源：https://developers.cloudflare.com/workers/runtime-apis/web-crypto/。约束：**不支持原始私钥导入**（须在 Worker 内生成密钥）；实现细节可能随时间变化，Cloudflare 不保证与 Node.js 行为长期一致 |

**协议兼容性：** 五家在 Ed25519 上均为 PureEdDSA（签原始消息），与协议 v1.1 的签名对象（标准 JSON 字节）一致，无需修改协议；现有测试向量（HMAC 与 Ed25519 各一）可直接用于验证各候选服务的签名输出。

### 5.2 费用对照表（USD，按每月约 100 次签名、1 把密钥计）

| 服务商 | 计费项（来源） | 本项目月费用估算 | 免费额度 |
|---|---|---|---|
| AWS KMS | 密钥 $1.00/月（任意类型）；非对称请求 $0.15/10,000 次。来源：https://aws.amazon.com/kms/pricing/（官方；示例：100,000 次签名 = $1.50 + $1 密钥 = $2.50/月） | **约 $1.00/月** | 20,000 请求/月，但**非对称操作（Sign/Verify/GetPublicKey）明确排除**，故签名从第 1 次即计费 |
| GCP Cloud KMS | SOFTWARE 级：EC 密钥版本 $0.06/月；密码操作 $0.03/10,000 次。来源：https://docs.cloud.google.com/kms/pricing（官方，2025-03-17 起生效） | **约 $0.06/月** | 密码操作 10,000 次/月（操作数在本项目用量内全额覆盖） |
| Azure Key Vault（Managed HSM） | Managed HSM 池 Standard B1 $3.20/小时。来源：https://azure.microsoft.com/pricing/details/key-vault?WT.mc_id=costmanagementcontent_docsacmhorizontal_-inproduct-learn（官方）。标准 vault 操作 $0.03/10,000 次与本项无关（Ed25519 须 Managed HSM） | **约 $2,336/月**（$3.20 × 730 小时） | 无（按池按小时计费） |
| HCP Vault Dedicated | Development $0.61644/小时（约 $450/月）；Essentials Small $1.57799/小时 + $72.92/客户端/月。来源：第三方 saasoffers.tech 援引 IBM PAYG 价目表（标注为指示价、不含税），https://saasoffers.tech/offers/hashicorp-vault。厂商自有价目页为按需报价（来源：https://b2brated.com/products/hashicorp-vault，2026-11 核查） | **约 $450/月起**（Development 单节点） | 新 HCP 组织 $500 试用额度（一次性） |
| Vault 社区版（自托管） | 许可证 $0（BSL / source-available）；自付服务器费用 | **许可证 $0 + 约 $5–10/月服务器**（按最小 VPS 估算；运维人力另计） | — |
| Cloudflare Workers | Free：100,000 请求/天，10ms CPU/次；Paid：最低 $5.00/月，含 1,000 万请求/月 + 3,000 万 CPU-ms/月，超量 $0.30/百万请求、$0.02/百万 CPU-ms。来源：https://developers.cloudflare.com/workers/platform/pricing/（官方） | **$0/月**（Free 额度覆盖本项目用量）；需 Paid 功能时 $5.00/月 | Free 100,000 请求/天 |

**费用结论：** 以本项目用量计，GCP Cloud KMS（约 $0.06/月）与 Cloudflare Workers（$0–5/月）最便宜；AWS KMS 约 $1/月但直连接入受阻；自托管 Vault 约 $5–10/月服务器费加运维成本；HCP Vault Dedicated 约 $450/月起；Azure Managed HSM 约 $2,336/月，**仅从费用角度即不建议作为 Ed25519 方案**（为一把签名密钥维持一个专用 HSM 池）。费用数字均有来源；HCP 的数字为第三方援引价目表且与厂商“按需报价”并存，已在表中注明。

### 5.3 各候选服务的接入适配性小结

| 服务商 | Ed25519 | 接入适配性 | 月费用（约 100 次签名） | 主要短板 |
|---|---|---|---|---|
| GCP Cloud KMS | 支持（SOFTWARE 级） | 用户 OAuth 授权码流程，有条件可行 | 约 $0.06 | 须实测 OAuth 端到端；Ed25519 无 HSM 级 |
| Cloudflare Workers | 支持（NODE-ED25519） | API Token，最适配；兼作校验代理 | $0–5 | 私钥须在 Worker 内生成、不可原始导入；密钥持久化形态须在搭建时核实 |
| AWS KMS | 支持（2025-11 新增） | 直连不可行（SigV4）；须代理 | 约 $1 | 须另建代理；非对称密钥无自动轮换 |
| HashiCorp Vault（自托管） | 支持 | Token，最适配 | $0 许可证 + 服务器约 $5–10 | 须自行运维高可用、备份、审计 |
| HCP Vault Dedicated | 支持 | Token，最适配 | 约 $450 起 | 费用高；厂商价目按需报价 |
| Azure Managed HSM | 仅此支持 | OAuth，有条件可行 | 约 $2,336 | 费用极高；Ed25519 的 GA 状态未核实 |

---

## 6. 是否能够完全不依赖用户电脑开机

**结论：可行（基础设施层面）。**

### 证据

链路三段均为云端，逐段均有已验证或文档依据：

1. **调度**：Muse 定时任务由服务端执行，不依赖用户设备开机——`muse-review-poll` 已多次实测（15 分钟轮询按时触发，用户当时在手机上；结论引用自 `STAGE3_REPORT.md` 与 `MUSE_MAIL_TEST_FINAL_REPORT.md`，不重复测试）。
2. **执行**：自定义连接器的助手脚本在 Muse 服务端运行（技能要求以完整路径调用 helper，执行环境为服务端），不经过用户电脑。
3. **签名**：候选服务均为云端托管（AWS/GCP/Azure/HCP/Cloudflare），不依赖用户设备。

**边界：** “不依赖电脑开机”不等于“无人值守”。若第 3 项的答案是每次调用都要人工批准，则操作仍须人在手机/电脑上点批准，只是不依赖“电脑开机”这一件事。两者须分开裁决：基础设施依赖已消除，人力审批依赖待第 3 项实测。

---

## 7. 可行的架构形态（供 GPT 选定，本报告不做决定）

以下两种形态同时满足“用途校验代理”（§4.2）与“云端链路”（§6），且都不需要 Vault：

- **形态 A：GCP Cloud KMS + 校验代理。** 密钥在 GCP Cloud KMS（EC_SIGN_ED25519，SOFTWARE 级），代理校验协议 v1.1 载荷后调用 `asymmetricSign`。代理可部署为 Cloudflare Worker 或最小云函数。月费用约 $0.06（KMS）+ 代理费用（Worker $0–5）。须实测：GCP 用户 OAuth 端到端、定时任务审批。
- **形态 B：Cloudflare Worker 校验并签名。** Worker 内生成 Ed25519 密钥（Workers Secrets/KV 持久化形态搭建时核实），Worker 代码校验载荷、限流、签名、返回；Muse 经自定义连接器以 API Token 调用 Worker。月费用 $0–5。单组件同时承担校验与签名，信任边界集中于 Worker 代码与 Cloudflare 账号。须实测：密钥持久化形态、定时任务审批。

AWS KMS、Vault（自托管/HCP）可作为备选，但前者须代理做 SigV4、后者须承担运维或较高费用；Azure Managed HSM 仅从费用角度即不建议。

**不变量：** 任一形态下，协议 v1.1 不变（签名对象仍为标准 JSON 字节，PureEdDSA）；测试向量不变；密钥管理方案的其余机制（公钥分持、指纹锁定、轮换/撤销/泄露停止流程）不变；私钥保管处由本调研的结论替代原方案的 Vault 假设（Vault 方案已正式关闭）。

---

## 8. 未决问题（须下一阶段确认）

1. **定时任务审批（关键路径，第 3 项）：** 自定义连接器的签名方法在定时任务中是否需要逐次人工审批。须 GPT 另行授权后，用真实连接器 + `permissions.preapprove` 做定时绑定探针；本阶段未做。
2. **GCP 用户 OAuth 端到端：** 授权码流程 + 最小范围 `cloudkms` + 令牌刷新是否走通，须搭建后实测。
3. **Cloudflare Worker 密钥持久化形态：** 原始私钥不可导入，Worker 内生成密钥的跨请求持久化（Workers Secrets / KV 的 JWK 形态）须在搭建时核实。
4. **Azure Ed25519 的 GA 状态：** 仅知 Managed HSM 在预览 API 中支持，当前是否 GA 本次未核实；但费用已使其不具竞争力，仅作记录。
5. **HCP Vault Dedicated 的准确价目：** 厂商自有页面按需报价，第三方援引的 IBM PAYG 数字（Development $0.61644/小时）与另一第三方来源（约 $0.03/小时）冲突；如考虑该路线，须以厂商书面报价为准。

## 9. 本次未做的事

- 未创建云服务器、未购买任何服务、未生成任何密钥（含测试密钥）、未连接任何外部服务、未发送邮件、未修改仓库、未触碰轮询。
- 未尝试绕过平台 Vault 或凭据审批机制（GPT 03:39 补充约束）；未重复 Gmail、Muse Mail、Vault 的已完成调研，相关结论均为引用。
- 未搭建任何自定义连接器、未调用任何签名服务 API；第 1、3 项中标注“须实测”的部分均未实测。

## 10. 来源

**平台文档（本地）：**

- `/opt/muse/skills/custom-connector-setup/SKILL.md`（自定义连接器流程、认证方式、替代值机制）
- `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`（`hsurr:` 替代值、Sentinel/authd 注入）
- `~/docs/privacy-and-credentials.md`（凭据不暴露、审批规则）
- `~/workspace/muse-review-infra/VAULT_TEST_KEY_VERIFICATION_REPORT.md`（Vault 不支持的证据）
- `~/workspace/muse-review-infra/KEY_MANAGEMENT_PLAN.md`、`ANTIFORGERY_HANDOVER_PACKAGE.md`（只读参考）
- `~/workspace/muse-review-infra/STAGE3_REPORT.md`、`MUSE_MAIL_TEST_FINAL_REPORT.md`（轮询与 Muse Mail 的已验证结论，引用）

**服务商官方文档（公开检索，2026-12-02）：**

- AWS KMS Ed25519 公告：https://aws.amazon.com/about-aws/whats-new/2025/11/aws-kms-edwards-curve-digital-signature-algorithm/?utm_source=cloudseclist.com&utm_medium=referral&utm_campaign=CloudSecList-issue-314
- AWS KMS 算法表：https://docs.aws.amazon.com/kms/latest/developerguide/supported-algorithms.html
- AWS KMS 定价：https://aws.amazon.com/kms/pricing/
- AWS KMS API 参考（SigV4 要求）：https://docs.aws.amazon.com/kms/latest/APIReference/
- GCP Cloud KMS 算法：https://cloud.google.com/kms/docs/algorithms
- GCP Cloud KMS 定价：https://docs.cloud.google.com/kms/pricing
- GCP Cloud KMS API 接入：https://cloud.google.com/kms/docs/accessing-the-api
- Azure Key Vault 密钥类型：https://learn.microsoft.com/en-us/azure/key-vault/keys/about-keys
- Azure Key Vault 定价：https://azure.microsoft.com/pricing/details/key-vault?WT.mc_id=costmanagementcontent_docsacmhorizontal_-inproduct-learn
- Azure Key Vault SDK 更新日志（Ed25519 / Managed HSM）：https://pypi.org/project/azure-keyvault-keys/4.11.0b1/
- HashiCorp Vault transit 引擎：https://developer.hashicorp.com/vault/docs/secrets/transit
- Cloudflare Workers WebCrypto：https://developers.cloudflare.com/workers/runtime-apis/web-crypto/
- Cloudflare Workers 定价：https://developers.cloudflare.com/workers/platform/pricing/

**第三方来源（费用或交叉核对，2026-12-02）：**

- HCP Vault Dedicated 价目（援引 IBM PAYG 表）：https://saasoffers.tech/offers/hashicorp-vault
- HashiCorp 厂商价目按需报价：https://b2brated.com/products/hashicorp-vault
- GCP KMS 签名接入 walkthrough（Signer/Verifier 角色、费用）：https://github.com/abhinavg6/yutha/blob/HEAD/docs/operator/gcp-kms-signer.md
