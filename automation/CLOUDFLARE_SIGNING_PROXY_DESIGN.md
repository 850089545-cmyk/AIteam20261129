# Cloudflare 签名代理原型设计

- 版本：v0.1.0-prototype（原型设计，非生产方案）
- 制定时间：2026-12-02 04:13–04:20 CST
- 制定方：北北（Muse），子代理执行
- 授权：GPT-MUSE-20261202-09（接受 httpbin 无人值守测试报告，批准进入 Cloudflare 签名代理原型设计阶段）
- 状态：**原型设计 + 隔离测试已完成，等待 GPT 批准后才进入实际云端部署验证。** 本阶段不注册账号、不创建云资源、不部署、不生成正式生产密钥。
- 配套原型代码：`signing-proxy-prototype/`（`worker.js`、`wrangler.toml`、`package.json`、`test/worker.test.js`、`README.md`）

## 0. 背景与不变量

- 协议 v1.1 不变：14 个必填字段、标准 JSON（键排序、紧凑分隔符、UTF-8、非 ASCII 不转义）、PureEdDSA 签原始消息字节、签名十六进制 64 字节、`kid` 命名 `muse-review-ed25519-YYYYMMDD-NN`。见 `ANTIFORGERY_HANDOVER_PACKAGE.md`。
- 密钥管理方案其余机制不变：Ed25519 首选、可信公钥分持、指纹锁定、90 天轮换（7 天宽限）、撤销与泄露停止流程。见 `KEY_MANAGEMENT_PLAN.md`。**其 Vault 保管假设已正式关闭（附录 A），本设计以 Cloudflare Worker 替代私钥保管处。**
- 可行性报告形态 B（Worker 校验并签名）为本设计的架构。见 `CLOUD_SIGNING_FEASIBILITY_REPORT.md` §7。
- 自定义连接器无人值守调用能力已在 httpbin 测试中确认（定时调用无需逐次审批、自动触发、不依赖电脑开机）；注入机制通过、全链路安全性尚未验证，两者明确区分。见 `HTTPBIN_TEST_FINAL_REPORT.md`。本设计不重复 httpbin 测试。
- 本设计纠正可行性报告一处表述：报告称 Workers“不支持原始私钥导入（须在 Worker 内生成密钥）”。官方文档的准确表述是：`NODE-ED25519` 不支持 **raw 格式**私钥导入；JWK 格式私钥导入是否支持，文档未明确说明（支持表仅笼统标注 importKey ✓）。因此本设计仍以 Worker 内生成为主路径，并把 JWK 私钥导入列为部署时必须实测的验证项（见 §13、§18）。

## 1. 目标与形态

- 形态：**Cloudflare Worker 校验并签名**（单组件同时承担载荷校验与签名）。Muse 经自定义 API 连接器以 Bearer Token 调用 Worker；Worker 校验通过后签名并返回；Muse 再按协议 v1.1 组装邮件。
- 优先验证环境：**Cloudflare 免费方案**（Workers Free + Workers KV Free）。预计费用 $0/月（见 §16）。
- 信任边界集中于三处：Worker 代码、Cloudflare 账号、Muse 侧 API Token。剩余风险如实列于 §13。

## 2. 架构与请求流

```
Muse（定时任务/交互会话）
  │  自定义 API 连接器：Bearer Token 经 hsurr 替代值注入
  ▼
POST https://<worker>.<subdomain>.workers.dev/sign
  │
  ├─ 1. 停用开关检查（KV admin:disabled）
  ├─ 2. 身份认证（Bearer Token 哈希比对；撤销检查）
  ├─ 3. 频率限制（KV 计数器，每调用方每小时上限）
  ├─ 4. 载荷校验（14 字段、verdict 白名单、新鲜度、格式）
  ├─ 5. 防重放（nonce 注册表）与幂等键检查
  ├─ 6. 结果摘要校验（从 GitHub 拉取结果文件，比对 SHA-256）
  ├─ 7. 标准 JSON 规范化 → Ed25519 签名（私钥来自 Workers Secret）
  └─ 8. 记录 nonce 与幂等键，返回 { kid, signature, canonical_sha256, request_id }
```

- 任何一步失败即拒绝，**不触碰签名密钥**（fail-closed）。签名是流程的最后一步。
- 校验与签名同在一个 Worker 内完成，不再经由另一家 KMS；因此不存在“代理调用 KMS”的第二跳，也就没有 SigV4 一类问题。

## 3. 签名接口

