# 22-K 独立仓库初始化最终验收报告

| 项目 | 内容 |
|---|---|
| 审核方 | 北北（Muse，独立验收协调员；A–E 五组分工核查 + 协调员独立抽查与执行重跑） |
| 授权 | GPT-MUSE-20261202-22-K（独立仓库初始化最终验收） |
| 授权转达 | 用户东旭转达；GPT 已直接读取 4534e6c0 报告 |
| 审核对象 | 新仓库 `850089545-cmyk/sqlite-v1-validation`，验收基准提交 `f9dfe9059a0f48129c00990f60bd0202ff8e68e5` |
| 迁移源 | 正式项目 `850089545-cmyk/AIteam20261129`，PR #7 分支 `automation/v24-review-integration`，head `853866373e0e3cd77e34dde56fe5299be820aef5`（open、未合并） |
| 正式项目基线 | main HEAD `24b59e4c9030bf87c373a6af9bdf5303e333a4a0` |
| 核查时间 | 2026-12-02 15:17–15:40 CST |
| 方式 | 只读。GitHub 连接器只读工具 + 公开 API 文本读取；每个文件 blob 按 `sha1("blob <字节数>\0"+内容)` 独立重算；新版 Gate 1 脚本由协调员用合成数据本地正反向重跑。未触发任何 workflow，未写入任何仓库，未执行 D1，未合并 PR，未启动 D4，未接入 Gmail，未购买服务 |
| 分报告 | `~/workspace/audit-v24-plan-review/22k-parts/`：`part-a-branches-tree-ledger.md`（分支/树/台账）、`part-b-workflows-gate.md`（workflow/门禁）、`part-c-security-cost.md`（安全/费用）、`part-d-formal-unchanged.md`（正式项目不变）、`part-e-22j-crosscheck.md`（22-J 定位/交叉核对）；协调员工作底稿 `22k-parts/scratch-coord/` |
| 复用证据 | 21-A 报告 `~/workspace/audit-v24-plan-review/AUDIT_21A_MINIMAL_DEFECTS_ACCEPTANCE.md`（85386637 源状态）；独立仓库书面设计 `docs/gpt-wb-20261202-18/INDEPENDENT_TEST_REPO_DESIGN.md`（v24 分支，21,611 B，blob `cceca720206e89b2a347cf8630225d62a155257f`） |

## 总体结论：有条件通过

实质初始化已核实通过：两分支同一 HEAD、全树恰好 13 文件、10 个迁移文件与 85386637 源逐字节对应、冻结模块与 07-report 已审核原件逐字节一致、两个 workflow 仅手动触发且已注册、无运行记录、身份门禁已改为必填且经本地执行重跑验证、权限最小、仅合成数据、测试密钥运行时生成且无固定值残留、零新增费用、正式项目零修改。**不重新审核已关闭的 S1–S7、E1–E8；未重复本地压力测试。**

三项残余条件（均不涉及错误代码或未授权代码，见 §7–§8）：

| 条件 | 内容 | 性质 |
|---|---|---|
| C-22K-1 | 设计 §1.2 枚举“六个文件”，台账实际迁移 10 个代码文件——多出的 4 个均为 85386637 源 staging 真实文件且各有设计依据，需 GPT 裁决该 10 文件集合是否属于 22-A 授权范围 | GPT 裁决项；若认定超出授权则为执行阻断 |
| C-22K-2 | Secret scanning 与 push protection 的启用状态未核实（公开 API 无法核实仓库设置项，需有管理员权限者在 Settings → Code security and analysis 中确认） | 未核实项；是否须在首次执行前闭合，由 GPT 裁决 |
| C-22K-3 | 台账未复述归档分支 ≥90 天保留规则（设计 + README 两处已明确写入且一致） | 文档性缺口；补写一行即可闭合，不影响执行 |

另有一项定位缺口（不计入上述条件，但须 GPT 知悉）：**22-J 只读回读验收报告未找到**——授权称“五项全部通过”，但新仓库全树、正式项目 `docs/`、归档分支、本地工作区四处均无该报告，台账 §5 提及的 "initialization report" 未给任何位置标识；“五项全部通过”因此**未独立核实**。22-K 的结论不依赖 22-J（关键项已独立重核），是否构成阻断由 GPT 裁决（见 §8 第 4 项）。

| 验收项 | 结论 |
|---|---|
| 1. 分支与树 | **满足** |
| 2. 迁移台账与来源 | **部分满足**（唯一待裁决点：10 文件 vs 设计“六个文件”口径） |
| 3. expected_workflow_name 必填门禁 | **满足**（静态核查 + 协调员本地执行重跑，见 §3 与附录 B） |
| 4. 两个 workflow | **满足** |
| 5. 安全与费用 | **部分满足**（台账未复述 ≥90 天；扫描/推送保护未核实） |
| 6. 正式项目不变 | **满足** |

---

## 1. 分支与树 — 满足

### 1.1 两分支提交一致：同一 HEAD 提交

| 分支 | HEAD 提交（完整 SHA） | 提交信息 | 作者 / 时间（UTC） |
|---|---|---|---|
| `main` | `f9dfe9059a0f48129c00990f60bd0202ff8e68e5` | `Initialize SQLite V1 validation` | 许东旭 / 2026-12-02T06:34:18Z |
| `evidence/archive` | `f9dfe9059a0f48129c00990f60bd0202ff8e68e5` | `Initialize SQLite V1 validation` | 许东旭 / 2026-12-02T06:34:18Z |

“提交一致”的实测含义是**同一 HEAD 提交**（不是“各自 HEAD 含同一树”的弱一致）。两分支提交历史也完全相同，均只含 2 个提交：`f9dfe905…`（初始化）与初始提交 `970b49d2df922cc80d8341b06525115cb2e57dac`（`Initial commit`，2026-12-02T05:28:55Z，GitHub web-flow 创建，根目录仅含 58 B 的 README，blob `3d11d25167d46363c418132f219af142caa29b7a`）。

公开 API 独立佐证（`browser.open` 读取 branches 列表，2026-12-02 07:22 UTC）：该仓库恰好 2 个分支（`evidence/archive`、`main`），均指向 `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`，均 `protected: false`。两分支根目录 listing 的目录 SHA 完全相同；`evidence/archive` ref 下抽查两级目录，文件 SHA 与 `main` 逐项相同。

仓库可见性（公开 API 实测）：`private: false`、`visibility: "public"`、`default_branch: "main"`，创建于 2026-12-02T05:28:53Z，最后推送 2026-12-02T06:41:21Z。

### 1.2 远端全树：恰好 13 个文件

递归列出全部目录，**共 13 个文件，不多不少**。字节数与 blob SHA 取自远端目录 listing，13 个文件全部逐字节重算复核，与 listing 一致（A、E 两组独立走查一致；C 组两次独立拉取均为 ALL_MATCH）。

| # | 路径 | 字节 | blob SHA（完整） |
|---|---|---|---|
| 1 | `MIGRATION_LEDGER.json` | 5,975 | `f4b9a32ba1e3eadbcbeef8d4bab189049ccf08b7` |
| 2 | `MIGRATION_LEDGER.md` | 6,790 | `18c21f62ebcb33e3913ff3156e312a5d9e102c91` |
| 3 | `README.md` | 4,364 | `56a67484f4ac0a672ec2f2a813d77d6476f2b37b` |
| 4 | `.github/workflows/sqlite-v1-validation.yml` | 13,262 | `6332c38ed8f916a22a6cf2c0bc1e8c05769d9d29` |
| 5 | `.github/workflows/sqlite-v1-crossrun-retrieval.yml` | 11,999 | `adb902f9eb0732f268f2b390e72a4978ddb08c84` |
| 6 | `automation/sqlite_v1_staging/sqlite_v1_inject.py` | 52,923 | `3fb6f5e01fb28bf308e70266d57d3610220ad0e4` |
| 7 | `automation/sqlite_v1_staging/E1E2_SIMULATION_LABELING.md` | 8,259 | `8b162eab02dbea2be8effa60b2247208eb150f51` |
| 8 | `automation/sqlite_v1_staging/gate1_source_run_check.py` | 8,126 | `bf1f9d95660f7f19f93af33148622962f104401d` |
| 9 | `automation/sqlite_v1_staging/frozen_ref/FROZEN_MODULE_SHA256.json` | 2,999 | `e99abb485b60ba80bbc1745595a3ef9e631f3d22` |
| 10 | `automation/sqlite_v1_staging/frozen_ref/ed25519_verify.py` | 2,855 | `8562c97e1f65b0977d2aae901cf5c9cbe551c55b` |
| 11 | `automation/sqlite_v1_staging/frozen_ref/review_auth_ed25519.py` | 9,913 | `b37b0f2c1ad7ee093945f82d693984d7dbbffbce` |
| 12 | `automation/sqlite_v1_staging/tests/secret_residue_scan.py` | 8,064 | `64609a8dfdbd263b9d5d4393f7f909de342501e9` |
| 13 | `automation/sqlite_v1_staging/tests/test_gate1_gate3_local.py` | 15,588 | `8434aeef07098afb0df2c3f96e18f24b98434df9` |

