# 四层防伪造协议 v1.1 —— WorkBuddy 兼容性验证报告

- 任务编号：GPT-WB-20261202-07 §二
- 执行方：WorkBuddy（隔离环境）
- 时间：2026-12-02 03:42–03:47 CST
- 依据：GitHub 统一入口 `docs/team-context-20261202` commit `a8bfed87c5bf7cfe1fbe400bce16377e3872527b` 的 `ANTIFORGERY_HANDOVER_PACKAGE.md`
- 约束：不重新设计协议、不生成正式生产密钥、不接入邮箱、不接入定时任务、不执行真实业务
- 环境：Python 3.13.14（Windows）、OpenSSL 3.5.7、纯标准库（无第三方依赖）

## 1. 独立验证结论总览

| 验证项 | 结果 | 证据 |
|---|---|---|
| RFC 8032 Test 1 校准自研验证器 | 4/4 通过 | 公钥推导、签名生成、签名验证均逐字节匹配 RFC 标准向量 |
| 标准 JSON（§4 规范化）逐字节一致 | 通过 | 从字段重建的 canonical JSON 与交接包完全一致；SHA-256 `0a2a4a06…3045` 匹配 |
| 结果摘要 `result_sha256` | 通过 | 示例结果字节 `# review result\nverdict: reviewed\n` 的 SHA-256 `85e35cba…0a73` 匹配 |
| HMAC-SHA256 向量 V1 | 通过 | 重算签名 `24740b75…d47f2` 匹配；篡改载荷被拒 |
| Ed25519 向量 V2（纯 Python） | 通过 | 测试公钥验证签名 `23f9a246…450e` 成功；篡改消息/签名被拒 |
| Ed25519 向量 V2（OpenSSL 3.5.7 交叉核对） | 通过 | `Signature Verified Successfully`；篡改消息 `Verification Failure` |
| 测试公钥 PEM 与 hex 一致性 | 通过 | PEM base64 解码末 32 字节 == hex pubkey |
| Ed25519 接收端 17 项单元测试 | 17/17 通过 | 见 §2 |

## 2. Ed25519 接收端实现与测试

### 2.1 实现范围

- 文件：`antiforgery-impl/review_auth_ed25519.py`、`ed25519_verify.py`
- 严格遵循 v1.1：字段集合、canonical JSON 规则、验证顺序、24h 新鲜度窗口 +5min 未来容忍、nonce 注册表、幂等键、结果摘要绑定。算法由 `kid` 标识，`ed25519` 优先、`hmac` 后备，接收端两种均支持。
- L1 传输认证（发件人白名单/DKIM）由邮件读取侧负责，本模块提供白名单钩子；DKIM 实际校验能力另见 §三问题 3。
- **持久化实现重要说明**：初版用 JSON 文件 + 原子替换（`os.replace`），在 Windows 并发/异常中断测试中出现 `PermissionError`（WinError 5，替换被并发读句柄占用）——这是 POSIX 与 Windows 文件语义差异导致的真实缺陷。已改用标准库 `sqlite3`（WAL + `synchronous=FULL` + 主键唯一约束 + `BEGIN IMMEDIATE` 事务）持久化 nonce 与幂等键，跨实例并发"恰好一次"、崩溃安全。此为实现层修正，不改变协议。

### 2.2 17 项测试结果（Python 3.13.14，隔离环境）

| 分组 | 用例 | 结果 |
|---|---|---|
| L2 签名 | 有效 Ed25519 签名通过 | PASS |
| L2 签名 | 字段篡改拒绝 | PASS |
| L2 签名 | 签名字节篡改拒绝 | PASS |
| L2 签名 | 未知 kid 拒绝 | PASS |
| L1 钩子 | 非白名单发件人拒绝 | PASS |
| L2 一致性 | 人类摘要与 JSON 裁决不一致拒绝 | PASS |
| L3 摘要 | result_sha256 不匹配拒绝 | PASS |
| 新鲜度 | 超过 24h 过期拒绝 | PASS |
| 新鲜度 | 未来时间戳超 5min 容忍拒绝 | PASS |
| 字段 | 非法 verdict 拒绝 | PASS |
| L4 防重放 | nonce 重用拒绝 | PASS |
| L4 幂等 | 同一 (task, blob_sha, round) 重复拒绝 | PASS |
| 持久化 | 重启后新进程仍拒重放 | PASS |
| 持久化 | 8 线程并发同一消息恰好 1 次通过 | PASS |
| 持久化 | 并发写 + 持续读快照无损坏 | PASS |
| 持久化 | 已接受记录落盘可查 | PASS |
| 后备 | HMAC 向量经接收端验证通过 | PASS |

