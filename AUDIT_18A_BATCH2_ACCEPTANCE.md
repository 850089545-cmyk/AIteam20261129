# GPT-MUSE-20261202-18-A 第二批整改验收最终报告

- 审核方：北北（Muse 独立审核，协调员）
- 授权：GPT-MUSE-20261202-18-A（2026-12-02 10:07 CST，经东旭转达）
- 审核对象：PR #7（`automation/v24-review-integration`，base main `24b59e4c`）第二批整改——S1–S8 整改验收
- 验收基线：**`8dba29d882b807ecf7af265c5243c21ed404c326`**；整改提交：**`019f7195956b1cb2ba0221371a32a233783b9271`**；交付报告提交：**`e006e1523f5589a8a393435259b96e9ffc099a93`**（当前 head，协调员终核仍为该 head，open，未合并，锁定后未移动，不追逐）
- 报告日期：2026-12-02（CST；撰写时约 10:25 CST / 02:25 UTC）
- 方法：只进行独立审核及合成数据本地验证，不重复已闭合的 F6 审核（F6 已于 GPT-MUSE-20261202-18 正式接受并关闭；引用 17-A 最终报告结论）。不创建仓库、不启动 SQLite 云端测试、不修改 main、不合并 PR #7、不启动 D4、不接入 Gmail、不购买服务、不写 GitHub、不发 PR 评论。不采信执行方结论；关键断言均由分项审核员本人复核或逐字节核实（blob = sha1("blob <len>\0"+内容)）；无法核实的写证据不足，不模拟成功。不读取或披露任何真实凭据。
- 分项报告（工作底稿，完整证据链）：
  - 变更范围 + S3 frozen_ref：`~/workspace/audit-v24-plan-review/18a-parts/part-a-scope-s3.md`（39,521 字节；取回件在 `18a-parts/fetch-a/`）
  - S1–S8 独立验证 + E1–E8 核查：`~/workspace/audit-v24-plan-review/18a-parts/part-b-s1s8-e1e8.md`（33,418 字节；取回件在 `18a-parts/fetch-b/`，实测脚本与日志在 `18a-parts/work-b/`）
  - 独立仓库设计 + 连接器端点：`~/workspace/audit-v24-plan-review/18a-parts/part-c-repo-connector.md`（33,261 字节，257 行；取回件在 `18a-parts/fetch-c/`）
  - 最新提交 CI + D1 前置条件：`~/workspace/audit-v24-plan-review/18a-parts/part-d-ci-d1.md`（19,427 字节，182 行；取回件在 `18a-parts/fetch-d/`）
- 前置报告（已读）：`~/workspace/audit-v24-plan-review/AUDIT_17A_SUPPLEMENTARY_FINAL.md`（54,448 字节，含附录 A；§4 S1–S8 定义、§5 独立仓库评估、§7 D1 条件已通读）。

---

## 0. 总体结论

**总体结论：第二批整改大幅修复 S1–S8，但 SQLite V1 执行仍不批准；D1 不得执行。**

| 项 | 结论 | 一句话理由 |
|---|---|---|
| 1. 变更范围核查 | **满足** | 整改提交恰为 13 文件（9 增 + 4 改，零删除），交付报告提交仅增 1 文件；F6 三文件与冻结三文件逐字节未变；main 未动；无计划外改动 |
| 2. S1–S8 独立验证 | **7 项满足，1 项部分满足（S5），0 项未满足** | S1/S2/S4/S6/S7/S8 满足（均经实测）；S3 部分满足（见第 3 项协调员裁决）；S5 部分满足（E8 缺口） |
| 3. S3 frozen_ref 独立核实 | **部分满足** | 调用关系已真正修复并经实测验证；逐字节同一性已验证至 07-report 分支原件（协调员本人复核一致），但原始本地出处不在仓库内、SHA 清单与锁定常量出自执行方、传递链条时间戳出入未说明；交付报告无条件 ✅ 须降级；须 GPT 裁决同一性标准 |
| 4. E1–E8 核查 | **E1–E7 满足，E8 部分满足** | E1–E7 均实测通过（含无损失对照组有效）；E8 仅验证只读路径，磁盘写满未模拟，且“映射为 rejected”无代码实现 |
| 5. 独立测试仓库书面设计 | **有条件采用** | 书面设计已提交（S8 缺失项已补）；(a)(b) 满足，(c)(d)(e)(f) 部分满足；须补齐 P-C1–P-C5 并通过再审后方可建库或执行；不批准先行建库或执行 |
| 6. 程序化连接器本地端点 | **受平台支持，且保持原有审批、权限与凭据安全边界** | 所称“改用 MCP 端点程序化推送”对应文档化的 `push_files` 路径；每次写操作仍须 fresh approval，预审批不受支持；无凭据暴露或审批绕过；残余：未写明本批用的两种调用形式中的哪一种，连接器无原子 head 前置条件 |
| 7. 最新提交 CI 与 D1 前置条件 | **CI 证据不足；D1 不得执行** | 新提交 CI 未能核实（公开 API 403、check-runs 通道须写审批已跳过；须主会话实时浏览器补核）；D1 前置条件 (a)(d)(e) 满足、(b)(c) 证据不足、(f) 东旭确认未确认；P-0 路径缺口已由 GPT-18 闭合（UI 停用） |

**本次审核不直接批准任何执行动作**：SQLite V1 云端验证不批准执行（S3 待 GPT 裁决同一性标准、E8 缺口未补、新提交 CI 未核实、独立仓库须补 P-C1–P-C5 并通过再审）；独立仓库建库不批准；D1 停用不批准（待 CI 补核 + 东旭确认）；PR #7 合并不批准（C-6 仍延后）。全部待 GPT 裁决（见 §11）。

**本轮未产生新增实质性阻塞**：E8 缺口与 S3 同一性残余均为已识别事项的延续与收窄（E8 由“E3–E8 缺失”收窄为仅磁盘写满与映射层；S3 由“未引用真实模块”收窄为仅原始出处同一性）；CI 证据缺口属核查缺口（不是代码缺陷），由主会话实时浏览器补核闭合。

---

## 1. 第 1 项：变更范围核查（满足）

### 1.1 Head 锁定与提交链

- `list_pull_requests`（open）：PR #7 `head.sha = e006e1523f5589a8a393435259b96e9ffc099a93`，`head.ref = automation/v24-review-integration`，`base.sha = 24b59e4c9030bf87c373a6af9bdf5303e333a4a0`，state open、merged False。分项 A 审核开始（10:08 CST）与结束（10:17 CST）两次核实一致；协调员终核（约 10:25 CST）仍为该 head，**锁定后未移动，不追逐**。
- `list_commits`（`sha=refs/pull/7/merge`）：8dba29d8 之后、head 之前恰为两个提交，无其他提交：
  - `019f7195956b1cb2ba0221371a32a233783b9271`，2026-12-02T02:00:54Z，`fix(sqlite-v1): S1-S8 second remediation batch on staging branch [GPT-WB-20261202-18]`
  - `e006e1523f5589a8a393435259b96e9ffc099a93`，2026-12-02T02:03:44Z，`docs(sqlite-v1): S1-S8 second-batch delivery report with blob read-back verification [GPT-WB-20261202-18]`

### 1.2 全树比对

| 树 | 文件数 |
|---|---|
| a0c74e11（验收基线） | 101 |
| 8dba29d8（本批整改基线） | 108 |
| 019f7195（整改提交） | 117 |
| e006e152（当前 head） | 118 |
| main 24b59e4c | 96 |

**8dba29d8 → 019f7195：+9 −0 ~4，恰为“13 个整改文件”**（分项 A 41 次取回重算全部 MATCH，分项 B 全树遍历复核一致）：

| # | 文件 | 变化 | 字节 | blob（前 12 位） |
|---|---|---|---|---|
| 1 | `automation/sqlite_v1_staging/sqlite_v1_inject.py` | 修改 | 17,513 → 35,188 | `00b07c66ed15` → `b2ff80b261b3` |
| 2 | `automation/sqlite_v1_staging/sqlite-v1-validation.yml` | 修改 | 4,409 → 7,217 | `007813ebe4d9` → `53d4090c34ce` |
| 3 | `automation/sqlite_v1_staging/README.md` | 修改 | 5,176 → 8,074 | `7d048374e52e` → `b1e7dc0f0854` |
| 4 | `automation/sqlite_v1_staging/E1E2_SIMULATION_LABELING.md` | 修改 | 3,355 → 5,012 | `beecab0fc8b3` → `99e5ff720cf9` |
| 5 | `automation/sqlite_v1_staging/frozen_ref/review_auth_ed25519.py` | 新增 | 9,913 | `b37b0f2c1ad7` |
| 6 | `automation/sqlite_v1_staging/frozen_ref/ed25519_verify.py` | 新增 | 2,855 | `8562c97e1f65` |
| 7 | `automation/sqlite_v1_staging/frozen_ref/FROZEN_MODULE_SHA256.json` | 新增 | 1,808 | `268b2769207a` |
| 8 | `docs/gpt-wb-20261202-18/S1_S8_REMEDIATION_MATRIX.md` | 新增 | 9,673 | `15b6984f75cb` |
| 9 | `docs/gpt-wb-20261202-18/INDEPENDENT_TEST_REPO_DESIGN.md` | 新增 | 9,451 | `4b318900eb11` |
| 10 | `docs/gpt-wb-20261202-18/LOCAL_VALIDATION_EVIDENCE.md` | 新增 | 5,881 | `956fb309990a` |
| 11 | `docs/gpt-wb-20261202-18/LOCAL_FULL_EVIDENCE.json` | 新增 | 6,576 | `1f0ca4281d05` |
| 12 | `docs/gpt-wb-20261202-18/LOCAL_JOBB_EVIDENCE.json` | 新增 | 1,224 | `69f9a3310cf2` |
| 13 | `docs/gpt-wb-20261202-18/LOCAL_NEGATIVE_CONTROLS.json` | 新增 | 1,094 | `b8e34f397c9a` |