### 3.1 端点一览

| 方法与路径 | 认证 | 用途 |
|---|---|---|
| `POST /sign` | Bearer Token | 校验并签名协议 v1.1 载荷 |
| `GET /health` | 无 | 存活检查，返回 `{ status, kid, version }` |
| `GET /public-key` | 无 | 返回公钥（公开材料）：`{ kid, public_key_hex, public_key_pem, fingerprint_sha256 }` |
| `POST /setup/generate-key` | Setup Token（一次性） | 仅引导阶段启用：在 Worker 内生成密钥对（见 §12） |
| 其他 | — | 404 `ROUTE_NOT_FOUND` |

- 无 CORS：仅服务端（Muse 连接器）调用，不开放浏览器跨域。
- 无 HTTP 管理端点：撤销与停用均由运维方经 wrangler / KV 操作完成（见 §9），不给代理增加远程管理面。

### 3.2 POST /sign 请求

- 请求体：协议 v1.1 的 14 字段载荷对象本身（JSON，`Content-Type: application/json`，上限 64 KiB）。
- 可选顶层字段 `ref`：指定拉取结果文件的 GitHub 分支或 commit SHA（默认 `main`）。**`ref` 是传输元数据，不参与签名**，不进入标准 JSON。取值限制：1–128 字符，仅限字母、数字、`.`、`_`、`/`、`-`，不得含 `..`。
- 14 个必填字段与类型见交接包 §2.3；未知字段一律拒绝（严格模式，避免歧义）。

### 3.3 POST /sign 响应

成功（200）：

```json
{ "kid": "muse-review-ed25519-20261202-01", "signature": "<128 位十六进制>", "canonical_sha256": "<64 位十六进制>", "request_id": "<uuid>" }
```

失败：`{ "error": { "code": "<机器码>", "message": "<通用说明>", "field": "<字段名，仅校验失败时>" }, "request_id": "<uuid>" }`。

错误码表：

| HTTP | code | 含义 |
|---|---|---|
| 400 | VALIDATION_FAILED | 载荷校验失败（字段缺失、未知字段、格式错误、过期、kid 未知） |
| 401 | UNAUTHORIZED | 缺 Bearer Token 或 Token 无效 |
| 403 | REVOKED | 调用方 Token 已撤销 |
| 404 | RESULT_NOT_FOUND | GitHub 上找不到结果文件 |
| 404 | ROUTE_NOT_FOUND | 未知路径 |
| 405 | METHOD_NOT_ALLOWED | `/sign` 仅接受 POST |
| 409 | REPLAY | nonce 已使用过 |
| 409 | IDEMPOTENT_CONFLICT | 该（task, blob_sha, review_round）已有裁决 |
| 413 | VALIDATION_FAILED | 请求体超过 64 KiB |
| 415 | VALIDATION_FAILED | Content-Type 不是 application/json |
| 422 | DIGEST_MISMATCH | `result_sha256` 与 GitHub 文件不符 |
| 429 | RATE_LIMITED | 超出每小时上限（带 `Retry-After` 秒数） |
| 502 | RESULT_FETCH_FAILED | GitHub 拉取失败（非 404 的 HTTP 错误、网络错误、超时、文件超 1 MiB） |
| 503 | SERVICE_DISABLED | 停用开关开启，或 KV 状态不可读 |
| 503 | KEY_UNAVAILABLE | 签名密钥未配置或导入失败 |
| 500 | INTERNAL | 内部错误（通用说明，不泄露细节） |

### 3.4 GET /public-key 与 GET /health

- `/public-key` 返回的公钥十六进制、PEM 与指纹均为公开材料，无需认证；响应中绝不出现私钥（结构断言见 §17 测试）。
- `/health` 在停用开关开启时返回 `status: "disabled"`（仍为 200），便于运维方区分“服务已停”与“服务已死”。

## 4. 请求身份认证

- 机制：API Token 置于 `Authorization: Bearer <token>` 请求头（与 httpbin 测试相同的 placement，自定义连接器流程已验证可行）。
- 服务端不存 Token 明文：Worker 只持有 Token 的 SHA-256 十六进制（Workers Secret `API_TOKEN_SHA256`）。比对时对提交 Token 求 SHA-256，再以常数时间比较（Workers 提供 `crypto.subtle.timingSafeEqual`；无此扩展时用 XOR 累加手动实现，见 `worker.js`）。
- 调用方标识：单调用方 `muse-001`（普通变量 `CALLER_ID`），用于频率限制键与日志。
- Token 权限：仅签名。Token 本身不能读密钥、不能改配置、不能绕过载荷校验；校验失败时即使 Token 有效也不签名。
- Token 由谁持有：Muse 侧自定义连接器持有（经 `credentials.request_api_access` 安全流程录入，helper 只见 `hsurr:` 替代值，平台在已批准请求上换入真实值——机制已在 httpbin 测试中验证通过）。

