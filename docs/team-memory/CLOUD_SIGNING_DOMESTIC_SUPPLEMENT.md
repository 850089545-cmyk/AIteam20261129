# 云端签名服务——国内云厂商补充调研

- 调研时间：2026-12-02 03:43–03:47 CST
- 性质：主报告《云端签名服务替代方案——针对性可行性调研证据报告》（`CLOUD_SIGNING_FEASIBILITY_REPORT.md`）的补充。主报告只覆盖 AWS、GCP、Azure、HashiCorp、Cloudflare 五家国外服务商；本报告补查国内四家，国外五家的结论直接引用主报告，不重复调研。
- 调研对象：阿里云 KMS、腾讯云 KMS、华为云 KMS（数据加密服务 DEW）、百度智能云 KMS。
- 费用口径：与主报告一致，按每月约 100 次签名、1 把密钥估算；币种为人民币（CNY），美元折算按约 ¥7.3/$ 估算并标注。
- 本报告不含任何密钥材料。本阶段仅为调研：未注册账号、未购买服务、未生成密钥、未连接任何服务、未发送邮件、未改仓库、未碰轮询。

## 结论总览

| 厂商 | Ed25519 支持 | 直连（API 密钥/Bearer/OAuth） | 代理模式 | 月费用估算（约 100 次签名、1 把密钥） |
|---|---|---|---|---|
| 阿里云 KMS | **支持**（签名算法 EdDSA） | **不可行**（只支持 AccessKey 请求签名） | 可行 | **约 ¥999/月**（实例费占大头） |
| 腾讯云 KMS | **不支持**（仅 RSA / SM2 / ECC） | **不可行**（TC3-HMAC-SHA256 请求签名） | 可行（但无 Ed25519 可签） | **¥7,699/月**（新购仅剩专业版） |
| 华为云 KMS（DEW） | **支持**（ED25519，签名验签） | **不可行**（AK/SK 请求签名） | 可行 | **约 ¥11.3/月** |
| 百度智能云 KMS | **不支持**（可查资料仅 RSA / SM 系列） | **不可行**（bce-auth-v1 请求签名） | 可行（但无 Ed25519 可签） | **无法验证**（单价未公开检索到） |

### 是否有任何一家改变此前报告的可行性图景？

**没有。** 理由有三：

1. **直连图景不变**：四家国内厂商与 AWS KMS 同理，全部只支持请求签名（AccessKey/SecretKey 的 HMAC 签名），没有 API 密钥、Bearer 或 OAuth 的替代接入方式。自定义连接器技能明示拒绝“签名请求”方案，因此四家都不能直连，只能与 AWS KMS 一样走代理模式。没有任何一家提供“直接以 API 密钥接入”的路径。
2. **费用图景不变**：四家中最便宜的是华为云约 ¥11.3/月（约 $1.55），与 AWS KMS 的约 $1/月相当，约为 GCP（约 $0.06/月）的 19 倍，落在 Cloudflare（$0–5/月）的区间上沿。阿里云约 ¥999/月、腾讯云 ¥7,699/月，均为实例/版本制定价，对本项目用量而言贵出两个数量级以上。百度价格无法验证。没有任何一家在费用上显著优于 GCP 与 Cloudflare。
3. **候选名单只多一个备选**：华为云是唯一同时满足“支持 Ed25519 + 费用合理”的国内厂商，可作为第三候选（排在 Cloudflare Worker 优先验证、GCP KMS + 代理的生产候选之后），但它同样需要代理、不改变架构形态、不改变技术路线（GPT-MUSE-20261202-06：Cloudflare Worker 优先、GCP KMS + 代理为生产候选、Ed25519 协议不变）。

---

## 1. 阿里云 KMS

### 1.1 Ed25519 支持：支持（仅签名）

- 官方文档《不同的密钥管理类型支持哪些密钥规格》非对称密钥表：软件密钥与硬件密钥均列出 **Ed25519，加密算法“不支持”，签名算法 EdDSA**。即 Ed25519 密钥可用于 SIGN/VERIFY（AsymmetricSign / AsymmetricVerify），不可用于加密。
- 来源：https://www.alibabacloud.com/help/en/kms/key-management-service/user-guide/key-types-and-specifications（已打开原文核实）

### 1.2 认证方式：只支持请求签名，直连不可行

- KMS OpenAPI 采用 RPC 签名风格，调用前须准备 AccessKey，SDK 封装签名过程；自签名对接须按签名机制实现，文档称“自签名细节非常复杂，需花费 5 个工作日左右”。
- 来源：https://www.alibabacloud.com/help/zh/kms/key-management-service/developer-reference/api-overview-1
- 无 API 密钥、Bearer 或 OAuth 的替代接入方式。**结论与 AWS KMS 相同：直连接入受阻，只能走代理。**

