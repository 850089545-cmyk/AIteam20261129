# Muse review signing proxy — prototype

Cloudflare Worker 原型（形态 B：Worker 校验并签名），对应设计文档
`../CLOUDFLARE_SIGNING_PROXY_DESIGN.md`。本阶段仅为原型设计与隔离测试：
**不注册账号、不创建云资源、不部署、不生成正式生产密钥。**

## 文件

| 文件 | 说明 |
|---|---|
| `worker.js` | Worker 实现（ES 模块，仅用 Workers 运行时 API：WebCrypto `NODE-ED25519`、`fetch`、KV、`console`） |
| `wrangler.toml` | 部署配置（KV namespace id 为占位符，部署时替换） |
| `package.json` | `type: module`；`npm test` 运行隔离测试 |
| `test/worker.test.js` | 隔离测试（Node `node:test`，无第三方依赖） |

## 运行隔离测试

```bash
cd signing-proxy-prototype
npm test
# 或：node --test test/worker.test.js
```

测试在 Node 24 下运行同一份 `worker.js` 逻辑，注入以下替身：

- `subtle`：Node WebCrypto，算法名 `Ed25519`（Workers 侧为 `NODE-ED25519`，两者均为 PureEdDSA，签同一原始消息）
- `SIGNING_KV`：内存 Map 实现的 KV 替身（含 `expirationTtl` 近似支持）
- `fetchFn`：GitHub 拉取替身（默认返回示例结果文件字节；各测试可改写为 404 / 500 / 摘要不符）
- `now`：固定可控时钟（新鲜度窗口测试用）
- `logger`：日志收集器（断言日志只含白名单字段）

测试密钥与令牌在每次运行时内存生成，永不落盘、不打印、不进报告。
唯一以字面量出现在测试文件中的密钥材料是交接包中的公开测试向量
（Ed25519 公钥 + 签名；对应私钥已删除）。

## 端点（原型）

- `POST /sign`：校验协议 v1.1 载荷并签名，返回 `{ kid, signature, canonical_sha256, request_id }`
- `GET /health`：`{ status, kid, version }`
- `GET /public-key`：`{ kid, public_key_hex, public_key_pem, fingerprint_sha256 }`（公开材料，无需认证）
- `POST /setup/generate-key`：仅引导阶段启用（`ALLOW_KEYGEN=1` + setup token）；生成密钥对并一次性返回私钥 JWK，部署后必须关闭

## 密钥引导流程（部署时执行，本阶段不做）

1. 部署 Worker 时设置 `ALLOW_KEYGEN=1` 与 `SETUP_TOKEN_SHA256`
2. 持 setup token 调用 `POST /setup/generate-key`，得到私钥 JWK 与公钥
3. `wrangler secret put SIGNING_KEY_JWK` 存入私钥 JWK；公钥 JWK 存为普通变量 `SIGNING_PUBLIC_JWK`；设置 `ACTIVE_KID`
4. 取消 `ALLOW_KEYGEN`、删除 `SETUP_TOKEN_SHA256`，重新部署
5. 用测试载荷调用 `POST /sign`，以公钥验证返回签名（部署自检）

完整步骤、费用与用户操作事项见设计文档。