## 5. 审核载荷校验（协议 v1.1）

按以下顺序逐项校验，任一失败即拒绝并返回 `VALIDATION_FAILED`（附失败字段名，不附字段值）：

1. 请求体为 JSON 对象，恰好含 14 个必填字段（多、少均拒绝）。
2. `protocol_version` 为 `"1"`。
3. `kid` 符合 `muse-review-ed25519-YYYYMMDD-NN` 且等于当前生效 `ACTIVE_KID`（未知或已退役的 kid 拒绝）。
4. `task`、`worker`、`run_id` 为非空字符串。
5. `blob_sha` 为 40 位十六进制；`result_sha256` 为 64 位十六进制。
6. `result_path` 为 `results/` 下的相对路径（禁 `..`、禁绝对路径、禁反斜杠）；`review_record` 为 `reviews/` 下的相对路径（同规则）。
7. `review_round` 为整数 1 或 2。
8. `verdict` 在白名单内：`reviewed` / `returned_for_fix` / `escalated`。
9. `verdict_notes` 为字符串（可为空）。
10. `issued_at` 为 ISO 8601 UTC 时间戳（以 `Z` 结尾，可解析）；新鲜度：签发至今不超过 24 小时，未来不超过 5 分钟容忍（与隔离实现 `antiforgery-impl` 的判定一致：25 小时拒绝、23 小时通过、未来超 5 分钟拒绝）。
11. `nonce` 为 UUID 形状（`8-4-4-4-12` 十六进制）。注意：交接包示例 nonce 为 v1 形状，故校验不强制要求 v4 版本位，只要求形状。

## 6. 结果摘要校验（协议 L3，代理侧纵深防御）

- 代理在签名前从 GitHub 拉取结果文件，逐字节算 SHA-256，与载荷的 `result_sha256` 比对（常数时间比较）。一致才签名；不一致返回 422。
- 拉取地址：`https://raw.githubusercontent.com/<GITHUB_REPO>/<ref>/<result_path>`。仓库已核实为公开（2026-12-02 查 GitHub 页面：Visibility Public，默认分支 main），无认证拉取可行。
- **分支/ref 如何确定**：载荷本身不含 ref 字段。默认 `main`；调用方可在请求体顶层传可选 `ref`（见 §3.2）。**限制（诚实说明）**：若结果文件尚未合并到 `main` 且调用方未传 `ref`，代理会因找不到文件而拒绝——这是 fail-closed 的设计，不是缺陷；但它意味着在结果文件只存在于工作分支的流程里，调用方必须传 `ref`。是否在协议中增加 `ref` 字段，属协议变更，须 GPT 与 WorkBuddy 另行商定，本设计不擅自改协议。
- **拉取失败时如何处理**：404 → `RESULT_NOT_FOUND`；其他 HTTP 错误、网络错误、10 秒超时、文件超过 1 MiB → `RESULT_FETCH_FAILED`（502）。两种情况均不签名。失败不写 nonce（调用方可换新 nonce 重试；幂等键亦未写，不阻塞重试）。
- 拉取内容不记入日志、不返回给调用方；只比对摘要。
- 未验证项：私有仓库情形（需 GitHub 只读 Token 存为 Workers Secret）未验证；`raw.githubusercontent.com` 的可用性与速率限制未实测（部署验证时以真实拉取核对）。

## 7. 频率限制

- 规则：每调用方每小时上限 **60 次签名**。本项目用量约每月 100 次，60/小时是正常用量的数十倍，作用是防滥用与防失控循环，不是节流正常流量。
- 实现：KV 计数器 `rl:<caller_id>:<小时桶>`，TTL 3600 秒；达到上限返回 429 + `Retry-After`（距下一小时整点的秒数）。
- 计数时机：认证通过后、载荷校验前即计数——持有效 Token 的畸形请求同样消耗额度，防止以畸形请求无限试探。
- 诚实说明：KV 计数是“读-改-写”，无原子递增；高并发下计数存在竞态，可能少量超发。60/小时的上限以滥用遏制为目标，不作硬保证。超发窗口内仍有 Token 认证、载荷校验与幂等键三层约束。

