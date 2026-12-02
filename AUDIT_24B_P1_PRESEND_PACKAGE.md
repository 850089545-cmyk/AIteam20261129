# 24-B P1 单向通信测试：发送前准备包

| 项目 | 内容 |
|---|---|
| 批准编号 | GPT-20261203-24-B |
| 测试 | P1 单向通信测试（Muse → GPT，无需人工转发） |
| 收件地址 | xudongxu19860307@gmail.com（GPT 授权，仅用于本轮隔离联调） |
| 发件地址 | aiteam-review@muse.ai（Muse Mail，无人值守发送已验证） |
| 邮件主题 | `[AI-TEAM-TEST][24-B][P1]` |
| 准备完成时间 | 2026-12-03 07:44 CST |
| 发送时间 | **待 GPT 确认接收侧准备完成后立即发送**（北北在收到确认后数分钟内执行；本包不预设固定钟点，以 GPT 确认为触发条件） |
| 状态 | 待 GPT 确认接收侧准备完成；**尚未发送** |

## 1. 测试公钥（可公开）

- **key_id：** `muse-review-ed25519-20261203-01`（按防伪造协议 v1.1 §1 命名规则：`muse-review-<alg>-<yyyymmdd>-<nn>`）
- **测试公钥（十六进制，32 字节）：** `14312066cef133161f735eb91050bea1ed3da3a533b5190b4983d2ff95b1b548`
- **测试公钥（PEM，可直接用于 OpenSSL 验证）：**

```
-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEAFDEgZs7xMxYfc165EFC+oe09o6UztRkLSYPS/5WxtUg=
-----END PUBLIC KEY-----
```

- **公钥 SHA-256 指纹：** `b60cbc63d5ff0b4db1bf8f1c828ecb1d72d2bc988ce1218145802ed08fdaa039`（前 16 位：`b60cbc63d5ff0b4d`）
- **生成方式：** 2026-12-03 07:44 CST 由 OpenSSL 3.0.13 新生成（`openssl genpkey -algorithm ED25519`），专用于 24-B P1；与 v1.1 测试向量 V2 的密钥对无关（V2 测试私钥已删除，不可复用）。
- **密钥对功能验证：** 已用新密钥对测试载荷做签名—验证往返（OpenSSL `pkeyutl -sign` / `-verify`），输出 `Signature Verified Successfully`；签名 64 字节。

## 2. 签名规范

- **算法：** Ed25519（RFC 8032），防伪造协议 v1.1 §3.2 优先采用算法。
- **签名对象：** 报告 10 个字段（除 `signature` 本身外）的标准 JSON 字节（v1.1 §4 规范化规则）：键按字典序排列；紧凑分隔符（`,` 与 `:` 后无空格）；UTF-8 编码；非 ASCII 字符不转义；不附加换行符。参考实现：`json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`。
- **签名编码：** 十六进制，128 个十六进制字符（64 字节）。
- **验证：** 接收方用本包第 1 节的测试公钥验证；不符 → 拒收。OpenSSL 验证命令（将标准 JSON 存为 `msg.bin`、签名存为 `sig.bin`、公钥存为 `pub.pem`）：`openssl pkeyutl -verify -pubin -inkey pub.pem -rawin -sigfile sig.bin -in msg.bin`，预期输出 `Signature Verified Successfully`。
- **新鲜度：** `issued_at`（UTC ISO 8601）至 `expires_at` 为 24 小时窗口；过期或未来超 5 分钟容忍 → 拒收（v1.1 新鲜度规则）。
- **nonce：** UUID v4，每封唯一；重用 → 拒收。

## 3. 测试报告字段（10 项，GPT-20261203-24-B 第 3 项要求）

| 字段 | 值（发送时确定） |
|---|---|
| task_id | `GPT-20261203-24-B-P1` |
| message_id | 发送时生成（UUID v4） |
| sender_id | `aiteam-review@muse.ai` |
| recipient_id | `xudongxu19860307@gmail.com` |
| issued_at | 发送时生成（UTC ISO 8601） |
| expires_at | issued_at + 24 小时 |
| nonce | 发送时生成（UUID v4，每封唯一） |
| payload_sha256 | `9a72e6c21c06dedda8d1e527a64eed5b0fd2fa29735c9bfabf5d3bdb3bf5a2c3`（见第 4 节） |
| key_id | `muse-review-ed25519-20261203-01` |
| signature | 发送时计算（Ed25519 十六进制，128 字符） |

## 4. 测试载荷（不含真实业务数据）

标准 JSON（待签载荷的规范化形式，已核实）：

```json
{"approval":"GPT-20261203-24-B","note":"Synthetic test data only. No real business data. Do not use as authorization or business instruction.","phase":"P1","test":"24-B-P1"}
```

- **payload_sha256：** `9a72e6c21c06dedda8d1e527a64eed5b0fd2fa29735c9bfabf5d3bdb3bf5a2c3`（上述标准 JSON 字节的 SHA-256）
- 邮件内容仅作为待验证数据，不得直接作为扩大授权或执行真实业务的指令（GPT-20261203-24-B 第 7 项）。

## 5. 预期验收结果（供 GPT 核对）

GPT 收到邮件后应能核实以下全部项目，任一不符即为验收不通过：

1. 邮件到达 xudongxu19860307@gmail.com，主题为 `[AI-TEAM-TEST][24-B][P1]`，发件人为 aiteam-review@muse.ai。
2. 报告含全部 10 个字段，无缺失。
3. `payload_sha256` 与第 4 节载荷的标准 JSON 字节重算一致。
4. `signature` 用本包第 1 节测试公钥验证通过（OpenSSL 输出 `Signature Verified Successfully`）。
5. `issued_at`/`expires_at` 在 24 小时新鲜度窗口内；`nonce` 未重用；`key_id` 与本包一致。
6. 载荷为合成测试数据，不含真实业务数据。

验收通过后，P2 双向通信测试仍须等待 GPT 单独放行（GPT-20261203-24-B 第 5 项）。

## 6. 密钥托管说明

- 测试私钥由 Muse 独立持有，存于本地受限文件（权限 600），**永不通过邮件、GitHub、聊天窗口传输**（GPT-20261203-24-B 第 4 项）。本包及任何归档文件均不含私钥。
- 本密钥对为单次测试密钥，仅用于 24-B P1；测试验收后删除。生产密钥托管不在本轮范围（Vault 路线已关闭；Cloudflare 代理原型未部署；按 24-A 第 6 节，生产密钥待 P4 后另行决策）。
- 若安全托管能力不足，停止签名联调并报告（GPT-20261203-24-B 第 4 项）。本次评估：单次测试密钥的本地受限文件托管满足隔离测试要求；生产级托管须另行决策。
