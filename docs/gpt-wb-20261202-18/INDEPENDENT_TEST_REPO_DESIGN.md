# 独立测试仓库完整书面设计（GPT-WB-20261202-18 / S8）

- 状态：**书面设计，未创建仓库、未部署、未购买服务**（本轮授权明令禁止创建独立测试仓库/启动云端 SQLite）。
- 基准：`8dba29d882b807ecf7af265c5243c21ed404c326`（PR #7 head，main 未动）。
- 目的：把 SQLite V1 验证宿主与生产仓库解耦，提供可复核、可追溯、零真实数据泄露的独立运行环境。
- 前置：须 GPT 明示授权后才可创建/激活；Muse 独立复审通过为前提。

---

## 1. 仓库与代码进入方式（Code Ingress）

### 1.1 仓库定位

| 项 | 设计 |
|---|---|
| 仓库名 | `sqlite-v1-validation`（独立、空仓库起步） |
| 可见性 | **公开**（证据可复核），但上传物仅有合成数据；见 §5 防泄露规则 |
| 默认分支 | `main`，仅含 workflow + 验证脚本 + SHA 锁定副本 + README |
| 触发器 | **仅 `workflow_dispatch`**，无 push / schedule / issue 触发器 |
| 权限 | 顶层 `permissions: contents: read`；两个 job 均不提权；不使用 `GITHUB_TOKEN` 写操作 |
| 生命周期 | 验证完成后由 GPT 裁决归档或删除；不承载任何生产状态 |

### 1.2 代码进入方式

1. **一次性导入**：从生产仓库 `automation/sqlite_v1_staging/` 复制四个文件（workflow、注入脚本、E1/E2 标注、`frozen_ref/` 三件）进入新仓库 `main`。复制后逐字节核对 SHA-256（见 §2）。
2. **禁止自动同步**：不配置 CI 从生产仓库拉取更新；每次变更须人工提交 + Muse 复审，避免"生产分支变更自动进入验证宿主"。
3. **不复制生产数据**：生产仓库的 `state/`、`results/`、`review.json`、`CONFIG.md`、`.deploy/` 等**一律不进入**测试仓库。
4. **提交签名与留痕**：每次提交信息标注授权编号（GPT-WB-xxxx / GPT-MUSE-xxxx）与基准 commit；保留完整 git 历史供追溯。

---

## 2. 代码 SHA 锁定与记录（S3 / S8 核心）

### 2.1 锁定对象

| 文件 | 原始路径 | SHA-256 | 字节 |
|---|---|---|---|
| `review_auth_ed25519.py` | `wb-work/antiforgery-impl/review_auth_ed25519.py` | `61655d32621dbceb349746567fd340ec7a77307afd6022e03447bb89b5cb99aa` | 9913 |
| `ed25519_verify.py` | `wb-work/antiforgery-impl/ed25519_verify.py` | `638822e892b8999fb917dd510a9add3680458aa24ba3b79a37c579ea2ab15d14` | 2855 |

锁定清单见 `frozen_ref/FROZEN_MODULE_SHA256.json`；生产仓库暂存目录的副本经 `cp` + `sha256sum` + `cmp` 三重校验为逐字节一致。

### 2.2 锁定机制

1. **静态清单**：`FROZEN_MODULE_SHA256.json` 记录原始路径、SHA、字节数、真实表结构（`nonces`/`idem` 列名）、PRAGMA（`journal_mode=WAL`、`synchronous=FULL`）、边界声明。
2. **运行期复核**：`sqlite_v1_inject.py` 在每次运行时重算两个文件的 SHA-256，写入 `evidence.json` 的 `frozen_module.sha256_locked_match`；**不匹配则该次验证失败**。
3. **导入源固定**：脚本 `sys.path.insert(0, frozen_ref)` 后 `from review_auth_ed25519 import PersistentStore`，禁止从其他路径导入同名模块。
4. **漂移处置**：若真实冻结模块更新，须由 GPT 授权 + Muse 复审后，以新提交更新清单与副本，并重新记录"原 SHA → 新 SHA"的迁移链；**不得静默覆盖**。

---

## 3. 跨运行快照恢复机制（S1 / S7 / L-9）

### 3.1 单一快照机制

- 机制：**`VACUUM INTO`**（脚本内、单条语句、从真实连接导出）。
- 禁止：workflow 侧 `sqlite3 <path> ".backup" ...` 对第二个 DB 路径操作（S1 静默空库覆写根因）。
- 产物：`build/v1/snapshot.db`，由 Job A 独占产出；Job B 不重建、不修改原快照。

### 3.2 跨运行持久化与检索（L-9 证据机制）

问题：GitHub Actions runner 文件系统临时，每次作业重置，不能作为持久存储。

设计：

| 环节 | 机制 |
|---|---|
| 产出 | Job A 生成 `snapshot.db` + `SHA256SUMS`，经 `actions/upload-artifact@v4` 上传（**7 天保留**） |
| 检索 | Job B（**全新 runner**）经 `actions/download-artifact@v4` 按名称下载到 `build/v1`；不依赖 runner 本地残留 |
| 完整性 | `sha256sum -c SHA256SUMS` 在 Job B 下载后首先执行，不一致即失败 |
| 门禁 | Job A 上传前 S1 门禁：非空 + `PRAGMA integrity_check=ok` + 真实表结构 + **精确 5 行 nonce** |
| 语义 | `snapshot.db` 是**一次性合成证据快照**，不是生产 nonce 库；其"持久性"仅指跨 runner 可检索、可验证，不代表生产宿主持久性 |
| 追溯 | 每次运行记录 run_id、commit SHA、Python/SQLite/平台版本、产物 SHA-256 于 `evidence.json`；artifact 名带 run 序号 |