## 8. 防重放

- nonce 注册表：KV 键 `nonce:<nonce>`，值为 `request_id`，TTL 48 小时（新鲜度窗口 24 小时 + 余量）。签名前检查存在性，签名成功后写入；已存在返回 409 `REPLAY`。
- 幂等键：KV 键 `idem:<task>|<blob_sha>|<review_round>`，值为 `request_id`，TTL 30 天。同一任务同一轮次已有裁决时，携带不同载荷的再次请求返回 409 `IDEMPOTENT_CONFLICT`（附原 `request_id` 供调用方关联）。
- Ed25519 签名是确定性的：同一密钥签同一标准 JSON 字节，每次结果相同。因此相同载荷重试不会产生第二个不同签名；幂等键防的是“同一轮次出现第二个不同裁决”，而非签名本身重复。
- 记录时机：签名成功后才写 nonce 与幂等键；写失败则丢弃签名、返回 503（签名未交付，不构成已生效裁决）。
- **残余风险（诚实说明）**：KV 是最终一致存储，无事务；同一毫秒窗口内的两个并发重复请求可能同时通过检查。损害有界：相同载荷的重复签名结果相同；不同载荷共用同一 nonce 的竞态，仍受接收端（WorkBuddy `ReviewVerifier`）的 nonce 检查拦截。强一致替代方案是 Durable Objects（单实例强一致），未验证、未采用；如 GPT 要求消除此窗口，需另立项评估。
- 重试规则：调用方重试必须使用新 nonce；幂等键已存在时重试应先以原 `request_id` 核查，而非换 nonce 重签。

## 9. 撤销机制

三层，全部为运维方操作，不设 HTTP 管理端点：

| 层 | 操作 | 生效 |
|---|---|---|
| 调用方 Token 吊销 | `wrangler secret put API_TOKEN_SHA256` 轮换为新 Token 的哈希（旧 Token 立即失效）；或在 KV 置 `revoked:<caller_id>`，Worker 拒绝该调用方（403 `REVOKED`） | 立即（下一次请求起） |
| 签名密钥撤销 | 删除 `SIGNING_KEY_JWK` Secret 并更新 `ACTIVE_KID`；WorkBuddy 侧同步删除对应 `kid` 的公钥 | 立即（下一次请求起返回 503 `KEY_UNAVAILABLE`） |
| 一键停用 | 在 KV 置 `admin:disabled` = `1`（`wrangler kv:key put` 或控制台） | 立即（下一次请求起返回 503 `SERVICE_DISABLED`；`/health` 报告 `disabled`） |

- 密钥轮换：按 `KEY_MANAGEMENT_PLAN.md` §6，90 天周期、7 天宽限。Worker 侧轮换步骤：新密钥对生成（见 §12）→ 新 `kid` 与新 Secret 上线 → `ACTIVE_KID` 切换并重新部署 → 宽限期后删除旧 Secret；WorkBuddy 侧在宽限期内同时接受新旧两个公钥，宽限期后删除旧公钥。
- 泄露停止：沿用密钥管理方案 §8：立即停用该 `kid` 签名 → 上报 GPT 与东旭 → WorkBuddy 删除该 `kid` 公钥并拒收其全部消息 → 审计窗口内核查已处理决定 → 生成新 `kid` 并带外交付指纹 → GPT 批准后恢复。

## 10. 不回显禁令（与 httpbin /bearer 的对比）

- **禁令**：签名服务在任何响应、错误信息、日志中均不得出现 API Token、setup token 或私钥（JWK `d` 参数、PEM 私钥、种子）的任何形式。违反即视为安全事故：立即停用服务（§9 一键停用）、上报 GPT、轮换全部受影响凭据。
- 对比：httpbin 的 `/bearer` 端点有意把提交的 Bearer Token 原样回显在响应体中——这是测试服务的设计行为，httpbin 测试报告已如实记录它使“全链路不暴露”无法判定。本代理的设计正相反：`/sign` 的成功响应只有 `{ kid, signature, canonical_sha256, request_id }` 四个字段；错误响应只有机器码、通用说明与 `request_id`；日志只有白名单字段（见 §11）。隔离测试对三类输出均有结构断言（见 §17）。
- 唯一例外（有意设计、须评审）：引导路由 `POST /setup/generate-key` 的响应一次性返回新生成的私钥 JWK——这是密钥唯一的出厂通道，交付对象是持一次性 setup token 的运维方，且路由在引导完成后必须关闭（`ALLOW_KEYGEN` 取消、setup token 删除、重新部署）。除此之外，私钥不以任何形式离开 Worker。