目录树 SHA（`main` ref 下实测）：`.github` `4360c7a7bd720acaf7e44b3720c0115ea653bbbe`；`.github/workflows` `a2beb50e5ed8f8ef5e7096a84cbf56eb1f9c44b9`；`automation` `117410a9819c4c1c754ddab018cb451632952ba6`；`automation/sqlite_v1_staging` `1d2c9b13b27f9d5dd1b561350215dbfe577f70e5`；`frozen_ref` `6399ab98a15f0eac65e2a79c970c2bd9b7036f82`（与源 staging 相同）；`tests` `f2fbc8f5e02b2111aef92394da868117df600fab`（与源不同，因 `test_gate1_gate3_local.py` 已适配，符合预期）。

---

## 2. 迁移台账与来源 — 部分满足

### 2.1 迁移源基准核实

- `list_pull_requests`（state open）实测：正式项目仅 1 个 open PR，即 PR #7，head `853866373e0e3cd77e34dde56fe5299be820aef5`，分支 `automation/v24-review-integration`，状态 open。**与台账所称迁移源一致。**
- 源 staging 目录（`85386637…` 下）实测与台账所列一致；设计文档在源 head 下读取：21,611 字节，blob `cceca720206e89b2a347cf8630225d62a155257f`，与任务给定值一致。注意：设计文档注明的基准是旧 head `ccc53691`，而本次迁移源是新 head `85386637`——设计文档本身如此注明，不构成台账问题；台账以 85386637 为源是正确的（与 PR #7 当前 head 一致）。

### 2.2 台账逐项比对表（10 个迁移代码文件）

核对方法：源目录 listing 的源 blob、台账所列源 blob、台账所列迁移 blob、新仓库目录 listing 的迁移 blob 四方比对；6 个 identical 文件另直接取回源与迁移两边的完整字节做 `==` 比对并重算 blob；4 个 adapted 文件另做完整 unified diff（§2.4）并重算两边 blob。A、E 两组独立重算，**20/20 与台账所载一致**。

| # | 迁移路径 | 字节（迁移） | 源 blob | 迁移 blob | 台账声称 | 实测 |
|---|---|---|---|---|---|---|
| 1 | `automation/sqlite_v1_staging/sqlite_v1_inject.py` | 52,923 | `3fb6f5e01fb28bf308e70266d57d3610220ad0e4` | `3fb6f5e01fb28bf308e70266d57d3610220ad0e4` | identical | 两边字节 `==`，blob 重算一致 |
| 2 | `automation/sqlite_v1_staging/E1E2_SIMULATION_LABELING.md` | 8,259 | `8b162eab02dbea2be8effa60b2247208eb150f51` | `8b162eab02dbea2be8effa60b2247208eb150f51` | identical | 两边字节 `==`，blob 重算一致 |
| 3 | `automation/sqlite_v1_staging/frozen_ref/FROZEN_MODULE_SHA256.json` | 2,999 | `e99abb485b60ba80bbc1745595a3ef9e631f3d22` | `e99abb485b60ba80bbc1745595a3ef9e631f3d22` | identical | 两边字节 `==`，blob 重算一致 |
| 4 | `automation/sqlite_v1_staging/frozen_ref/ed25519_verify.py` | 2,855 | `8562c97e1f65b0977d2aae901cf5c9cbe551c55b` | `8562c97e1f65b0977d2aae901cf5c9cbe551c55b` | identical | blob 重算一致；SHA-256 见 §2.3 |
| 5 | `automation/sqlite_v1_staging/frozen_ref/review_auth_ed25519.py` | 9,913 | `b37b0f2c1ad7ee093945f82d693984d7dbbffbce` | `b37b0f2c1ad7ee093945f82d693984d7dbbffbce` | identical | blob 重算一致；SHA-256 见 §2.3 |
| 6 | `automation/sqlite_v1_staging/tests/secret_residue_scan.py` | 8,064 | `64609a8dfdbd263b9d5d4393f7f909de342501e9` | `64609a8dfdbd263b9d5d4393f7f909de342501e9` | identical | 两边字节 `==`，blob 重算一致 |
| 7 | `automation/sqlite_v1_staging/gate1_source_run_check.py` | 8,126（源 7,270） | `fe03b29d202e8cd108eeb2ca87b9d344dc508e84` | `bf1f9d95660f7f19f93af33148622962f104401d` | adapted | 源/迁移 blob 均重算一致；diff 见 §2.4 |
| 8 | `automation/sqlite_v1_staging/tests/test_gate1_gate3_local.py` | 15,588（源 14,275） | `e21dc6c1030d265e47c2b445212b7d89eb1b7aed` | `8434aeef07098afb0df2c3f96e18f24b98434df9` | adapted | 源/迁移 blob 均重算一致；diff 见 §2.4 |
| 9 | `.github/workflows/sqlite-v1-validation.yml` | 13,262（源 12,540） | `1a1524556741355e498a7bb9a3270f01ca272296` | `6332c38ed8f916a22a6cf2c0bc1e8c05769d9d29` | adapted（移入 `.github/workflows/`，仅改头部） | 源/迁移 blob 均重算一致；diff 见 §2.4 |
| 10 | `.github/workflows/sqlite-v1-crossrun-retrieval.yml` | 11,999（源 10,837） | `5a95b95c4d8fdaedef4893e5ff7ba4c4345befb3` | `adb902f9eb0732f268f2b390e72a4978ddb08c84` | adapted（头部 + `expected_workflow_name` 必填） | 源/迁移 blob 均重算一致；diff 见 §2.4 |

**台账自洽检查**（`MIGRATION_LEDGER.json` 全文已读，5,975 字节，blob `f4b9a32ba1e3…`，重算一致；`.md` 版 6,790 字节，blob `18c21f62ebcb…`，重算一致；两版内容一致，`.md` 中 adapted blob 用 `…` 缩写并明示以 `.json` 为准）：
- `identical_count` 6、`adapted_count` 4、`migrated_code_files` 10 项，与实测一致；
- `new_files` 列出 2 项（`README.md`、`MIGRATION_LEDGER.md`），均与实测一致；`MIGRATION_LEDGER.json` 本身未列入 `new_files`，台账以 `self_blob_note` 说明自指原因，属合理处理，不是遗漏；
- `excluded` 3 项：源 staging `README.md`（13,059 B，blob `7b86a77d684e1ee7c34482163460f1fc8b44e798`，新仓库全树中确实无此文件）、`docs/gpt-wb-20261202-*/**`、任何源仓库 git 历史——三项均与新仓库全树实测相符；
- `known_non_change`：`sqlite_v1_inject.py` 的 `BASE_COMMIT = "39470aead0b0dd43ba59dfbbaadd8372504f39be"`——实测迁移版第 120 行确为该值未改动，且该文件与源逐字节一致，声称属实。

### 2.3 冻结模块 SHA-256 锁定核对

| 文件 | 字节 | SHA-256（实测） | 设计 §2.1 锁定值 | 07-report 原件 blob（实测） |
|---|---|---|---|---|
| `frozen_ref/review_auth_ed25519.py` | 9,913 | `61655d32621dbceb349746567fd340ec7a77307afd6022e03447bb89b5cb99aa` | 一致 | `b37b0f2c1ad7ee093945f82d693984d7dbbffbce` 一致 |
| `frozen_ref/ed25519_verify.py` | 2,855 | `638822e892b8999fb917dd510a9add3680458aa24ba3b79a37c579ea2ab15d14` | 一致 | `8562c97e1f65b0977d2aae901cf5c9cbe551c55b` 一致 |

