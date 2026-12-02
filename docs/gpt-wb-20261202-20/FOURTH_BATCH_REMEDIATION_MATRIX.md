# GPT-WB-20261202-20 第四批定向收尾整改对照表

- 授权：**GPT-WB-20261202-20**（定向收尾整改，2026-12-02）
- 审核依据：Muse 最终报告 `AUDIT_19A_BATCH3_ACCEPTANCE.md`，commit **`dc5933a0450292f942981bae7a0fe6254e541d08`**（13 项正式裁决）
- 整改基准：**`ccc536914ccaf5209428584abce683bc95550358`**（PR #7 head；实施前经连接器 `list_commits` 核验远端 HEAD 仍为该值）
- 原则：仅整改授权清单内的定向事项；已关闭事项不重新开发；F6/冻结功能模块/main/现有 CI workflow 零改动
- 本地合成验证：full 11/11、core 9/9、Job B 3/3、反向控制 6/6（均 `--fail-nonzero` 退出 0）

---

## 一、E8 最终闭合（R-B0 / R-B1 / M-B1 / M-B2）

| 项 | Muse 19-A 判据 | 本轮整改 | 实测结果 |
|---|---|---|---|
| **R-B0**（必须，(d) 唯一阻塞项） | 删除 `EnospcFault.__init__` 的 `PRAGMA journal_mode=DELETE` 切换；订正 docstring 不实前提（"max_page_count requires rollback-journal mode"）；重跑 full 确认 E8b 仍通过 | ✅ 切换一行已删（`sqlite_v1_inject.py` `EnospcFault.__init__`）；类 docstring 全文重写，写明该前提经 Muse 分项 B P1/P7 与协调员独立探针证伪，E8b 全程保持生产一致的 `journal_mode=wal` | E8b PASS；evidence 新增字段 `journal_mode_at_fault="wal"`；错误仍为真实 `OperationalError: database or disk is full` |
| **R-B1**（建议随 R-B0 补入） | (i) 多行事务在封顶下失败后无部分行；(ii) 恢复后探测 nonce 接受、随后重放拒绝——两项断言补入 `e8b_enospc_isolated_failclosed`，使 CI 证据自包含 | ✅ 两条断言已补入：`BEGIN IMMEDIATE` + 两条大行 INSERT 在 SQLITE_FULL 处中止后 rollback，断言 multi 行零残留；`cleanup()` 后断言探测接受一次、同 nonce 重放 `False`。**【订正 M-B5】原行“且 fill 行计数不变”措辞与代码不符：`fill_rows_before/after` 仅被计算、未纳入断言条件；实际断言的是 multi 行零残留（填充行不受后一事务回滚影响）** | 断言全部通过；detail 含 `multi-row transaction atomic …=True`、`probe replay then rejected=True`；evidence 新增 `multi_tx_error` 字段 |
| **M-B1** | 文件头 docstring 残留 progress-handler 旧表述 | ✅ 文件头第四批说明改写为 `PRAGMA max_page_count` 机制 | — |
| **M-B2** | E8a detail "no partial commit" 过度声明 | ✅ 改为 "no accepted state (single-row write; multi-row atomicity is asserted in E8b)" | — |
| 回归证据 | — | full 档重跑 | **11/11 PASS**；`LOCAL_FULL_EVIDENCE.json`（SHA-256 `557c25d5…`） |

## 二、R-C1：跨运行检索可执行实现

| 项 | Muse 19-A 判据 | 本轮整改 |
|---|---|---|
| R-C1 | 新增独立检索 workflow 文件（或加入主 workflow），含 `source_run_id` 输入、job 级 `actions: read`、run-id + token 下载、四重校验；写明与主 workflow 关系 | ✅ 新增 `automation/sqlite_v1_staging/sqlite-v1-crossrun-retrieval.yml`（**暂存不激活、不注册**）：① `workflow_dispatch` 必填输入 `source_run_id` + `expected_head_sha`（40 位），**无"最新成功 run"推断路径**；② 顶层 `permissions: contents: read` + `actions: read`（最小必需，无任何写权限）；③ Gate 1 源运行校验（exists/completed/success/head_sha 精确匹配/artifacts 存在，API 实现）；④ Gate 2 `download-artifact@v4` 带 `run-id` + `github-token`（无 run-id 只能读当前 run 会冒充跨运行，故 run-id 硬性必填）；⑤ Gate 3 artifact 身份 + `sha256sum -c` + 可选声明快照 SHA 比对；⑥ Gate 4 真实冻结模块 `--verify-against` 恢复验证；⑦ 四道 Gate 任一失败即显式 FAIL + 非零退出，**绝不回退为空库或当前 run 快照**（文件头与各 Gate 双重声明）；⑧ 文件头写明与主 workflow 的关系、共同 R-D2 互斥路径与 P-C5 前提 |