**019f7195 → e006e152：+1 −0 ~0**——仅新增交付报告 `docs/gpt-wb-20261202-18/DELIVERY_REPORT_GPT_WB_20261202_18.md`（7,240 B，blob `2823e3723e94`），既有文件零改动。**本批总变更集 14 文件（10 增 + 4 改），删除 0 个**，全部位于 `automation/sqlite_v1_staging/`（含新增 `frozen_ref/`）或新增目录 `docs/gpt-wb-20261202-18/` 内。

交付报告核查（分项 A）：§1 所列 13 文件与上表逐一一致（路径、字节、blob 全 40 位均与本人重算值相同）；行数统计“+1909/−378”经 `git diff --no-index --numstat` 复算逐数一致；三处 JSON 的 CRLF 备注可信（远端三文件确为 LF）。唯一瑕疵：交付报告把自身列入 019f7195 的 13 文件表（实际它是 e006e152 的唯一新增），属提交归属表述出入 1 文件，无内容影响（见 §9 次要发现 M3）。

### 1.3 F6 已验收文件与冻结功能代码——逐字节未变

| 文件 | e006e152 字节 | blob（前 12 位） | 17-A 接受值 | 结论 |
|---|---|---|---|---|
| `automation/CONFIG.md` | 21,782 | `e369e8d6fa61` | `e369e8d6fa61…` | MATCH，未变 |
| `scripts/ai_team_v24_test.py` | 39,069 | `4c4422ffb7fa` | `4c4422ffb7fa…` | MATCH，未变 |
| `automation/state/state_of_record.json` | 5,520 | `66b98c7308c4` | `66b98c7308c4…` | MATCH，未变 |
| `scripts/review_queue.py` | 15,879 | `b7d9313f46ae` | `b7d9313f46ae…` | MATCH，未变 |
| `automation/AUTOMATION_PROMPT_V24.md` | 6,454 | `455fcc017f96` | `455fcc017f96…` | MATCH，未变 |
| `.github/workflows/ai-team-poll.yml` | 6,962 | `320ff0f17ec5` | `320ff0f17ec5…` | MATCH，未变 |

8dba29d8 → e006e152 全树比对中，除 §1.2 的 4 改 10 增外无任何其他 blob 变化；104/108 文件与基线逐字节相同。`.github/workflows/`、`scripts/`、`automation/`（除 staging 外）、`automation/state/` 均零改动；暂存 workflow 仍在 staging 目录内，不会被 Actions 注册。

### 1.4 main 未动

main tip 仍为 `24b59e4c`（默认分支首提交核实）；main 树 96 文件；`automation/state/queue.json` 332 B blob `4222bdc160ecb207431840f7e5c4722fbe34b2fc`（version 26），与 17-A 核实值一致；main workflow 3,245 B blob `209dfc7e59d9…`（schedule 触发在位），与 17-A 核实值一致；**main 上无新增文件**。

**第 1 项结论：满足。**

---

## 2. 第 2 项：S1–S8 独立验证（7 项满足，1 项部分满足）

分项 B 本地独立复跑（Python 3.12.3、SQLite 3.45.1，仅合成数据；非 3.11 验收环境，仅证明脚本逻辑与断言行为）：`--profile full` 9/9、`--profile core` 7/7、Job B `--verify-against` 3/3、反向控制 `--negative-controls` 5/5，exit 均为 0，全部复现执行方声称；快照 20,480 字节、5 nonce、3 idem，行级比对与独立重建的期望库逐行一致（除时间戳外）。执行方快照 SHA `be41bf8f…` 与本人复跑 `5d9d45e3…` 不同，属预期（时间戳字段不同）。

| 项 | 结论 | 一句话理由 |
|---|---|---|
| S1 快照静默覆写 | **满足** | `.backup` 步骤已删除；旧危害复现（20,480 B→4,096 B，exit 0）且新 S1 门禁能捕获覆写快照 |
| S2 Job B 恒真断言 | **满足** | V1/V2/V3 全改为可伪断言；有效快照 3/3 通过，执行方 4 类坏快照各 3/3 失败，另加本人自构 3 类坏快照全部失败 |
| S3 真实冻结模块 | **部分满足**（见 §3 协调员裁决） | 调用关系已修复；逐字节同一性已验证至 07-report 分支原件，但原始本地出处无法独立核实 |
| S4 E1/E2 窗口区分 | **满足** | 子进程按窗口显式分叉；双 marker 实测延迟 E1/E2 均为 0.3003 s；kill 在窗口内，无部分行 |
| S5 E3–E8 补齐 | **部分满足** | E3/E4/E5/E6/E7 均按原编号补齐并实测通过；**E8 仅验证只读路径，磁盘写满未模拟，且“映射为 rejected”无代码实现** |
| S6 E7 告警平凡化 | **满足** | 告警由观测差集生成（遗忘恰为快照后 2 个 nonce，经独立重算逐字节核对）；无损失对照组告警为 null |
| S7 快照机制统一 | **满足** | 唯一机制 `VACUUM INTO`，workflow 无可执行 `.backup`，选型依据书面化 |
| S8 独立仓库设计 | **满足（文件范围）** | 设计文档 §1–§7 齐全，未创建仓库；实质充分性由第 5 项裁决 |

### 2.1 S1——满足

- workflow 全文 grep：`sqlite3`/`.backup` 仅出现在注释、步骤名与 banner 文本中，**无任何可执行的 `sqlite3 … ".backup"` 步骤**；脚本只写 `out_dir/snapshot.db`（`VACUUM INTO`），不写 `validated.db`。
- S1 门禁（新增步骤）：`test -s snapshot.db` + `PRAGMA integrity_check=ok` + `nonces` 列名精确断言 + **精确 5 行 nonce**，任一不满足即 `exit 1`。好快照 → `S1 gate GOOD: PASS nonces=5`（exit 0）。
- 旧危害复现（分项 B 实测）：取 full-run 真实快照（20,480 字节、5 nonce、3 idem），在 `validated.db` 不存在的前提下执行旧步骤 `sqlite3 build/v1/validated.db ".backup build/v1/snapshot.db"`——`validated.db` 被静默创建为 0 字节；`snapshot.db` 变为 **4,096 字节、0 张表**，而 `PRAGMA integrity_check` 仍返回 `ok`，exit 0；与 17-A 复现的危害逐字节一致。对覆写后快照执行新门禁逻辑：`OperationalError: no such table: nonces`，**门禁失败（符合要求）**。L-1 闭合。

### 2.2 S2——满足

- `verify_snapshot` 现为：V1 = 冻结模块 SHA 匹配 + 文件非空 + 真实表结构（`nonces`/`idem` 列名精确）+ 完整性 + **精确行数**；V2 = 已知 nonce 重放必须 `False` + 未知 nonce 必须 `True` + idem 命中必须 `False` + 行数约束；V3 = 观测 nonce 集合与期望集合精确相等 + 告警必须为 `None` + 全部期望 nonce 重放拒绝。旧恒真式（`n >= 0`、接受任一结果、字面 `True`）已全部消除（grep 确认无残留）。
- 坏快照反例（分项 B 实测）：脚本自带 `--negative-controls`：空库 / 损坏（4096 零字节）/ 错数据（仅 1 个无关 nonce）/ 截断（前一半字节）四类，**各 3/3 检查失败**；valid-control 0/3 失败；5/5 PASS，exit 0。**本人另构 3 类坏快照**（旧表结构、缺 1 个 nonce、多 1 个未知 nonce）**全部使 Job B 失败**（exit 1）。有效快照 3/3 通过（V1 `nonce_rows=5`；V2 已知重放拒绝、未知接受、idem 命中拒绝；V3 `missing=[]`、`extra=[]`、`alert=None`）。L-2 闭合。
- 残余（非阻塞，M1）：旧表结构快照使 `--verify-against` 以未处理 `OperationalError: no such table: nonces` 崩溃（exit 1），而非逐项 FAIL 报告，且未写出 `evidence.json`。失败方向正确（Job B 仍失败），但该场景无结构化证据；建议 `scalar` 前加 `schema_ok` 守卫或捕获后记为 V1–V3 FAIL。

### 2.3 S4——满足

- `CHILD_CRASH` 按 `window` 显式分叉：`begin-insert`（E1）在 `BEGIN IMMEDIATE` 后、`INSERT` 前写 enter/armed 双 marker 并 `sleep(delay)`；`insert-commit`（E2）先执行 `INSERT`，再写双 marker、`sleep(delay)`。两窗口不再共用同一路径。
- 本人复跑实测：E1/E2 双 marker 延迟均为 **0.3003 s**（设定 0.30 s）；父进程在 armed marker 后 SIGKILL，崩溃后无部分行、integrity ok、nonce 可重新提交；父进程断言 `elapsed >= delay * 0.8`，否则用例失败——延迟是实测值而非设定值复述。L-4 闭合。

### 2.4 S6——满足