- 两模块 SHA-256 与设计 §2.1 锁定值、与 `FROZEN_MODULE_SHA256.json` 内三处记载值全部一致。
- **同一性标准直接核实**：另行读取 `docs/gpt-wb-20261202-07-report` 分支下的两原件全文并重算：字节数、blob SHA、SHA-256 与上表完全相同。迁移的冻结模块与 07-report 分支已审核原件**逐字节一致**，不是仅凭台账转述。
- 附带记录：`FROZEN_MODULE_SHA256.json` 内 `base_commit` 为 `e006e1523f5589a8a393435259b96e9ffc099a93`（vendoring 时的基准，与本次迁移源不同），该值属于被逐字节迁移的原始内容，不构成迁移篡改。
- 口径说明（E 组 D-2）：设计 §2.1 所列 SHA-256 与台账 git blob SHA 数值不同，是因为两者为**不同算法、不同对象**（文件内容 SHA-256 vs `sha1("blob <字节数>\0"+内容)`），字节数一致，哈希值不可直接比对，非不一致。

### 2.4 唯一待裁决点：迁移文件数 10 vs 设计 §1.2 的“六个文件”

- 设计 §1.2 写明复制**六个文件**：workflow（1）、注入脚本（1）、E1/E2 标注文档（1）、`frozen_ref/` 三件（3）。台账实际迁移 10 个代码文件，多出 4 个：`gate1_source_run_check.py`、`tests/secret_residue_scan.py`、`tests/test_gate1_gate3_local.py`、跨运行检索 workflow。
- 经核实，这 4 个文件**全部是 85386637 源 staging 目录下的真实文件**，源 blob 与台账一致，不存在凭空新增的代码；且均有设计依据：跨运行检索 workflow 是设计 §3.2（R-C1）明确要求落地的独立文件；gate1 helper 是 §3.2 Gate 1 的执行脚本；secret 扫描与本地 harness 分别对应设计 §5.3 与 §6 的执行载体。
- E 组补充说明（D-1）：差异属**设计版本时序**所致——设计为第四版，按 20-A（`746401e9`）订正；其“六个文件”未计入 20/21 批新增的 4 个文件，设计未随 21-A 更新文件计数；不判定为台账错误。
- 因此判 **部分满足** 而非不满足：来源对应关系本身 10/10 核实通过，扣分仅在“迁移集合超出设计 §1.2 枚举的 6 文件”这一口径差异，需 GPT 裁决该 10 文件集合是否属于 GPT-22-A 授权范围（22-A 授权表述为“迁移代码与 85386637 对应、最小适配”，未逐字限定 6 文件；但设计 §1.2 的数字是明确的，本报告不代为解释）。即条件 C-22K-1。

### 2.5 最小适配 — 满足

对 4 个 adapted 文件取回源与迁移完整字节做 unified diff，逐行核对。**全部落在台账 notes A–D 声称范围内，无声称外改动**：

| 文件 | diff 规模 | 实测改动内容 | 与台账声称对照 |
|---|---|---|---|
| `gate1_source_run_check.py`（7,270 → 8,126 B） | +27 / −12 行，3 个 hunk | ① docstring：身份断言由可选改为强制；② 校验逻辑：空/空白值本身即硬失败，`run.name` 须与去空白后的值精确相等；③ `argparse`：`--expected-workflow-name` 由 `default=""` 改为 `required=True`；④ 顶部说明改为迁移 provenance。其余检查无改动 | 与 note A 一致 |
| `tests/test_gate1_gate3_local.py`（14,275 → 15,588 B） | +28 / −12 行 | ① `run_gate1` 默认 `expected_workflow_name=WORKFLOW_NAME` 并新增 `omit_workflow_name_arg` 参数；② argv 条件拼接；③ P2 注释与 note 更新；④ 新增 N9（空值拒绝）、N10（参数省略 → argparse 拒绝）、N11（空白值拒绝）。Gate 3 / Job B shell 场景无改动 | 与 note B 一致 |
| `.github/workflows/sqlite-v1-validation.yml`（12,540 → 13,262 B） | +32 / −22 行，**仅 1 个 hunk（文件头部）** | 仅头部注释块：staging/未注册/R-D2 双路径措辞 → 独立仓库/已注册/路径 (ii) 已选、路径 (i) 放弃 + 迁移 provenance + 布局说明 + diff 声明；steps、`permissions`、`env`、input 块无任何改动；文件由 staging 目录移入 `.github/workflows/` | 与 note C 一致 |
| `.github/workflows/sqlite-v1-crossrun-retrieval.yml`（10,837 → 11,999 B） | +27 / −12 行，2 个 hunk | ① 头部注释块（同上口径）+ diff 声明；② `expected_workflow_name` 输入：`required: false` → `true`，`default: ""` 删除，description 更新。Gate 1–4 逻辑、`permissions`、`env` 无改动 | 与 note D 一致 |

- **授权范围判断**：`expected_workflow_name` 由可选改为必填，是 22-K 授权第 4 项明确要求的硬化；两 workflow 移入 `.github/workflows/` 是 R-D2 路径 (ii) 落地所必需的位置移动；头部措辞改动只改注释不改行为。未发现超出授权的改动（无新增触发器、无权限扩大、无新增文件、无功能逻辑改动）。
- 台账 `.md` §2 称“Adaptation notes（complete; nothing else differs）”——经完整 diff 核实，该声称属实。

---

## 3. expected_workflow_name 必填门禁 — 满足

### 3.1 结论

**不再是 opt-in。** 21-A 报告记录的 O-B4 状态（`expected_workflow_name` 选填、默认 `""`、不填时不做断言）已改为必填，三层强制均已落实：workflow 输入层、Gate 1 脚本 CLI 层、Gate 1 脚本校验逻辑层。缺失、空值、空白值或与实际 workflow 名不符时均为硬失败（非零退出），无可绕过的可选项分支。

### 3.2 新仓库 Gate 1 脚本定位与版本

| 项目 | 值 |
|---|---|
| 新仓库路径 | `automation/sqlite_v1_staging/gate1_source_run_check.py` |
| 新仓库版本 | 8,126 B，blob `bf1f9d95660f7f19f93af33148622962f104401d`，187 行（协调员独立取回重算一致） |
| 源版本（21-A） | 7,270 B，blob `fe03b29d202e8cd108eeb2ca87b9d344dc508e84`，172 行 |
| 关系 | **不是同一文件**：+856 B，+15 行。差异全部集中于必填硬化（见 §2.5），其余逻辑逐字节一致 |

### 3.3 三层强制证据（关键行号与逻辑，摘录关键行）

**第 1 层 — workflow 输入必填（`sqlite-v1-crossrun-retrieval.yml` L80–83）：**

```yaml
expected_workflow_name:
  description: "REQUIRED: exact workflow name ... Missing/empty/mismatching value is REJECTED (GPT-WB-20261202-22-A)"
  required: true
  type: string
```

无 `default` 键（源版本为 `required: false` + `default: ""`）。dispatch 时 GitHub 要求提供该输入。

**第 2 层 — Gate 1 脚本 CLI 参数必填（新版 `gate1_source_run_check.py` L152–154）：**

```python
p.add_argument("--expected-workflow-name", required=True,
               help="REQUIRED (GPT-WB-20261202-22-A): exact workflow name the "
                    "source run must belong to; empty value is rejected")
```

源版本 L139 为 `p.add_argument("--expected-workflow-name", default="", help="optional: ...")`。新版省略该参数时 `argparse` 直接报错退出（exit 2），无法进入校验。

**第 3 层 — 校验逻辑硬失败（新版 L81–95、L141、L176–179、L186–187）：** `wf_name = (expected_workflow_name or "").strip()`（L85）；无条件追加两项检查——“expected workflow name PROVIDED (now mandatory, empty = reject)”（L87–88，`bool(wf_name)`）与“source run workflow identity (run.name == expected workflow name)”（L92–93，`bool(wf_name) and run_meta.get("name") == wf_name`）；`all_ok = all(...)`（L141），任一失败即 `return 1`（L179）→ `sys.exit(1)`（L187）。

**旧 opt-in 分支已删除：** 源版本 L77–81 的 `if expected_workflow_name.strip():` 条件守卫（仅非空时才追加身份检查）在新版中不存在；全文检索确认新版无任何“为空时跳过断言”的分支。

