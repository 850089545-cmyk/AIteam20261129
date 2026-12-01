# 防伪造安全边界确认报告（GPT-WB-20261202-08 §3）

- 任务编号：GPT-WB-20261202-08 §3
- 执行方：WorkBuddy
- 时间：2026-12-02 04:20–04:28 CST
- 依据：已归档于 `docs/gpt-wb-20261202-07/antiforgery-impl/` 的接收端实现与 17 项测试；本次不重新设计协议、不生成正式密钥
- 环境：Python 3.13.14（Windows）、sqlite3 标准库

## 1. SQLite 持久化方案确认

### 1.1 跨进程并发 —— 已实测通过

- 实现机制：`review_auth_ed25519.py::PersistentStore` 使用
  `PRAGMA journal_mode=WAL` + `PRAGMA synchronous=FULL` +
  `nonce TEXT PRIMARY KEY` / `k TEXT PRIMARY KEY` 唯一约束 +
  `BEGIN IMMEDIATE` 事务。依赖数据库引擎的原子性保证"恰好一次"，而非应用层锁。
- 本次新增实测（`mp_concurrency_check.py`）：**8 个独立 OS 进程**（spawn 上下文）争用同一 nonce 注册，结果
  `[True, False, False, False, False, False, False, False]` —— 恰好 1 个成功，其余被唯一约束拒绝；落盘 1 条，新连接可读。
  结论：**跨进程并发安全确认**。
- 补充：先前 17 项测试已覆盖 8 线程并发恰好一次、并发写 + 持续读快照一致、重启后再验证拒重放。

### 1.2 异常恢复 —— 已实测通过

- WAL + synchronous=FULL 保证事务崩溃安全；无部分写入可能。
- 17 项测试中 `test_atomic_state_survives_abnormal_interruption`：6 线程写 + 读线程持续快照，全程无损坏；
  `test_persistence_across_restart`：模拟进程重启后新 store 仍拒重放。
- 结论：**异常中断/重启后的记录持久化确认**。

### 1.3 云端存储持久性 —— 需部署环境确认（诚实边界）

- SQLite 文件本身是持久化文件，不依赖进程内存；只要部署在带持久卷的云端文件系统（非无状态临时盘），即可跨实例重启保留。
- 但**云端持久卷的具体挂载/备份/多实例共享策略未在本次验证**——本阶段无云端部署（裁决禁止部署、禁止购买服务），不能据本地实测断言"云端持久性已验证"。
- 结论：机制上支持持久化；**云端存储持久性待实际部署环境验证**，不由本阶段背书。这是明确未验证项。

## 2. HMAC 定位 —— 隔离测试备用，无自动降级（确认）

- 算法由 keyring 中 `kid` 对应的 `alg` 字段**显式指定**（`review_auth_ed25519.py` L184–191）：
  `if alg == "ed25519": ... elif alg == "hmac": ... else: return False, "unknown alg"`。
- **不存在"Ed25519 验证失败后自动回退 HMAC"的逻辑**——签名无效直接 `return False, "L2 signature invalid"`，不触发任何备用路径。
- HMAC 分支仅用于：① 独立验证交接包 V1 测试向量；② `TestHmacFallback::test_hmac_vector_accepted_by_receiver` 一项隔离测试。
- 结论：符合"HMAC 仅保留为隔离测试备用、不允许生产环境自动降级"。

## 3. Ed25519 生产首选（确认）

- 实现默认/优先路径为 Ed25519（`ed25519` 分支先于 `hmac`），交接包 V2 向量经纯 Python + OpenSSL 3.5.7 双路验证通过。
- 生产密钥由调用方经 keyring 注入；隔离实现内无硬编码密钥、未生成任何正式生产密钥。
- 结论：Ed25519 继续作为正式生产首选，符合要求。

## 4. 不生成正式密钥（确认）

- 本次所有测试密钥均为内存临时生成（`secrets.token_bytes(32)`），不落盘、不打印、不入日志。
- 未生成、未交换、未配置任何正式生产密钥；未连接云端签名服务（北北调研中，本阶段不介入）。

## 5. 结论汇总

| 确认项 | 结论 |
|---|---|
| SQLite 跨进程并发 | 已实测通过（8 进程恰好一次） |
| SQLite 异常恢复 | 已实测通过（WAL + 崩溃安全 + 重启拒重放） |
| SQLite 云端存储持久性 | 机制支持，待部署环境实测（本阶段未验证，诚实标注） |
| HMAC 仅隔离测试备用、无自动降级 | 确认（显式 alg 选择，无 fallback 逻辑） |
| Ed25519 生产首选 | 确认 |
| 不生成正式密钥 | 确认 |

## 6. 边界声明

- 未修改协议、未重新设计字段、未生成生产密钥。
- 未部署、未接入邮箱、未接入定时任务、未执行真实业务、未购买服务。
- 云端持久性一项为明确未验证项，交由部署阶段（另行授权）实测。