- 本人复跑实测：E7 先注册 5 个 nonce 并拍旧快照，再注册 2 个新 nonce（`synth_nonce(90)`、`synth_nonce(91)`）；恢复旧快照后观测 `forgotten = live - restored_set`。本人独立重算 `synth_nonce(90/91)` 与复跑 `evidence.json` 中 `observed_forgotten` **逐字节相等**；告警字段（`observed_forgotten_count=2`、`observed_retained_count=5`、旧快照 SHA）全部来自观测集合与快照 SHA，非预设字面量；保留的 5 个 nonce 在恢复库上重放全部被拒绝。
- 无损失对照组：同一用例内，快照在全部 7 个 nonce 注册后重拍并恢复，`fresh_forgotten=[]`，`no_loss_control_alert=None`——**对照组有效：有损失时告警出现，无损失时告警不出现**，证明告警非硬编码。L-6 闭合。

### 2.5 S7——满足

- 脚本唯一机制为 `VACUUM INTO`（`make_snapshot` 从真实连接导出）；workflow 全程无可执行 `.backup`；README §4.1 写明四条选型依据；冻结方案的 `.backup` 被明确界定为部署期运维工具，与测试快照机制区分。L-7 闭合。

### 2.6 S8——满足（文件范围）

- `docs/gpt-wb-20261202-18/INDEPENDENT_TEST_REPO_DESIGN.md`（9,451 字节）已提交，§1–§7 覆盖 17-A 要求的四项书面内容（代码进入方式、跨运行持久化检索机制、SHA 锁定与记录方式、公开仓库防泄露书面规则）；未创建仓库。实质充分性由第 5 项裁决。

### 2.7 有效快照原始记录保留核实（S1(b)/S2(c) 专项）

分项 B 独立重建期望库（同一 `TEST_SECRET`、同一 `PersistentStore`、同一 5 nonce + 3 idem，不经过被测脚本的 `run_injection`），逐行比对 full-run 快照：nonce 行（除 `registered_at` 时间戳外）5/5 相同；idem 行（除 `accepted_at` 外）3/3 相同；快照字节 20,480，`integrity_check=ok`，表仅 `nonces`/`idem`。**结论：有效快照完整保留原始持久化记录。**

**第 2 项结论：7 项满足，1 项部分满足（S5），0 项未满足。**

---

## 3. 第 3 项：S3 frozen_ref 独立核实（部分满足——协调员裁决）

本项分项 A 与分项 B 结论不一致（A：部分满足；B：满足），协调员通读两份分报告全文并亲自复核后裁决如下。先列事实，再列分歧，最后给结论。

### 3.1 已验证一致的事实（A、B、协调员三方独立核实）

| 事实 | 核实方 | 证据 |
|---|---|---|
| frozen_ref 两副本与 07-report 分支原件逐字节相同 | B（独立取回原件比对）、协调员（本人取回重算） | `review_auth_ed25519.py` blob `b37b0f2c1ad7…`（9,913 B）、SHA-256 `61655d32…`；`ed25519_verify.py` blob `8562c97e1f65…`（2,855 B）、SHA-256 `638822e8…`；两处 blob 与 SHA-256 均一致 |
| 两副本 blob 与复审轮记录的接收端实现 blob 一致 | 协调员（与复审报告记录比对） | 复审报告记录：`review_auth_ed25519.py` blob `b37b0f2c1ad7ee093945f82d693984d7dbbffbce`（9,913 B）、`ed25519_verify.py` blob `8562c97e1f65…`——与本轮取回值逐字节一致；该分支文件在复审轮已被北北独立取回、记录 blob 并跑通接收端测试（17/17）与测试向量（16/16） |
| 新脚本直接 import 并调用 vendored `PersistentStore` | A（通读脚本 + grep）、B（复跑） | 模块顶 `sys.path.insert(0, frozen_ref)` 后 `from review_auth_ed25519 import PersistentStore`；E3–E8、Job B V2–V3、反向控制均调真实方法；旧 `nonce_store`/`idem_store` 与自写函数全文 grep 清零 |
| 表名 `nonces`/`idem`、列名、`synchronous=FULL` 与真实代码一致 | A（源码 + /tmp 冒烟实测）、B（复跑 evidence.json） | 副本源码 L74–75 `PRAGMA journal_mode=WAL` / `PRAGMA synchronous=FULL`；实测 `PRAGMA synchronous` 返回码 2、`journal_mode=wal`、建表 `['nonces','idem']`、列名与脚本期望常量一致、重放拒绝、`idem_key` 格式 `task\|blob_sha\|round` |

### 3.2 分歧点：同一性的“原件”标准

- **分项 B 的标准**：以 `docs/gpt-wb-20261202-07-report` 分支 `docs/gpt-wb-20261202-07/antiforgery-impl/` 下两文件为“原始冻结模块”，frozen_ref 副本与之逐字节相同 → S3 满足。B 认为矩阵所称本地路径“在仓库内对应此分支路径”。
- **分项 A 的标准**：以执行方矩阵自述的原始路径 `wb-work/antiforgery-impl/`（另一工作区 `2026-12-02-03-21-33`）为“原始冻结模块”。A 穷举五棵树（a0c74e11、8dba29d8、019f7195、e006e152、main）+ team-context 分支 tip `eae1c187` 全树文件名与 8dba29d8 全部 17 个 .py 文件 grep——**仓库内任何位置都不存在该模块**；SHA 清单与运行期锁定常量均出自执行方自身，属自我印证 → 同一性证据不足。
- **协调员复核**：(a) 本人复核 frozen_ref 与 07-report 分支原件逐字节相同（§3.1），B 的比对结论成立；(b) 本人复核 A 的穷举结论——10-report 与 14-plan 两个报告分支的 `docs/` 目录亦无该模块（A 未遍历的残余缺口已由协调员闭合）；原始本地路径 `wb-work/antiforgery-impl/` 确实不在仓库内任何位置；(c) 本人复核交付报告 S3 一行原文（L40）：“S3 | ✅ | `frozen_ref/` SHA 锁定逐字节副本，直接 `import PersistentStore`……”，L65 亦称“仅 SHA 锁定逐字节副本入库（`cmp` 校验一致）”——**无条件 ✅ 表述属实，A 的“局部夸大”认定成立**；(d) 传递链条时间戳出入属实：`LOCAL_FULL_EVIDENCE.json` 的 `frozen_module.imported_from` 为本地工作区 `2026-12-02-00-06-35`，与矩阵所称原始模块所在工作区 `2026-12-02-03-21-33` 不同，链条未在任何文件中书面说明。

### 3.3 协调员裁决：部分满足

| S3 子项 | 结论 | 依据 |
|---|---|---|
| (a) 直接 import 并调用 `PersistentStore`，不再重写函数 | **满足** | A、B 一致验证（§3.1） |
| (b) 表名 `nonces`/`idem` 与真实代码一致 | **满足**（就 vendored 副本而言） | A、B 一致验证（§3.1） |
| (c) `synchronous=FULL` 与真实代码一致 | **满足**（就 vendored 副本而言） | A、B 一致验证（§3.1） |
| (d) vendored 副本与原始冻结模块逐字节相同 | **部分满足** | 逐字节同一性已验证至 07-report 分支原件（该原件在复审轮已被北北独立取回、记录 blob 并跑通测试，是仓库内可得的唯一原件，也是 V1 实际测试的对象）；但原始本地出处（`wb-work/antiforgery-impl/`）不在仓库内，SHA 清单与锁定常量出自执行方，传递链条时间戳出入未说明——同一性的最终根源仍含执行方自证成分 |

**裁决理由**：分项 B 的“满足”建立在“07-report 分支文件即原始模块”这一前提上，该前提本身未经独立证明——07-report 分支同样是执行方交付的分支，其文件与本地原始文件的等同性从未被独立观测。反之，分项 A 的“证据不足”亦须限定：同一性并非全无证据，而是已验证至仓库内唯一可得的原件（07-report 分支文件），且该原件在复审轮已被北北独立观测与测试；未验证的只是原件与本地原始路径的等同性。S3 的立法本意（V1 测试真实模块而非重写 imitation）就“实际测试对象”而言已经实现；但交付报告将此写成无条件 ✅，夸大了证据的覆盖范围。

**闭合 (d) 的两条路径（供 GPT 裁决，二选一）**：
1. **接受 07-report 分支比对作为同一性标准**：GPT 明确接受“frozen_ref 副本与复审轮已审核的 07-report 分支原件逐字节一致”作为 S3 同一性证据，S3 即告闭合；但须在案记录该证据为“与已审核原件一致；原始本地出处未独立核实”。交付报告 S3 一行须降级表述为“调用关系已修复；逐字节同一性已验证至已审核原件，原始本地出处未独立核实”。
2. **补交原始文件入库比对**：执行方将原始模块（`wb-work/antiforgery-impl/` 下两文件，或其所在工作区的对应提交）以可核查方式提交至仓库（例如只读暂存或独立分支），由审计员重新取回、重算 SHA-256 并与 vendored 副本逐字节比对；比对一致则 S3 闭合，不一致则 S3 仍阻塞。

在 GPT 裁决之前，S3 不得写为“已修复”；SQLite V1 不得据此视为 S3 已修复而放行执行。分项 B 的“满足”结论作为异议记录在案，其比对事实（§3.1）全部采纳，唯结论口径不予采纳。

**第 3 项结论：部分满足。**

---