**调用链完整：** 跨运行 workflow Gate 1 步骤（L116–145）以 `set -euo pipefail`（L123）运行，先两次 curl 取源运行元数据与 artifacts 列表（非 200 即 `exit 1`，L132/L138），再调用脚本并传入 `--expected-workflow-name "$EXPECTED_WORKFLOW_NAME"`（L145），其中 `EXPECTED_WORKFLOW_NAME` 取自 `${{ github.event.inputs.expected_workflow_name }}`（L121）。脚本非零退出即导致该步骤失败，无回退分支。

**其余 Gate 1 逻辑未变：** `status == completed`（L67）、`conclusion == success`（L72）、`head_sha` 比对（L78）、`total_count >= 1`（L106）、artifact 名匹配（L112）、`workflow_run.id` 关联（L130）、`expired == false`（L137）均与源版本一致；`artifacts_count` 可执行读取仍为 0 处（该词仅出现在 docstring/注释中）。

**残余说明（非绕过）：** `validate()` 函数签名仍保留默认值（新版 L61：`expected_workflow_name: str = ""`，与源版本 L57 相同）。这只是 Python 函数默认值：任何以默认值（空串）调用时，L88 的 `bool(wf_name)` 检查即失败，不构成绕过。workflow 的唯一调用路径是 CLI（`required=True`），不存在以空默认值调用并放行的路径。

### 3.4 协调员本地执行重跑（合成数据，闭合 B 组 §2.5 限定）

B 组为只读静态核查，未对新版脚本做本地执行重跑。协调员独立取回新版脚本（8,126 B，blob `bf1f9d95…`，与 B 组记录一致；`py_compile` 通过），用合成 API 响应 JSON（completed/success run，`head_sha` 为 `f9dfe905…`，`name` 为 `sqlite-v1-validation (isolated, manual only)`；artifacts 列表含 1 项未过期 `sqlite-v1-synthetic-artifacts`，关联同一 run id）执行 6 个用例，**全部符合预期**（工作底稿 `22k-parts/scratch-coord/`：`gate1_new.py`、`run_meta.json`、`artifacts.json`、`p1/n1/n2/n3/n4/n5.log`）：

| 用例 | 输入 | 预期 | 实测退出码 | 实测输出关键行 |
|---|---|---|---|---|
| P1 | 名称相符 | 0 | **0** | `Gate 1 OK`，全部检查 OK |
| N1 | 省略 `--expected-workflow-name` 参数 | 2（argparse） | **2** | `error: the following arguments are required: --expected-workflow-name` |
| N2 | 空字符串 `""` | 1 | **1** | 两项检查 FAIL（PROVIDED 与 identity），`::error::Gate 1 source-run validation failed` |
| N3 | 纯空白 `"   "` | 1 | **1** | 同 N2（strip 后为空） |
| N4 | 不符名称 `some-other-workflow` | 1 | **1** | PROVIDED OK，identity FAIL，`::error::…` |
| N5 | 首尾空白的相符名称 | 0（strip 后相等） | **0** | `Gate 1 OK` |

门禁的执行层面证据缺口已闭合。本项结论为**满足**。

---

## 4. 两个 workflow — 满足

### 4.1 定位与完整性（基准提交树内，`main` 分支 `.github/workflows/` 下）

目录读取（`ref=refs/heads/main`）返回恰好 2 个文件，无其他 workflow 文件：

| 文件 | 路径 | 字节 | blob SHA（目录列表值 = 全文重算值，一致） |
|---|---|---|---|
| 主 workflow | `.github/workflows/sqlite-v1-validation.yml` | 13,262 B | `6332c38ed8f916a22a6cf2c0bc1e8c05769d9d29` |
| 跨运行检索 workflow | `.github/workflows/sqlite-v1-crossrun-retrieval.yml` | 11,999 B | `adb902f9eb0732f268f2b390e72a4978ddb08c84` |

两文件均以 `ref=f9dfe9059a0f48129c00990f60bd0202ff8e68e5` 全文取回，逐字节重算 blob 与上表一致（259 行 / 214 行）。

### 4.2 `name:` 字段原文

| 文件 | 行 | 原文 |
|---|---|---|
| `sqlite-v1-validation.yml` | L73 | `name: sqlite-v1-validation (isolated, manual only)` |
| `sqlite-v1-crossrun-retrieval.yml` | L62 | `name: sqlite-v1-crossrun-retrieval (isolated, manual only)` |

两名称与公开 Actions API 返回的注册名称逐字一致（见 §4.3）。

### 4.3 触发器：仅 `workflow_dispatch`，无其他触发器

YAML 解析结果（`on` 在 YAML 1.1 下解析为布尔键，已按解析后结构核对）：两文件 `on:` 均仅含 `workflow_dispatch`（主 L75–76；跨运行 L64–65）。补充核查（排除注释行后的代码正文全文检索，`push` / `pull_request` / `schedule` / `workflow_call` / `workflow_run` / `release` 均为 **0 处**；每文件顶层 `on:` 出现恰好 1 次）：`push`、`pull_request`、`schedule` 三词在每文件全文中各出现 1 次，**全部位于头部注释行**（主 L19、跨运行 L34），均为“`workflow_dispatch` ONLY（no schedule, no push, no pull_request）”的声明文字，不是触发器定义。两文件 YAML 均通过解析，`permissions` / `jobs` 结构完整（主 workflow：`contents: read`，jobs 为 `inject-and-snapshot` / `restore-and-replay`；跨运行 workflow：`contents: read` + `actions: read`，job 为 `crossrun-retrieve-and-verify`）。

### 4.4 `workflow_dispatch.inputs` 清单（首次执行步骤所需，见 §7.C）

**主 workflow `sqlite-v1-validation.yml`（L77–82）—— 1 个输入：**

| 输入名 | 必填 | 默认值 | 类型 | 描述原文 |
|---|---|---|---|---|
| `profile` | 否（`required: false`） | `"full"` | string | `Injection profile: full (E1-E8) \| core (E3-E8 only)` |

**跨运行检索 workflow `sqlite-v1-crossrun-retrieval.yml`（L66–83）—— 4 个输入：**

| 输入名 | 必填 | 默认值 | 类型 | 描述原文 |
|---|---|---|---|---|
| `source_run_id` | 是（`required: true`） | 无 | string | `Run ID of the PREVIOUS validation run whose artifact is to be re-verified (explicit; no auto-inference)` |
| `expected_head_sha` | 是（`required: true`） | 无 | string | `Full 40-hex commit SHA the source run MUST have been built from` |
| `expected_snapshot_sha256` | 否（`required: false`） | `""` | string | `Optional: expected SHA-256 of snapshot.db (64 hex). If empty, the SHA256SUMS manifest inside the artifact is still enforced` |
| `expected_workflow_name` | 是（`required: true`） | 无（无 `default` 键） | string | `REQUIRED: exact workflow name the source run must belong to (e.g. \`sqlite-v1-validation (isolated, manual only)\`). Missing/empty/mismatching value is REJECTED (GPT-WB-20261202-22-A)` |

### 4.5 已正确注册 — 满足

判定依据：workflow 文件位于默认分支 `main` 的 `.github/workflows/` 下即被 GitHub Actions 注册；另以公开 Actions API 独立核实（`browser.open` 读取 `https://api.github.com/repos/850089545-cmyk/sqlite-v1-validation/actions/workflows`，2026-12-02 07:20 UTC 抓取，成功返回）：
- `total_count: 2`，恰好两个 workflow，无多余注册。
- `sqlite-v1-crossrun-retrieval (isolated, manual only)`：id `437953091`，path `.github/workflows/sqlite-v1-crossrun-retrieval.yml`，`state: active`，`created_at: 2026-12-02T06:39:33Z`。
- `sqlite-v1-validation (isolated, manual only)`：id `437953093`，path `.github/workflows/sqlite-v1-validation.yml`，`state: active`，`created_at: 2026-12-02T06:39:33Z`。
- 两者 `name` 与文件内 `name:` 字段逐字一致，`path` 与 §4.1 路径一致。

### 4.6 无实际运行记录 — 满足

公开 API 核实（`browser.open` 读取 `https://api.github.com/repos/850089545-cmyk/sqlite-v1-validation/actions/runs`，2026-12-02 07:20 UTC 抓取，成功返回）：`{"total_count":0,"workflow_runs":[]}`。即该仓库 Actions 运行总数为 0，无任何实际运行记录。本组未触发任何 workflow（无 dispatch 操作），运行数为 0 与“未执行”状态一致。

### 4.7 与源对照 — 满足

