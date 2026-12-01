# Cloudflare 签名代理原型 — 7 项要求对应清单

- 授权：GPT-MUSE-20261202-09（Cloudflare 签名代理原型建设裁决，2026-12-02 04:12 CST）
- 归档授权：GPT 正式授权指令（2026-12-02 06:16 CST），仅限归档至测试分支 `automation/plan-a-poll`
- 设计文档：`automation/CLOUDFLARE_SIGNING_PROXY_DESIGN.md`（v0.1.0-prototype）
- 原型代码：`automation/signing-proxy-prototype/`（`worker.js`、`wrangler.toml`、`package.json`、`test/worker.test.js`、`README.md`）
- 状态：**原型设计 + 隔离测试已完成，等待 GPT 批准后才进入实际云端部署验证。**

## 7 项要求完成情况

| # | 裁决要求 | 落实位置 | 状态 |
|---|---|---|---|
| 1 | 使用 Cloudflare 免费方案作为优先验证环境 | 设计 §1、§16：Workers Free（100,000 请求/天、10 ms CPU）+ KV Free（读 100,000/天、写 1,000/天、存储 1 GB）；按每月约 100 次签名计费用 **$0/月**；超量后 Paid 最低 $5/月 | 完成 |
| 2 | 设计 Ed25519 签名接口 | 设计 §3：`POST /sign`（14 字段载荷 + 可选 `ref`，`ref` 不参与签名）、`GET /health`、`GET /public-key`、`POST /setup/generate-key`（仅引导）；签名对象为协议 v1.1 标准 JSON 字节（PureEdDSA）；交接包测试向量 V2 已验证 | 完成 |
| 3 | 设计请求身份认证、审核载荷校验、频率限制、防重放及撤销机制 | 设计 §4–§9：Bearer Token（只存 SHA-256 哈希，常数时间比较）→ 每调用方 60 次/小时（429 + `Retry-After`）→ 14 字段校验（verdict 白名单、新鲜度 24 小时/未来容忍 5 分钟）→ nonce 注册表（KV，TTL 48 小时）+ 幂等键（TTL 30 天）→ 结果摘要校验（从 GitHub 拉取文件比对 SHA-256，失败时 fail-closed 不签名）；撤销三层（Token 吊销、密钥撤销、一键停用），无 HTTP 管理端点 | 完成 |
| 4 | 签名服务不得回显 API 凭据或私钥 | 设计 §10：成功响应仅 `{ kid, signature, canonical_sha256, request_id }` 四个字段；错误与日志均不含 Token 或私钥；与 httpbin `/bearer` 的回显行为对比说明；唯一例外是引导路由一次性返回新生成私钥 JWK（有意设计、须评审，引导后必须关闭） | 完成 |
| 5 | 明确日志脱敏、密钥存储及权限隔离方式 | 设计 §11–§13：日志只允许 10 个白名单字段；私钥在 Worker 内生成、JWK 存 Workers Secret、运行时 `importKey` 时 `extractable: false`；Muse 只持 API Token；信任边界与残余风险引用可行性报告 §4.2 | 完成 |
| 6 | 与 WorkBuddy 已实现的 Ed25519 接收端保持协议兼容 | 设计 §14：10 项兼容清单，7 项已隔离验证（含同一标准 JSON、签名格式、kid 命名、向量 V2、白名单、新鲜度、nonce/幂等语义）；公钥带外交付与指纹锁定不变，HMAC 保留为后备（Worker 不实现）；第 8、10 项待部署执行/双方联调验证 | 部分完成（7/10 已验证，余下待部署验证） |
| 7 | 提供完整部署步骤、预计费用及需要用户操作的事项 | 设计 §15–§16：10 步部署流程（含部署自检清单）、费用明细（$0/月）、需用户/GPT 做的事（创建 Cloudflare 账号须 GPT 另行批准，本阶段未做；部署时登录、建 KV、存 Secret、核对指纹、建 Muse 连接器） | 完成 |

## 隔离测试结果

- 运行：`cd signing-proxy-prototype && npm test`（Node v24.22.1，`node --test`，无第三方依赖）
- 结果（2026-12-02 04:20 CST，主会话独立复跑核实）：**37 项全部通过，0 失败**（`tests 37, pass 37, fail 0`，约 0.3 秒）
- 分组：标准 JSON 与测试向量 V2（4）、POST /sign 正常路径（3）、POST /sign 校验拒绝（10）、防重放、幂等、结果摘要（5）、认证、限流、撤销（6）、不回显与日志（3）、引导、健康、公钥、未知路由（6）
- 关键验证点：标准 JSON 与交接包 §5.1 字符串逐字节一致；Ed25519 测试向量 V2 以已知公钥验证通过（含篡改失败）；签名经两种独立实现（WebCrypto + Node `crypto.verify`）交叉验证；V2 公钥指纹 `b63c8fd484ceced11d42f335f03df48fcb5d2e610be968297102ad8404c7b55b`（公开材料）
- 测试密钥与令牌：每次运行内存生成，永不落盘、不打印、不进报告；原型与设计文档已扫描核实：无私钥 JWK、无 HMAC 测试密钥、无令牌值

## 已知风险与未验证项（设计 §18，共 9 项）

1. **JWK 私钥导入（关键）**：`NODE-ED25519` 的 JWK 私钥导入在真实 Workers 运行时是否接受，未验证；部署自检必须覆盖；备用方案（标准 `Ed25519` 算法名）本身亦未经 Workers 运行时验证。
2. **Workers 侧签名输出与测试向量的一致性**：须在部署后以 V2 向量同一方法验证；本阶段仅在 Node 下验证。
3. **KV 最终一致性窗口**：nonce 防重放存在毫秒级竞态；Durable Objects 强一致替代方案未评估。
4. **频率限制计数竞态**：KV 读-改-写无原子性。
5. **ref 确定机制**：协议无 ref 字段；默认 `main` + 可选传输 `ref` 是否满足工作流，待 WorkBuddy 确认。
6. **私有仓库情形**：需 GitHub 只读 Token，未验证。
7. **Secrets 数量上限**：免费方案每 Worker 64 个变量、每值 5 KB 为第三方来源，官方文档未明示；部署时以 wrangler 实际接受为准。
8. **Cloudflare 账号尚未创建**：须 GPT 另行批准；账号持有者、账单责任人与访问权限分配待确定。
9. **Muse 侧连接器定时审批**：httpbin 测试已证自定义连接器定时调用无需逐次审批（本次测试条件下）；签名 Worker 的连接器是否同样免批，须在部署验证时以真实调用复核（方法相同，端点不同，不得默认）。

另有一处表述纠正：可行性报告称 Workers“不支持原始私钥导入（须在 Worker 内生成密钥）”；官方文档的准确表述是 `NODE-ED25519` 不支持 **raw 格式**私钥导入，JWK 格式私钥导入是否支持文档未明确。因此本设计仍以 Worker 内生成为主路径，并把 JWK 私钥导入列为部署时必须实测的验证项。

## 本阶段未做的事

- 未注册 Cloudflare 账号、未创建 KV namespace、未部署 Worker、未生成正式生产密钥、未连接任何外部服务、未发送邮件、未修改 main、未合并 PR、未新增定时任务、未执行真实业务。
- 未重复 httpbin 测试；未重复 Gmail、Muse Mail、Vault 的已完成调研。
- 原型代码与测试未经过真实 Workers 运行时；`wrangler.toml` 中的 KV namespace id 为占位符。
- 本次推送仅为归档，不包含正式部署、生产凭据接入、新增定时任务或真实业务执行。