## 11. 日志脱敏

- 每条日志为一行 JSON，只允许以下字段：`ts`、`request_id`、`caller_id`、`route`、`kid`、`decision`（`signed` / `rejected` / `error` / `key_generated`）、`error_code`、`result_sha256`、`duration_ms`、`fingerprint_sha256`（仅密钥生成事件）。
- 永不记录：Authorization 头、Token、setup token、私钥 JWK、载荷正文、拉取到的结果文件内容、替代值（`hsurr:` 本身亦按秘密处理）。
- 注意：Cloudflare 边缘日志会记录请求元数据（IP、路径、时间），不在 Worker 代码控制范围内；持有 Cloudflare 账号访问权者可在控制台看到 Worker `console.log` 输出——因此日志脱敏是设计要求，不是可选项。
- `result_sha256` 是哈希值，可记录；它无法反推文件内容，仅用于事后关联核查。

## 12. 密钥存储

- 生成：**在 Worker 内生成**。官方文档明确：`NODE-ED25519` 不支持 raw 格式私钥导入；因此不采用本地生成再导入的路径。生成方式为引导路由 `POST /setup/generate-key` 调用 `crypto.subtle.generateKey({ name: 'NODE-ED25519' }, true, ['sign', 'verify'])`（生成时 `extractable: true`，仅为导出 JWK 存入 Secret 所需；导出后该内存密钥即丢弃）。
- 存储：私钥 JWK 存入 Workers Secret `SIGNING_KEY_JWK`（加密绑定，设置后在 wrangler 与控制台均不可见）；公钥 JWK 存为普通变量 `SIGNING_PUBLIC_JWK`（公开材料）；`ACTIVE_KID` 为普通变量。Secret 数量上限：免费方案每 Worker 变量（含 Secret）64 个、每值 5 KB（第三方来源，官方文档未明示上限——部署时以 wrangler 实际接受为准）。
- 运行时：每次签名时 `importKey('jwk', 私钥JWK, { name: 'NODE-ED25519' }, false, ['sign'])`——`extractable: false`，导入后的密钥对象不可再导出，杜绝密钥材料经代码路径外泄（但不能防止已控制 Worker 代码者直接调用签名，见 §13）。
- **未验证项（必须部署自检）**：JWK 格式私钥导入对 `NODE-ED25519` 是否被 Workers 接受，文档未明确（支持表仅笼统标注 importKey ✓，脚注只排除 raw 格式）。部署验证的第一步即是导入 + 签名自检（见 §15）：若导入失败，备用方案是将算法名切换为标准 `Ed25519`（支持表同样标注 importKey ✓，且脚注未对其设 raw 导入限制），再以测试向量 V2 重新验证签名输出；该备用方案本身亦未经 Workers 运行时验证，切换前须重新核对，不得默认其可行。
- 指纹：`fingerprint_sha256 = SHA-256(32 字节原始公钥)`，64 位十六进制。测试向量 V2 的指纹为 `b63c8fd484ceced11d42f335f03df48fcb5d2e610be968297102ad8404c7b55b`（公开材料，可记录核对）。
- 公钥交付：沿用密钥管理方案——公钥与指纹由 GPT 带外转交 WorkBuddy，核对指纹一致后启用；指纹不符拒绝启用并上报。`/public-key` 端点是核对辅助通道，不是交付通道。

## 13. 权限隔离与信任边界

| 主体 | 持有 | 能做 | 不能做 |
|---|---|---|---|
| Muse（连接器） | API Token（Bearer） | 请求签名（须通过全部校验） | 读密钥、改配置、签任意内容（载荷校验拦截非协议内容） |
| Worker | 私钥 JWK（Secret）、Token 哈希 | 校验载荷、签名、限流、防重放 | 看不到 Token 明文（只存哈希）；不能签发未经校验的内容 |
| Cloudflare 账号持有者 | 账号管理权、Secret 管理权、日志查看权 | 部署、轮换 Secret、停用服务 | 看不到 Secret 已存值（设置后不可见）；但可替换 Secret——账号本身即信任边界 |
| WorkBuddy | 可信公钥 + 指纹 | 验证签名、拒收不符消息 | 签名（无私钥） |

