# SQLite V1 隔离验证 — 暂存材料（GPT-WB-20261202-18 第二批整改；GPT-WB-20261202-19 第三批增补；GPT-WB-20261202-20 第四批收尾）

> **状态：仅暂存待审，未激活、未执行、未上云。**
> 本目录文件是 GPT-WB-20261202-17 准备的暂存材料，经 Muse 最终报告
> `AUDIT_17A_SUPPLEMENTARY_FINAL.md`（commit `e89e182e`）S1–S8 裁定后，由
> **GPT-WB-20261202-18** 授权第二批整改（基准 `8dba29d8`，实施前已核验远端 HEAD）；再经 Muse
> 验收报告 `AUDIT_18A_BATCH2_ACCEPTANCE.md`（commit `0bad4e4d`）裁定后，由
> **GPT-WB-20261202-19** 授权第三批定向整改（基准 `e006e152`，实施前已核验远端 HEAD 仍为该值）；
> 再经 Muse 最终报告 `AUDIT_19A_BATCH3_ACCEPTANCE.md`（commit `dc5933a0`）裁定后，由
> **GPT-WB-20261202-20** 授权第四批定向收尾（基准 `ccc53691`，实施前已核验远端 HEAD 仍为该值）；
> 再经 Muse 最终报告 `AUDIT_20A_CLOSING_ACCEPTANCE.md`（commit `746401e9`，15 项裁决：E8 正式关闭、CI #236/#237 正式接受）裁定后，由
> **GPT-WB-20261202-21** 授权第五批最小缺陷修复（基准 `39470aea`，实施前已核验远端 HEAD 仍为该值；D-C1-1/D-C1-2/D-C3-1/D-C3-2 + 证据收尾）。
> **本目录不在 `.github/workflows/` 内，GitHub 不会注册或触发其中任何 workflow；执行须待 Muse 复审通过 + GPT 后续指令。**

## 1. 授权与裁决状态

- 授权链：GPT-WB-20261202-14（方案）→ Muse 审核 → GPT-WB-20261202-16（修订）→ Muse 差异审核通过 →
  GPT-WB-20261202-17（第一批执行，停止执行并上报）→ Muse 最终报告 `e89e182e`（S1–S8）→
  GPT-WB-20261202-18（第二批整改）→ Muse 验收报告 `0bad4e4d`（7 满足 + S3/S5 部分满足；E8 缺口；P-C1–P-C5）→
  GPT-WB-20261202-19（第三批定向整改）→ Muse 最终报告 `dc5933a0`（不通过-有条件：R-B0/R-C1/R-C2/R-C3/R-C4 + R-A3/A4/A5）→
  GPT-WB-20261202-20（第四批定向收尾）→ Muse 最终报告 `746401e9`（收尾定向验收：E8 可关闭，D-C1-1/D-C1-2/D-C3-1 阻断，D-C3-2 须订正）→
  **GPT-WB-20261202-21（第五批最小缺陷修复，本轮）**。
- 第四批整改范围：R-B0（E8b 删除 journal_mode=DELETE 切换，全程 WAL）+ R-B1（多行事务原子性与恢复后重放拒绝断言）；
  R-C1（新增独立跨运行检索 workflow 文件，暂存不激活）；R-C3（测试密钥运行时生成实际改码）；R-C2（长期归档落点：
  `sqlite-v1-validation` 仓库 `evidence/archive` 分支）；R-C4（P-C5 前提明文复述）；R-A3/R-A4/R-A5（证据订正）；
  R-C5/R-C6/R-C7、R-A1/R-A2、M-19-1、M-B1/M-B2（文字与文档残留订正）。
- 第二批授权边界（原文内化）：仅测试分支暂存材料与书面设计；不修改真实冻结功能模块；不修改已验收 F6；
  不修改 main、不合并 PR #7；不创建独立测试仓库、不启动云端 SQLite；不启动 D4、不接 Gmail、不购买服务。