### 1.3 定价（人民币）：约 ¥999/月

- 阿里云 KMS 自建应用签名须购买密钥管理实例，计费为“实例费 + 密钥费 + QPS 调用费”，按日结算：
  - 实例费：软件密钥管理实例 **30 元/天**（硬件 60 元/天），即约 ¥900/月；
  - 密钥费：**0.3 元/天/个**，1 把密钥约 ¥9/月；
  - QPS 调用费：**3 元/天/QPS 计量值**，计量值取当日每分钟 QPS 最大值向上取整（0<最大值<1 时计为 1）。本项目用量下，调用日计 3 元/天，全月调用日最多约 ¥90/月。
  - 合计：**约 ¥918–999/月**。包年包月软件实例为 **2,499 元/月**（中国内地），更贵。
- 默认密钥免费，但仅用于云产品服务端加密，不能用于自建应用签名。
- 来源：https://help.aliyun.com/zh/kms/key-management-service/pay-as-you-go ；https://help.aliyun.com/zh/kms/key-management-service/product-overview/kms-billing

### 1.4 代理模式：可行

- 与主报告的 AWS KMS 变通路径相同：在 KMS 之前部署接受 API 密钥认证的代理，由代理持阿里云 AccessKey 完成请求签名后调用 KMS。代理成为信任边界，须另行评审。未验证，未搭建。

### 1.5 其他门槛

- 阿里云账号注册须实名认证（国内云通用要求）；KMS 本身未发现额外的企业认证要求。
- 费用结构是实例制定价：即使只用 1 把密钥、每月 100 次签名，也要承担整个实例的费用。这是阿里云在本项目用量下最贵的原因。

---

## 2. 腾讯云 KMS

### 2.1 Ed25519 支持：不支持

- 官方概述《非对称密钥的类型》：腾讯云 KMS 目前支持三种非对称密钥算法——**RSA（2048 位）、SM2、ECC（KeyUsage = ASYMMETRIC_SIGN_VERIFY_ECC）**。控制台指南的签名验签算法列表为 SM2、RSA_2048、RSA_3072、ECC、ECDSA384_SHA384、Dilithium。**Ed25519 未在任何官方算法列表中出现。**
- 来源：https://intl.cloud.tencent.com/document/product/1030/35541（已打开原文核实，最后更新 2026-07-30）

### 2.2 认证方式：只支持请求签名，直连不可行

- 腾讯云 API 3.0 要求每个请求使用安全凭证签名，推荐 **TC3-HMAC-SHA256**（SecretId/SecretKey）。无 API 密钥、Bearer 或 OAuth 的替代接入方式。
- 来源：https://cloud.tencent.com/document/product/679/47719
- **结论：直连接入受阻；且因无 Ed25519，代理模式也无意义（无 Ed25519 可签）。**

### 2.3 定价（人民币）：¥7,699/月（新购仅剩专业版）

- 现行可购版本：**专业版 7,699 元/月**（支持 1,000 个 CMK、5 个 DEK；国际站标价 $1,288/月）。独享版须联系商务、按年议价。
- 曾便宜的版本均已停售新购：**标准版**（用户密钥 0.4 元/个/天 + API 调用前 20,000 次免费、超出 1.2 元/万次）于 **2023-03-17 起停止新购**；**基础版**（2,499 元/月）于 **2025-03-14 起停止新购**。按标准版估算本项目用量仅约 ¥12/月，但新用户已无法购买。
- 来源：https://main.qcloudimg.com/raw/document/product/pdf/573_34474_cn.pdf（购买指南，更新于 2026-11-05）；https://indonesia.tencentcloud.com/document/product/1030/31966

### 2.4 代理模式：技术上可行，但无 Ed25519 可签

- 代理持 SecretId/SecretKey 做 TC3 签名在技术上与阿里云、AWS 的代理模式相同；但腾讯云 KMS 没有 Ed25519 密钥，代理无法提供协议所需的 Ed25519 签名。**腾讯云 KMS 不在本项目候选之列。**

### 2.5 其他门槛

- 腾讯云账号注册须实名认证；KMS 本身未发现额外的企业认证要求。
- 最大门槛是价格：新购仅剩 ¥7,699/月的专业版，对一把密钥、每月 100 次签名的用量而言不具可行性。

---

## 3. 华为云 KMS（密码安全中心 DEW）

### 3.1 Ed25519 支持：支持（签名验签）

- 官方文档《KMS 支持的密钥算法类型》：非对称密钥 **ED25519，规格 ED25519，椭圆曲线密码（Edwards 曲线），适用场景数字签名和验签**。自定义密钥与外部密钥均支持 ED25519。
- 来源：https://support.huaweicloud.com/usermanual-dew/dew_01_7775.html ；https://support.huaweicloud.com/intl/en-us/dew_faq/dew_01_0189.html（更新于 2026-08-24）