源文件均以 `ref=853866373e0e3cd77e34dde56fe5299be820aef5` 全文取回并 blob 核对：主 workflow 源 12,540 B blob `1a1524556741355e498a7bb9a3270f01ca272296`（与 21-A 记录一致）；跨运行 workflow 源 10,837 B blob `5a95b95c4d8fdaedef4893e5ff7ba4c4345befb3`（与新仓库文件头注明的源 blob 一致）；Gate 1 脚本源 7,270 B blob `fe03b29d202e8cd108eeb2ca87b9d344dc508e84`（与 21-A 记录一致）。差异全部属于最小适配（见 §2.5）。两 workflow 文件头注明的源 blob 与实际取回的源文件 blob 逐字一致；Gate 1 脚本头注明的源提交 `853866373e0e3cd77e34dde56fe5299be820aef5` 与实际取回的源 ref 一致。

---

## 5. 安全与费用 — 部分满足

### 5.1 权限最小 — 满足

- **主 workflow** `.github/workflows/sqlite-v1-validation.yml` L85–86：`permissions:` / `contents: read`（L84 注释：`Zero repository write needs for the whole V1 validation.`）。
- **跨运行检索 workflow** L85–87：`permissions:` / `contents: read` / `actions: read`（L40–42 注释：`MINIMAL PERMISSIONS (P-C3): contents: read … actions: read ONLY because actions/download-artifact@v4 NEEDS it … No write permissions of any kind; no secrets.* used.`）。
- 写权限扫描：两 workflow 文件中 `: write` 正则命中数均为 **0**；`contents: write` / `actions: write` / `checks: write` / `issues: write` / `pull-requests: write` 等全文 **0 命中**。
- `uses:` 动作清单（全部为 GitHub 官方免费 action，无第三方 action）：主 workflow `actions/checkout@v4`、`actions/setup-python@v5`、`actions/upload-artifact@v4`、`actions/download-artifact@v4`；跨运行 workflow `actions/checkout@v4`、`actions/setup-python@v5`、`actions/download-artifact@v4`。
- `${{ secrets.* }}` 表达式在两 workflow 中命中数为 0。全文 `secrets.` 出现共 3 处，全部不是 GitHub secrets 上下文：主 workflow L55（注释，Python 标准库 `secrets.token_hex`）、L120（代码，`KEY=$(python -c "import secrets; print(secrets.token_hex(24))")`）、跨运行 workflow L42（注释，“no secrets.* used”本身）。
- 跨运行 workflow 使用 `${{ github.token }}` 共 **2 处**：L118（Gate 1 curl 的 `GH_TOKEN`）与 L156（`download-artifact` 的 `github-token`）。这是 GitHub 每次运行自动生成的临时令牌，非存储凭据，运行结束自动失效；设计 L116 明确允许此用法。README L35 的「no `secrets.*`」表述与实现一致。
- 全树 `ghp_` / `github_pat_` 命中 **0**；`BEGIN PRIVATE` / `BEGIN RSA` / `BEGIN EC` 命中 **0**；`AKIA` 命中 5 处，全部位于 `secret_residue_scan.py` 的扫描器模式定义与模式清单，非凭据。
- 冻结模块 `review_auth_ed25519.py`（L1–7）明文声明「No production keys are generated or embedded; all keys here are test-only and passed in by the caller」；`ed25519_verify.py` 为纯 Python RFC 8032 验证器，无密钥材料。

### 5.2 仅合成数据 — 满足

- 合成声明逐项在位：`README.md` L24–25、L30–32、L66；`sqlite_v1_inject.py` L19–24、L79–81、L897；`test_gate1_gate3_local.py` L9、L28、L66、L209、L224；`secret_residue_scan.py` L10–12、L167–169；`E1E2_SIMULATION_LABELING.md` 全文（E1/E2 为插桩机制模拟的诚实标注）。
- 生产文件禁入核查（全树 13 文件字符串核查）：`state/` 0、`results/` 0、`CONFIG.md` 0、`.deploy/` 0；`review.json` 仅 1 处（`sqlite_v1_inject.py` L832 字符串 `"idem keys rebuilt from review.json semantics via the REAL …"`——引用的是 review.json 的**语义/格式**，非读取该文件；树中不存在 `review.json` 文件）；树中无 `.db` 文件；注入脚本现场生成合成库。
- `production` 字样出现处均为文字说明或配置描述，非生产数据引用。`test_gate1_gate3_local.py` L11、L291 引用正式仓库一次真实 API 响应的**字段结构**（run 46797978007 的响应无 `artifacts_count` 字段，D-C1-1 根因）与 live GET URL——仅为响应结构样本与来源标注，不含生产业务数据。

### 5.3 测试密钥运行时生成、无固定值残留 — 满足

判据：旧固定测试密钥（52 字符值，原文绝不转录）的 SHA-256 前 16 字符 `ece765ac290799cc`。

| 检查项 | 结果 |
|---|---|
| 旧值 SHA-256 前缀字面串 `ece765ac290799cc` 在全树出现次数 | **0** |
| 对全树所有 ≥52 字符连续字母数字串逐个取 SHA-256，前缀等于旧值前缀的个数 | **0** |
| 独立 52 字符 token 形态（`[A-Za-z0-9_-]{52}` 且前后非同类字符）个数 | **0** |
| 48-hex 字面串（`token_hex(24)` 运行时形状）个数 | **0** |
| `TEST_SECRET="…"` 字面赋值形态个数 | **0** |
| 21-A 记录的快照 SHA 摘要子串前缀 `65b669a3c50c9e1a` 出现次数 | **0**（21-A 所述 52 字符 token 行为本地证据文件内容，不在新仓库树中，未误报） |

全树 ≥52 字符连续串共 39 处（去重后 14 个不同值），逐个取 SHA-256 核对旧值前缀均为不匹配，定性如下：设计文档引用路径、75 字符注释分隔线、用例名、冻结模块 SHA-256 摘要（64 hex，与实算一致）、长文件路径、API 路径片段、迁移源路径片段——无一为密钥。

**运行时生成路径（真实存在，三段闭环）：**
- （a）生成步骤 — 主 workflow Job A（L118–126）：L120 `KEY=$(python -c "import secrets; print(secrets.token_hex(24))")`（48 hex 字符，与旧 52 字符固定值形状不同）；L121 `echo "::add-mask::$KEY"`（掩蔽）；L122 `TEST_SECRET` 写入 `$GITHUB_ENV`（值不回显）；L123–125 写入 `build/v1/synthetic-test-key.txt`；L126 notice 仅声明“已运行时生成（已掩蔽；值不打印）”。
- （b）注入脚本消费 — 无硬编码回退（`sqlite_v1_inject.py` L124–141、L164、L168）：docstring 明言「synthetic test secret comes from the environment, NEVER from a committed literal. There is deliberately NO hardcoded fallback」；`secret = os.environ.get("TEST_SECRET")`，缺失则 stderr 报错并 `raise SystemExit(1)`（fail fast）。
- （c）跨 job / 跨运行传递 — 经 7 天临时 artifact 内合成密钥文件：同 run Job A → Job B（主 workflow L180–188 上传，Job B L218–225 读入、掩蔽、重新写入 `GITHUB_ENV`，L224 用后删除该文件）；跨运行 Gate 4（跨运行 workflow L192–198 读入、掩蔽，L198 用后删除）。

扫描器自洽性：`secret_residue_scan.py`（8,064 B，blob `64609a8dfdbd…`）的 5 类模式面向合成材料；历史固定值须运行时 `--target-file` 另行提供，**不入库**；该扫描器本身不含旧值及其哈希前缀，与 21-A 方法一致。

### 5.4 artifact 白名单与保留规则 — 部分满足

