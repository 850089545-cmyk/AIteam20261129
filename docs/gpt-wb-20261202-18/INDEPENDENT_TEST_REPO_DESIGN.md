# 独立测试仓库完整书面设计（S8；GPT-WB-20261202-19 按 P-C1–P-C5 订正）

- 状态：**书面设计，未创建仓库、未部署、未购买服务**。
- 基准：`e006e1523f5589a8a393435259b96e9ffc099a93`（PR #7 head，main 未动）。
- 目的：把 SQLite V1 验证宿主与生产仓库解耦，提供可复核、可追溯、零真实数据泄露的独立运行环境。
- 前置（P-C5）：**建库与执行是两个独立动作，须分别获得 GPT 明示授权**；Muse 独立复审通过为前提。
- 修订记录：初版 GPT-WB-20261202-18（blob `4b318900eb11`）；本版按 Muse 18-A 报告 §5.3 P-C1–P-C5 与 §9 R-D1 订正。

---

## 1. 仓库与代码进入方式（Code Ingress）

### 1.1 仓库定位

| 项 | 设计 |
|---|---|
| 仓库名 | `sqlite-v1-validation`（独立、空仓库起步） |
| 可见性 | **公开**（证据可复核），但上传物仅有合成数据；见 §5 防泄露规则 |
| 默认分支 | `main`，仅含 workflow + 验证脚本 + SHA 锁定副本 + README |
| 触发器 | **仅 `workflow_dispatch`**，无 push / schedule / issue 触发器 |
| 权限 | 默认顶层 `permissions: contents: read`；跨运行检索 job 额外仅需 `actions: read`（见 §3.2）；不使用 `GITHUB_TOKEN` 写操作 |
| 生命周期 | 验证完成后由 GPT 裁决归档或删除；不承载任何生产状态 |

### 1.2 代码进入方式（R-D1 订正：六个文件）

1. **一次性导入**：从生产仓库 `automation/sqlite_v1_staging/` 复制**六个文件**（workflow、注入脚本、E1/E2 标注文档、`frozen_ref/` 三件：模块、依赖、SHA 清单）进入新仓库 `main`。复制后逐字节核对 SHA-256（见 §2）。
   - *订正说明：初版误写「四个文件」，Muse 18-A R-D1 指出实为 6 个；本版已订正。*
2. **禁止自动同步**：不配置 CI 从生产仓库拉取更新；每次变更须人工提交 + Muse 复审，避免"生产分支变更自动进入验证宿主"。
3. **不复制生产数据**：生产仓库的 `state/`、`results/`、`review.json`、`CONFIG.md`、`.deploy/` 等**一律不进入**测试仓库。
4. **提交签名与留痕**：每次提交信息标注授权编号（GPT-WB-xxxx / GPT-MUSE-xxxx）与基准 commit；保留完整 git 历史供追溯。

---

## 2. 代码 SHA 锁定与记录（S3 / S8 核心；P-C2 来源订正）

### 2.1 锁定对象与来源标准（P-C2 订正）

| 文件 | 已审核原件路径（同一性标准） | SHA-256 | 字节 |
|---|---|---|---|
| `review_auth_ed25519.py` | `docs/gpt-wb-20261202-07-report` 分支 `docs/gpt-wb-20261202-07/antiforgery-impl/review_auth_ed25519.py`（blob `b37b0f2c1ad7…`，引入提交 `6a2c938a3385…`，2026-12-01T20:01:04Z） | `61655d32621dbceb349746567fd340ec7a77307afd6022e03447bb89b5cb99aa` | 9913 |
| `ed25519_verify.py` | 同分支 `…/ed25519_verify.py`（blob `8562c97e1f65…`，引入提交 `f287b7f28c7e…`，2026-12-01T20:00:28Z） | `638822e892b8999fb917dd510a9add3680458aa24ba3b79a37c579ea2ab15d14` | 2855 |

**P-C2 来源订正（按 GPT-WB-20261202-19 对 Muse §3 的裁决）**：
- **同一性标准 = 07-report 分支已审核原件**：该原件在复审轮已被 Muse 独立取回、记录 blob 并跑通接收端测试（17/17）与测试向量（16/16）。frozen_ref 副本与其**逐字节一致**（协调员本人复核）。
- **证据效力上限（如实记录）**：原始本地出处 `wb-work/antiforgery-impl/` **未获独立核实**；"副本与已审核原件逐字节一致"是本设计全部来源证据的边界，不超出此边界表述。传递链与两个本地工作区时间戳差异的完整说明见 `docs/gpt-wb-20261202-19/S3_EVIDENCE_CORRECTION.md`。
- 初版设计 §2.1 所称"生产仓库暂存目录的副本经 `cp`+`sha256sum`+`cmp` 三重校验为逐字节一致"仅指**副本自洽校验**，**不得**再作为"与原始模块一致"的已核实结论引用（Muse P-C2 明令）。

