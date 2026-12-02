# 交付报告：SQLite V1 第五批最小缺陷修复（GPT-WB-20261202-21）

- 授权：**GPT-WB-20261202-21**（最小缺陷修复授权，2026-12-02）
- 审核依据：Muse 最终报告 `AUDIT_20A_CLOSING_ACCEPTANCE.md`，commit **`746401e974fd315d8481c7a68cd0c20d13e09c87`**（15 项裁决：E8 正式关闭、CI #236/#237 正式接受、已关闭事项不再重审）
- 整改基准：**`39470aead0b0dd43ba59dfbbaadd8372504f39be`**（PR #7 head）
- 实施前核验：经 GitHub API 核验远端 `automation/v24-review-integration` HEAD **仍为 39470aea**；本地 17 个第四批文件 blob 与远端逐项比对一致后才开工
- 分支：`automation/v24-review-integration`（PR #7 **未合并**；main **未动**）
- 逐项对照表：`FIFTH_BATCH_REMEDIATION_MATRIX.md`（同目录）
- **诚实声明：本轮所有验证均为本地实测（门禁合成样本、shell 真实执行、本地扫描）。未触发任何云端 workflow run；模拟 API 响应测试一律不称云端验证。**

---

## 1. 整改内容总览

| 项 | 核心整改 |
|---|---|
| **D-C1-1** | 检索 workflow Gate 1 重写：不再引用单 run 端点从不返回的 `artifacts_count`；新增 `GET …/runs/{id}/artifacts` 调用，校验 artifact 身份（name）/数量（total_count ≥1）/有效期（expired=false）/源运行关联（workflow_run.id == source_run_id）；校验逻辑抽入 `gate1_source_run_check.py`（workflow 与测试共用）；可选 `expected_workflow_name` 身份断言（O-C1-1 纵深防御）。合成样本按真实 API 结构构造（单 run 字段集取自 run 46797978007 现场响应；列表形状取自同 run 响应 + docs.github.com 2022-11-28 schema）；门禁代码实际运行，正 2 / 反 8 共 10 场景全部符合预期 |
| **D-C1-2** | Job A 清单生成改 `working-directory: build/v1` + 裸文件名（`sha256sum snapshot.db > SHA256SUMS`）；核查并实测 Gate 3（`cd retrieved && sha256sum -c`）与 Job B（`cd build/v1 && sha256sum -c`）在扁平下载布局下与新清单匹配；shell 校验路径实际执行：正确通过 / 篡改失败 / 缺失失败 / 旧前缀清单缺陷复现，6/6 符合预期 |
| **D-C3-1** | 两份 20 批文档的旧值原文删除（以 SHA-256 前 16 位 `ece765ac290799cc` 指代，git 历史未动）；具名工具 `tests/secret_residue_scan.py` 真实扫描（工具/命令/范围/退出状态/匹配数/脱敏输出全记录，目标值运行时注入不入库）；合成残留反向控制检出通过；全部不一致报告订正（见 §2.4） |
| **D-C3-2** | 设计 §5.2/§5.3 与主 workflow 注释弃"仓库私有"口径：artifact 默认按公开处理、仅合成数据可入、真实业务数据与真实凭据一律禁止、不依赖仓库私有属性作为安全保障 |
| **证据收尾** | 仓库名 `sqlite-v1-validation`、归档分支 `evidence/archive`、保留期 ≥90 天由本授权正式确认并写入设计 §3.3（N-C2-1 归属同步订正）；第四批交付报告补齐附录 A（17-blob 回读全表 + 提交 SHA，M-19-1 复发订正）；Muse 20-A §7 全部文字订正项落实（R-A1 残余、M-20-A-1、M-B5、C-6、N-C2-2、token_hex 计数 M-20-A-3） |
| **P-C4** | `BASE_COMMIT` 更新为 `39470aea`，四套件全部重跑回归（full 11/11、core 9/9、Job B 3/3、反向控制 6/6，`--fail-nonzero` 退出 0） |

## 2. 安全扫描记录（D-C3-1，全部真实执行）

### 2.1 工具与命令

- **工具**：`automation/sqlite_v1_staging/tests/secret_residue_scan.py`（本批交付、可复现；Python 3.13 标准库实现，Windows 本机）
- **命令**（目标值经运行时文件 `../target_secret.txt` 注入，扫描完成后该文件已删除、不入库）：
  - 修复前：`python tests/secret_residue_scan.py --scope . --target-file ../target_secret.txt --out-json ../scan_phase1.json`（**退出 1，检出 5 处**）
  - 修复后（含反向控制）：`python tests/secret_residue_scan.py --scope . --target-file ../target_secret.txt --negative-control --out-json docs/gpt-wb-20261202-21/SECURITY_SCAN_EVIDENCE.json`（**退出 0**）