- **上传白名单：恰 3 项 — 满足。** 主 workflow L180–189（`actions/upload-artifact@v4`）：`name: sqlite-v1-synthetic-artifacts`（L183）、`retention-days: 7`（L184）、`path:` 恰 3 项（L185–188：`build/v1/snapshot.db`、`build/v1/SHA256SUMS`、`build/v1/synthetic-test-key.txt`）、`if-no-files-found: error`（L189）。与设计 L126、L148 及 README L30–32 一字相符。树中其他位置无第二个 `upload-artifact` 调用；跨运行 workflow 无上传（仅下载，L152），其 L210–213 明确「nothing is re-uploaded or published」。
- **临时 artifact 保留 7 天 — 满足。** `retention-days: 7` 见主 workflow L184；设计 L88、L126；README L31；跨运行 workflow 头注释 L29 与 Gate 1 辅助脚本 L28–29（以 `expired == false` 校验 7 天窗口仍开放）均一致。
- **归档分支 `evidence/archive` 保留 ≥90 天 — 部分满足。** 设计 L89、L97（“项目结束后至少 90 天（确定值，R-C2）”、“归档分支 `evidence/archive`（长期分支；与 `main` 分离，仅追加、不覆盖）；保留期：项目结束后至少 90 天”）、L98（目录结构 `evidence/archive/<验收批次>/<source_run_id>/`）、L100（责任分工：WorkBuddy 生成脱敏证据 → Muse 审核 → GPT 批准归档，三步缺一不可）均已明确写入；新仓库 `README.md` L39–40 同样明确写入；`evidence/archive` 分支存在且与 `main` 同 commit 已核实。**仅台账 `MIGRATION_LEDGER.md` / `.json` 全文无 `retain` / `archive` / `90 day` / `90天` 表述**（之前扫描中出现的 “90” 命中全部是 blob SHA 十六进制子串误报）。台账的职责是文件来源对照，不写保留期不影响规则执行（保留靠 artifact 过期机制与归档流程执行，不靠台账），故列为**部分满足**而非不满足；如要求三处文字一致，补写一行即可闭合。即条件 C-22K-3。

### 5.5 零新增费用条件 — 满足

- 仓库可见性：公开 — 已核实（`GET /repos/850089545-cmyk/sqlite-v1-validation`，2026-12-02 07:22 UTC：`"private":false`，`"visibility":"public"`，`"default_branch":"main"`，`created_at` 2026-12-02T05:28:53Z，`fork:false`）。公开仓库适用 GitHub Actions 免费额度。
- Actions 用量面：两 workflow 均 `runs-on: ubuntu-latest`（主 L97、L202；跨运行 L96），与设计 L124 一致；单 job `timeout-minutes: 10`；常规 2 个 job + 按需 1 个跨运行检索 job，无矩阵、无并发 fan-out；仅 1 个 artifact，`retention-days: 7`；脚本本身零网络调用，仅 actions 标准下载依赖与 GitHub API 只读调用（Gate 1 两次 GET）。
- 付费服务引用：零。全树字符串核查（13 文件）：`cloudflare` / `KMS` / `huawei` / `gcp` / `aliyun` / `tencent` / `baidu` / `azure` / `billing` / `subscrib` / `premium` / `enterprise` / `openai` / `anthropic` / `API_KEY` 均为 0；`paid` 仅 1 处否定表述（`sqlite_v1_inject.py` L81「no paid resources」）；`aws` 仅扫描器模式说明 1 处，非服务引用。设计 L127 亦明确：「外部服务 **零**：不创建云主机、数据库、对象存储、KMS、Worker；不购买服务」。

### 5.6 未核实：Secret scanning 与 push protection — 条件 C-22K-2

设计 §5.3 / §7 要求建库后启用 Secret scanning 与 push protection 作为第二道防线。**公开 API 无法核实仓库设置项**，本轮未核实其启用状态。须由有仓库管理员权限者登录后在 Settings → Code security and analysis 页面核实并告知；未登录浏览器亦无法查看设置页，故不列入浏览器补核（见 §9）。是否须在首次执行前闭合，由 GPT 裁决。

---

## 6. 正式项目不变 — 满足

### 6.1 main 无新提交、无改动

- `list_commits`（`sha=refs/heads/main`，返回 30 条，最新在首）首条即 `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`（2026-12-01T16:01:44Z，`feat(muse-review): add review infrastructure — review queue, reviews dir, runbook [GPT-MUSE-20261202-01 stage 1]`），与基线 HEAD **完全一致，无新提交**。
- 关键文件（`ref=refs/heads/main` 取回，解析 SHA 均为 `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`；blob 均独立重算 = 连接器返回）：

| 文件 | 字节 | blob SHA（完整） | 基线 | 结果 |
|---|---|---|---|---|
| `automation/state/queue.json` | 332 B | `4222bdc160ecb207431840f7e5c4722fbe34b2fc` | `4222bdc160ec…` | 一致（内容首行 `"version": 26`，仍为 v26；`items`、`blocked`、`claims` 均为空数组） |
| `.github/workflows/ai-team-poll.yml` | 3,245 B | `209dfc7e59d945f2d5e932abba59b90420778351` | `209dfc7e59d9…` | 一致 |
| `automation/state/review.json` | 71 B | `5112eb11462fe2968325296c95a8501b654ad434` | `5112eb11…` | 一致（全文 `{"items":[],"lease_ttl_seconds":3600,"max_review_rounds":2,"version":1}`，仍为空队列） |

### 6.2 v24 测试分支无新提交、无改动

- `list_pull_requests`（`state=open`）全仓库仅返回 **1 个** open PR，即 #7：`state: open`；`merged_at: None`（未合并）；`head.sha: 853866373e0e3cd77e34dde56fe5299be820aef5`；`head.ref: automation/v24-review-integration`；`base.ref: main`。分支引用本身亦经核实：以 `ref=refs/heads/automation/v24-review-integration` 取回 `automation/CONFIG.md`，解析 SHA 为 `853866373e0e3cd77e34dde56fe5299be820aef5`——**分支引用未移动**。协调员抽查一致（2026-12-02 15:40 CST）。
- `list_commits`（`sha=refs/pull/7/merge`）最新在首为 `252992ffae2e747ed721e3cce9b365536df8b19f`（2026-12-02T04:39:19Z，GitHub 生成的 merge 提交，不计入分支提交范围），其后即 `853866373e0e3cd77e34dde56fe5299be820aef5`（04:39:15Z）、`e39005873346441bd8cdfb165d84a4b1e67532f2`（04:37:57Z）、`11b22a1fb50e634b181f6896b9cbca755cac7fa0`（04:32:49Z）——与 21-A §1.1 的三提交链逐项一致，**无新增提交**。
- F6 三文件 + 冻结三文件 + frozen_ref 两模块（`ref=853866373e0e3cd77e34dde56fe5299be820aef5`，8 个 blob 一个不漏，全部逐字节一致）：

| 文件 | 字节 | blob SHA（完整） | 基线 | 结果 |
|---|---|---|---|---|
| `automation/CONFIG.md`（F6） | 21,782 B | `e369e8d6fa61caa6293476a236be897489d00b12` | `e369e8d6fa61` | 一致 |
| `scripts/ai_team_v24_test.py`（F6） | 39,069 B | `4c4422ffb7faece94ee52c311039b1a839c282b8` | `4c4422ffb7fa` | 一致 |
| `automation/state/state_of_record.json`（F6） | 5,520 B | `66b98c7308c4f69715e447fe6df1e13dc05fb5c9` | `66b98c7308c4` | 一致 |
| `scripts/review_queue.py`（冻结） | 15,879 B | `b7d9313f46aee5c7b5b95cc3742e3a7ae924a492` | `b7d9313f46ae` | 一致 |
| `automation/AUTOMATION_PROMPT_V24.md`（冻结） | 6,454 B | `455fcc017f9674d29251e96100b3d09e5e4a169b` | `455fcc017f96` | 一致 |
| `.github/workflows/ai-team-poll.yml`（冻结） | 6,962 B | `320ff0f17ec5e6734860150e23650e3da2c5ae49` | `320ff0f17ec5` | 一致 |
| `automation/sqlite_v1_staging/frozen_ref/review_auth_ed25519.py` | 9,913 B | `b37b0f2c1ad7ee093945f82d693984d7dbbffbce` | `b37b0f2c1ad7` | 一致 |
| `automation/sqlite_v1_staging/frozen_ref/ed25519_verify.py` | 2,855 B | `8562c97e1f65b0977d2aae901cf5c9cbe551c55b` | `8562c97e1f65` | 一致 |

路径说明（非偏差）：21-A §1.3 将后两文件简写为 `frozen_ref/…`，完整路径实为 `automation/sqlite_v1_staging/frozen_ref/…`；按简写路径取回时连接器只返回潜在匹配提示，按完整路径重取后两 blob 均与基线一致，文件本身未移动、未改动。

### 6.3 新仓库创建未触及正式项目

内容与时间线两方面均确认：main HEAD 仍为 `24b59e4c…`（最新提交时间 2026-12-01T16:01:44Z，早于新仓库创建），PR #7 head 仍为 `85386637…`（2026-12-02T04:39:15Z），11 个基线文件 blob 全部未变。正式项目自 21-A 以来**零新提交、零文件改动**；新仓库的创建未在正式项目产生任何提交或文件改动。