### 2.2 锁定机制

1. **静态清单**：`FROZEN_MODULE_SHA256.json` 记录已审核原件路径与 blob、SHA-256、字节数、真实表结构（`nonces`/`idem` 列名）、PRAGMA（`journal_mode=WAL`、`synchronous=FULL`）、证据边界声明。
2. **运行期复核**：`sqlite_v1_inject.py` 在每次运行时重算两个文件的 SHA-256，写入 `evidence.json` 的 `frozen_module.sha256_locked_match`；**不匹配则该次验证失败**。
3. **导入源固定**：脚本 `sys.path.insert(0, frozen_ref)` 后 `from review_auth_ed25519 import PersistentStore`，禁止从其他路径导入同名模块。
4. **漂移处置**：若真实冻结模块更新，须由 GPT 授权 + Muse 复审后，以新提交更新清单与副本，并重新记录"原 SHA → 新 SHA"的迁移链；**不得静默覆盖**。

---

## 3. 跨运行快照恢复机制（S1 / S7 / L-9；P-C1 订正）

### 3.1 单一快照机制

- 机制：**`VACUUM INTO`**（脚本内、单条语句、从真实连接导出）。
- 禁止：workflow 侧 `sqlite3 <path> ".backup" ...` 对第二个 DB 路径操作（S1 静默空库覆写根因）。
- 产物：`build/v1/snapshot.db`，由 Job A 独占产出；Job B 不重建、不修改原快照。

### 3.2 跨运行检索（P-C1：明确指定源 run-id 方案）

**订正**：初版 §3.2 仅设计了同 run 内 Job A→Job B 的跨 runner 传递，**不构成跨运行验证**（`download-artifact@v4` 无 run-id/token 时只能读当前 run）。且初版"artifact 名带 run 序号"与 workflow 固定名不一致，本版一并纠正：artifact 名固定为 `sqlite-v1-synthetic-artifacts`，**跨运行寻址依靠 run-id（artifact 按 run 隔离），不靠改名**。

**跨运行检索 job（独立于常规 Job B，仅在需要跨运行验证时运行）：**

| 环节 | 设计 |
|---|---|
| 输入 | `workflow_dispatch` 显式输入 `source_run_id`（明确指定的源运行编号，禁用"最新成功 run"自动推断为唯一依据） |
| 权限 | 该 job 声明 `permissions: actions: read`（**最小权限**，仅读运行与 artifact 元数据/下载）+ `contents: read`；用内置 `GITHUB_TOKEN`（运行时自动生成、作用域限于本仓库、运行结束即失效，不落盘不入库） |
| API | `GET /repos/{owner}/{repo}/actions/runs/{source_run_id}/artifacts` 列举源 run 的 artifacts；按官方下载 API 取内容 |
| 源运行校验 | 下载前断言源 run：`status=completed`、`conclusion=success`、`head_sha` 等于**指定/预期的代码提交 SHA**、`head_branch` 符合预期；任一不符即失败 |
| artifact 身份校验 | 断言 artifact：`name == sqlite-v1-synthetic-artifacts`、`expired == false`、`size_in_bytes` 与 `archive_download_url` 记录在案 |
| 内容完整性 | 下载后 `sha256sum -c SHA256SUMS`（**完整 SHA-256 校验**，与源 run 的 Step Summary 中记录的快照 SHA-256 比对一致） |
| 失败行为 | 任何校验不通过 → 该 job 显式 FAIL + 非零退出，**不回退到当前 run 的跨 job 传递冒充跨运行结果** |

**同 run 的 Job A→Job B 传递保留**：作为常规验证流程（本 run 内跨 runner），但其证据标注为 **同 run 跨 runner**，不与跨运行检索混用、不冒充跨运行验证。

### 3.3 快照保留与长期证据落点（P-C1）

| 层级 | 内容 | 保留 |
|---|---|---|
| 临时快照 artifact | `snapshot.db` + `SHA256SUMS`（仅合成数据） | **7 天**（`retention-days: 7`，过期自动删除） |
| 长期验收证据 | **脱敏报告**（Markdown/Step Summary：用例结论、计数、校验值）+ **完整哈希归档**（快照 SHA-256、SHA256SUMS、evidence.json 全文） | 建议保留至**项目结束后至少 90 天**（落点：验证仓库的长期分支或经 GPT 裁决的归档位置；由 GPT 裁决具体落点与责任人） |
| 原始 DB | **不长期公开**：7 天后原始 `snapshot.db` 不再可得，也不以任何长期公开渠道重新分发原始数据库文件；复核需求在 7 天窗口内完成，或依赖哈希归档 + 可重现重建（同输入 → 同逻辑，行内容可独立重建，仅时间戳不同） | — |

