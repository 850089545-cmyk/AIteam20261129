# S1–S8 逐项整改对照表（GPT-WB-20261202-18）

- 审核依据：Muse 最终报告 `AUDIT_17A_SUPPLEMENTARY_FINAL.md`，commit `e89e182e3de8209b5ef1ac5472859a7c1a886574`。
- 整改基准：`8dba29d882b807ecf7af265c5243c21ed404c326`（实施前经 GitHub 连接器核验远端 HEAD 仍为该值）。
- 授权：GPT-WB-20261202-18，仅测试分支暂存材料与书面设计。
- 本地验证：合成数据，full 9/9、Job B 3/3、反向控制 5/5（均 `--fail-nonzero` 退出 0）。
- 边界：未改真实冻结模块、未改 F6、未改 main、未合并 PR #7、未创建独立测试仓库、未启动云端 SQLite。

---

## S1 — 快照静默覆写为空库

| 项 | 内容 |
|---|---|
| Muse 裁定 | workflow `.backup` 步骤引用 `build/v1/validated.db`，脚本从不写入 out-dir；sqlite3 CLI 静默创建空库并把真实快照（20,480 字节、5 nonce）覆写为 4,096 字节空库，后续步骤仍全绿——一次"全绿"运行产生零证据。 |
| 整改前 | `sqlite-v1-validation.yml` 第 58 行：`sqlite3 build/v1/validated.db ".backup build/v1/snapshot.db"`；脚本只写 `out_dir/snapshot.db`。 |
| 整改后 | ① 删除该 `.backup` 步骤；② 注入脚本独占产出 `snapshot.db`（`VACUUM INTO`，20,480 字节 / 5 nonce）；③ 新增 **S1 门禁**步骤：`test -s` + `PRAGMA integrity_check=ok` + 真实表结构断言 + **精确 5 行 nonce**，任一不满足即 `exit 1`。 |
| 证据 | `sqlite-v1-validation.yml` S1 gate 步骤；`/tmp/v1full/snapshot.db` 本地 20,480 字节 SHA-256 `be41bf8f…`；Job B V1 断言 `nonce_rows=5 (expected 5)`。 |
| 判定 | 已整改，错误必然导致失败。 |

## S2 — Job B 恒真断言

| 项 | 内容 |
|---|---|
| Muse 裁定 | V1 断言 `n >= 0`（恒真）、V2 接受 `{accepted, rejected}` 任一结果（恒真）、V3 为字面 `True`；实测 3/3 在零行空快照上通过。 |
| 整改前 | `run_verify()` 三条 `results.append(...)` 全部恒真。 |
| 整改后 | **V1**：冻结模块 SHA 匹配 + 文件非空 + 真实表结构（`nonces`/`idem` 列名精确）+ 完整性 + **精确行数**；**V2**：已知 nonce 重放必须 `False` + 未知 nonce 必须 `True` + idem 命中必须 `False` + 行数约束 `expected+1`；**V3**：观测 nonce 集合与期望集合精确相等（missing/extra 均为空）+ 告警必须为 `None` + 全部期望 nonce 重放拒绝。新增 `--negative-controls` 模式。 |
| 反向验证 | 空库 / 损坏（非 DB 字节）/ 错数据 / 截断四类坏快照：各 3/3 检查 FAIL；valid-control 0/3 FAIL。本地 `NEG EXIT=0`（5/5 通过）。 |
| 证据 | `sqlite_v1_inject.py::verify_snapshot` / `run_negative_controls`；`/tmp/v1neg/negative_controls.json`；Job B 新增 S2 步骤。 |
| 判定 | 已整改，恒真断言已替换为可伪断言并有反例证据。 |

## S3 — 未引用真实冻结模块