### 6.4 C-9 观测值状态（附带记录，不作裁决）

取自 v24 分支 `automation/state/state_of_record.json`（blob `66b98c7308c4f69715e447fe6df1e13dc05fb5c9`，5,520 B，与基线一致，未作任何修改）：`updated_at` 2026-12-02T00:25:00Z；`cron.observed_schedule_runs_as_of` 2026-12-02T00:20:35Z；`cron.observed_schedule_run_count` 4（运行号 204、205、212、218，结论均为 success，均针对 main HEAD `24b59e4c`）；文件内 `cron.workflow_blob_sha` 为 `209dfc7e59d945f2d5e932abba59b90420778351`——与 §6.1 实测的 main workflow blob 一致（交叉印证）。检查时刻 2026-12-02 15:20 CST：`updated_at` 距检查时刻约 6 小时 55 分，`observed_as_of` 约 6 小时 59 分，均未过期；按较早的 `observed_as_of` 为准，首次过期为 **2026-12-03 08:20:35 CST**（剩余约 17 小时）；如后续工作跨越该时间，须报告 GPT 单独裁决刷新，本报告未作任何修改。

---

## 7. 最终结论（A–D）

### A：初始化是否正式通过 — 有条件通过

实质初始化已核实通过（§1–§6：分支与树、全树 13 文件、10 文件迁移逐字节对应、冻结模块同一性、双 workflow 手动触发且已注册、零运行记录、身份门禁必填且经执行重跑验证、权限最小、仅合成数据、临时密钥无残留、零新增费用、正式项目零修改）。三项残余条件见本报告开头总表（C-22K-1 授权范围裁决、C-22K-2 扫描/推送保护核实、C-22K-3 台账补写一行），均不涉及错误代码或未授权代码；其中 C-22K-3 为文档性缺口，可随后续提交补写，不影响执行。

### B：是否具备首次云端执行条件 — 有条件具备

技术条件全部就绪：workflow 已注册（`total_count: 2`，均为 `active`）、仅手动触发、无运行记录、身份门禁必填且经执行重跑验证、权限最小（`contents: read` / `actions: read`）、仅合成数据、测试密钥运行时生成、零新增费用、正式项目零修改。待 GPT 对 C-22K-1 作出裁决、并确认 C-22K-2 的处理方式后，即具备申请首次云端执行授权的条件。**实际执行本身仍须 GPT 第二次独立明示授权（P-C5：建库授权不隐含执行授权）；本次验收未授权执行，本报告亦未触发任何 workflow。**

### C：首次执行的准确 workflow 名称、输入参数及操作步骤

**首次执行（第一步）——主验证 workflow：**

- **准确 workflow 名称**（取文件 `name:` 字段原文）：`sqlite-v1-validation (isolated, manual only)`（文件 `.github/workflows/sqlite-v1-validation.yml` L73；公开 API 注册名逐字一致，id `437953093`）。
- **输入参数**（`workflow_dispatch.inputs`，L77–82）：仅 1 个——`profile`，必填否（`required: false`），默认值 `"full"`，类型 string，描述原文 `Injection profile: full (E1-E8) | core (E3-E8 only)`。可留空取默认 `full`（E1–E8 全量），或填 `core`（仅 E3–E8）。
- **操作步骤：**
  1. **触发人**：获 GPT 执行授权后的执行方（WorkBuddy）或仓库所有者东旭本人在 GitHub 仓库 `850089545-cmyk/sqlite-v1-validation` 的 Actions 页，打开 workflow `sqlite-v1-validation (isolated, manual only)`，点击 “Run workflow”，选择分支 `main`，输入 `profile`（可留空，默认 `full`），确认运行。**本次验收未触发；触发前须另行取得 GPT 的执行授权。**
  2. **触发后观察**：Actions 运行列表出现新运行（`workflow_dispatch` 事件）；两个 job 依次执行——`inject-and-snapshot`（Job A：注入并产出快照）与 `restore-and-replay`（Job B：恢复与重放验证）；运行结束后检查 artifact `sqlite-v1-synthetic-artifacts`（应含 `snapshot.db`、`SHA256SUMS`、`synthetic-test-key.txt`，7 天保留）与 evidence 内容。
  3. **成功的判定标准**：运行结论为 Success；Job A 与 Job B 均通过；Gate 1–3 检查全部通过（含 `total_count >= 1`、artifact 身份与 SHA-256 清单校验、快照恢复验证）；`evidence.json` 完整写出且冻结模块 SHA-256 锁定匹配；无错误接受、无部分提交；运行记录与 artifact 由 Muse 独立复核后方可称为“首次云端执行通过”。

**第二步（首次执行成功之后）——跨运行检索 workflow：**

- **准确 workflow 名称**（取文件 `name:` 字段原文）：`sqlite-v1-crossrun-retrieval (isolated, manual only)`（文件 `.github/workflows/sqlite-v1-crossrun-retrieval.yml` L62；公开 API 注册名逐字一致，id `437953091`）。
- **输入参数**（L66–83）：`source_run_id`（必填，无默认值——第一步运行的 Run ID，显式指定，无自动推断）；`expected_head_sha`（必填，无默认值——源运行所基于的完整 40 位 commit SHA，应为 `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`）；`expected_snapshot_sha256`（选填，默认 `""`——快照 SHA-256，留空时仍强制执行 artifact 内 SHA256SUMS 清单校验）；`expected_workflow_name`（必填，无默认值——必须填 `sqlite-v1-validation (isolated, manual only)`，缺失/空值/不符均硬失败）。
- **操作步骤**：在同一仓库 Actions 页打开该 workflow，点击 “Run workflow”，选择分支 `main`，按上表填写四个输入，确认运行；观察 job `crossrun-retrieve-and-verify`：Gate 1–4 全部通过（源运行校验、artifact 下载、身份与 SHA-256 校验、恢复验证）且不回退为空库或当前 run 快照，方为跨运行检索验证通过。**同样须 GPT 授权后方可触发。**

### D：是否存在实际执行阻断项 — 有（条件性阻断 3 项 + 程序性前提 1 项）

| # | 阻断项 | 性质 |
|---|---|---|
| D-22K-1 | 10 文件迁移集合的授权范围待 GPT 裁决（设计 §1.2“六个文件”口径差异，即 C-22K-1）。若 GPT 认定超出授权，则为执行阻断；若认定属于授权范围，则解除。 | 条件性阻断 |
| D-22K-2 | Secret scanning 与 push protection 启用状态未核实（即 C-22K-2）。若 GPT 要求首次执行前必须启用并核实，则为执行阻断；若接受延后核查，则不阻断。 | 条件性阻断 |
| D-22K-3 | 首次云端执行本身尚未获得 GPT 授权（P-C5：建库授权不隐含执行授权）。须 GPT 第二次独立明示授权后方可 dispatch。 | 程序性前提（非技术阻断） |
| — | 22-J 报告未找到，“五项全部通过”未独立核实 | **不列为阻断**：22-K 已对关键项独立重核（10 文件 20/20 blob 一致、门禁执行重跑通过、注册与零运行经公开 API 核实），结论不依赖 22-J；但请 GPT 确认 22-J 报告的存放处或确认其为未归档的过程验收（见 §8 第 4 项） |
| — | 台账未复述 ≥90 天保留规则（C-22K-3） | **不列为阻断**：文档性缺口，规则已在设计 + README 中明确写入；可随后续提交补写一行 |

---

## 8. 需 GPT 裁决事项（5 项）

