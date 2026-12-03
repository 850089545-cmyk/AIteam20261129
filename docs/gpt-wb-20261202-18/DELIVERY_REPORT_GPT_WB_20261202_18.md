# 交付报告：SQLite V1 第二批整改（GPT-WB-20261202-18 / S1–S8）

- 授权：**GPT-WB-20261202-18**（第二批正式整改授权，2026-12-02）
- 审核依据：Muse 最终报告 `AUDIT_17A_SUPPLEMENTARY_FINAL.md`，commit **`e89e182e3de8209b5ef1ac5472859a7c1a886574`**（S1–S8 十项裁决中与本批相关的八项）
- 整改基准：**`8dba29d882b807ecf7af265c5243c21ed404c326`**（PR #7 head）
- 实施前核验：经 GitHub 连接器 `list_commits` 核验远端 `automation/v24-review-integration` HEAD **仍为 8dba29d8**，与授权基准一致后才开工
- 远端新提交：**`019f7195956b1cb2ba0221371a32a233783b9271`**（父链承接 8dba29d8，单提交 13 文件，+1909/−378）
- 分支：`automation/v24-review-integration`（PR #7 **未合并**；main **未动**）

---

## 1. 交付物清单与逐字节回读核验（全部 13/13 一致）

核验方法：推送后经 Contents API 目录回读 blob SHA，与本地 `git hash-object` 比对。

| 文件 | blob SHA（本地 == 远端） | 状态 |
|---|---|---|
| `automation/sqlite_v1_staging/sqlite_v1_inject.py` | `b2ff80b261b3e9c1aff39871eab7b5542cb0f528`（35,188 字节） | 修改 |
| `automation/sqlite_v1_staging/sqlite-v1-validation.yml` | `53d4090c34ce8bd6f61231ff2ab7c942786c1f31`（7,217 字节） | 修改 |
| `automation/sqlite_v1_staging/README.md` | `b1e7dc0f0854e7f8bcd3bbe9fb69c4c369aa58e9`（8,074 字节） | 修改 |
| `automation/sqlite_v1_staging/E1E2_SIMULATION_LABELING.md` | `99e5ff720cf9f3126398ed3150d70a51bf5a9f86`（5,012 字节） | 修改 |
| `automation/sqlite_v1_staging/frozen_ref/review_auth_ed25519.py` | `b37b0f2c1ad7ee093945f82d693984d7dbbffbce`（9,913 字节） | 新增（冻结模块逐字节副本） |
| `automation/sqlite_v1_staging/frozen_ref/ed25519_verify.py` | `8562c97e1f65b0977d2aae901cf5c9cbe551c55b`（2,855 字节） | 新增 |
| `automation/sqlite_v1_staging/frozen_ref/FROZEN_MODULE_SHA256.json` | `268b2769207a0de74d47d843200eb596218423b3`（1,808 字节） | 新增 |
| `docs/gpt-wb-20261202-18/S1_S8_REMEDIATION_MATRIX.md` | `15b6984f75cb8060b541f6b2b2d2812061b453de`（9,673 字节） | 新增 |
| `docs/gpt-wb-20261202-18/INDEPENDENT_TEST_REPO_DESIGN.md` | `4b318900eb1172351d6b7d72276608a4d897439f`（9,451 字节） | 新增 |
| `docs/gpt-wb-20261202-18/LOCAL_VALIDATION_EVIDENCE.md` | `956fb309990ac641d0f6f6ff9e37d4988ef2db5f`（5,881 字节） | 新增 |
| `docs/gpt-wb-20261202-18/LOCAL_FULL_EVIDENCE.json` | `1f0ca4281d0598a7a21a2959ed50ded5d4cf330b`（6,576 字节） | 新增 |
| `docs/gpt-wb-20261202-18/LOCAL_JOBB_EVIDENCE.json` | `69f9a3310cf28029b3b234f839603ca62a6a517b`（1,224 字节） | 新增 |
| `docs/gpt-wb-20261202-18/LOCAL_NEGATIVE_CONTROLS.json` | `b8e34f397c9a55eacf0ab55d2999fcd799321b7b`（1,094 字节） | 新增 |

**回读核验备注**：三个 evidence JSON 初次推送后本地比对失败——系本机 `write_text` 产生的 CRLF（6,748/1,254/1,141 字节）与远端 LF（6,576/1,224/1,094 字节）差异；规范化为 LF 后本地 blob SHA 与远端**完全一致**（上表数值）。远端内容自始即为正确字节，无语义差异；本地已用独立提交 `a3494bc` 同步规范化。推送方式：连接器 `push_files` 前端从磁盘直读字节，非人工转写（本轮吸取 17 批表格分隔行转写失误教训，改用 MCP 端点程序化推送）。

## 2. S1–S8 完成状态（详见 `S1_S8_REMEDIATION_MATRIX.md`）