| 项 | 内容 |
|---|---|
| Muse 裁定 | 所谓"冻结代码原样"测试从不引用 `review_auth_ed25519.py` / `PersistentStore`；自造表名 `nonce_store`/`idem_store`、无 `synchronous=FULL`；E3–E8"证据级"分级不成立。 |
| 整改前 | 脚本自写 `register_nonce`/`register_idem`，表 `nonce_store`/`idem_store`，仅 `journal_mode=WAL`。 |
| 整改后 | ① 新增 `frozen_ref/` 逐字节副本（SHA `61655d32…` / `638822e8…`，`cp` + `sha256sum` + `cmp` 校验）【订正指引，GPT-WB-20261202-20/R-A3：此处的「逐字节副本」指**与 07-report 分支已审核原件逐字节一致**；原始本地出处 `wb-work/antiforgery-impl/` 未获独立核实，完整口径见第二批交付报告附录 A 与 `docs/gpt-wb-20261202-19/S3_EVIDENCE_CORRECTION.md`】；② `from review_auth_ed25519 import PersistentStore` 直接导入；③ 运行期断言真实表 `nonces` 列 `[nonce,kid,task,review_round,registered_at]`、`idem` 列 `[k,record,accepted_at]`、`synchronous=2 (FULL)`、`journal_mode=wal`；④ 证据 JSON 记录 SHA 与 `sha256_locked_match=true`。 |
| 真实模块定位 | 原路径 `wb-work/antiforgery-impl/review_auth_ed25519.py`（位于另一工作区 `2026-12-02-03-21-33`）【订正指引，GPT-WB-20261202-20/R-A3：同一性标准实为 **07-report 分支已审核原件**；该路径为所称原始出处，未获独立核实】；生产仓库内本不存在该模块，故以 SHA 锁定逐字节副本方式引用，未修改原文件。 |
| 证据 | `/tmp/v1full/evidence.json`：`frozen_module.sha256=61655d32…`、`sha256_locked_match=true`、`table_columns` 为真实列名、`synchronous_is_FULL=true`。 |
| 判定 | 已整改，E3–E8 与 Job B 为真实模块证据；E1/E2 仍诚实标注机制模拟。 |

## S4 — E1/E2 故障窗口与 delay_hook

| 项 | 内容 |
|---|---|
| Muse 裁定 | E1/E2 走同一代码路径（子进程总在 `INSERT` 后写 marker），E1 窗口从未行使；`delay_hook` 为死代码。 |
| 整改前 | `CHILD_CODE` 固定顺序 `BEGIN → INSERT → marker → sleep → COMMIT`；`delay_hook` 参数从未被传入。 |
| 整改后 | ① `CHILD_CRASH` 按 `window` 显式分叉：`begin-insert`（E1）在 `BEGIN` 后、`INSERT` 前注入；`insert-commit`（E2）在 `INSERT` 后、`COMMIT` 前注入；② 双 marker `enter(t0)`/`armed(t1)` + `sleep(delay)`；③ 父进程实测 `t1-t0 >= 0.8×delay` 才 SIGKILL；④ 证据记录窗口、marker、实测延迟。 |
| 本地证据 | E1 `window=begin-insert`，`delay_hook_seconds=0.3019`；E2 `window=insert-commit`，`delay_hook_seconds=0.3016`（设定 0.30）。两例均 PASS，崩溃后无部分行、integrity ok、nonce 可重新提交。 |
| 判定 | 已整改，窗口区分且 hook 有效。 |

## S5 — E3–E8 缺失与编号错位

| 项 | 内容 |
|---|---|
| Muse 裁定 | 方案稿 E3（COMMIT 后崩溃）、E4（正常重启）、E5/E6（8 进程并发）、E8（磁盘满）缺失；编号与判据错位（原脚本 E3=重放拒绝、E4=idem 命中、E5=快照保留、E6=恢复后重放）。 |
| 整改后（按冻结方案原编号） | **E3** post-commit 子进程 SIGKILL → COMMIT 已落盘、nonce 存在、重放拒绝；**E4** 真实 `PersistentStore` 重开 → `snapshot()` 逐键一致、全部重放拒绝；**E5** 8 进程争用同一 nonce → 恰好 1 接受、DB 1 行；**E6** 8 进程同一 idem 键不同 nonce → 恰好 1 接受、DB 1 行；**E7** 旧快照恢复（见 S6）；**E8** query-only DB → 写失败异常、harness 映射拒绝、无已接受状态。另保留 **REBUILD** 演练（idem 从 review.json 重建、nonce 不重建、损失窗口标注）。 |
| 本地证据 | full 档 9/9 PASS（E3–E8 + REBUILD + E1/E2）。 |
| 判定 | 已整改，编号与判据对齐冻结方案。 |

## S6 — E7 告警预设冒充验证

| 项 | 内容 |
|---|---|
| Muse 裁定 | E7 断言被平凡化：告警只是 dict 字面量，`alert["action"].startswith(...)` 恒真；且原脚本把 `fconn` 误用为 fresh 副本，"rejected"结论不成立。 |
| 整改后 | ① 取自真实两次快照的 nonce 集合差集：`forgotten = live - restored_set`、`retained = live ∩ restored_set`；② `build_stale_restore_alert()` 仅在 `forgotten` 非空时生成，字段全部来自观测（数量/样本/保留数/快照 SHA）；③ 断言 `forgotten == post_nonces`、保留 nonce 全部拒绝、告警字段与观测一致；④ **无损失对照组**：快照在全部注册之后拍摄 → `fresh_forgotten=[]` 且 `fresh_alert=None`，证明非硬编码；⑤ 诚实记录遗忘 nonce 在 store 层为 UNKNOWN（损失窗口，C-4 暂定），协议层须重新验证。 |
| 本地证据 | E7 `observed_forgotten_count=2`、`snapshot_sha256=33a97b2d…`、`no_loss_control_alert=null`，PASS。 |
| 判定 | 已整改，告警由真实观测触发且有对照组。 |