### 3.4 反例保证（S2）

`--negative-controls` 在 Job B 构造五类坏快照（空库 / 损坏 / 错数据 / 截断 / 旧表结构）并断言 `verify_snapshot` 全部失败；本地实测 5/5 FAIL + 1 valid-control PASS。这证明跨运行恢复检查**不是恒真**。

---

## 4. 权限与费用控制

### 4.1 权限

- 默认顶层 `permissions: contents: read`；无 `actions: write`、`checks: write`、`issues: write`。
- **唯一例外（P-C1）**：跨运行检索 job 追加 `actions: read`（只读运行元数据与 artifact 下载），为完成跨运行校验的最小必需权限；无任何写权限。
- 不使用 `secrets.*`；不配置任何生产凭据、Token、私钥。跨运行检索使用运行时 `GITHUB_TOKEN`（自动生成、自动失效，非存储凭据）。
- `workflow_dispatch` 仅手动；无 `schedule`（不复用生产 D1 cron 通道）。
- 测试仓库与生产仓库无 CI 互信、无 PAT 互通。

### 4.2 费用控制

| 项 | 控制 |
|---|---|
| 运行器 | `ubuntu-latest` 公共仓库免费额度；单 job `timeout-minutes: 10` |
| 作业数 | 常规 2 个 job（A 注入、B 验证）+ 按需 1 个跨运行检索 job，无矩阵、无并发 fan-out |
| 制品 | 仅 1 个 artifact，`retention-days: 7`，白名单 2 个文件 |
| 外部服务 | **零**：不创建云主机、数据库、对象存储、KMS、Worker；不购买服务 |
| 网络 | 脚本本身零网络调用；仅 actions 标准下载依赖与 GitHub API 只读调用 |
| 超支停止 | 若 GPT 后续授权涉及付费资源，须单独评估并书面批准；本设计不含任何付费项 |

---

## 5. 数据隔离与防泄露书面规则（L-10；P-C3 补强）

### 5.1 数据分类

| 类别 | 允许进入测试仓库 | 说明 |
|---|---|---|
| 合成 nonce / idem 键 | ✅ | 由测试密钥派生，非真实业务标识 |
| 测试密钥 | ✅（**P-C3：运行时临时生成，见 §5.3**） | 明确非生产密钥 |
| 生产私钥 / 生产公钥 / 生产 kid | ❌ | 一律禁止 |
| `review.json` / `tasks/` / `results/` / `state/` 真实内容 | ❌ | 仅可用合成条目模拟 |
| `.deploy/` 部署证据 / 备份 | ❌ | 不得迁移 |
| 真实邮件正文 / 收件人 / 业务数据 | ❌ | 不得进入 |

### 5.2 公开仓库防泄露规则（书面）

1. **白名单上传**：artifact 仅 `snapshot.db` + `SHA256SUMS`；JSON 证据与 Markdown 只进 Step Summary / 日志，不上传。
2. **上传前扫描**：Job A 在上传前打印快照内 nonce 样本与计数；样本须全部匹配合成 nonce 格式（可由 `--expected-nonce-count` 与集合断言保证）。
3. **无真实数据入口**：workflow 无 secrets、无外部 API、无邮件/文档读取步骤；物理上无法取得真实数据。
4. **密钥边界**：`review_auth_ed25519.py` 的 keyring 由调用方传入；本验证**不构造任何真实 keyring**，仅用 `PersistentStore`（不涉及签名验证）。
5. **泄露应急**：若误上传疑似真实数据，立即删除 artifact（7 天内）、撤销该 run、上报 GPT/Muse，并在证据链留痕；不得自行宣布无影响。
6. **访问审计**：公开仓库的 clone/download 由 GitHub 审计；本设计不假设私密性，因此以"上传物本身不含敏感数据"为第一道防线。

### 5.3 测试密钥管理（P-C3：运行时临时生成优先）

- **首选方式（本设计采用）**：Job A 运行时在 runner 内存中临时生成测试密钥（例如 `python -c "import secrets; print(secrets.token_hex(32))"` 写入 runner 内临时文件/env，**永不提交入库、永不出现在任何文件内容中**），Job 内传递仅经 runner 本地环境；运行结束随 runner 销毁。生产脚本入库时不含任何密钥值（以占位符 + 注入说明代替）。
  - *订正说明：初版把测试密钥明文硬编码入库，无安全论证（Muse P-C3 指出）；本版改为运行时生成。历史批次入库的明文合成测试密钥（`sqlite-v1-synthetic-test-secret-…`）仅曾用于本地验证，仍属可公开的合成材料，但后续入库版本不再沿用该方式。*