## 4. 第 4 项：E1–E8 核查（E1–E7 满足，E8 部分满足）

| 用例 | 结论 | 一句话理由 |
|---|---|---|
| E1 BEGIN→INSERT 崩溃 | **满足**（机制模拟级） | 窗口被实际行使，`delay_hook` 有效（0.3003 s），kill 在窗口内，无部分行 |
| E2 INSERT→COMMIT 崩溃 | **满足**（机制模拟级） | 同上，窗口 `insert-commit`，延迟 0.3003 s |
| E3 COMMIT 后崩溃 | **满足**（真实模块级） | COMMIT 已落盘、nonce 存在、重放拒绝、完整性 ok |
| E4 正常重启 | **满足**（真实模块级） | 重开后 `snapshot()` 逐键一致，全部重放拒绝 |
| E5 8 进程 nonce 争用 | **满足**（真实模块级） | 恰 1 接受、7 拒绝、库内 1 行 |
| E6 8 进程 idem 争用 | **满足**（真实模块级） | 恰 1 接受、7 拒绝、库内 1 行 |
| E7 旧快照恢复告警 | **满足**（真实模块级） | 告警由观测差集触发；无损失对照组无告警 |
| E8 写失败 fail-closed | **部分满足** | 只读路径已验证（异常逃逸、无已接受状态）；**磁盘写满未模拟；无“映射为 rejected”的代码层** |
| 无损失对照组 | **满足** | E7 鲜快照对照组 `forgotten=[]`、`alert=None`；负向控制 valid-control 0/3 失败 |

### 4.1 E1/E2——满足（机制模拟级）

- 注入窗口被实际触发：子进程 `begin-insert` 分支在 `BEGIN IMMEDIATE` 后写 enter marker，`sleep(0.30)` 后写 armed marker，父进程见 armed marker 后 SIGKILL，`INSERT` 从未执行；E2 窗口 `insert-commit`：`INSERT` 已执行、marker 后 SIGKILL、`COMMIT` 从未执行。两窗口代码分叉、marker 位置与执行路径均不同。
- `delay_hook` 有效注入点：实测 `t1-t0 = 0.3003 s >= 0.30 s`，父进程断言 `elapsed >= 0.8 × delay`，否则失败；证据记录 `window`、`marker_enter`、`marker_armed`、`delay_hook_seconds`。崩溃后无部分行、integrity ok、nonce 可重新提交。
- 证据效力：`mechanism-simulation-instrumented-copy`，标注诚实（插桩副本直接写真实表，但绕过 `register_nonce` 调用——LABELING §4 称“真实冻结模块写路径 + 且仅以下注入”基本属实：INSERT 语句与 `register_nonce` 的 SQL 一致，但严格说子进程是内联 SQL 而非调用 `register_nonce`；效力分级本身已降为模拟级，不构成误导）。

### 4.2 E3–E6——满足（真实模块级）

- E3：子进程经真实 `PersistentStore.register_nonce` 返回 `True` 后写 marker，父进程 marker 后 SIGKILL；本人复跑：COMMIT 已落盘、nonce 存在、重放拒绝、integrity ok。
- E4：5 nonce + 3 idem 注册后关闭再重开真实 `PersistentStore`；`snapshot()` 前后逐键一致；全部重放拒绝；integrity ok。
- E5：8 子进程各以真实 `register_nonce` 争用同一 nonce；本人复跑：`accepted=1, rejected=7, db rows=1`。
- E6：8 子进程同一 idem 键（不同 nonce）；本人复跑：`accepted=1, rejected=7, db rows=1`。

### 4.3 E7——满足（真实模块级）

- 恢复旧快照后：保留的 5 个 nonce 重放全部拒绝；遗忘的 2 个 nonce 由观测差集识别并生成告警（字段全部来自观测，见 §2.4 S6）；无损失对照组无告警。判据完整且可执行。
- 边界（诚实标注，非阻塞）：遗忘 nonce 在 store 层为 UNKNOWN——复跑证据确认 `loss window=[True, True]`（遗忘 nonce 在恢复库上可作为新 nonce 接受，即 store 层无法区分）；协议层重新验证路径本身未在本脚本内执行，文档已明示该边界。

### 4.4 E8——部分满足（本轮唯一缺口）

- **已验证（只读路径）**：`PRAGMA query_only=1` 的只读库上调用真实 `register_nonce`，本人复跑：原始异常 `OperationalError: attempt to write a readonly database` 逃逸，`outcome` 非 `True`，`nonce_seen(probe) is False`（无已接受状态）。“失败不得静默接受”在 store 调用层成立。
- **缺失 1：磁盘写满未模拟。**方案稿 E8 为“磁盘写满/只读挂载”两者；脚本只以 `query_only` 模拟只读（另以 `os.chmod 444` 辅助，但实际起作用的是 `query_only`），磁盘写满（ENOSPC）路径无任何模拟。17-A 已指出此缺失，本轮仍未补。
- **缺失 2：“映射为 rejected”无代码实现。**用例 detail 称“harness caller contract maps any non-IntegrityError to rejection”，但代码中不存在该映射层：`e8_write_failure_failclosed` 仅记录逃逸异常并断言 `escaped is not None`，没有任何 wrapper 把异常转为 `rejected` 返回值。`register_nonce` 本身只捕获 `IntegrityError`、其余异常直接传播——调用方契约是文字主张，不是已实现的行为。

**第 4 项结论：E1–E7 满足，E8 部分满足；无损失对照组满足。**

---

## 5. 第 5 项：独立测试仓库书面设计审核（有条件采用）

### 5.1 设计文件已提交（S8 缺失项已补）

与 17-A 时不同，本轮执行方已提交书面设计：`docs/gpt-wb-20261202-18/INDEPENDENT_TEST_REPO_DESIGN.md`（9,451 字节，blob `4b318900eb11`，154 行），首行即声明“书面设计，未创建仓库、未部署、未购买服务”。结构：§1 仓库与代码进入方式、§2 代码 SHA 锁定与记录、§3 跨运行快照恢复机制、§4 权限与费用控制、§5 数据隔离与防泄露书面规则、§6 证据追溯、§7 不越界声明。关键设计点：新仓库名 `sqlite-v1-validation`，**公开**，默认分支 `main`，仅 `workflow_dispatch` 触发，顶层 `permissions: contents: read`，不使用 `GITHUB_TOKEN` 写操作；代码进入为一次性复制、不自动同步、不复制生产数据；SHA 锁定为静态清单 + 运行期重算；跨运行为 Job A 上传 artifact（7 天保留）→ Job B 下载、`sha256sum -c` 校验；费用为 `ubuntu-latest`、2 job、各 `timeout-minutes: 10`、零外部服务。

### 5.2 六点逐项核查

| 核查点 | 结论 | 理由 |
|---|---|---|
| (a) 是否真正零新增费用 | **满足** | GitHub 计费文档原文核实：公共仓库标准 runner 免费、Free 套餐 artifacts 500 MB；用量 ~20 KB、2 job × ≤10 分钟，远低于免费额度 |
| (b) 是否能保持正式仓库 main 零修改 | **满足** | 一次性复制出库，不改正式仓库任何文件；新仓库自身 main 承载 workflow 即满足 workflow_dispatch 注册要求；附一处计数小瑕疵：设计 §1.2“四个文件”实为 6 个文件 |
| (c) 是否能完成跨运行持久化验证 | **部分满足** | 同 run 内跨 runner 传递已设计且与 workflow 一致；**真正的跨 run 检索未设计**（无 run-id / github-token / workflow_run；按 download-artifact@v4 官方行为，无此二者只能读当前 run）；7 天过期后长期落点未定；设计“artifact 名带 run 序号”与 workflow 固定名不一致 |
| (d) 是否可以锁定原始代码 SHA 保证证据可追溯 | **部分满足** | 锁定机制与记录方式已设计，副本 SHA-256 与字节数已逐字节核实一致，运行期复核已在脚本中实现；**副本与所称原始模块的来源关系无法从仓库内独立核实**（原始路径不在仓库内，见 §3） |
| (e) 是否避免真实数据及密钥泄露 | **部分满足**（附书面规则条件） | 三项书面规则均已写出（防泄露规则、artifacts 白名单、禁真实数据/密钥）；残余缺口：测试密钥明文提交无安全论证、无密钥扫描/推送保护规则、无日志内容排除规则（Step Summary 同样公开） |
| (f) 证据效力 | **部分满足** | 追溯链已设计，evidence.json 核心字段已实现；但设计声称的 run_id 与 Python/SQLite/平台版本字段**脚本实际未写**（全文零命中），`base_commit` 为硬编码常量，7 天后落点未定 |

### 5.3 须补齐的前置条件（P-C1–P-C5，通过再审后方可建库或执行）