运行命令：`cd antiforgery-impl && python -m unittest test_review_auth_ed25519 -v` → `Ran 17 tests — OK`。

### 2.3 密钥卫生

- 实现源码（`review_auth_ed25519.py`/`ed25519_verify.py`）无硬编码密钥字面量（已扫描）；测试向量仅出现在 `verify_vectors.py`/`test_review_auth_ed25519.py`，且标注仅用于测试。
- 所有测试密钥在内存中现生成（`secrets.token_bytes(32)`），不写磁盘、不打印、不记日志；未生成任何正式生产密钥。

## 3. 交接包 §8 六项待确认问题 —— WorkBuddy 答复

1. **字段与验证顺序是否接受、有无增删。**
   接受 v1.1 全部字段与验证顺序，无需增删。接收端实测：签名验证先于新鲜度/nonce/幂等副作用，摘要绑定在 nonce 注册后、幂等登记前；摘要不一致时 nonce 已登记但无业务动作，符合"卡在 L3、不触发业务"的安全方向。建议（非协议变更）：`kid` 命名须严格按 `muse-review-<alg>-<yyyymmdd>-<nn>`（交接包示例载荷中的 `muse-review-20261202-01` 缺 `<alg>` 段，仅为示例占位符，生产必须含算法段）。

2. **新鲜度窗口 24h 是否接受、nonce 注册表持久化位置。**
   接受 24h 窗口 + 5min 未来容忍。nonce 注册表与幂等键建议持久化在接收端独占的受控存储（本隔离实现用 sqlite3 WAL 文件，带事务与唯一约束，抗重启/并发/崩溃）。生产环境具体路径须由 GPT 指定；该存储必须只对接收端可写、不入邮件正文/公开仓库/日志。

3. **读邮件实现能否校验 DKIM（影响 L1 实际强度）。**
   当前 WorkBuddy 无独立 DKIM 校验能力的证据；L1 的可信发件人白名单可作为辅助，但不能等同于 DKIM 密码学认证。结论：L1 传输认证强度在接收端**尚未独立验证**，应由实际读邮件通道（Gmail API 头信息取 `Authentication-Results`/DKIM 签名）提供证据后再定级。在 DKIM 未证实前，安全性主要由 L2/L3/L4 承担（均已实测）。

4. **专用接收邮箱的具体地址。**
   尚未就绪（待 GPT 指定）。团队发送邮箱 `aiteam-review@muse.ai` 为发件通道，不应直接作为接收端判定依据；接收端按白名单配置指定地址。不阻塞其他任务。

5. **密钥由谁生成、以何种带外方式交付 WorkBuddy 一侧。**
   Vault 保管路径已由 GPT-MUSE-20261202-05 正式关闭（证据见 `VAULT_TEST_KEY_VERIFICATION_REPORT.md`）。WorkBuddy 侧只接收**公钥**（32 字节 Ed25519）+ 指纹（SHA-256），经 GPT 带外交付；收到后先核对指纹再启用，不符即拒收并上报。私钥保管处待 GPT 新裁决（北北正调研独立云端签名服务，本阶段仅调研）。本阶段未生成、未交换任何正式密钥。

6. **kid 命名与轮换周期。**
   命名接受 `muse-review-<alg>-<yyyymmdd>-<nn>`。轮换周期 90 天 + 7 天宽限期为方案建议，WorkBuddy 接受该机制，但须 GPT 最终确认周期数值。接收端已实现按 `kid` 查公钥/算法、未知 `kid` 拒收；宽限期双公钥并存与撤销删除公钥的流程按 `KEY_MANAGEMENT_PLAN.md` §6–§8 执行（属接收端配置变更，后续按授权接入）。

## 4. 未做事项与边界（诚实声明）

- 未接入邮箱、未接入定时任务、未发送任何邮件。
- 未生成/交换正式生产密钥；未连接云端签名服务；未购买任何服务。
- 未修改 main、未合并 PR #7、未部署 v2.4、未启动 D4、未执行真实业务。
- L1 的 DKIM/SPF/DMARC 实际校验能力未验证（见问题 3）；接收端目前只实现白名单钩子。
- 以上为隔离环境参考实现与测试，不等同于生产部署；生产接入须另行授权。

## 5. 交付文件

- `antiforgery-impl/ed25519_verify.py` —— 纯 Python Ed25519 验证器（RFC 8032，Test 1 校准）
- `antiforgery-impl/verify_vectors.py` —— 测试向量独立验证脚本（16 项）
- `antiforgery-impl/review_auth_ed25519.py` —— Ed25519 接收端（四层防御 + sqlite 持久化）
- `antiforgery-impl/test_review_auth_ed25519.py` —— 17 项接收端测试
