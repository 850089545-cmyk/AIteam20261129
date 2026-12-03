# 交付报告：SQLite V1 第三批定向整改（GPT-WB-20261202-19）

- 授权：**GPT-WB-20261202-19**（第三批定向整改授权，2026-12-02）
- 审核依据：Muse 最终验收报告 `AUDIT_18A_BATCH2_ACCEPTANCE.md`，commit **`0bad4e4dc6922706db2d9cb4edc49fb765a39666`**（11 项裁决）
- 整改基准：**`e006e1523f5589a8a393435259b96e9ffc099a93`**（PR #7 head）
- 实施前核验：经 GitHub 连接器 `list_commits` 核验远端 `automation/v24-review-integration` HEAD **仍为 e006e152**，与授权基准一致后才开工
- 分支：`automation/v24-review-integration`（PR #7 **未合并**；main **未动**）
- 原则：仅整改剩余问题；F6 已验收关闭未触碰；已验证满足项（S1/S2/S4/S6/S7、E1–E7 判据）未重做

---

## 1. 整改内容总览（详见 `THIRD_BATCH_REMEDIATION_MATRIX.md`）

| 项 | 核心整改 |
|---|---|
| **S3 证据订正（R-S3）** | 接受 07-report 分支已审核原件为同一性标准；新增专项文档补齐历史提交（`6a2c938a…`/`f287b7f2…`）与完整 SHA；说明两个本地工作区时间戳差异（四点书面说明）；第二批交付报告追加附录 A 将 S3 ✅ 降级为「与已审核原件逐字节一致；原始本地出处未获独立核实」；SHA 清单新增 `identity_standard` 块；未重复上传原件 |
| **E8 阻断项（R-E8a/R-E8b）** | E8 拆为三子用例：E8a 只读路径（保留）；E8b ENOSPC 隔离模拟（`max_page_count` 封顶隔离测试库 → **真实 SQLite `SQLITE_FULL`**，宿主磁盘从不填满，~20 KB 隔离文件；无错误接受、无部分提交、解除后可继续写入）；E8c 测试调用层显式 rejected 映射（代码级契约：任何非 True 结果→结构化 rejected，4 场景实测）并**明确标注测试专有、非生产调用层** |
| **P-C1–P-C5** | 设计文档重写：P-C1 指定源 run-id 跨运行检索方案（最小 `actions: read`、源运行/代码版本/artifact 身份/完整 SHA-256 四重校验、不冒充跨运行）+ 7 天临时快照 / ≥90 天脱敏哈希归档 / 原始 DB 不长期公开；P-C2 来源与证据效力上限订正；P-C3 测试密钥运行时临时生成【订正指引（R-C3，GPT-WB-20261202-20）：本批 P-C3 仅完成书面规则，脚本当时仍含明文固定密钥，声称与实现矛盾；第四批已实际改码实现运行时生成，详见 `docs/gpt-wb-20261202-20/`】 + 提交前扫描 + secret scanning/push protection + 日志与 Step Summary 排除规则；P-C4 字段已实际实现（见下）；P-C5 建库与执行分别独立 GPT 授权 |
| **M1 失败报告** | `safe_scalar` 守卫 + V2/V3 异常捕获 → 旧表结构/损坏库等异常一律转为显式 FAIL 证据 + `evidence.json` 恒写出 + 非零退出；反向控制新增第 5 类坏快照 old-schema-db 实测 3/3 FAIL |
| **R-D1–R-D3、M2、M6** | 设计 §1.2「四个文件」→六个文件；yml 文件头两路径互斥关系明确；`snapshot_policy_note` 幽灵字段声明订正（指明实际记录位置，不注入未验证元数据）；M3 提交归属订正（第二批报告附录 A）；M6 死代码 `joined_child` 删除 |

## 2. P-C4 落地证据（设计与实现一致）