- **P-C1（跨 run 检索设计）**：补写真正的跨 run 快照检索方案——`run-id` + `github-token` + `actions: read` 的使用方式、run 定位方法（最新成功 run / 指定 run 号 / `workflow_run` 触发）、以及 artifact 7 天过期后的长期证据落点（落到何处、由谁裁决、保留多久）。同时纠正设计 §3.2“artifact 名带 run 序号”与 workflow 固定名的不一致。
- **P-C2（冻结模块原始出处证据）**：补交 `wb-work/antiforgery-impl/` 原始文件来源的可核实说明（原始文件何处可读、由谁在何时执行 `cp`/`sha256sum`/`cmp`、校验记录何在），或由 GPT 定性接受“副本自洽、原始出处以执行方本地校验为准”的证据效力上限；不得再以未附证据的“三重校验”作为已核实结论。与 §3 的 S3 裁决同一问题，二者须一并裁决。
- **P-C3（公开仓库安全规则补强）**：补写密钥扫描 / 推送保护规则（是否启用 secret scanning / push protection、提交前扫描步骤）；补写日志与 Step Summary 内容排除规则（禁止出现密钥派生材料与完整 DB 转储，evidence.json 入日志前的检查）；复核测试密钥明文提交方式并给出书面安全论证或改为更安全的注入方式。
- **P-C4（证据字段与实现一致）**：或在注入脚本中实际写入 run_id 与 Python / SQLite / 平台版本并规定 `base_commit` 常量的更新责任，或修改设计口径以符合实现；二者须一致后方可称证据可追溯。长期证据落点与 P-C1 一并明确。
- **P-C5（沿用 17-A 前置条件）**：先修复 S1–S7（本轮分项 B 已验证 S1/S2/S4/S6/S7 满足，S3/S5 部分满足——见 §2/§3）；建库与执行仍须 GPT 明示授权（设计 §7 已声明），Muse 独立复审通过为前提。

可直接肯定的事项（无须再改设计）：零费用设计（(a)）；main 零修改的代码进入方式（(b)，除 §1.2“四个文件”计数改为 6 个文件外）；SHA 锁定机制与运行期复核的设计与实现一致性（(d) 中已核实部分）；artifacts 白名单与禁真实数据/密钥的书面规则（(e) 中已写出部分）；追溯链设计与 evidence.json 核心字段（(f) 中已实现部分）。

**第 5 项结论：有条件采用。**设计本身诚实（明确声明未建库、未部署、7 天过期边界、“任一环节缺失视为证据不足”），无虚报。但四项部分满足均涉可追溯性或安全性的实质环节，在补齐前不得据此建库或执行。

---

## 6. 第 6 项：程序化连接器本地端点调用核查（受平台支持，且保持原有审批、权限与凭据安全边界）

### 6.1 方案定位

执行方提出的程序化连接器本地端点调用，在本批 13 个交付文件中**仅有一处表述**，无独立的方案文档、无代码、无配置：交付报告 §1 回读核验备注（L32）：“推送方式：连接器 `push_files` 前端从磁盘直读字节，非人工转写（本轮吸取 17 批表格分隔行转写失误教训，改用 MCP 端点程序化推送）。”据文义，该句描述的是**本批推送本身的执行方式**（既成事实说明），而非一份面向未来的端点调用方案。以下按任务要求对其作两点核查。

### 6.2 (a) 是否受平台支持——受支持（以平台文档原文与工具 schema 为准）

| 依据 | 原文 / 事实 |
|---|---|
| 连接器文档（`/opt/hatch/connectors/github/CONNECTOR.md`） | “`/opt/hatch/bin/github` calls GitHub's official MCP server for repositories on public GitHub.”——“MCP 端点”即本连接器的传输方式，属实 |
| 实时工具目录（`github list-tools`，分项 C 执行） | `push_files` 在列：`hatch_action: write`，`hatch_command: call-tool`，`hatch_permission: mcp.write`；描述 "Push multiple files to a GitHub repository in a single commit"；必填 `owner`、`repo`、`branch`、`files`、`message` |
| 连接器参考文档（`references/snapshot-push.md`，“Push the snapshot”节） | “For local-file uploads, always use `github push-files`, even when their contents have already been assembled into a small JSON payload.”；“Both call the same MCP `push_files` tool through the existing provider handler, connector token, write approval, and response guard.”——“前端从磁盘直读字节”对应文档化的 `github push-files --source-dir --paths-file` 本地文件推送路径；两种调用形式（CLI `push-files` 与 `call-tool push_files`）调用的是同一 MCP 工具 |
| 适用边界 | 同文档限定：快照推送仅适用于 UTF-8 文件、无删除、无本地 Git 历史/标签/分支/文件模式/符号链接/二进制内容，且至多 2,000 文件、16 MiB UTF-8 内容；本批 13 文件、纯文本，符合该边界 |

结论：**受平台支持**。执行方所称“改用 MCP 端点程序化推送”有平台文档与实时工具 schema 为据，不是臆测的调用方式。残余限定：交付报告未说明本批实际使用的是 CLI `push-files` 还是 `call-tool push_files` 两种形式中的哪一种；按参考文档，两者调用同一 MCP 工具、同一审批与凭据边界，该区分不影响支持结论，但报告措辞应予明确（建议后续交付写明调用形式）。

### 6.3 (b) 是否保持原有审批、权限和凭据安全边界——保持

| 边界 | 核查结果 |
|---|---|
| 每次写操作仍需批准 | **保持**。连接器文档：“`call-tool` runs writes and every new or unknown tool, and each call asks for fresh approval.”——`push_files` 经 `call-tool` 调用，每次调用均须 fresh approval。参考文档亦确认两种调用形式均经过 "write approval"。另：2026-12-02 预审批可行性实验已证实 `push_files` 返回 `not_preapprovable`（方法层拒绝，与绑定条件无关），即不存在预先批准、事后免批的路径；本批 019f7195 / e006e152 两提交已在远端存在，其写入系按平台机制经批准后发生 |
| 权限边界 | **保持**。`push_files` 的权限为连接器自身的 `mcp.write`，受仓库选择（App 安装范围）与用户 GitHub 权限的双重约束；本次推送目标为同一 PR 分支，未见权限扩大；未使用 `GITHUB_TOKEN` 写操作之外的提权路径 |
| 凭据不暴露 | **保持**。凭据由连接器托管，不经过执行方之手。本批 13 个交付文件中未发现任何真实凭据值（全文检索 `secret / token / PAT / 凭据 / 密钥` 仅命中设计 §5 的合成测试密钥分类与边界声明；注入脚本 L77 的测试密钥赋值在工具输出中已被平台脱敏，分项 C 未记录、未复述、未推测其值） |
| 是否绕过审批 | **未发现绕过**。材料中无任何绕过审批的机制、配置或描述；“程序化”指的是输入组装方式（从磁盘直读字节、避免人工转写失误），不是审批路径的改变；审批仍在调用层（`call-tool` fresh approval） |

残余限定（既有限制，非新发现的违规）：参考文档明确指出 "the CLI validates file inputs but provides no atomic head precondition or synchronization, so concurrent writes remain possible"——程序化推送不提供原子 head 前置条件，并发写入仍可能；分支检查与同步记录由 agent 负责。本批为单提交顺序推送，未观测到并发写入问题；该限定应在后续程序化推送中继续遵守（推送前核对分支 head）。

**第 6 项结论：受平台支持，且保持原有审批、权限与凭据安全边界。**未发现凭据值泄露或审批绕过；未触碰任何真实凭据。

---

## 7. 第 7 项：最新提交 CI 与 D1 停用前置条件（CI 证据不足；D1 不得执行）

### 7.1 最新提交 CI——证据不足

- 提交已确认：`019f7195`（2026-12-02T02:00:54Z）、`e006e152`（02:03:44Z），均在 #229 运行（启动于 2026-12-02T01:11:58Z）之后约 49–52 分钟。按既往模式（每个 PR 提交通常触发 push + pull_request synchronize 各一次），两提交预计触发最多 4 个 PR 运行；但**编号、事件与结论均未核实，不得以既往模式认定**。
- 通道 (a) 公开 API 文本抓取返回 **403**，按指引未重复请求（annotations 端点亦未尝试，属规避同一拒绝）；通道 (b) 连接器 `get_check_runs` 不在只读集合内、须写能力审批，按任务要求跳过，未调用 `call-tool`。
- 两提交触发的运行（编号、事件、结论、作业结论、annotations 数字）**全部未核实**，不得推断补全；**须主会话实时浏览器补核**（清单见 §7.4）。历史结论引用（不重审）：#220–#229 全部 Success 已由主会话实时浏览器核实（17-A 附录 A），F6 已于 GPT-MUSE-20261202-18 正式接受并关闭。
- 注释总数按 **669** 计（3 轮 × 223；每轮 170 回归 + 53 v24），不得再引 645 为总数；新运行的 verify-meta 行是否仍含 215/645 过期值未核实，列入补核清单。#230 的状态：17-A 附录 A.2 已确认截至 09:37–09:39 CST 核查时 #230 不存在；新提交之后产生的运行编号必然 ≥230，但具体编号归属未核实，不得推断。

### 7.2 D1 停用前置条件——部分满足，不得执行

核查时刻：2026-12-02 10:08–10:09 CST（02:08–02:09 UTC）。