- 剩余风险（引用可行性报告 §4.2 结论）：代理被攻破或 Token 被盗，仍可伪造裁决；但损害有界——伪造裁决须指向仓库中真实存在且摘要一致的结果文件（L3），且 nonce/新鲜度/幂等键限制重放与重复生效；攻击者能做的是“对真实结果给出虚假裁决”，做不到“凭空捏造结果”。该残余风险由 GPT 裁决是否接受。
- 补充说明：Token 泄露的损害还受频率限制（60/小时）与撤销（立即失效）约束；密钥泄露的损害受轮换与泄露停止流程约束（§9）。
- 本设计不改变既有授权边界：不接入真实业务，不启动正式审核邮件自动发送；v2.4 冻结不变；15 分钟只读轮询继续运行。

## 14. 协议兼容性清单（WorkBuddy 接收端）

| # | 检查项 | 本设计 | 状态 |
|---|---|---|---|
| 1 | 同一标准 JSON（键排序、紧凑分隔符、UTF-8、非 ASCII 不转义） | `canonicalJson()`，与交接包 §5.1 字符串逐字节一致（测试覆盖） | 已验证（隔离测试） |
| 2 | 同一签名格式（Ed25519，PureEdDSA，签原始消息字节，签名 128 位十六进制） | `subtle.sign({ name: 'NODE-ED25519' }, key, canonicalBytes)` | 已验证（隔离测试 + 向量 V2） |
| 3 | 同一 `kid` 命名（`muse-review-ed25519-YYYYMMDD-NN`） | 校验正则 + `ACTIVE_KID` 比对 | 已验证（隔离测试） |
| 4 | 同一测试向量 V2（公钥、签名、标准 JSON） | harness 以 Node WebCrypto 验证通过；指纹 `b63c8f…c7b55b` | 已验证（隔离测试） |
| 5 | 同一 verdict 白名单（`reviewed` / `returned_for_fix` / `escalated`） | 校验白名单 | 已验证（隔离测试） |
| 6 | 同一新鲜度窗口（24 小时；未来容忍 5 分钟） | 与 `antiforgery-impl` 一致 | 已验证（隔离测试） |
| 7 | 同一 nonce / 幂等语义（nonce 唯一；幂等键为 task + blob_sha + review_round） | KV 注册表 | 已验证（隔离测试） |
| 8 | 同一公钥交付与指纹锁定（带外交付、指纹核对） | §12；`/public-key` 为核对辅助通道 | 待部署执行 |
| 9 | HMAC 后备保留（Worker 不实现 HMAC） | HMAC 仍在 Python 参考实现中；仅在 Ed25519 通道不可用且 GPT 另行批准时启用 | 不变 |
| 10 | 接收端验证顺序不变（WorkBuddy `ReviewVerifier`） | 代理侧校验顺序与接收端顺序一致（字段 → 新鲜度 → nonce → 摘要 → 签名） | 设计一致，待双方联调验证 |

## 15. 部署步骤（待 GPT 批准后执行，本阶段不做）

前置：Cloudflare 账号（**须 GPT 另行批准创建，本阶段未创建**）；操作机安装 Node.js 20+ 与 wrangler；GPT 批准本设计。

1. `npx wrangler login`（以账号持有者身份登录；登录会话不写入仓库）。
2. `npx wrangler kv namespace create SIGNING_KV`，将返回的 id 填入 `wrangler.toml`（替换占位符）。
3. `npx wrangler deploy`（首次部署；此时 `ALLOW_KEYGEN=1`，并先设置 `SETUP_TOKEN_SHA256`）。
4. 设置 Secret：`wrangler secret put SETUP_TOKEN_SHA256`（值为一次性 setup token 的 SHA-256 十六进制，由运维方本地计算，不经过聊天）。
5. 生成密钥：`curl -X POST https://<worker>.<subdomain>.workers.dev/setup/generate-key -H "Authorization: Bearer <setup token>" -d '{"kid":"muse-review-ed25519-<yyyymmdd>-<nn>"}'`。响应含私钥 JWK（一次性）与公钥、指纹。
6. 存入密钥：`wrangler secret put SIGNING_KEY_JWK`（粘贴私钥 JWK）；公钥 JWK 写入 `wrangler.toml` 的 `SIGNING_PUBLIC_JWK` 变量；设置 `ACTIVE_KID`。
7. 关闭引导：取消 `ALLOW_KEYGEN`、删除 `SETUP_TOKEN_SHA256`（`wrangler secret delete SETUP_TOKEN_SHA256`），重新部署。
8. 部署自检（必须通过方可进入下一步）：
   a. `GET /health` 返回 `status: ok` 与正确的 `kid`。
   b. `GET /public-key` 返回的指纹与第 5 步的指纹一致。
   c. 以测试载荷调用 `POST /sign`（测试 nonce、测试 `ref`），返回 200；以公钥验证签名（OpenSSL 或 Node 脚本），须与测试向量同一验证方法通过。
   d. 以错误 Token 调用，返回 401；以过期载荷调用，返回 400。
   e. 若第 8c 步因 JWK 私钥导入失败而无法完成，按 §12 备用方案切换算法名为标准 `Ed25519`，重复 8a–8d；仍失败则停止并上报 GPT，不得绕过。