## 三、R-C3：测试密钥运行时临时生成（实际改码）

| 项 | Muse 19-A 判据 | 本轮整改 |
|---|---|---|
| 脚本 | 从环境变量读取，**无默认值回退硬编码** | ✅ 新增 `_load_test_secret()`：`os.environ.get("TEST_SECRET")`，缺失即 stderr 明确报错并 `SystemExit(1)`；可执行代码内原明文字面量已删除。**【订正指引 R-21 / D-C3-1】**原行尾“仓库内零硬编码密钥”声称在 39470aea 时点不成立：旧固定合成值原文（SHA-256 前 16 位 `ece765ac290799cc`）存在于第四批两份文档各 1 处；已于 GPT-WB-20261202-21 批次删除并重扫（0 残留，具名工具+反向控制，见 `docs/gpt-wb-20261202-21/SECURITY_SCAN_EVIDENCE.json`） |
| workflow | 运行时生成（`token_hex`）写入 runner 环境，不入库、不进日志 | ✅ 主 workflow Job A 新增生成步骤：`python -c "import secrets; print(secrets.token_hex(24))"` → `::add-mask::` → `GITHUB_ENV`；值不回显；Job B 经 7 天临时 artifact 内合成密钥文件同 run 传递（合成派生种子、非生产凭据、仓库私有，注释与 README 双重说明） |
| 提交前扫描留痕（R-C7） | 扫描结果记录于提交说明 | ✅ 已执行（详见交付报告 §2）。**【订正指引 R-21 / D-C3-1】**该轮扫描为断言式结果表，无工具名/命令/范围/原始输出，不可复现；提交说明中“0 旧值残留”一句已被 Muse 20-A 证伪（提交说明不可改，以本轮跟进文档订正）。21 批次已重扫并存证 |
| 平台推送保护 | 留待建库后核查 | 按授权记为建库后核查项（写入设计 §7） |
| 设计声称订正 | 不得再声称未实现之事 | ✅ 设计 §5.3 重写为"已实现"口径；19 批交付报告 P-C3 行加订正指引 |

## 四、R-C2：长期证据归档落点（设计 + 暂存实现，不创建仓库/分支）

| 项 | 执行方提议（GPT-WB-20261202-20 批次落实）；仓库名与保留期已由 **GPT-WB-20261202-21 正式确认**（N-C2-1 归属订正） | 落实位置 |
|---|---|---|
| 仓库名称 | `sqlite-v1-validation`（GPT-WB-20261202-21 正式确认，不再“暂定”；建库仍须 P-C5 前提满足后另行授权） | 设计 §1.1、§3.3 |
| 归档分支 | `evidence/archive`，按验收批次 + run-id 目录区分 | 设计 §3.3 新表：`evidence/archive/<验收批次>/<source_run_id>/` |
| 责任分工 | WorkBuddy 生成脱敏证据 → Muse 独立审核 → GPT 批准归档 | 设计 §3.3 新表（三步缺一不可，GPT 批准前不写入） |
| 保留期限 | 临时 DB 7 天；长期脱敏报告及哈希至项目结束后 ≥90 天 | 设计 §3.3（90 天为确定值，不再写"建议"） |
| 归档五要素 | 代码版本、源运行编号、快照哈希、恢复验证结果、审核结论 | 设计 §3.3 新表逐项列出 |
| 重建证据边界 | 可用于长期追溯，不冒充原始 DB、不替代跨运行恢复验证 | 设计 §3.3 新表明确 |
| 本轮边界 | 仅落实设计及暂存实现 | ❌ 未创建仓库、❌ 未创建 evidence/archive 分支 |

## 五、R-C4：P-C5 前提明文复述