| 检查 | 结论 | 依据 |
|---|---|---|
| (a) 当前 HEAD 是否仍为 e006e152 | **满足** | 审核开始与结束两次核实，未移动；协调员终核（约 10:25 CST）仍为该 head，open，未合并 |
| (b) 最新提交 CI 是否全部结束 | **证据不足** | 与 §7.1 联动：019f7195 与 e006e152 所触发的运行均未核实，无从判断是否全部结束 |
| (c) 是否存在在途任务 | **证据不足** | 无可用运行列表，在途状态无法判断。补充说明（非证据）：main workflow 的 schedule 触发为每 10 分钟一次，每次 schedule 运行约 8–10 秒，故任意时刻撞上在途 schedule 运行的概率低，但**不能以概率代替核查**；执行前须立即再查 |
| (d) main queue.json 仍为 version 26；main workflow 基线未变 | **满足** | queue.json 332 字节 blob `4222bdc160ecb207431840f7e5c4722fbe34b2fc`（version 26）、workflow 3,245 字节 blob `209dfc7e59d945f2d5e932abba59b90420778351`（schedule `'3,13,23,33,43,53 * * * *'` 在位），均本人逐字节重算 MATCH，与 17-A 核实值一致。**D1 尚未执行** |
| (e) Muse 轮询状态正常（C-9 职责在位） | **满足** | 章程含 C-9 新增职责全文（`enabled: true`，15 分钟周期不变）；最近记录为 10:00 轮询（09:59:48 CST）：review.json 空队列，无 pending_review；state 文件 `updated_at 2026-12-02T00:25:00Z`、`observed_schedule_runs_as_of 2026-12-02T00:20:35Z`、`observed_schedule_run_count=4`，均未超 24 小时，观测值新鲜，无告警 |
| (f) 东旭确认亲自操作与时间窗口 | **未确认** | `~/memory/2026-12-02.md` 全文检索，无东旭确认亲自操作或时间窗口的记录。GPT-18 的“停用由用户亲自执行”是 GPT 的安排指令，**不是东旭本人的确认**，不能代作确认 |

已闭合的 17-A 缺口（P-0，不重审，仅记录）：17-A §7 的关键缺口“D1 路径（UI 或改代码）未获 GPT 直接点名”已由 **GPT-MUSE-20261202-18** 闭合：**采用 GitHub Actions 指定 workflow 的 UI 停用方式，不修改代码，不禁用整个仓库的 Actions**。

时效提醒：state 文件在新 head 上未变（blob `66b98c7308c4…`，`observed_at` 2026-12-02T00:20:35Z）；时效断言失效时刻为 **2026-12-03T00:20:35Z**（2026-12-03 08:20:35 CST）；核查时刻距失效约 22 小时 11 分，新提交 CI 运行均在窗口内，不存在因时效过期而变红的运行（条件性判断，非运行结论核实）。若 state 文件在失效时刻之前未刷新，此后任何 CI 运行的 verify 作业将因该断言变红（设计使然）；C-9 轮询届时应按章程告警（同一对值去重，只告警一次）。D1 停用后，观测值过期告警（约 2026-12-03 08:25 CST，若不再刷新）为**预期行为**，不是故障。

### 7.3 可操作建议（条件满足后方可执行；本报告不执行停用）

以下沿用 17-A §7.3–§7.5 框架，按 GPT-18 的 UI 路径更新（P-0 已闭合，不再列为待确认项）。

**执行前检查清单（P-1–P-4，执行前须逐项打勾）：**

- P-1：东旭确认亲自操作 + 时间窗口（UI 路径）。**未确认前不得执行。**（当前状态：未确认，见 §7.2 (f)）
- P-2：即时核查最新 head（届时复核仍为 e006e152，或按当时 head 重新锁定）CI 全部完成——019f7195 与 e006e152 各自的 push 与 PR sync 运行均已结束，无在途运行（须 §7.4 补核先行闭合；执行前立即再查一次，含 main schedule 运行）。
- P-3：记录基线 blob：queue.json `4222bdc160ecb207431840f7e5c4722fbe34b2fc`（version 26）；main workflow `209dfc7e59d945f2d5e932abba59b90420778351`（3,245 字节，schedule 触发在位）。执行前复核两值未变。
- P-4：确认 muse-review-poll 正常运行（C-9 告警机制在位；最近一轮巡检正常记录，队列空、观测值新鲜或已按预期告警）。

**操作步骤（UI 路径；仅建议，不执行）：**

1. 东旭在仓库 Settings → Actions → General 中，将**指定 workflow（AI team task poll / `.github/workflows/ai-team-poll.yml`）**停用（按 UI 实际选项选择最小范围：仅停用该 workflow 的 schedule 触发/该 workflow 本身）。**不禁用整个仓库的 Actions**（GPT-18 明确要求）。
2. 立即核查：main workflow 的 schedule 运行不再新增（20 分钟内无新 schedule 运行；注意 schedule 为每 10 分钟一 tick，20 分钟窗口覆盖约 2 个 tick）。
3. 核查 queue.json 未变（blob 仍为 `4222bdc1…`，version 26）。
4. 核查 muse-review-poll 仍在运行（下一轮 15 分钟巡检正常记录）。
5. 记录停用时间、操作人（东旭）、恢复路径（见下）。

**执行后核查项（V-1–V-5）：**

- V-1：queue.json 未变（blob 仍为 `4222bdc1…`，version 26）。
- V-2：20 分钟内无新增 schedule 运行。
- V-3：muse-review-poll 仍在运行（巡检日志正常）。
- V-4：C-9 过期告警按预期出现（约 2026-12-03 08:25 CST，若 state 未刷新，观测值超 24 小时）——此为预期行为，不是故障。
- V-5：CI 恢复验证路径已记录（见下）。

**恢复路径：** UI 路径：一键重新启用该 workflow（Settings → Actions → General），随后以一次手动触发（workflow_dispatch）或下一次 schedule tick 确认 CI 恢复；恢复后须复核 queue.json 仍为 version 26 且无非预期写入。**错峰说明：** D1 实际停用安排在第二批整改提交所触发的 CI 完成之后（GPT-18），避免阻断验证；本项的 (b) 证据不足即指该错峰条件尚未证实完成。停用后若 WorkBuddy 需提交第三批整改触发新 CI，须先按恢复路径恢复 CI，或由 GPT 另行裁决错峰安排——本报告不预授。

### 7.4 须主会话实时浏览器补核清单

以下项目分项审核员未能核实，须主会话以实时浏览器只读核查（方法与 17-A 附录 A 一致：公开运行页的状态、作业图与注释；未登录）：

1. 运行列表页：`https://github.com/850089545-cmyk/AIteam20261129/actions`（筛选分支 `automation/v24-review-integration`）——确认 019f7195 与 e006e152 各自触发的运行：编号、事件（push / pull_request synchronize）、头提交、结论；确认是否存在 push 运行缺失的情况（如 17-A 中 c31093ec 缺 push 运行的先例）；同时确认核查时刻前后 main 分支 schedule 运行的编号与结论，确认无在途运行。
2. 各运行页：`https://github.com/850089545-cmyk/AIteam20261129/actions/runs/<id>`——确认 verify / stress / queue 三作业结论；核对 annotations：每轮 TOTAL 170 + V24 TOTAL 53、failed: none，stress 100/0 + 10/0、zero_failures=True；确认 215/645 过期 meta 行是否仍在（按 669 计总数）。
3. 特别注意：新运行编号自 #230 起（17-A 附录 A 确认 #230 在 09:37–09:39 CST 时不存在）；须确认实际编号连续性，不把运行总数误作编号。
4. 补核完成后，(b)(c) 两项方可改判；(f) 仍须东旭本人确认，不由浏览器补核闭合。

**第 7 项结论：CI 证据不足；D1 前置条件部分满足，D1 不得执行。**

---

## 8. 可直接批准事项（汇总）

### 变更范围（第 1 项）

1. 接受本批变更范围：整改提交恰为 13 文件、交付报告提交仅增 1 文件；F6 三文件与冻结三文件逐字节未变；main 未动；无计划外改动。
2. 接受交付报告的文件清单、blob 与行数统计（13/13 一致，+1909/−378 复算一致）；交付报告把自身列入 019f7195 的归属出入不影响内容（见 §9 M3）。

### S1–S8（第 2/3 项，已验证部分）

3. S1：`.backup` 步骤删除 + S1 门禁（非空 + 完整性 + 真实表结构 + 精确 5 行 nonce）已验证有效。
4. S2：Job B V1–V3 可伪断言已验证有效（7 类坏快照全部失败，有效快照 3/3 通过）。
5. S4：E1/E2 窗口区分与 `delay_hook` 有效注入点已验证（双 marker 延迟 0.3003 s）。
6. S6：E7 告警由观测差集触发 + 无损失对照组有效已验证。
7. S7：唯一快照机制 `VACUUM INTO` + 选型依据书面化已验证。
8. S3 调用关系部分：新脚本直接 import 并调用 vendored `PersistentStore`、表名与 `synchronous=FULL` 与副本代码一致，已验证；逐字节同一性部分见 §3（待 GPT 裁决）。

### E1–E8（第 4 项，已验证部分）

9. E1–E7 验证判据完整且可执行（E1/E2 为机制模拟级，E3–E7 为真实模块级），均经实测通过；无损失对照组有效。

### 独立仓库设计（第 5 项，可直接肯定部分）

10. 零费用设计（(a)）；main 零修改的代码进入方式（(b)，除 §1.2“四个文件”计数改为 6 个文件外）；SHA 锁定机制与运行期复核的设计与实现一致性（(d) 中已核实部分）；artifacts 白名单与禁真实数据/密钥的书面规则（(e) 中已写出部分）；追溯链设计与 evidence.json 核心字段（(f) 中已实现部分）。

### 连接器端点（第 6 项）

11. 程序化 `push_files` 推送方式受平台支持，且保持原有审批、权限与凭据安全边界；可承认为后续交付的常规方式（须每次写明调用形式并遵守推送前 head 核对，见 §11）。

### D1（第 7 项，方向性）

12. UI 停用为默认操作路径（GPT-18 已确认）；不批准执行（待 CI 补核 + 东旭确认）。

---

## 9. 必须修改事项（汇总）