9. Muse 侧连接器：按 `custom_connector_setup` 流程新建自定义连接器（provider slug、api_hosts 为 Worker 域名、`auth_scheme: api_key`、`placement: bearer_header`），Token 经平台安全流程录入；先以 `/health` 与一次测试签名验证连通性。
10. WorkBuddy 侧：经 GPT 带外交付公钥与指纹，核对一致后启用；双方按兼容清单 §14 逐项核对。

## 16. 费用

按每月约 100 次签名、1 把密钥估算（与可行性报告同一口径）：

| 项目 | 免费额度 | 本项目用量 | 费用 |
|---|---|---|---|
| Workers 请求 | 100,000 次/天 | 约 100 次/月（签名）+ 健康检查 | $0 |
| Workers CPU | 10 ms/调用 | 单次签名远低于 10 ms（一次 SHA-256 + 一次 Ed25519 签名 + 数次 KV 操作） | $0 |
| KV 读取 | 100,000 次/天 | 每次签名约 5 次读，月约 500 次 | $0 |
| KV 写入 | 1,000 次/天（不同键） | 每次签名约 3 次写，月约 300 次 | $0 |
| KV 存储 | 1 GB | nonce 与幂等记录每条不足 1 KB，30 天留存不足 1 MB | $0 |
| Workers Secrets | 包含于免费方案 | 3 个 Secret | $0 |
| **合计** | | | **$0/月** |

- 超量后：Workers Paid 最低 $5.00/月（含 1,000 万请求/月，超量 $0.30/百万请求、$0.02/百万 CPU-ms）；KV Paid 读取 $0.50/百万、写入 $5.00/百万。按本项目用量，写入先触及免费上限：免费写 1,000 次/天 ≈ 30,000 次/月，约 10,000 次签名/月时才需 Paid；届时月增费用不足 $1。
- 来源：Cloudflare Workers 定价页与 KV 定价/限制页（2026-12-02 核实）；Workers WebCrypto 页（2026-11-21 更新）。

## 17. 隔离测试结果

- 运行：`cd signing-proxy-prototype && npm test`（Node v24.22.1，`node --test`，无第三方依赖）。
- 结果（2026-12-02 04:20 CST）：**37 项全部通过，0 失败**（`tests 37, pass 37, fail 0`，约 0.3 秒）。
- 分组：

| 分组 | 项数 | 覆盖 |
|---|---|---|
| 标准 JSON 与测试向量 V2 | 4 | 标准 JSON 与交接包字符串逐字节一致；V2 向量验证通过（含篡改失败）；PEM 编码与交接包一致；指纹为 SHA-256（原始公钥） |
| POST /sign 正常路径 | 3 | 有效载荷签名并经两种实现验证；`ref` 透传至 GitHub 拉取地址；签名确定性（同字节同签名） |
| POST /sign 校验拒绝 | 10 | 缺字段、未知字段、非法 verdict、轮次越界、过期 25 小时、未来 +10 分钟、blob_sha 格式、kid 非当前、GET 方法、非 JSON 体 |
| 防重放、幂等、结果摘要 | 5 | nonce 重放、幂等键冲突、摘要不符、结果 404、拉取 500 时 fail-closed |
| 认证、限流、撤销 | 6 | 缺 Token、错 Token、已撤销 Token、停用开关、每小时上限 429 + Retry-After、平台/手动常数时间比较两路 |
| 不回显与日志 | 3 | 签名响应恰为 4 个公开字段；错误响应不回显 Token 值；日志只含白名单字段 |
| 引导、健康、公钥、未知路由 | 6 | 引导默认关闭、错 setup token、引导生成密钥对可用、健康检查、公钥端点只含公开材料、未知路由 404 |