`sqlite_v1_inject.py` 新增 `run_metadata()`，三处 evidence（注入/验证/反向控制）均实际写入：
- `run.run_id`（GitHub Actions `GITHUB_RUN_ID`；本地运行显式 `local-*` 标注）
- `run.run_event`（`GITHUB_EVENT_NAME` / `manual-local`）、`run.commit_sha`（`GITHUB_SHA` / `local-uncommitted`）、`run.repository`
- `run.python_version`、`run.sqlite_version`、`run.platform`（实测值，非硬编码）
- `run.expected_base_commit`：常量改为交叉核对用途，更新责任写入设计 §6.1（每批次开工前对照远端 HEAD 更新并经 Muse 复核）
- 快照哈希：注入侧 `snapshot.sha256+bytes`；验证侧 `artifact_snapshot.sha256+bytes`（对被验 artifact 实算）

## 3. 本地合成验证（全部本地执行，未触云）

| 套件 | 结果 | 退出码 |
|---|---|---|
| full 档（E1/E2 + E3–E7 + E8a/E8b/E8c + REBUILD = 11 用例） | **11/11 PASS** | 0 |
| core 档（9 用例） | **9/9 PASS** | 0 |
| Job B（V1–V3） | **3/3 PASS** | 0 |
| 反向控制（5 坏快照必败 + 1 有效对照，含新增 old-schema-db） | **6/6 PASS** | 0 |

关键实测：E8b 填充与探测写入均停止于 `OperationalError: database or disk is full`（真实 SQLITE_FULL），探测未接受、种子行完好、integrity ok、解除后可写；E8c 四场景映射全部匹配；M1 旧表结构 → 3/3 显式 FAIL + 完整报告 + exit 1。
证据文件：`LOCAL_FULL_EVIDENCE.json`（9,452 B）/ `LOCAL_JOBB_EVIDENCE.json`（1,614 B）/ `LOCAL_NEGATIVE_CONTROLS.json`（1,626 B）+ `LOCAL_VALIDATION_EVIDENCE.md` 摘要。

## 4. 推送与回读核验

- **推送前 HEAD 核查**：连接器 `list_commits` 核验远端 HEAD == `e006e152`（授权要求）。
- **推送方式**：GitHub 连接器 MCP 端点程序化 `push_files`（**调用形式：`call-tool push_files`**，磁盘直读字节、非人工转写），经连接器既有写审批机制；符合 Muse §6「写明调用形式 + 推送前 head 核对」的要求。
- **提交后逐字节回读**：Contents API 目录回读全部 14 个 blob SHA 与本地 `git hash-object` 比对（结果见推送后更新于本节下方表格——见提交链与回读附录）。

### 附录 B：提交链与 14-blob 回读附录（M-19-1 补齐，GPT-WB-20261202-20）

原报告 §4 承诺的回读表格当时未随报告写入，现补齐（本节仅追加，不改原文）。提交链：第二批 `8dba29d8`（基准）→ `019f7195`（13 文件整改）→ `e006e152`（第二批交付报告提交，即本报告的整改基准）→ **`ccc53691`**（第三批整改，14 文件，2026-12-02T02:49:38Z）。`ccc53691` 的 14 个实改文件回读结果：**14/14 blob 一致**，且已由 Muse 19-A 分项 A 独立取回重算全部 MATCH 交叉印证：