### S3：交付报告表述降级（须改，不阻塞 V1 的其他部分）

- **R-S3**：交付报告 §2 的 S3 ✅ 须降级为“调用关系已修复；逐字节同一性已验证至已审核原件（07-report 分支文件），原始本地出处未独立核实，待 GPT 裁决”。矩阵文件的定位说明与交付报告的无条件 ✅ 之间存在依据落差，不得以交付报告单方表述作为 S3 已闭合的依据。

### S5/E8：补齐 E8（须改；是否构成执行阻塞由 GPT 裁决）

- **R-E8a**：补磁盘写满（ENOSPC）模拟（方案稿 E8 为“磁盘写满/只读挂载”两者，目前仅只读路径已验证）。
- **R-E8b**：补“非 IntegrityError 映射为 rejected”的代码层（目前仅为用例 detail 的文字主张，代码中不存在该映射层），或经 GPT 批准正式缩减 E8 范围并书面记录。

### 独立仓库设计：P-C1–P-C5（须改，见 §5.3）

- **P-C1**：跨 run 检索设计 + 长期证据落点（含“artifact 名带 run 序号”与 workflow 固定名的不一致纠正）。
- **P-C2**：冻结模块原始出处可核实说明，或由 GPT 定性证据效力上限（与 §3 的 S3 裁决同一问题，一并裁决）。
- **P-C3**：密钥扫描 / 推送保护规则 + 日志与 Step Summary 内容排除规则 + 测试密钥明文提交书面安全论证（或改为更安全的注入方式）。
- **P-C4**：证据字段与实现一致（补写 run_id 与版本字段，或改设计口径；`base_commit` 常量更新责任）。
- **P-C5**：先修复 S1–S7（S3/S5 见本节）；建库与执行仍须 GPT 明示授权。

### 设计与实现的小出入（须随后续提交纠正，不阻塞）

- **R-D1**：设计 §1.2“四个文件”改为 6 个文件（或改述为“四组文件”）。
- **R-D2**：暂存 workflow 文件头“激活需要 GPT 裁决的 main 单文件提交”与独立仓库路径并列易生混淆，须明确两条路径的互斥关系。
- **R-D3**：LABELING §7 所称 `snapshot_policy_note` 字段在 evidence.json 中实际不存在（M2）；S8 设计 §6 所称 run_id 与版本字段实际未写（见 P-C4）。

### 次要发现（不阻塞，但须记录；建议随后续提交修复）

| # | 发现 | 建议 |
|---|---|---|
| M1 | 旧表结构快照使 `--verify-against` 以未处理 `OperationalError: no such table: nonces` 崩溃（exit 1），而非逐项 FAIL 报告，且未写出 `evidence.json` | `scalar` 前加 `schema_ok` 守卫或捕获后记为 V1–V3 FAIL |
| M2 | LABELING §7 称 evidence.json 顶层有 `snapshot_policy_note` 字段，实际不存在 | 纠正文档或补字段（见 R-D3） |
| M3 | 交付报告 §1 的 13 文件表把自身列入 019f7195 的变更集；实际它是 e006e152 的唯一新增 | 纠正提交归属表述 |
| M4 | 执行方快照 SHA 与分项 B 复跑 SHA 不同 | 属预期（时间戳字段不同），行内容已逐项核对一致，无须处理 |
| M5 | S8 设计 §6/§5.2 两处与实现的小出入（run_id/版本字段、nonce 样本打印） | 见 P-C4；workflow S1 门禁仅打印计数与表结构 |
| M6 | 脚本内 `joined_child` 函数已定义但未被调用（死代码）；E1/E2 子进程实际使用 `wait_kill` | 代码整洁，不影响结论 |

### D1：无代码修改；须补确认（见 §7.3 P-1）

- 东旭确认亲自操作 + 时间窗口；新提交 CI 补核闭合 (b)(c)。

---

## 10. 尚缺证据清单（汇总）

1. 019f7195 与 e006e152 所触发的全部 CI 运行的编号、事件、结论、作业结论与 annotations 数字（API 403、check-runs 通道须审批；须主会话浏览器补核，见 §7.4）。
2. 核查时刻是否存在在途任务（无可用运行列表；执行前须立即再查）。
3. S3 同一性根源证据：原始本地路径 `wb-work/antiforgery-impl/` 的文件内容与校验记录；传递链条工作区时间戳出入（00-06-35 vs 03-21-33）的书面说明（见 §3）。
4. E8 磁盘写满模拟与“映射为 rejected”的代码实现（见 §4.4）。
5. 独立仓库 P-C1–P-C5 的补齐证据（见 §5.3）。
6. `base_commit` 硬编码常量的更新责任与校验方式；run_id 与 Python/SQLite/平台版本字段的写入证据（见 §5.2 (f)）。
7. 测试密钥明文提交的安全论证；密钥扫描/推送保护与日志排除规则的书面证据（见 §5.2 (e)）。
8. Python 3.11 验收环境下的脚本运行结果（分项 B 环境为 3.12.3；workflow 已 pin `python-version: '3.11'`，云端结果待执行后取得）。
9. V1 在 GitHub Actions 上的任何执行结果（未执行，合规停止）；artifacts 实际可下载性与内容（无 artifact 可供核查）。
10. `verify()` 全流程（签名/新鲜度）是否被 V1 行使（不在 S3 修复要求内，未验证）。
11. 东旭确认亲自操作与时间窗口（无转达文本）。

---

## 11. 需 GPT 裁决事项清单

1. **S3 同一性标准**：是否接受 07-report 分支比对作为同一性标准（路径 1：S3 闭合，记录为“与已审核原件逐字节一致；原始本地出处未独立核实”），或要求补交原始文件入库比对（路径 2：比对一致才闭合）？在裁决前，S3 维持“部分满足”，SQLite V1 不得据此视为 S3 已修复而放行执行。
2. **交付报告 S3 表述**：是否要求执行方将交付报告 §2 的 S3 ✅ 降级为“调用关系已修复；逐字节同一性已验证至已审核原件，原始本地出处未独立核实，待 GPT 裁决”，或接受现有表述？
3. **E8 缺口是否构成执行阻塞**：E8 磁盘写满未模拟、“映射为 rejected”无代码实现，是否须补齐后方可执行 V1，或批准正式缩减 E8 范围（仅只读路径）并书面记录？
4. **SQLite V1 执行授权**：S3（事项 1）、E8（事项 3）、新提交 CI（事项 6）闭合后，是否授权执行 V1 云端验证（及在何种仓库形态下执行——独立仓库或 main 单文件提交）？
5. **独立仓库 P-C1–P-C5**：是否要求执行方补齐 P-C1–P-C5 后通过再审，方可建库或执行？其中：P-C1 的长期证据落点与跨 run 检索方向（run-id 方案 / workflow_run 方案 / 其他）由 GPT 定方向；P-C2 的证据效力上限（与事项 1 一并裁决）；P-C3 的测试密钥明文提交方式是否接受，或要求改为更安全的注入方式；P-C4 的字段与实现一致。
6. **CI 补核方式**：§7.4 的浏览器补核由主会话执行，补核结果是否直接作为 D1 前置条件 (b)(c) 的最后闭合（无需再起审核轮次）？
7. **D1 停用**：待 CI 补核闭合 (b)(c) 且东旭确认亲自操作与时间窗口后，是否按 §7.3 可操作建议执行（由 GPT 通知用户执行）？
8. **程序化 push_files 推送方式**：是否承认为后续交付的常规方式（须每次写明调用形式——CLI `push-files` 或 `call-tool push_files`——并遵守推送前 head 核对）？
9. **M1 旧表结构崩溃式失败报告**：是否须修复（`schema_ok` 守卫或捕获后记为 V1–V3 FAIL）后方可执行 V1，或接受失败方向正确即可？
10. **C-6 延后确认**：PR #7 合并裁决仍延后至 D4 通过后（沿用既定顺序）。
11. **215/645 过期 meta 行**：workflow 内写死的 215/645 期望值是否随后续提交更新为 223/669（轻微非阻塞；新运行的 meta 行是否仍在未核实，列入 §7.4 补核）。

---

## 12. 关键 SHA 清单（协调员与分项审核员核实）