## S7 — 快照机制不一致

| 项 | 内容 |
|---|---|
| Muse 裁定 | 快照机制不一致（`VACUUM INTO` 与 `.backup` 并存），选型依据未说明。 |
| 整改后 | 统一为 **`VACUUM INTO`**（脚本内单一机制）；workflow 全程无 `.backup`；证据 JSON 顶层 `snapshot_mechanism.selected` 与 rationale 固化；README §4.1 写明四条选型依据（消除 S1 故障类、一致性紧凑性、确定性、运行期可断言）。冻结方案 §1.2/§4.2 的 `.backup` 为部署期运维工具，与本测试快照机制区分，频率仍 C-4 暂定。 |
| 证据 | `evidence.json` `snapshot_mechanism.selected="VACUUM INTO"`；workflow S1 gate 注释。 |
| 判定 | 已整改，机制统一且依据书面化。 |

## S8 — 独立测试仓库书面设计缺失

| 项 | 内容 |
|---|---|
| Muse 裁定 | 独立测试仓库书面设计缺失：代码进入方式、跨运行持久化检索机制、SHA 锁定与记录方式、公开仓库防泄露书面规则均未提交。 |
| 整改后 | 提交 `docs/gpt-wb-20261202-18/INDEPENDENT_TEST_REPO_DESIGN.md`，含：§1 代码进入方式（一次性导入、禁自动同步、不复制生产数据）、§2 代码 SHA 锁定（锁定对象/清单/运行期复核/漂移处置）、§3 跨运行快照恢复（单一机制、artifact 检索、完整性门禁、L-9 证据机制、反例保证）、§4 权限与费用控制、§5 数据隔离与防泄露书面规则（L-10）、§6 证据追溯链、§7 不越界声明。 |
| 边界 | **书面设计，不创建仓库、不启动云端验证**。 |
| 判定 | 已整改，设计完整且符合禁止项。 |

---

## 汇总

| 项 | 状态 | 关键证据 |
|---|---|---|
| S1 | ✅ | 删除 `.backup` + S1 门禁 + 20,480B 快照 |
| S2 | ✅ | 3 条可伪断言 + 4 类坏快照 FAIL + valid PASS |
| S3 | ✅【订正指引 R-A3】 | SHA 锁定真实模块导入 + 真实表/PRAGMA 断言；✅ 限于「与 07-report 已审核原件逐字节一致」口径（原始本地出处未获独立核实），见下注 |
| S4 | ✅ | E1/E2 分叉窗口 + 实测 delay 0.3019/0.3016s |
| S5 | ✅ | E1–E8 按原编号补齐 + 9/9 本地通过 |
| S6 | ✅ | 观测差集告警 + 无损失对照组 |
| S7 | ✅ | VACUUM INTO 单一机制 + 选型依据 |
| S8 | ✅ | 独立测试仓库书面设计（未创建仓库） |

> **订正注（R-A3，GPT-WB-20261202-20）**：本表 S3 行汇总表与正文中原有的**无条件 ✅**须按下述口径限定：S3 的技术同一性标准为 07-report 分支已审核原件（blob `b37b0f2c…`/`8562c97e…`，引入提交 `6a2c938a…`/`f287b7f2…`），frozen_ref 副本与其逐字节一致；**原始本地出处 `wb-work/antiforgery-impl/` 未获独立核实**，属已记录的证据边界。原文保留不改，完整降级口径见第二批交付报告附录 A。
>
> **订正注补充（GPT-WB-20261202-20；归属与计数订正见下句，M-20-A-1，GPT-WB-20261202-21）**：~~Muse 19-A（`dc5933a0`）对第二批 S1–S8 的最终结论为：7 项满足、S3/S5 部分满足~~【M-20-A-1 订正】原句归属与计数均误：**"7 项满足、S3/S5 部分满足"系 Muse 18-A（`0bad4e4d`）对第二批 S1–S8 的验收 tally（经 GPT-WB-20261202-19 裁决引用：5 项关闭 + S3/S5 等部分满足项转入第三批）**；Muse 19-A（`dc5933a0`）是第三批验收报告，未对第二批另行给出 tally。本表写于第三批整改前，反映当时的整改完成度；后续批次的最终验收结论以 Muse 各批次报告为准。

**本轮整改不涉及**：D8 文字问题、`risk_ref` 说明、`queue_json_version` 字段、CI 动态统计（列入后续维护清单）。