1. **C-22K-1 授权范围**：设计 §1.2 枚举“六个文件”，台账实际迁移 10 个代码文件（多出的 4 个均为 85386637 源 staging 真实文件且各有设计依据：跨运行检索 workflow 为设计 §3.2 R-C1 明确要求落地的独立文件；gate1 helper 为 Gate 1 执行脚本；secret 扫描与本地 harness 分别对应设计 §5.3 与 §6 的执行载体；差异属设计版本时序所致）。请 GPT 裁决该 10 文件集合是否属于 GPT-22-A 授权范围。
2. **C-22K-2 扫描/推送保护**：Secret scanning 与 push protection 是否须在首次云端执行前启用并核实，还是可接受延后核查（作为纵深防御，不阻塞首次执行）？核实须由有仓库管理员权限者登录设置页完成，公开 API 与未登录浏览器均无法核实。
3. **C-22K-3 台账补写**：台账补写归档分支 ≥90 天保留规则一行，或 GPT 接受设计 + README 两处写入即为充分？
4. **22-J 报告位置**：22-J 只读回读验收报告未在新仓库全树、正式项目 `docs/`、归档分支、本地工作区找到；台账 §5 提及的 "initialization report" 未给任何位置标识。请 GPT / WorkBuddy 确认 22-J 报告的准确存放处（仓库、分支、路径、提交），或确认其仅以对话形式交付、未落盘归档。在报告找到并逐项重核之前，22-K 不引用“22-J 五项全部通过”。
5. **首次云端执行授权**：22-A 仅授权建库及初始化；首次云端执行（主 workflow dispatch，进而跨运行检索 workflow）须 GPT 第二次独立明示授权。待上述裁决完成后，请 GPT 决定是否授予首次执行授权。

---

## 9. 待主会话浏览器补核事项

1. **分支页与仓库主页可视核对（可选，非必需）**：打开 https://github.com/850089545-cmyk/sqlite-v1-validation/branches ，确认页面显示恰好 `main` 与 `evidence/archive` 两个分支且均指向 `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`；打开仓库主页确认公开可访问、默认分支为 `main`。A、E 两组已用公开 API 核实上述结论，页面仅为补充佐证。
2. **Actions 页面人工复核（可选，非必需）**：打开 https://github.com/850089545-cmyk/sqlite-v1-validation/actions ，复核页面显示恰好两个 workflow（均为 `active`）且运行数为 0，与 §4.5–§4.6 的 API 证据一致。
3. **Secret scanning 与 push protection（无法用未登录浏览器核实，须管理员确认）**：设置页须登录且须仓库管理员权限，未登录浏览器任务无法查看。请主会话转请有权限者（WorkBuddy 或用户本人在 Settings → Code security and analysis）核实 `Secret scanning` 与 `Push protection` 的开启状态并告知结果；**不要用未登录浏览器任务尝试**，其必然看不到设置页。
4. **22-J 报告位置（浏览器无法解决）**：须向 GPT / WorkBuddy 核实准确存放处（见 §8 第 4 项）；A、E 两组已穷尽 GitHub 上述位置与本地工作区，均未找到。
5. **默认分支头独立核对（已由 API 闭合，仅列备查）**：B 组曾遇 `branches/main` API 返回 403，但 A、E 两组随后用 branches 列表 API 成功核实两分支均指向 `f9dfe905…`；如主会话希望再以浏览器页面复核一次分支 tip，可顺带确认。

---

## 附录 A. 协调员独立抽查记录（2026-12-02 15:35–15:40 CST）

1. **新版 Gate 1 脚本取回**：`automation/sqlite_v1_staging/gate1_source_run_check.py`，8,126 B，blob `bf1f9d95660f7f19f93af33148622962f104401d`（独立重算 = 连接器返回 = B 组记录），`py_compile` 通过。工作底稿 `22k-parts/scratch-coord/gate1_new.py`。
2. **本地正反向重跑**（合成 API 响应 JSON，见 §3.4）：6 用例全部符合预期（匹配→0、缺参数→2、空值→1、空白→1、不符→1、去空白后匹配→0）。B 组 §2.5 的执行层面缺口已闭合。
3. **PR #7 head 抽查**：`list_pull_requests`（state open）返回仅 1 个 open PR，#7，head `853866373e0e3cd77e34dde56fe5299be820aef5`，`automation/v24-review-integration`，open，`merged_at` 为空——与 D 组核实一致。
4. **四组交叉一致性**：A、B、C、E 四组独立核实的 13 文件清单、10 文件迁移 blob 表、两 workflow blob 与注册信息、冻结模块 SHA-256 逐项一致，无组间矛盾；唯一分歧点是 22-J 报告位置——A、E 两组均未找到，结论一致。

## 附录 B. 明确未核实事项汇总

1. Secret scanning 与 push protection 的启用状态（§5.6，条件 C-22K-2）。
2. 22-J 报告的位置、五项内容与声称结果（§8 第 4 项；E 组 §1–§2）。
3. 两个 workflow 的云端执行情况：新仓库运行数为 0 已核实，但 workflow 在云端的实际执行行为（首次运行是否通过）尚未发生、尚未核实——须 GPT 执行授权后方可验证。
4. 归档分支 `evidence/archive` 的保留期执行情况（≥90 天规则在文字层面已写入；保留期执行须待归档发生后核实）。
5. 正式项目 Actions 运行状态（有无在途运行、最新 schedule 运行结论）——不在 22-K 第 6 项核查范围内；D1 执行前须即时重查，不得以本报告代替。
6. 新仓库初始提交 `970b49d2…` 的具体内容未逐项核查（仅核实根目录含 58 B README 一文件；两分支共享该提交已核实）。

---

## 附录 C. 主会话浏览器补核（2026-12-02 15:30–15:31 CST，实时浏览器只读核查，未登录）

本附录由主会话追加，闭合报告 §9 第 1、2 项（分支页与仓库主页、Actions 页的可视核对）。核查方法与既往各轮一致：公开页面可见内容；未登录，不点击任何会改变状态的内容。报告正文已有附录 A（协调员抽查）与附录 B（未核实事项），故本附录编号为 C。

### C.1 分支页与仓库主页

- 分支页（`https://github.com/850089545-cmyk/sqlite-v1-validation/branches`）：恰好 **2 个分支**——默认分支 `main` 与活动分支 `evidence/archive`，无其他分支，无登录提示。分支页本身不显示提交 SHA；SHA 经主页与提交页核对：主页最新提交显示缩短 SHA `f9dfe90`，提交页地址为 `https://github.com/850089545-cmyk/sqlite-v1-validation/commit/f9dfe9059a0f48129c00990f60bd0202ff8e68e5`，完整 SHA 与基准一致；`evidence/archive` 分支页（`/tree/evidence/archive`）显示同一最新提交“Initialize SQLite V1 validation”、同一缩短 SHA `f9dfe90`，并提示“This branch is up to date with main.”——**两分支均指向 `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`**，与 §1.1 一致。
- 仓库主页：未登录完整可见，标记 **Public**，默认分支 `main`，显示“2 Branches”“0 Tags”“2 Commits”；最新提交“Initialize SQLite V1 validation”（`f9dfe90`）；顶层文件与 §1.2 一致（`.github`、MIGRATION_LEDGER.json、MIGRATION_LEDGER.md、README.md、automation；页面因目录折叠显示为 `.github/workflows` 与 `automation/sqlite_v1_staging`）。

### C.2 Actions 页

- Actions 页（`https://github.com/850089545-cmyk/sqlite-v1-validation/actions`）：左侧 Workflows 栏恰好列出 **2 个工作流**——`sqlite-v1-crossrun-retrieval (isolated, manual only)` 与 `sqlite-v1-validation (isolated, manual only)`，名称与 §4.2 逐字一致；运行总数为 **0**，页面明确显示“0 workflow runs”，正文提示“There are no workflow runs yet.”，与 §4.6 一致。
- 限定：Actions 页侧栏仅列工作流名称，**不显示 active/inactive 状态标识**，“均为 active”仍为 §4.5 的公开 API 证据，网页本身未直接标示状态。本项不因此降级——工作流数量与 0 运行数已由网页直接证实。

### C.3 主会话补核结论

- **§9 第 1、2 项已闭合**：分支数、分支名、共同提交 SHA、顶层文件、2 个工作流及 0 次运行均由可见网页印证，与审计结论一致；核查中无任何页面要求登录。
- **§9 第 3 项（Secret scanning 与 push protection）无法由浏览器解决**：设置页须登录且须仓库管理员权限，未登录浏览器必然看不到。须转请有权限者（WorkBuddy 或用户本人在 Settings → Code security and analysis）核实并告知，或请 GPT 裁决是否可延后核查（见 §8 第 2 项）。
- **§9 第 4 项（22-J 报告位置）浏览器无法解决**：须向 GPT / WorkBuddy 核实准确存放处（见 §8 第 4 项）。
- **§9 第 5 项（默认分支头）已由 API 闭合**，本次浏览器核对再次印证两分支均指向 `f9dfe905…`，无须再查。

---
*报告结束。下一步：主会话浏览器补核（§9）、附录 A 追加、归档至 `docs/gpt-muse-20261202-11-review`、等 GPT 裁决。*