**诚实边界**：artifact 7 天后过期；跨运行恢复能力限于该窗口。长期证据须把 `evidence.json`（日志/Step Summary）与关键 SHA 落到可长期保存的位置（由 GPT 裁决），**不依赖 artifact 永久留存**。

### 3.3 反例保证（S2）

`--negative-controls` 在 Job B 构造四类坏快照（空库 / 损坏 / 错数据 / 截断）并断言 `verify_snapshot` 全部失败；本地实测 4/4 FAIL + 1 valid-control PASS。这证明跨运行恢复检查**不是恒真**。

---

## 4. 权限与费用控制

### 4.1 权限

- 顶层 `permissions: contents: read`；无 `actions: write`、`checks: write`、`issues: write`。
- 不使用 `secrets.*`；不配置任何生产凭据、Token、私钥。
- `workflow_dispatch` 仅手动；无 `schedule`（不复用生产 D1 cron 通道）。
- 测试仓库与生产仓库无 CI 互信、无 PAT 互通。

### 4.2 费用控制

| 项 | 控制 |
|---|---|
| 运行器 | `ubuntu-latest` 公共仓库免费额度；单 job `timeout-minutes: 10` |
| 作业数 | 2 个 job（A 注入、B 验证），无矩阵、无并发 fan-out |
| 制品 | 仅 1 个 artifact，`retention-days: 7`，白名单 2 个文件 |
| 外部服务 | **零**：不创建云主机、数据库、对象存储、KMS、Worker；不购买服务 |
| 网络 | 脚本本身零网络调用；仅 actions 标准下载依赖 |
| 超支停止 | 若 GPT 后续授权涉及付费资源，须单独评估并书面批准；本设计不含任何付费项 |

---

## 5. 数据隔离与防泄露书面规则（L-10）

### 5.1 数据分类

| 类别 | 允许进入测试仓库 | 说明 |
|---|---|---|
| 合成 nonce / idem 键 | ✅ | 由 `TEST_SECRET` 派生，非真实业务标识 |
| 测试密钥 `TEST_SECRET` | ✅ | 硬编码为 `sqlite-v1-synthetic-test-secret-NOT-A-PRODUCTION-KEY`，**明确非生产密钥** |
| 生产私钥 / 生产公钥 / 生产 kid | ❌ | 一律禁止 |
| `review.json` / `tasks/` / `results/` / `state/` 真实内容 | ❌ | 仅可用合成条目模拟 |
| `.deploy/` 部署证据 / 备份 | ❌ | 不得迁移 |
| 真实邮件正文 / 收件人 / 业务数据 | ❌ | 不得进入 |

### 5.2 公开仓库防泄露规则（书面）

1. **白名单上传**：artifact 仅 `snapshot.db` + `SHA256SUMS`；JSON 证据与 Markdown 只进 Step Summary / 日志，不上传。
2. **上传前扫描**：Job A 在上传前打印快照内 nonce 样本与计数；样本须全部匹配 `synth_nonce(i)` 格式（可由 `--expected-nonce-count` 与集合断言保证）。
3. **无真实数据入口**：workflow 无 secrets、无外部 API、无邮件/文档读取步骤；物理上无法取得真实数据。
4. **密钥边界**：`review_auth_ed25519.py` 的 keyring 由调用方传入；本验证**不构造任何真实 keyring**，仅用 `PersistentStore`（不涉及签名验证）。
5. **泄露应急**：若误上传疑似真实数据，立即删除 artifact（7 天内）、撤销该 run、上报 GPT/Muse，并在证据链留痕；不得自行宣布无影响。
6. **访问审计**：公开仓库的 clone/download 由 GitHub 审计；本设计不假设私密性，因此以"上传物本身不含敏感数据"为第一道防线。

---

## 6. 证据追溯（End-to-end Traceability）

| 追溯维度 | 落地 |
|---|---|
| 授权 | 每份证据 JSON 顶层记录 `authorization: GPT-WB-20261202-18`、`base_commit` |
| 代码 | `frozen_module.sha256` + `sha256_locked_match` + `table_columns` + `pragmas` |
| 机制 | `snapshot_mechanism.selected = VACUUM INTO` + rationale |
| 用例 | 每条 Case 含 `case` / `evidence_grade` / `passed` / `detail` + 附加字段（窗口、marker、alert 等） |
| 观测 | E7 告警含 `observed_forgotten_count` / `observed_forgotten_sample` / `snapshot_sha256` |
| 反例 | `negctl/negative_controls.json` 记录四类坏快照的 FAIL 证据 + valid-control PASS |
| 运行 | run_id、commit SHA、Python/SQLite/平台版本、生成时间 `generated_at` |
| 产物 | `SHA256SUMS` + Job B `sha256sum -c` 结果 |
| 复核 | Muse 可下载 artifact（7 天内）重跑 `--verify-against` 与 `--negative-controls` |

**追溯链**：授权编号 → 基准 commit → 冻结模块 SHA → 注入脚本 → 快照 SHA → 用例证据 → 反例证据 → artifact → run_id。任一环节缺失视为证据不足，不模拟成功。

---

## 7. 不越界声明

本设计为**书面方案**，本轮：
- ❌ 不创建独立测试仓库
- ❌ 不启动云端 SQLite 验证 / 不注册 workflow / 不触发任何 run
- ❌ 不修改真实冻结模块、不改 main、不合并 PR #7
- ❌ 不启动 D4、不接 Gmail、不购买服务
- ✅ 仅提交本设计文档，等待 Muse 独立审核与 GPT 裁决