- **提交前扫描**：每次推送前执行本地敏感信息扫描（关键字：`secret`/`token`/`BEGIN .*PRIVATE KEY`/`AKIA` 等 + 实际密钥值），并记录扫描结果于提交说明；Muse 复审时复核。
- **平台防护**：建库后立即启用 GitHub **secret scanning** 与 **push protection**（公开仓库默认可用）；push protection 阻断含疑似密钥的推送，为第二道防线。
- **日志与 Step Summary 排除规则**：任何密钥派生材料（密钥值本身、密钥派生中间值）与**完整 DB 转储**禁止进入日志与 Step Summary；`evidence.json` 打印前检查——只允许含合成 nonce（其派生输入为运行时密钥，日志不打印该密钥）、计数、SHA-256、布尔值与时间戳；workflow 中以固定白名单字段拼接 Step Summary，不整段 cat 含运行时密钥相关上下文的原始 JSON（脚本已确保 evidence.json 本身不含密钥值）。
- **真实凭据**：任何真实凭据**禁止**进入本仓库（代码、artifact、日志、Step Summary 均不得）。

---

## 6. 证据追溯（End-to-end Traceability；P-C4 订正：字段与实现一致）

### 6.1 已实现的证据字段（与 `sqlite_v1_inject.py` 实际写入一致）

| 追溯维度 | 实现字段（evidence.json） | 实现位置 |
|---|---|---|
| 授权 | `authorization` | 注入 / 验证 / 反向控制三处 evidence 顶层 |
| **运行事实（P-C4）** | `run.run_id`、`run.run_event`、`run.commit_sha`、`run.repository`（GitHub Actions 环境 `GITHUB_RUN_ID`/`GITHUB_EVENT_NAME`/`GITHUB_SHA`/`GITHUB_REPOSITORY`；本地运行显式标注 `local-*`） | `run_metadata()`，三处 evidence 均写入 |
| **版本事实（P-C4）** | `run.python_version`、`run.sqlite_version`、`run.platform` | 同上（实测值，非硬编码） |
| 基准交叉核对 | `run.expected_base_commit`（常量，仅作交叉核对；**更新责任**：每次授权批次开工前由执行方对照远端 HEAD 更新并写入交付报告，Muse 复审核对） | 同上 |
| 代码 | `frozen_module.sha256` + `sha256_locked_match` + `table_columns` + `pragmas` | 注入 evidence |
| **快照哈希（P-C4）** | `snapshot.sha256` + `bytes`（注入侧）；`artifact_snapshot.sha256` + `bytes`（验证侧，对被验 artifact 实算） | 注入 / 验证 evidence |
| 机制 | `snapshot_mechanism.selected = VACUUM INTO` + rationale | 注入 evidence |
| 用例 | 每条 Case 含 `case` / `evidence_grade` / `passed` / `detail` + 附加字段 | 全部用例 |
| 观测 | E7 告警 `observed_forgotten_count` / `observed_forgotten_sample` / `snapshot_sha256` | E7 |
| 反例 | `negative_controls.json` 五类坏快照 FAIL + valid-control PASS | 反向控制 |

- *订正说明（Muse 18-A §5.2 (f) / R-D3）：初版 §6 声称 evidence.json 已含 run_id 与版本字段，实际脚本未写——本版改为上表口径（脚本第三批已实现这些字段），设计与实现一致后方可称证据可追溯。*

### 6.2 追溯链

授权编号 → 基准 commit → 冻结模块 SHA（已审核原件标准）→ 注入脚本 → 快照 SHA → 用例证据 → 反例证据 → artifact → run_id + 运行事实。任一环节缺失视为证据不足，不模拟成功。

---

## 7. 不越界声明与授权前提（P-C5 订正）

本设计为**书面方案**，当前轮：
- ❌ 不创建独立测试仓库
- ❌ 不启动云端 SQLite 验证 / 不注册 workflow / 不触发任何 run
- ❌ 不修改真实冻结模块、不改 main、不合并 PR #7
- ❌ 不启动 D4、不接 Gmail、不购买服务
- ✅ 仅提交本设计文档，等待 Muse 独立审核与 GPT 裁决

**P-C5（订正后明确）**：
1. **建库**（创建 `sqlite-v1-validation` 仓库并推送初始内容）须获得 GPT **单独、明示**的授权；
2. **执行**（注册并触发任何 workflow run）须获得 GPT **另一次单独、明示**的授权——建库授权不隐含执行授权；
3. 两者均以 Muse 对 P-C1–P-C5 补齐内容的独立复审通过为前提。