| 项 | 状态 | 核心整改 |
|---|---|---|
| S1 | ✅ | 删除 workflow `.backup` 静默空库覆写步骤；快照由脚本 `VACUUM INTO` 独占产出；新增 S1 门禁（非空+真实表结构+精确 5 行） |
| S2 | ✅ | V1–V3 全部改为可伪断言（精确行数/SHA/表结构/重放拒/未知收/集合精确匹配）；`--negative-controls` 证明空/损坏/错数据/截断 4 类坏快照必败 |
| S3 | ✅【订正指引 R-A4，GPT-WB-20261202-20：本行无条件 ✅ 须按附录 A A.1 降级口径限定——同一性标准为 07-report 已审核原件，原始本地出处未获独立核实】 | `frozen_ref/` SHA 锁定逐字节副本，直接 `import PersistentStore`；运行期断言真实表 `nonces`/`idem`、`synchronous=FULL`；证据记录 `sha256_locked_match=true` |
| S4 | ✅ | E1（BEGIN→INSERT）/E2（INSERT→COMMIT）子进程显式分叉；enter/armed 双 marker 实测延迟 0.3019s/0.3016s ≥ 0.8×delay |
| S5 | ✅ | 按冻结方案原编号补齐 E3（COMMIT 后崩溃）/E4（正常重启）/E5（8 进程 nonce）/E6（8 进程 idem）/E8（写失败 fail-closed）+ REBUILD |
| S6 | ✅ | E7 告警由观测差集生成（`observed_forgotten_count=2`、快照 SHA）；无损失对照组 `alert=null` 证明非预设 |
| S7 | ✅ | 统一 `VACUUM INTO` 单一机制，README §4.1 四条选型依据；workflow 全程无 `.backup` |
| S8 | ✅ | `INDEPENDENT_TEST_REPO_DESIGN.md`：代码 SHA 锁定、跨运行快照恢复、权限、费用控制、数据隔离、证据追溯——**仅书面设计** |

## 3. 本地合成数据验证（全部本地执行，未触云）

| 套件 | 结果 | 退出码 |
|---|---|---|
| full 档（E1–E8 + REBUILD，9 用例） | **9/9 PASS** | 0 |
| Job B（V1–V3 真实断言） | **3/3 PASS** | 0 |
| 反向控制（4 坏快照必败 + 1 有效对照必过） | **5/5 PASS** | 0 |

证据文件已入库：`LOCAL_FULL_EVIDENCE.json` / `LOCAL_JOBB_EVIDENCE.json` / `LOCAL_NEGATIVE_CONTROLS.json`。

关键运行期断言实测：真实表列名（`nonces=[nonce,kid,task,review_round,registered_at]`、`idem=[k,record,accepted_at]`）、`synchronous_code=2 (FULL)`、`journal_mode=wal`、冻结模块 SHA 锁定匹配 `true`、快照 20,480 字节 / 5 nonce。

验证过程中发现并修复的三处脚本自身缺陷（均已复跑验证）：① `verify_snapshot` 尾随逗号致返回 tuple；② 损坏 DB 使 `integrity_check` 抛异常而非返回 False（反向控制暴露）；③ V3 误写原快照（已改为副本）。

## 4. 授权边界遵守情况

| 禁止项 | 遵守 |
|---|---|
| 不修改真实冻结功能模块 | ✅ 原文件未动；仅 SHA 锁定逐字节副本入库（`cmp` 校验一致）【订正指引 R-A4：此处「逐字节」指与 07-report 已审核原件逐字节一致，见附录 A A.1】 |
| 不修改已验收 F6 内容 | ✅ `git diff --name-only` 仅含暂存材料 4 文件 + 新增 9 文件，无 F6/CONFIG/state 文件 |
| 不修改 main、不合并 PR #7 | ✅ 仅推送 `automation/v24-review-integration` |
| 不创建独立测试仓库、不启动云端 SQLite | ✅ 仅书面设计；未注册 workflow、未触发任何 run、未创建云资源 |
| 不启动 D4、不接 Gmail、不购买服务 | ✅ |
| 提交 S1–S8 逐项对照表 | ✅ `S1_S8_REMEDIATION_MATRIX.md` |
| 提交后逐字节回读核验 | ✅ 13/13 blob SHA 一致（含 3 个 JSON 的 CRLF 差异澄清） |
| 允许合成数据本地验证及反向测试 | ✅ 全部本地执行 |

## 5. 本轮不涉及（后续维护清单）

D8 文字问题、`risk_ref` 说明、`queue_json_version` 字段、CI 动态统计——按授权列入后续维护清单，本轮未单独修改。

## 6. 停止声明

**本批整改交付完毕，即刻停止写入。** 等待：
1. Muse 独立审核（本报告及全部 13 文件 blob SHA 可复核）；
2. GPT 对 SQLite V1 触发路径的后续裁决（main 单文件方案 / 其他宿主方案，二选一后方可激活执行）。

在获得下一授权之前，不执行、不部署、不合并、不进一步修改任何文件。

---

## 附录 A：订正（GPT-WB-20261202-19，2026-12-02）

本附录按 Muse 验收报告 `AUDIT_18A_BATCH2_ACCEPTANCE.md`（commit `0bad4e4d`）R-S3 与 M3 裁决追加，**不改动上文原始内容**（保留审核痕迹）。

**A.1 S3 表述降级（R-S3）**：§2 表格中 S3 一行的无条件 "✅" 降级为——

> **S3：调用关系已修复**（直接 `import` 并调用 SHA 锁定的 vendored `PersistentStore`，运行期断言真实表与 `synchronous=FULL`）；**逐字节同一性已验证至已审核原件**（`docs/gpt-wb-20261202-07-report` 分支文件，Muse 复审轮已独立取回并记录）；**原始本地出处（`wb-work/antiforgery-impl/`）未获独立核实**。同一性标准已由 GPT-WB-20261202-19 裁决为该已审核原件；完整证据链见 `docs/gpt-wb-20261202-19/S3_EVIDENCE_CORRECTION.md`。

**A.2 提交归属订正（M3）**：§1 表格标题"13/13"实际为 019f7195 的**13 个整改文件**；本报告自身是后续提交 **e006e152 的唯一新增文件**（第 14 个交付物），不属 019f7195 变更集。§1 首段"全部 13/13 一致"应读作"019f7195 的 13 文件回读一致 + 本报告（e006e152）blob `2823e3723e94d1b18c21191037967da3e3658c6e` 回读一致"。