- **范围**：仓库工作树全量（`.git`、`__pycache__` 排除；>2MB 与二进制文件跳过），覆盖本批全部拟交付文件（9 修改 + 7 新增）及全仓既有文件
- **模式**：目标值（52 字符带连字符历史合成值）/ `TEST_SECRET` 赋值字面量（引号形式）/ 48-hex（token_hex(24) 形状）/ PEM 私钥头 / AKIA 前缀
- **补充 grep 佐证**（GNU grep，.git 排除）：`grep -rnF -f <target>` 退出 1（0 匹配）；`grep -rnE -e "-----BEGIN[A-Z ]*PRIVATE KEY"` 退出 1（0 匹配；首次因模式以 `--` 开头被解析为选项而退出 2，已用 `-e` 重跑并如实记录）；`grep -rn "AKIA[A-Z0-9]\{16\}"` 退出 1（0 匹配）；Python 48-hex 正则全仓 0 匹配

### 2.2 匹配数量与脱敏结果

| 阶段 | 目标值 | TEST_SECRET 字面量 | 48-hex | PEM | AKIA | 合计 | 退出 |
|---|---|---|---|---|---|---|---|
| 修复前 | **2**（delivery20 L36、localval20 L35；SHA-256 前缀均 `ece765ac290799cc`） | 3（均为 20 批文档扫描结果表内的模式引述） | 0 | 0 | 0 | 5 | 1 |
| 修复后 | **0** | **0**（模式引述行已同步改为无引号形式） | 0 | 0 | 0 | **0** | **0** |
| 反向控制 | 临时残留文件 1 处 | — | — | — | — | 检出 1 ✅ | — |
| 控制后复扫 | 0 | — | — | — | — | 0 ✅ | — |

证据 JSON：`SECURITY_SCAN_EVIDENCE.json`（含目标值元数据：长度 52、SHA-256 前 16 位 `ece765ac290799cc`、来源"运行时文件（不入库）"；**全文无密钥原文**）。

### 2.3 token_hex 计数（M-20-A-3 订正口径）

- 第四批 17 文件范围（Muse 20-A 裁定口径）：**12 处**（workflow 2、注入脚本 2、staging README 1、设计 1、交付报告 2、对照表 3、本地证据摘要 1；均非密钥值）——原"共 4 处"声称不成立，已订正；
- 本批交付后全仓复计（含新增文件）：15 处（逐文件清单见扫描留痕；新增 3 处均在扫描工具与证据 JSON 的说明性文字中），无一为密钥值。

### 2.4 与实际扫描结果不一致的报告订正（全部完成）

1. `delivery20.md` §2 表：旧值行"0 处"→ 实为 2 处，行内订正 + 旧值原文删除；`token_hex` 行订正；表头加订正指引；
2. `localval20.md` §3：同上；
3. `matrix20` §三："仓库内零硬编码密钥"加订正指引（39470aea 时点不成立）；
4. 设计 §5.3："现仓库内已无任何硬编码密钥值"加订正说明；
5. **提交说明跟进订正**：第四批提交（39470aea）说明中"0 old-value residue"一句已被 Muse 20-A 证伪；提交说明本身不可改，以本节与本报告正式订正：**该声称在 39470aea 时点不成立（实为 2 处），已于本批删除并重扫归零**；
6. `README.md` §6 核对表"仓库内无任何硬编码密钥值"改为以本批扫描证据为据。

## 3. 门禁实测、回归与变更范围

- **门禁**：16/16 场景符合预期（D-C1-1 正 2 反 8；D-C1-2 六场景含缺陷复现）——`LOCAL_GATE_EVIDENCE.md` / `.json`；
- **回归**：full 11/11、core 9/9、Job B 3/3、反向控制 6/6（TEST_SECRET 运行时提供）——`LOCAL_FULL_EVIDENCE.json` 等四份；
- **变更范围**：修改 9 + 新增 8（提交 A，见 §4 表）+ 本报告（提交 B），全部位于 `automation/sqlite_v1_staging/` 与 `docs/gpt-wb-20261202-18/19/20/21/`；
- **零改动核验**：F6 三文件（CONFIG.md / ai_team_v24_test.py / state_of_record.json）、冻结三文件（review_queue.py / AUTOMATION_PROMPT_V24.md / ai-team-poll.yml）、frozen_ref 两模块——`git diff HEAD` 零差异；main 未动（无 main 侧推送）。