### 3.2 认证方式：只支持请求签名，直连不可行

- 华为云 API 统一采用 **AK/SK 签名认证**（HMAC-SHA256；API 网关场景为 V11-HMAC-SHA256），须以 AK/SK 对请求签名。无 API 密钥、Bearer 或 OAuth 的替代接入方式。
- 来源：https://support.huaweicloud.com/intl/en-us/devg-apisign/apisign-devg-pdf.pdf（《API 签名指南》）
- **结论与 AWS KMS 相同：直连接入受阻，只能走代理。**

### 3.3 定价（人民币）：约 ¥11.3/月

- 密钥管理按需计费，无最低费用：密钥实例费 **¥0.015458/个/小时**，即 1 把密钥约 ¥11.28/月；API 调用费 **0.6 元/万次**，**每月每个密钥有 20,000 次免费请求**，本项目每月约 100 次调用全额免费。
- 合计：**约 ¥11.3/月**。
- 来源：https://www.huaweicloud.com/product/dew.html（定价栏）；https://support.huaweicloud.com/intl/en-us/price-dew/dew_03_0006.html（计费项：密钥实例费 × 时长 + API 请求数 × API 请求费）

### 3.4 代理模式：可行

- 与主报告的 AWS KMS 变通路径相同：代理持华为云 AK/SK 完成请求签名后调用 KMS，Muse 只以 API 密钥调代理。代理成为信任边界，须另行评审。未验证，未搭建。
- 补充：华为云另有专属加密服务（DHSM，含签名服务器，算法含 ED25519），标准版 ¥2,000/台/月，费用上不具竞争力，本报告不将其作为候选。

### 3.5 其他门槛

- 华为云账号注册须实名认证；KMS 本身未发现额外的企业认证要求。
- 境内访问优势：华为云中国区节点对国内团队延迟低；但签名调用由 Muse 云端发起，境内延迟优势对本项目不是决定因素。密钥托管于中国境内，受中国法律法规管辖（合规层面的中性事实，由 GPT 裁决是否接受）。

---

## 4. 百度智能云 KMS

### 4.1 Ed25519 支持：不支持（据可查资料）

- 可检索到的官方文档（发布记录截至 2022-12）列出的非对称算法仅为 **RSA_1024、RSA_2048、RSA_4096**，商用密码算法为 **SM1、SM2、SM4**。**Ed25519 未在任何检索到的官方文档中出现。**
- 保留说明：检索到的百度 KMS 文档较旧（最新功能发布记录为 2022-12）；未能检索到当前的密钥类型一览页，理论上产品可能已新增算法，但无证据支持。本报告按“可查资料不支持”记录，不作肯定断言。
- 来源：https://bce-cdn.bj.bcebos.com/p3m/pdf/bce-doc/online/KMS/KMS.pdf?timeStamp=1749600000081（百度智能云 KMS 文档 PDF）

### 4.2 认证方式：只支持请求签名，直连不可行

- 百度智能云全部 HTTP 请求须使用 AK/SK 生成认证字符串 **bce-auth-v1**：签名密钥 = HMAC-SHA256(SK, 前缀串)，签名 = HMAC-SHA256(签名密钥, 规范请求串)。无 API 密钥、Bearer 或 OAuth 的替代接入方式。
- 来源：https://ecweb.ecer.com/topic/en/detail-160474-baidu_smart_cloud_simplifies_authentication_with_authorization_strings.html（第三方解读文章；官方签名文档为 https://cloud.baidu.com/doc/Reference/s/njwvz1yfu ，本次未能打开原文，以该解读文章的公式为准，公式本身与 BCE 公开签名规范一致）
- **结论：直连接入受阻；且因无 Ed25519，代理模式也无意义。**

### 4.3 定价（人民币）：无法验证

- 计费公式已知：密钥费用 = 密钥个数 × 保管费单价 + 密钥 API 调用次数 × API 调用单价；后付费、按天出账单。
- **保管费单价与 API 调用单价未能通过公开检索获得**：官方文档只写“具体价格请见：KMS 价格”，该价格页未能检索到；第三方文章亦只转述公式、未给出单价。促销文章提到的“20 元/月”是 API 密钥管理促销价，不是 KMS 单价，不能作为证据。
- 结论：**月费用无法验证**，须以百度智能云官方当前价目页或控制台报价为准。

### 4.4 代理模式：技术上可行，但无 Ed25519 可签

- 与阿里云、腾讯云同理，代理持 AK/SK 做 bce-auth-v1 签名在技术上可行；但百度 KMS 没有 Ed25519 密钥，代理无法提供协议所需的 Ed25519 签名。**百度智能云 KMS 不在本项目候选之列。**