| 对象 | SHA / 值 |
|---|---|
| PR #7 最新 head（本轮锁定对象，审核结束时复核未移动） | `e006e1523f5589a8a393435259b96e9ffc099a93`，open，未合并 |
| PR #7 base / main tip | `24b59e4c9030bf87c373a6af9bdf5303e333a4a0` |
| 验收基线 | `8dba29d882b807ecf7af265c5243c21ed404c326` |
| 整改提交 019f7195 | `019f7195956b1cb2ba0221371a32a233783b9271`（2026-12-02T02:00:54Z） |
| F6 接受文件（未变） | CONFIG `e369e8d6fa61…`（21,782 B）；测试 `4c4422ffb7fa…`（39,069 B）；state `66b98c7308c4…`（5,520 B） |
| 冻结功能代码（未变） | review_queue `b7d9313f46ae…`；prompt `455fcc017f96…`；workflow `320ff0f17ec5…` |
| 13 整改文件 blob（全 40 位） | 见 §1.2 表（分项 A 逐文件取回重算，全部 MATCH；分项 B 14/14 MATCH 复核） |
| 交付报告 blob | `2823e3723e94d1b18c21191037967da3e3658c6e`（7,240 B） |
| frozen_ref `review_auth_ed25519.py` | blob `b37b0f2c1ad7ee093945f82d693984d7dbbffbce`（9,913 B）；SHA-256 `61655d32621dbceb349746567fd340ec7a77307afd6022e03447bb89b5cb99aa` |
| frozen_ref `ed25519_verify.py` | blob `8562c97e1f65b0977d2aae901cf5c9cbe551c55b`（2,855 B）；SHA-256 `638822e892b8999fb917dd510a9add3680458aa24ba3b79a37c579ea2ab15d14` |
| 07-report 分支原件（与 frozen_ref 逐字节相同，协调员本人复核） | `docs/gpt-wb-20261202-07/antiforgery-impl/review_auth_ed25519.py` blob `b37b0f2c1ad7…`；`ed25519_verify.py` blob `8562c97e1f65…` |
| 清单 `FROZEN_MODULE_SHA256.json` | blob `268b2769207a…`（1,808 B） |
| 新注入脚本 / 新 workflow | `b2ff80b261b3…`（35,188 B）/ `53d4090c34ce…`（7,217 B） |
| 独立仓库设计 | blob `4b318900eb11…`（9,451 B） |
| main queue.json（零写入佐证） | `4222bdc160ecb207431840f7e5c4722fbe34b2fc`（version 26） |
| main workflow（D1 未执行佐证） | `209dfc7e59d945f2d5e932abba59b90420778351`（3,245 B，schedule `'3,13,23,33,43,53 * * * *'` 在位） |
| 分项 B 复跑快照 SHA-256 | `5d9d45e354813d43976909ffe856c584aa3372d207814e07c96f959201f60b68`（20,480 字节，5 nonce，3 idem） |
| 执行方快照 SHA-256（供参考） | `be41bf8f…`（20,480 字节；与复跑 SHA 不同属预期，时间戳所致） |
| 行数统计 | 019f7195：`+1,909/−378`（git numstat 复算一致） |
| 时效断言失效时刻 | 2026-12-03T00:20:35Z（2026-12-03 08:20:35 CST） |
| 注释总数 | 按 **669** 计（3 轮 × 223；每轮 170+53），不得再引 645 |

---

## 13. 明确未验证清单

- 019f7195 与 e006e152 所触发的全部 CI 运行的编号、事件、结论、作业结论与 annotations 数字（API 403、check-runs 通道须审批；须主会话浏览器补核，见 §7.4）。
- 核查时刻是否存在在途任务（无可用运行列表）。
- S3 同一性根源：原始本地路径 `wb-work/antiforgery-impl/` 的文件内容与校验记录；传递链条工作区时间戳出入的书面说明（见 §3）。
- E8 磁盘写满模拟与“映射为 rejected”的代码实现（本轮唯一缺口，见 §4.4）。
- 独立仓库 P-C1–P-C5 的补齐内容（见 §5.3）。
- Python 3.11 验收环境下的脚本运行结果（分项 B 环境为 3.12.3）。
- V1 在 GitHub Actions 上的任何执行结果（未执行，合规停止）；artifacts 实际可下载性与内容。
- `verify()` 全流程（签名/新鲜度）是否被 V1 行使。
- 东旭确认亲自操作与时间窗口。
- D1 停用后的状态（未执行，故未核查）。
- 本批推送当时的批准卡是否逐次弹出（未直接观测；结论依据连接器文档的 fresh-approval 机制与预审批实验的方法层拒绝）。
- 独立测试仓库建库后的实际行为（未建库，未执行，故未核查）。
- 本报告未重新验证 F6 内容（GPT-18 已正式接受并关闭）、未重新验证 17-A 附录 A 的浏览器结论（引用）、未重新验证 17-A §2 的 CI 核查表（引用）。

---

## 14. 审核记录与方法说明

- **分工**：协调员通读 17-A 最终报告全文（含附录 A）后，并行分派四项分项审核（A：变更范围 + S3；B：S1–S8 + E1–E8；C：独立仓库设计 + 连接器端点；D：最新提交 CI + D1 条件）；各分项审核员独立取回、重算 blob、本地复跑或实测；协调员通读四份分报告全文，复核关键断言（PR #7 head 终核、frozen_ref 与 07-report 原件逐字节一致、10-report/14-plan 分支无原始模块、交付报告 S3 一行原文），裁决分项 A/B 的 S3 分歧，统一成此一份最终报告。
- **环境**：分项 A/B/C/D 各自的本地环境（Python 3.12.3 / Linux；分项 B 另用 SQLite 3.45.1 实测 S1/S2/E1–E8）。协调员复核：PR #7 head（list_pull_requests）、frozen_ref 与 07-report 原件（各取回重算 blob 与 SHA-256）、10-report/14-plan 分支 `docs/` 目录列举、交付报告 S3 一行原文。
- **CI 核查限制**：公开 Actions API 文本抓取返回上游 403，按指引未重复请求；连接器 `get_check_runs` 不在只读集合内、须写能力审批，按任务要求跳过；#220–#229 与 F6 结论引用 17-A 附录 A，不重复验证；新提交 CI 须主会话实时浏览器补核（见 §7.4）。
- **未做**：未写 GitHub、未发 PR 评论、未创建仓库、未启动 SQLite 测试、未修改任何代码、未执行 D1 停用、未复跑 F6 测试套件、未读取或披露任何真实凭据（注入脚本 L77 的测试密钥赋值在工具输出中已被平台脱敏，分项 C 未记录、未复述）。
- **归档**：本报告仅提交为审核意见，不写入 GitHub，不发 PR 评论。归档由主会话处理。

---

## 附录 A. 主会话 CI 补核（2026-12-02 10:23–10:24 CST，实时浏览器只读核查，未登录）

本附录由主会话追加，闭合报告 §7.4 的补核清单（新提交 CI 与 D1 前置条件 (b)(c)）。核查方法与既往各轮一致：公开运行页的状态、作业图与注释；作业日志与作业摘要未登录不可见。

### A.1 核查结果：新提交运行 #230–#232 全部 Success；e006e152 的 push 运行缺失

| 编号 | 事件 | 头提交 | Run ID | 结论 | verify | stress | queue |
|---|---|---|---|---|---|---|---|
| #230 | push | 019f7195（完整 SHA 已核实） | 46791785855 | **Success**（29s） | 9s 成功 | 27s 成功 | skipped |
| #231 | pull_request synchronize | 019f7195 | 46791793367 | **Success**（52s） | 9s 成功 | 23s 成功 | skipped |
| #232 | pull_request synchronize | e006e152 | 46792164647 | **Success**（28s） | 8s 成功 | 24s 成功 | skipped |

全部 3 个运行的注释数字一致：每轮 TOTAL 170 例（6 模块）+ V24 TOTAL 53 例（1 模块），failed modules: none；verify-done“all 3 rounds passed with zero failures”；stress concurrency 100/0、regression 10/0、zero_failures=True；每运行页均为 2 warnings（Node.js 20）+ 7 notices。**3 个运行的 verify-meta 行仍含过期写死值 rounds=3、cases_per_round=215、total=645**；按注释实际数字，每轮真实总量为 170+53=223，三轮为 669。

### A.2 缺失的运行：e006e152 的 push 运行不存在

预期每个提交触发 push + PR sync 各一次，共 4 个运行；实际只找到 3 个。**e006e152 只有 PR 运行 #232，没有对应的 push 运行**（分支列表 10:23 与 10:24 两次查看，第二次为刷新后，均未出现）。019f7195 则 push（#230）与 PR（#231）齐全。此为 17-A 中 c31093ec 缺 push 运行的同类先例。PR 运行 #232 测试的是同一 head（e006e152）的代码且已通过；缺失的 push 运行未出现在列表中，原因未核实（未推断），记为残余项。

### A.3 在途任务与 main 定时运行

- **检查时刻没有任何运行在进行中**（PR 分支列表与 main 分支列表均无进行中状态）。
- main 分支定时运行逐个确认：**#219（08:24 CST，10s，Success）、#218（06:45，8s，Success）、#212（05:02，11s，Success）、#205（02:55，8s，Success）、#204（00:54，19s，Success）**。至此 main schedule 运行 #204/#205/#212/#218/#219 的逐个结论全部核实为 Success，F6 报告附录 A 残留的“#205/#212 未逐个复核”限定就此闭合；零写入结论不受影响（queue.json 仍为 version 26）。

### A.4 主会话补核结论

- **§7.4 清单已全部闭合**：019f7195 与 e006e152 各自触发的运行已核查（#230/#231/#232 全部 Success，注释数字符合预期）；e006e152 的 push 运行缺失已记录（残余项，见 A.2）；新运行编号自 #230 起连续，列表页“28 workflow run results”为结果总数、不是编号。
- **D1 前置条件 (b) 与 (c) 可改判**：(b) 已触发的运行全部结束——3 个已存在运行均为 Success；缺失的 e006e152 push 运行从未出现，不构成在途任务（PR 运行 #232 已覆盖同一 head 并通过）；(c) 检查时刻无在途运行。两项的实质判断为满足，但 (b) 附带残余项（缺失 push 运行），(c) 为检查时刻快照——**执行前仍须按 §7.3 P-2 立即再查一次**。
- **D1 仍不得执行**：剩余唯一缺口为 (f) 东旭确认亲自操作与时间窗口（未确认），不由本补核闭合。待 (f) 确认后，方可按 §7.3 可操作建议执行（由 GPT 通知用户）。

---
*本报告仅提交为审核意见，不写入 GitHub，不发 PR 评论。归档由主会话处理。*