| 项 | GPT-20 要求 | 落实 |
|---|---|---|
| P-C5 | **S1–S7 相关阻断项全部关闭且经 Muse 复审后，方可申请建库及执行授权** | ✅ 设计 §7 第 1 条明文复述（含 S1/S2/S4/S6/S7 与 S3 已裁决关闭、S5 与 E8 闭合状态以 Muse 各批次验收为准、R-B0 已完成并附重跑证据的引用） |

## 六、证据与文字订正（R-A3 / R-A4 / R-A5 及残留）

| 项 | Muse 19-A 判据 | 本轮整改 |
|---|---|---|
| **R-A3**（主要残余） | 第二批矩阵 S3 §与汇总表 L97 的无条件 ✅ 未订正 | ✅ `S1_S8_REMEDIATION_MATRIX.md`：S3 行、真实模块定位行、汇总表 S3 行各加【订正指引】，表后追加统一订正注（同一性标准 = 07-report 已审核原件、原始本地出处未获独立核实）；另加 Muse 19-A 对第二批 7 满足 + S3/S5 部分满足的最终结论注。**原文保留**（脚注/指引方式） |
| **R-A4** | 附录降级方式定性待 GPT；只读正文者仍见无条件 ✅ | ✅ 按本轮授权"正文对应位置标明订正指引"处理：第二批交付报告 §2 表格 S3 行与 §4 "`cmp` 校验一致"行各加行内订正指引（指向附录 A A.1），原文保留 |
| **R-A5** | 时间戳说明三处内在矛盾（"更早"工作区、实现时段、归档先后 hedge） | ✅ `S3_EVIDENCE_CORRECTION.md` §3 全文订正：删除全部时间先后推断；明确标注未知事项（实现时点未知、两工作区先后未知、本地操作时点未知）；不编造解释；新增第 5 点 R-A5 订正说明记录本次修改 |
| **R-C5** | 注入脚本 docstring L37–38 旧口径 | ✅ 脚本头 S3 段改为 07-report 已审核原件标准表述（含引入提交号与证据边界） |
| **R-C6** | `localval19.md` §3 快照 SHA `056ef646…` 与归档证据 `5c4ced9a…` 不一致 | ✅ 订正为归档值 `5c4ced9ad2cf…`，并注明原因（初稿取自未归档的中间运行，最终归档 JSON 出自其后另一次完整复跑；以归档 JSON 为准，中间运行作废） |
| **R-A1/R-A2** | README §3/§6 未加限定措辞 | ✅ README 文件表 frozen_ref 行与核对表末行改为"与已审核原件逐字节一致；原始本地出处未获独立核实"口径 |
| **M-19-1** | 19 批交付报告承诺的 14-blob 回读附录缺失 | ✅ 追加附录 B：完整提交链 + 14 实改文件 blob 全 40 位表（与 Muse 19-A §5.1 独立重算值交叉印证）+ 冻结模块/F6 未变佐证（仅追加，不改原文） |
| **M-B1/M-B2** | 见 §一 | ✅ 已改 |

## 七、边界遵守核对

| 禁止/边界项 | 遵守 |
|---|---|
| 不重新打开已关闭事项、不重复全面验证 | ✅ 仅做定向整改；E1–E7/S1/S2/S4/S6/S7 判据未重做 |
| 不修改已验收 F6 | ✅ CONFIG.md / state_of_record.json / ai_team_v24_test.py 零改动（diff 核验） |
| 不修改冻结功能模块 | ✅ frozen_ref 两模块文件零改动（blob 不变） |
| 不修改正式 main 及现有 CI workflow | ✅ 仅推送 `automation/v24-review-integration`；main 上 ai-team-poll.yml 未动 |
| 不创建独立仓库 / 不创建 evidence/archive 分支 | ✅ 仅书面设计 |
| 不启动云端 SQLite | ✅ 无任何 run 触发 |
| 不执行 D1、不合并 PR #7、不启动 D4、不接 Gmail、不购买服务 | ✅ |
| 提交前核查 HEAD | ✅ 开工前连接器核验远端 HEAD == `ccc53691` |
| 提交后逐字节回读 | ✅ 见交付报告 §4 与 §6 附录 A（17-blob 全表 + 提交 SHA `39470aea`；附录 A 系 21 批次补齐，订正 M-19-1 复发） |
| 新检索 workflow 不激活 | ✅ 暂存目录内，GitHub 不注册 |