### 4.5 其他门槛

- 百度智能云账号注册须实名认证后才能开通服务；KMS 本身未发现额外的企业认证要求。

---

## 5. 对照表（国内四家 + 国外最便宜的两家，供参考）

| 服务商 | Ed25519 | 直连 | 代理 | 月费用（约 100 次签名、1 把密钥） | 主要短板 |
|---|---|---|---|---|---|
| 华为云 KMS（DEW） | 支持 | 不可行（AK/SK 签名） | 可行 | **约 ¥11.3（约 $1.55）** | 须代理；无 HSM 级 Ed25519 说明 |
| 阿里云 KMS | 支持 | 不可行（AccessKey 签名） | 可行 | **约 ¥999（约 $137）** | 实例制定价，费用高 |
| 腾讯云 KMS | 不支持 | 不可行（TC3 签名） | 无意义 | **¥7,699（约 $1,055）** | 无 Ed25519；新购仅剩专业版 |
| 百度智能云 KMS | 不支持（可查资料） | 不可行（bce-auth-v1 签名） | 无意义 | **无法验证** | 无 Ed25519；单价未公开检索到 |
| GCP Cloud KMS（主报告） | 支持 | 有条件可行（OAuth） | 可行 | 约 $0.06（约 ¥0.44） | 须实测 OAuth 端到端 |
| Cloudflare Workers（主报告） | 支持 | 可行（API Token） | —（本身即代理） | $0–5（约 ¥0–36.5） | 私钥须在 Worker 内生成 |

## 6. 未决问题

1. 百度 KMS 的当前密钥类型一览与单价：须以百度智能云官方当前文档或控制台报价为准，本次公开检索未能获得。
2. 华为云 Ed25519 密钥的保护级别：文档未说明 Ed25519 是否有 HSM 级别（GCP 明确 Ed25519 仅 SOFTWARE 级）；如需 HSM 级别，须进一步核实。
3. 四家厂商的代理模式均未搭建、未实测；代理的具体形态（Cloudflare Worker / 最小云函数 / 专用服务）与信任边界评审，待 GPT 选定技术路线后进行。
4. 境内合规与管辖问题（密钥托管于中国境内）由 GPT 裁决是否接受，本报告不做决定。

## 7. 本次未做的事

- 未注册任何账号、未购买任何服务、未生成任何密钥（含测试密钥）、未连接任何外部服务、未发送邮件、未修改仓库、未触碰轮询。
- 未重复国外五家的已完成调研，相关结论均引用主报告。
- 未搭建任何自定义连接器、未调用任何签名服务 API。

## 8. 来源

**主报告（引用）：**

- `~/workspace/muse-review-infra/CLOUD_SIGNING_FEASIBILITY_REPORT.md`（国外五家结论、费用口径、代理模式、校验代理）

**阿里云（官方）：**

- 密钥规格：https://www.alibabacloud.com/help/en/kms/key-management-service/user-guide/key-types-and-specifications
- 按量付费定价：https://help.aliyun.com/zh/kms/key-management-service/pay-as-you-go
- 包年包月定价：https://help.aliyun.com/zh/kms/key-management-service/product-overview/kms-billing
- API 签名风格：https://www.alibabacloud.com/help/zh/kms/key-management-service/developer-reference/api-overview-1

**腾讯云（官方）：**

- 非对称密钥类型：https://intl.cloud.tencent.com/document/product/1030/35541
- 计费概述（中文 PDF）：https://main.qcloudimg.com/raw/document/product/pdf/573_34474_cn.pdf
- 计费概述（国际站）：https://indonesia.tencentcloud.com/document/product/1030/31966
- 签名方法 v3：https://cloud.tencent.com/document/product/679/47719

**华为云（官方）：**

- 密钥管理概述：https://support.huaweicloud.com/usermanual-dew/dew_01_7775.html
- 密钥算法 FAQ：https://support.huaweicloud.com/intl/en-us/dew_faq/dew_01_0189.html
- DEW 产品与定价：https://www.huaweicloud.com/product/dew.html
- 计费项：https://support.huaweicloud.com/intl/en-us/price-dew/dew_03_0006.html
- API 签名指南：https://support.huaweicloud.com/intl/en-us/devg-apisign/apisign-devg-pdf.pdf

**百度智能云（官方文档 + 第三方解读）：**

- KMS 文档 PDF：https://bce-cdn.bj.bcebos.com/p3m/pdf/bce-doc/online/KMS/KMS.pdf?timeStamp=1749600000081
- bce-auth-v1 签名机制解读（第三方）：https://ecweb.ecer.com/topic/en/detail-160474-baidu_smart_cloud_simplifies_authentication_with_authorization_strings.html