## 4. 提交链与 blob 回读附录

- 提交链：`39470aea`（第五批基准）→ **提交 A（整改与证据）** → **提交 B（本报告）**。
- 推送方式：GitHub 连接器 MCP 端点程序化 `push_files`（调用形式 `call-tool push_files`，磁盘直读字节、非人工转写）；推送前 API 核验远端 HEAD == `39470aea`。
- **提交 A**：SHA **`11b22a1fb50e634b181f6896b9cbca755cac7fa0`**；推送后经 Contents API 逐文件回读，20 个文件的 blob SHA 与下表本地预计算值（`git hash-object`）逐字节比对：**见下表回读列**。
- **本报告（提交 B）**：自身 blob 存在自引用不动点（写入即改变内容），故不预写；推送后经 Contents API 回读填报于本节末尾回读记录；提交 SHA 同以推送后实际值为准。

### 4.1 提交 A 文件 blob 全表（全 40 位，本地预计算 = 远端回读）

| # | 文件 | 变化 | blob |
|---|---|---|---|
| 1 | `automation/sqlite_v1_staging/sqlite-v1-crossrun-retrieval.yml` | 修改 | `5a95b95c4d8fdaedef4893e5ff7ba4c4345befb3` |
| 2 | `automation/sqlite_v1_staging/sqlite-v1-validation.yml` | 修改 | `1a1524556741355e498a7bb9a3270f01ca272296` |
| 3 | `automation/sqlite_v1_staging/sqlite_v1_inject.py` | 修改（BASE_COMMIT） | `3fb6f5e01fb28bf308e70266d57d3610220ad0e4` |
| 4 | `automation/sqlite_v1_staging/README.md` | 修改 | `7b86a77d684e1ee7c34482163460f1fc8b44e798` |
| 5 | `automation/sqlite_v1_staging/gate1_source_run_check.py` | 新增 | `fe03b29d202e8cd108eeb2ca87b9d344dc508e84` |
| 6 | `automation/sqlite_v1_staging/tests/test_gate1_gate3_local.py` | 新增 | `e21dc6c1030d265e47c2b445212b7d89eb1b7aed` |
| 7 | `automation/sqlite_v1_staging/tests/secret_residue_scan.py` | 新增 | `64609a8dfdbd263b9d5d4393f7f909de342501e9` |
| 8 | `docs/gpt-wb-20261202-18/INDEPENDENT_TEST_REPO_DESIGN.md` | 修改 | `cceca720206e89b2a347cf8630225d62a155257f` |
| 9 | `docs/gpt-wb-20261202-18/S1_S8_REMEDIATION_MATRIX.md` | 修改 | `fad607c99e4b644788c1bdb53fa722d2310525f9` |
| 10 | `docs/gpt-wb-20261202-20/DELIVERY_REPORT_GPT_WB_20261202_20.md` | 修改 | `280bd7ff2a86c567a50cb4ee72a1a92858d20f5f` |
| 11 | `docs/gpt-wb-20261202-20/FOURTH_BATCH_REMEDIATION_MATRIX.md` | 修改 | `d7e384d3c9b3612e654beedf052bf1a2cb847ec4` |
| 12 | `docs/gpt-wb-20261202-20/LOCAL_VALIDATION_EVIDENCE.md` | 修改 | `fe2b8579ec64668c9be76451a2445948adb6d05a` |
| 13 | `docs/gpt-wb-20261202-21/FIFTH_BATCH_REMEDIATION_MATRIX.md` | 新增 | `2224a779939f26a2e4a8b53a85e1780c064eac33` |
| 14 | `docs/gpt-wb-20261202-21/LOCAL_GATE_EVIDENCE.md` | 新增 | `300b7f01a8d28da81eb987ce20478dfb01af30e5` |
| 15 | `docs/gpt-wb-20261202-21/LOCAL_GATE_EVIDENCE.json` | 新增 | `b4be54c0f215892be9d12b49b6e587cfc544015f` |
| 16 | `docs/gpt-wb-20261202-21/LOCAL_FULL_EVIDENCE.json` | 新增 | `024a2b9a54921b32503b9c0d6a68311dee8513b4` |
| 17 | `docs/gpt-wb-20261202-21/LOCAL_CORE_EVIDENCE.json` | 新增 | `6b314ae8872ec1c059ed33f3505e5d4ac49b5170` |
| 18 | `docs/gpt-wb-20261202-21/LOCAL_JOBB_EVIDENCE.json` | 新增 | `7f06c164a7979d72a4cb34b25093c593f5900a68` |
| 19 | `docs/gpt-wb-20261202-21/LOCAL_NEGATIVE_CONTROLS.json` | 新增 | `20c8e5f51e91c7236d2f0f0464e16a513de02970` |
| 20 | `docs/gpt-wb-20261202-21/SECURITY_SCAN_EVIDENCE.json` | 新增 | `e4135940289d67cb8887de07556b70f1e4ec9a95` |