| # | 文件（ccc53691 实改，7 改 + 7 增） | blob（全 40 位） | 回读 |
|---|---|---|---|
| 1 | `automation/sqlite_v1_staging/sqlite_v1_inject.py`（改） | `e2c5b3aef42bd3aeef4c68b9c08a2f95b82455e8` | ✅ |
| 2 | `automation/sqlite_v1_staging/sqlite-v1-validation.yml`（改） | `be20278e04e12130e6e1a076699b7d9c7e0bb01e` | ✅ |
| 3 | `automation/sqlite_v1_staging/README.md`（改） | `271a8d2771e1f885af0abaecb4728d5aa09d67e9` | ✅ |
| 4 | `automation/sqlite_v1_staging/E1E2_SIMULATION_LABELING.md`（改） | `3ed26c06531605a42b47dc3469b84805832c31de` | ✅ |
| 5 | `automation/sqlite_v1_staging/frozen_ref/FROZEN_MODULE_SHA256.json`（改） | `e99abb485b60ba80bbc1745595a3ef9e631f3d22` | ✅ |
| 6 | `docs/gpt-wb-20261202-18/DELIVERY_REPORT_GPT_WB_20261202_18.md`（改，仅追加附录 A） | `373f546626d1d471bab6ad9a2ccc073c47daf220` | ✅ |
| 7 | `docs/gpt-wb-20261202-18/INDEPENDENT_TEST_REPO_DESIGN.md`（改） | `a66747bd7e3e9847bdc3cfa5a1cc67f7855e4de7` | ✅ |
| 8 | `docs/gpt-wb-20261202-19/DELIVERY_REPORT_GPT_WB_20261202_19.md`（增） | `7b36a1ad6184cd3eaa49ec1d5e2a23e1b0e9ade2` | ✅ |
| 9 | `docs/gpt-wb-20261202-19/LOCAL_FULL_EVIDENCE.json`（增） | `7684115af1022a56c387f9ae061fde31b7468285` | ✅ |
| 10 | `docs/gpt-wb-20261202-19/LOCAL_JOBB_EVIDENCE.json`（增） | `03ea1b5cfdcf482d53449c6a62e2b9c7ca7eebac` | ✅ |
| 11 | `docs/gpt-wb-20261202-19/LOCAL_NEGATIVE_CONTROLS.json`（增） | `6bf66c4f7c18ca3e736382853c525730e5c61120` | ✅ |
| 12 | `docs/gpt-wb-20261202-19/LOCAL_VALIDATION_EVIDENCE.md`（增） | `d8062b099566964d31900c7cfe432eefa3557006` | ✅ |
| 13 | `docs/gpt-wb-20261202-19/S3_EVIDENCE_CORRECTION.md`（增） | `882601d284fd8289d70d427ee304ed92bcb588c3` | ✅ |
| 14 | `docs/gpt-wb-20261202-19/THIRD_BATCH_REMEDIATION_MATRIX.md`（增） | `a22f64f0e1da75343498b877528011f0ff9ad2ec` | ✅ |

未变佐证（不在 14 文件内）：`frozen_ref/review_auth_ed25519.py` blob `b37b0f2c…`、`ed25519_verify.py` blob `8562c97e…` 零改动；F6 三文件与冻结功能代码零改动（Muse 19-A §5.1 全树比对：基线 118 文件中 111 个逐字节相同，+7 改 +7 增，无其他变化）。

## 5. 授权边界遵守情况

| 禁止项 | 遵守 |
|---|---|
| 不重新打开已关闭事项 / 不修改已验收 F6 | ✅ F6 三文件与冻结功能代码零改动（`git diff --name-only` 核验） |
| 不修改真实冻结功能模块 | ✅ `frozen_ref/` 两模块文件零改动（本轮仅改 SHA 清单 JSON 的元数据块） |
| 不修改 main、不合并 PR #7 | ✅ 仅推送 `automation/v24-review-integration` |
| 不创建独立仓库、不启动云端 SQLite | ✅ P-C1–P-C5 为书面设计；未注册/触发任何 workflow |
| 不启动 D4、不接 Gmail、不购买服务 | ✅ |
| D1 由 GPT 另行协调 | ✅ 本轮未触碰任何 D1 相关操作 |
| 提交整改对照表 | ✅ `THIRD_BATCH_REMEDIATION_MATRIX.md`（14 行逐项） |
| 提交前核查 HEAD / 提交后逐字节回读 | ✅ 见 §4 |
| 允许本地合成数据测试及反向验证 | ✅ 全部本地执行 |

## 6. 本轮不涉及（后续维护清单）

D8 文字问题、`risk_ref` 说明、`queue_json_version` 字段、215/645 meta 常量（GPT 裁决事项 11）、CI 动态统计、生产调用层实现（属未授权的后续工作）、`snapshot_policy_note` 机器可读字段——本轮均未修改。

## 7. 停止声明

**本批整改交付完毕，即刻停止写入。** 等待：
1. Muse 独立审核（本报告、对照表与全部 blob SHA 可复核）；
2. GPT 后续裁决（S3 已按路径 1 闭合；E8 与 P-C1–P-C5 待复审确认；SQLite V1 执行授权与仓库形态、PR #7 合并均维持 GPT 裁决前置）。

在获得下一授权之前，不执行、不部署、不合并、不进一步修改任何文件。