- D8 文字问题、`risk_ref` 说明、`queue_json_version` 字段、CI 动态统计列入后续维护清单，本轮不单独修改。

## 2. workflow_dispatch 默认分支注册限制 — 维持停止执行决定

**已核实**：`workflow_dispatch` 的 workflow 文件必须存在于默认分支（main）才会被注册；仅存在于非默认分支不会出现在列表，也无法经 REST API dispatch。

**处置**：在**不修改 main** 的前提下本 workflow 无法注册与触发。按授权**停止执行环节**，交付物为暂存材料本身，等待 GPT 裁决：
- (a) 授权将 workflow 单提交加入 main（独立于 `ai-team-poll.yml`，回滚 = 删除该文件）；或
- (b) 改用其他不触碰 main 的触发宿主（另行设计并重新送审）。

`ai-team-poll.yml` 虽已在 main 注册且含 `workflow_dispatch`，但执行的是入队扫描逻辑，**不得**借道复用。

## 3. 文件清单

| 文件 | 用途 | 激活后目标路径 |
|---|---|---|
| `sqlite-v1-validation.yml` | 验证 workflow（workflow_dispatch 仅手动；`contents: read`；Job A 注入+快照+**S1 快照门禁**+**R-C3 运行时生成合成测试密钥**，Job B 恢复+真实断言+**S2 反向控制**） | `.github/workflows/sqlite-v1-validation.yml` |
| `sqlite-v1-crossrun-retrieval.yml` | **R-C1 跨运行检索 workflow**（第四批新增，暂存不激活；第五批 D-C1-1 修复）：显式 `source_run_id` 校验（源运行状态/代码 SHA/**artifacts 列表端点：身份+数量+有效期+源运行关联，不依赖不存在的 `artifacts_count` 字段**）+ SHA-256 校验（**D-C1-2：裸文件名清单匹配扁平下载布局**）+ 恢复验证；仅 `contents: read` + `actions: read`；任何失败即停、不回退为空库或当前 run 快照 | `.github/workflows/sqlite-v1-crossrun-retrieval.yml` |
| `gate1_source_run_check.py` | **Gate 1 门禁辅助脚本**（第五批新增，D-C1-1）：workflow 与本地测试共用同一份校验逻辑（run 元数据四项 + artifacts 列表端点：total_count/name/expired/workflow_run.id） | 同目录（随仓库检出） |
| `tests/test_gate1_gate3_local.py` | **门禁本地实测 harness**（第五批新增）：Gate 1 以符合真实 GitHub API 响应结构的合成样本执行正反 10 场景；Gate 3/Job B 实际执行 shell 校验路径 6 场景（通过/篡改/缺失 + 旧清单缺陷复现）。**本地门禁实测 ≠ 云端验证**（无任何 workflow run 被触发） | 同目录 | 
| `tests/secret_residue_scan.py` | **密钥残留扫描工具**（第五批新增，D-C3-1）：目标值经运行时注入不落库；脱敏输出（SHA-256 前缀）；支持合成残留反向控制 | 同目录 |
| `sqlite_v1_inject.py` | 故障注入与验证脚本：**直接导入 SHA 锁定的真实冻结模块**；E1–E8 + 重建演练；负向控制；失败非零退出 | `automation/sqlite_v1_staging/sqlite_v1_inject.py`（随仓库检出） |
| `frozen_ref/review_auth_ed25519.py` | 真实冻结模块逐字节副本（SHA-256 `61655d32…`），S3 要求直接引用而非重写仿造。**口径（R-S3/R-A1 订正）**：与 07-report 分支已审核原件逐字节一致；原始本地出处（`wb-work/antiforgery-impl/`）未获独立核实 | 同目录（随仓库检出） |
| `frozen_ref/ed25519_verify.py` | 上述模块的纯 Python 依赖副本（SHA-256 `638822e8…`）。**口径（R-A1 订正）**：与 07-report 分支已审核原件逐字节一致；原始本地出处（`wb-work/antiforgery-impl/`）未获独立核实 | 同目录 |
| `frozen_ref/FROZEN_MODULE_SHA256.json` | SHA 锁定清单：原始路径、SHA、字节数、表结构、PRAGMA、边界声明 | 同目录 |
| `E1E2_SIMULATION_LABELING.md` | E1/E2 插桩副本差异清单、E1/E2 窗口区分、证据效力分级标注 | 同目录 |

## 4. S1–S8 整改落地对照（详见 `docs/gpt-wb-20261202-18/S1_S8_REMEDIATION_MATRIX.md`）

| 项 | Muse 裁定问题 | 本轮整改 |
|---|---|---|
| S1 | workflow 的 `.backup` 引用脚本从不写入的 `validated.db`，静默创建空库并覆写真实快照 | 删除该步骤；快照由注入脚本以 VACUUM INTO 产出；新增 S1 门禁（非空 + 真实表结构 + 精确 5 行），空/错快照必然红 |
| S2 | Job B V1–V3 恒真（V1 `n>=0`、V2 接受任一结果、V3 字面 `True`） | 改为可伪断言：V1 精确行数+SHA+表结构+完整性；V2 已知 nonce 拒重放 + 未知 nonce 接受 + idem 命中拒绝 + 行数约束；V3 观测 nonce 集合精确匹配；`--negative-controls` 证明空/损坏/错数据/截断四类坏快照均 FAIL |
| S3 | 所谓"冻结代码原样"从不引用真实模块，自造表名 `nonce_store`/`idem_store`、无 `synchronous=FULL` | `frozen_ref/` SHA 锁定逐字节副本，`from review_auth_ed25519 import PersistentStore` 直接导入；运行期断言真实表 `nonces`/`idem` 列名与 `synchronous=2(FULL)`；E1/E2 之外全部为真实模块证据。**同一性标准（R-S3 订正，GPT-WB-20261202-19）**：与 07-report 分支已审核原件逐字节一致；**原始本地出处未获独立核实**，完整说明见 `docs/gpt-wb-20261202-19/S3_EVIDENCE_CORRECTION.md` |
| S4 | E1/E2 走同一代码路径，E1 窗口从未行使；`delay_hook` 为死代码 | 子进程按 `window` 参数分叉：E1 在 `BEGIN IMMEDIATE`→`INSERT`、E2 在 `INSERT`→`COMMIT`；enter/armed 双 marker 实测延迟 ≥0.8×delay 才 SIGKILL，证明 hook 有效注入点 |
| S5 | E3–E6/E8 缺失、编号与判据错位 | 按冻结方案原文编号补齐：E3 COMMIT 后崩溃、E4 正常重启、E5/E6 8 进程争用、E7 旧快照、E8 写失败 fail-closed；另附 REBUILD 演练。**第三批增补（R-E8a/E8b）**：E8 拆为 E8a（只读，保留）/ E8b（ENOSPC 隔离模拟，真实 SQLITE_FULL，宿主磁盘不填满）/ E8c（测试调用层显式 rejected 映射并实测，**非生产调用层**）；M1：Job B 异常一律转为显式 FAIL 证据 + 非零退出 + 必写 evidence.json（新增旧表结构反向控制场景） |
| S6 | E7 告警为预设 dict 字面量 | 告警由真实观测集合差集生成（`forgotten`/`retained` + 快照 SHA）；另设"无损失"对照组，证明无遗忘时不产生告警（非硬编码） |
| S7 | 快照机制不一致（`VACUUM INTO` 与 `.backup`） | 统一为 `VACUUM INTO`（选型依据见 §4.1）；workflow 不再出现 `.backup` |
| S8 | 独立测试仓库书面设计缺失 | `docs/gpt-wb-20261202-18/INDEPENDENT_TEST_REPO_DESIGN.md`（代码 SHA 锁定、跨运行快照恢复、权限、费用控制、数据隔离、证据追溯） |

### 4.1 快照机制选型依据（S7）

选择 **`VACUUM INTO`**（脚本内、单一机制），理由：
1. **消除 S1 故障类**：`.backup` 版本依赖第二个 DB 路径（`validated.db`），路径不存在时 sqlite3 CLI 静默建空库；`VACUUM INTO` 只从已打开的真实连接导出，无"第二个路径"就没有静默覆写入口。
2. **一致性与紧凑性**：`VACUUM INTO` 在单条语句内产出已提交、紧凑、可校验的快照，不依赖外部 CLI 版本。
3. **确定性**：脚本独占产出 `snapshot.db`，workflow 只做门禁、SHA 与上传，职责单一。
4. **运行期可断言**：脚本记录 `snapshot_mechanism.selected`，证据 JSON 与 workflow 注释一致。

冻结方案 §1.2/§4.2 所述的 `sqlite3 .backup` 为**部署期运维工具**，与本验证脚本内的测试快照机制不同；该运维快照频率/保留仍为 C-4 暂定，本轮不批准生产部署。

## 5. 验证范围与诚实标注

- **E1/E2 = 机制模拟验证（插桩副本，已区分窗口）**：`mechanism-simulation-instrumented-copy`。
- **E3–E8 + 重建演练 + Job B = 真实冻结模块验证**：`evidence-grade-real-module`（直接导入 SHA 锁定模块）。
- 验证的是代码持久性语义 + 备份/恢复流程，**不是生产宿主持久性**；「机制在云端隔离环境工作」≠「生产部署已验证」。
- E7 旧快照恢复：快照后的 nonce 遗忘属**预期**；告警由观测生成；协议层 fail-closed 需重新验证，损失窗口受快照节拍约束（C-4 暂定）。
- 灾后重建演练：从 review.json 条目重建 idem 库，nonce 不重建、损失窗口如实标注。

## 6. 安全约束核对表（Muse 审核检查点）

- [x] 触发器仅 `workflow_dispatch`，无 push/schedule（两个 workflow 文件均如此；检索 workflow 额外要求显式 `source_run_id`）
- [x] 顶层 `permissions: contents: read`；检索 workflow 仅额外追加 `actions: read`（跨 run 下载 artifact 的最小必需权限）
- [x] `actions/upload-artifact`：`retention-days: 7`，path 白名单 = 合成 DB + SHA256SUMS + 合成测试密钥（R-C3 同 run 传递；合成派生种子、非生产凭据；**D-C3-2：仓库为公开仓库，artifact 默认按公开处理、仅合成内容、不依赖仓库私有属性作为防线**）
- [x] **R-C3：测试密钥运行时临时生成（实际改码实现）**：脚本从环境变量读取（无硬编码回退，缺失即报错）；workflow `token_hex` 生成、`::add-mask::` 掩蔽、不回显日志/Step Summary；**D-C3-1 订正：仓库内无硬编码密钥值的声称以 21 批次具名工具扫描 + 反向控制为据（旧值原文 2 处已于 21 批次从交付文档删除）**
- [x] 无付费资源调用（ubuntu-latest 免费额度，标准 actions）
- [x] 不写入仓库任何文件（无 git add/commit/push 步骤）
- [x] artifacts 公开可下载声明已写入步骤输出（内容仅合成数据）
- [x] 冻结模块与已审核原件逐字节一致（同一性标准为 07-report 原件；原始本地出处未获独立核实），SHA 锁定 + 运行期复核，不修改原模块

## 7. 回滚

验证 workflow 为独立文件：删除 `.github/workflows/sqlite-v1-validation.yml` 即完全回滚；全部状态在 runner 内，零仓库写入、零生产影响。本暂存目录的删除亦零影响。