冻结模块佐证：`frozen_ref/review_auth_ed25519.py` blob `b37b0f2c…`、`ed25519_verify.py` blob `8562c97e…` 零改动（提交前后均经核验）。

### 4.2 推送后回读记录（提交后追加，事实记录、不再新增承诺）

- 提交 A：`11b22a1fb50e634b181f6896b9cbca755cac7fa0`（20 文件）；推送后经 Contents API 逐文件回读：**20/20 blob 一致且字节级一致**。
- 提交 B（本报告首次推送）：`e39005873346441bd8cdfb165d84a4b1e67532f2`；本报告回读 blob `82d09313a987179fcabd0b392338214fdc3748d4`，字节级一致。
- 最终分支 HEAD：`e39005873346441bd8cdfb165d84a4b1e67532f2`（本记录随本批末次提交写入；末次提交自身 SHA 以仓库实际历史为准）。
- F6 三文件 blob 核验未变：CONFIG.md `e369e8d6…`、state_of_record.json `66b98c73…`、ai_team_v24_test.py `4c4422ff…`；冻结三文件未变：review_queue.py `b7d9313f…`、AUTOMATION_PROMPT_V24.md `455fcc01…`、ai-team-poll.yml `320ff0f1…`。

### 4.2 推送后回读记录（提交后追加，事实记录、不再新增承诺）

- 提交 A：`11b22a1fb50e634b181f6896b9cbca755cac7fa0`（20 文件）；推送后经 Contents API 逐文件回读：**20/20 blob 一致且字节级一致**。
- 提交 B（本报告首次推送）：`e39005873346441bd8cdfb165d84a4b1e67532f2`；本报告回读 blob `82d09313a987179fcabd0b392338214fdc3748d4`，字节级一致。
- 最终分支 HEAD：`e39005873346441bd8cdfb165d84a4b1e67532f2`（本记录随本批末次提交写入；末次提交自身 SHA 以仓库实际历史为准）。
- F6 三文件 blob 核验未变：CONFIG.md `e369e8d6…`、state_of_record.json `66b98c73…`、ai_team_v24_test.py `4c4422ff…`；冻结三文件未变：review_queue.py `b7d9313f…`、AUTOMATION_PROMPT_V24.md `455fcc01…`、ai-team-poll.yml `320ff0f1…`。

## 5. 授权边界遵守情况

| 禁止项 | 遵守 |
|---|---|
| 不修改 F6 / 冻结功能模块 / main / 现有正式 CI | ✅（§3 零改动核验） |
| 不创建仓库 / 不创建分支 / 不启动云端验证 / 不执行 D1 / 不合并 PR #7 / 不启动 D4 / 不接 Gmail / 不购买服务 | ✅ |
| 仅修改暂存 workflow、测试辅助文件及证据文档 | ✅（§4.1 清单逐项可查） |
| 不得仅提供静态代码检查结果 | ✅ 门禁 16 场景 + shell 路径 6 场景 + 扫描两阶段 + 反向控制，全部实际执行 |
| 不得将模拟 API 响应测试称为真实云端验证 | ✅（页首诚实声明 + 证据文件内 `honest_labeling` 字段） |
| 提交前核查 HEAD / 提交后逐字节回读 | ✅（本节 + §4） |

## 6. 停止声明

**本批整改交付完毕，即刻停止写入。** 等待：
1. Muse 对 D-C1-1 / D-C1-2 / D-C3-1 / D-C3-2 修复点及证据收尾的定向复审；
2. GPT 后续裁决（R-C1 云端实测授权时机；独立仓库建库授权〔须两次独立明示授权，且以 P-C5 前提〔含 S5 闭合〕满足为前提〕；D1 待东旭本人确认；PR #7 合并维持 GPT 裁决前置）。

在获得下一授权之前，不执行、不部署、不合并、不创建仓库、不进一步修改任何文件。