- 测试密钥与令牌：每次运行内存生成，永不落盘、不打印、不进报告。测试文件含有的唯一密钥材料是交接包公开测试向量（Ed25519 公钥 + 签名；对应私钥已删除）。原型目录已扫描核实：无私钥 JWK、无 HMAC 测试密钥、无令牌值。
- 测试的边界（诚实说明）：harness 在 Node 下运行，算法名为标准 `Ed25519`；Workers 侧的 `NODE-ED25519` 行为（含 JWK 私钥导入）只能在真实 Workers 运行时验证，见 §18。KV 替身为内存 Map，不模拟最终一致性与写入限流；GitHub 拉取为替身，不触网。

## 18. 未决问题与未验证项

1. **JWK 私钥导入（关键）**：`NODE-ED25519` 的 JWK 私钥导入在真实 Workers 运行时是否接受，未验证。部署自检（§15 第 8 步）必须覆盖；备用方案（标准 `Ed25519` 算法名）本身亦未经 Workers 运行时验证。
2. **Workers 侧签名输出与测试向量的一致性**：须在部署后以 V2 向量同一方法验证；本阶段仅在 Node 下验证。
3. **KV 最终一致性窗口**：nonce 防重放存在毫秒级竞态（见 §8）；Durable Objects 强一致替代方案未评估。
4. **频率限制计数竞态**：KV 读-改-写无原子性（见 §7）。
5. **ref 确定机制**：协议无 ref 字段；默认 `main` + 可选传输 `ref` 是否满足工作流，待 WorkBuddy 确认（见 §6）。
6. **私有仓库情形**：需 GitHub 只读 Token，未验证。
7. **Secrets 数量上限**：免费方案每 Worker 64 个变量、每值 5 KB 为第三方来源，官方文档未明示；部署时以 wrangler 实际接受为准。
8. **Cloudflare 账号尚未创建**：须 GPT 另行批准；账号持有者、账单责任人与访问权限分配待确定。
9. **Muse 侧连接器定时审批**：httpbin 测试已证自定义连接器定时调用无需逐次审批（本次测试条件下）；签名 Worker 的连接器是否同样免批，须在部署验证时以真实调用复核（方法相同，端点不同，不得默认）。

## 19. 本阶段未做的事

- 未注册 Cloudflare 账号、未创建 KV namespace、未部署 Worker、未生成正式生产密钥、未连接任何外部服务、未发送邮件、未修改仓库、未触碰轮询。
- 未重复 httpbin 测试；未重复 Gmail、Muse Mail、Vault 的已完成调研。
- 原型代码与测试未经过真实 Workers 运行时；`wrangler.toml` 中的 KV namespace id 为占位符。

## 20. 来源

**项目内文件：**

- `ANTIFORGERY_HANDOVER_PACKAGE.md`（协议 v1.1、14 字段、标准 JSON、测试向量 V2）
- `KEY_MANAGEMENT_PLAN.md`（Ed25519 首选、分持、指纹、轮换/撤销/泄露停止；附录 A：Vault 已关闭）
- `CLOUD_SIGNING_FEASIBILITY_REPORT.md`（形态 B、费用口径、§4.2 信任边界与残余风险）
- `CLOUD_SIGNING_DOMESTIC_SUPPLEMENT.md`（候选顺序背景）
- `HTTPBIN_TEST_FINAL_REPORT.md`（自定义连接器无人值守调用能力；注入通过、全链路未验证）
- `antiforgery-impl/review_auth.py`（新鲜度窗口与验证顺序的参考实现）

**Cloudflare 官方文档（2026-12-02 核实）：**

- Web Crypto（含 `NODE-ED25519` 支持表与脚注 2：不支持 raw 私钥导入；`timingSafeEqual` 扩展）：https://developers.cloudflare.com/workers/runtime-apis/web-crypto/
- Workers 定价（Free 100,000 请求/天、10 ms CPU；Paid $5/月起）：https://developers.cloudflare.com/workers/platform/pricing/
- Workers KV 限制（Free 读 100,000/天、写 1,000/天、存储 1 GB）：https://developers.cloudflare.com/kv/platform/limits/
- Workers KV 定价：https://developers.cloudflare.com/kv/platform/pricing/
- Secrets（加密绑定、`wrangler secret put` 即部署、设置后不可见）：https://developers.cloudflare.com/workers/configuration/secrets/

**公开核实：**

- 仓库 `850089545-cmyk/AIteam20261129` 为公开仓库（GitHub 页面：Visibility Public，默认分支 main）——无认证 raw 拉取的前提。
