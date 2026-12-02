# 最小缺陷最终验收报告（GPT-MUSE-20261202-21-A）

| 项目 | 内容 |
|---|---|
| 审核方 | Muse（协调员 + 5 个分项子代理并行独立核查） |
| 授权 | GPT-MUSE-20261202-21-A（2026-12-02 12:44 CST） |
| 审核对象 | PR #7，分支 `automation/v24-review-integration`，仓库 `850089545-cmyk/AIteam20261129` |
| 验收基准 | `39470aead0b0dd43ba59dfbbaadd8372504f39be`（20-A 收尾批次） |
| 锁定 HEAD | `853866373e0e3cd77e34dde56fe5299be820aef5`（open，未合并；合成时复核未移动） |
| 审核窗口 | 2026-12-02 12:45–13:00 CST |
| 上一轮输入 | `AUDIT_20A_CLOSING_ACCEPTANCE.md`（`746401e9`，含附录 A）；其中 §3 的 D-C1-1、D-C1-2、D-C3-1、D-C3-2 四项阻断/须订正项与 §7 必须修改事项为本轮直接验收输入 |
| 已关闭事项（不复核） | E8、R-C2、S3 订正、CI #236/#237（GPT-21）；F6（GPT-18）；S3 技术同一性、S1/S2/S4/S6/S7、E1–E7、连接器调用方式、M1、P-C4 本地实现（GPT-19） |

## §0 总结论：通过

**四项最小缺陷全部关闭；无实质阻断项；不再增加整改轮次。**

| 验收项 | 结论 |
|---|---|
| D-C1-1（Gate 1 门禁代码与 API 结构） | **满足** |
| D-C1-2（Job A 清单、Gate 3、Job B 路径） | **满足** |
| D-C3-1（旧值清理与扫描证据） | **满足（附残余记录项 R-21-D-1/D-2/D-3，见 §4.4–§4.5）** |
| D-C3-2（公开环境安全标准） | **满足** |
| 提交范围与回读记录（M-19-1 复发项） | **满足；M-19-1 已闭合** |
| 最新 CI（#238–#241） | **满足**（最终 head #241 运行级 + 作业级均经公开 API 亲自核实） |

**四个必须回答的问题（§8 详述）：**

- **A. 四项最小缺陷是否全部关闭？是。** D-C1-1、D-C1-2、D-C3-1、D-C3-2 逐项满足；D-C3-1 的三项残余均为报告计数精度与证据留存形式问题，无安全实质，不构成阻断。
- **B. 是否具备独立测试仓库创建条件？具备（技术层面）。** R-C1 与 R-C3 的代码与证据链已闭合；S5 的唯一实质内容（E8 缺口）已由 GPT-21 关闭，S5 随之可视为满足（形式认定见 §8.2，请 GPT 裁决确认）。建库仍须 GPT 两次独立、明示授权（建库授权不隐含执行授权），此为程序门槛，非缺陷。
- **C. 是否具备后续云端执行申请条件？具备。** 检索 workflow 按原文已可在云端跑通（代码层验证完成、本地正反向重放通过）；实际云端执行仍须 GPT 另行授权，首次云端跑通后方可称“跨 run 检索已验证”。
- **D. D1 是否具备用户亲自操作条件？不具备。** 前置条件 (a)–(e) 满足，仅缺 (f) 东旭本人确认（亲自操作 + 时间窗口）。与 20-A 时点相同，无变化。

**C-9 状态：** 正常，未跨越有效期。观测值 `updated_at` 2026-12-02T00:25:00Z、`observed_as_of` 2026-12-02T00:20:35Z、count 4，未变；首次过期 2026-12-03 08:20:35 CST；本验收未跨越该时间，未作任何修改。如后续工作跨越该时间，须报告 GPT 单独裁决刷新（GPT-20 要求）。

---

## §1 审核对象与锁定

### 1.1 提交链（merge-ref 历史核实）

| 提交 | 完整 SHA | 时间（UTC） | 变更 |
|---|---|---|---|
| 基准 | `39470aead0b0dd43ba59dfbbaadd8372504f39be` | — | 20-A 收尾批次 |
| A（整改） | `11b22a1fb50e634b181f6896b9cbca755cac7fa0` | 2026-12-02T04:32:49Z | 20 文件（11 增 + 9 改，0 删） |
| B（交付报告） | `e39005873346441bd8cdfb165d84a4b1e67532f2` | 2026-12-02T04:37:57Z | +1 交付报告文件（blob `82d09313a987179fcabd0b392338214fdc3748d4`） |
| C（回读记录追加） | `853866373e0e3cd77e34dde56fe5299be820aef5` | 2026-12-02T04:39:15Z | 交付报告 1 文件改动（blob → `efc0ccb1988dc53cf30f9038550b58018286f7be`） |
| merge-ref（不计入范围） | `252992ffae2e747ed721e3cce9b365536df8b19f` | 2026-12-02T04:39:19Z | Merge 85386637… into 24b59e4c… |

净变更 **21 文件（12 增 + 9 改，0 删除）**，树文件数 132 → 144。全部变更位于 `automation/sqlite_v1_staging/` 与 `docs/gpt-wb-20261202-18/20/21/` 内；`.github/` 零触碰；无范围外文件。

### 1.2 分项报告（工作底稿）

| 分项 | 内容 | 报告 |
|---|---|---|
| A | 三提交变更范围 + 回读记录 + F6/冻结/main | `21a-parts/part-a-scope-readback.md`（28,516 B） |
| B | D-C1-1 门禁代码与 API 结构 + 10 项正反向测试 | `21a-parts/part-b-gate1.md` |
| C | D-C1-2 清单路径 + Gate 3/Job B shell 校验 | `21a-parts/part-c-gate3.md` |
| D | D-C3-1 扫描 + D-C3-2 公开标准 | `21a-parts/part-d-scan-public.md`（26,610 B） |
| E | CI + D1 + C-9 | `21a-parts/part-e-ci-d1.md`（34,134 B） |

各分项均独立复算 blob、独立重跑本地测试（合成数据，Python 3.12.3），不只信执行方自述。协调员另做独立抽查（§13.2）：Gate 1 辅助脚本 blob 与可执行引用计数、Job A 清单生成行、旧值清理（哈希法）、F6/冻结三文件 blob、PR #7 head 合成时复核。

### 1.3 不变基线（逐字节核对，全部未变）

| 文件 | blob（前 12 位） | 大小 |
|---|---|---|
| `scripts/review_queue.py`（冻结） | `b7d9313f46ae` | 15,879 B |
| `automation/AUTOMATION_PROMPT_V24.md`（冻结） | `455fcc017f96` | 6,454 B |
| `.github/workflows/ai-team-poll.yml`（冻结） | `320ff0f17ec5` | 6,962 B |
| `frozen_ref/review_auth_ed25519.py` | `b37b0f2c1ad7` | 9,913 B |
| `frozen_ref/ed25519_verify.py` | `8562c97e1f65` | 2,855 B |
| `automation/CONFIG.md`（F6） | `e369e8d6fa61` | 21,782 B |
| `scripts/ai_team_v24_test.py`（F6） | `4c4422ffb7fa` | 39,069 B |
| `automation/state/state_of_record.json`（F6） | `66b98c7308c4` | 5,520 B |
| main `automation/state/queue.json` | `4222bdc160ec`（version 26，332 B） | — |
| main workflow | `209dfc7e59d9`（3,245 B，schedule 在位） | — |
| main tip | `24b59e4c9030bf87c373a6af9bdf5303e333a4a0` | — |

---

## §2 D-C1-1：满足

**20-A 缺陷：** Gate 1 断言 `artifacts_count >= 1`（crossrun.yml L101），但真实 `GET /actions/runs/{id}` 响应从不返回该字段，Gate 1 按原文恒失败。

### 2.1 修复路径：改查 artifacts 列表端点（20-A 二选一中的第一条）

- 新辅助脚本 `automation/sqlite_v1_staging/gate1_source_run_check.py`（7,270 B，blob `fe03b29d202e8cd108eeb2ca87b9d344dc508e84`），单文件、全树唯一路径。
- 旧内联 heredoc Python（含 L101 `artifacts_count` 断言）已删除；crossrun.yml 改为两次 curl（单 run 端点 + artifacts 列表端点，非 200 即硬失败），再以 6 个 CLI 参数调用该辅助脚本（参数名逐字一致）。
- Gate 1 判定：`total_count >= 1` + artifact 名 + `expired == false` + `workflow_run.id` 关联 + 可选 workflow 名断言（O-C1-1 纵深防御）。超出最低要求。
- **`artifacts_count` 可执行读取：0 处。** 协调员独立复核：该字面量在辅助脚本中出现 4 次，均为 docstring/注释/成功打印字符串中的根因说明文字；`.get("artifacts_count"` 形式的可执行读取 0 次；`total_count` 出现 9 次。crossrun.yml 中亦仅剩 2 处注释说明。

### 2.2 API 响应结构：所读每个字段均经核实存在且含义一致

| 端点 | 所读字段 | 核实依据 |
|---|---|---|
| 单 run 端点 `GET /actions/runs/{id}` | `status` / `conclusion` / `head_sha` / `name` | 20-A run #233 live 记录 + 官方 “Get a workflow run” schema（本轮经搜索结果核实） |
| artifacts 列表端点 `GET /actions/runs/{id}/artifacts` | `total_count` / `artifacts[]` / `name` / `expired` / `workflow_run.id` | 官方 “List workflow run artifacts” 响应示例与 schema（本轮 2026-12-02 04:51 UTC 取回） |

证据缺口（诚实记录，非代码缺陷）：本轮 live API 文本抓取两次返回 403（与 20-A 同），未重试，run #233 响应沿用 20-A 记录；本仓库现无带 artifact 的运行，故无 live 非空 artifacts 响应；Gate 1 云端实测未执行、未授权。

### 2.3 10 项正反向测试：真实有效，无恒真

执行方声称的 10 项位于 `tests/test_gate1_gate3_local.py` 的 `gate1_scenarios()`（L136–L175），正 2（P1–P2）/反 8（N1–N8）。两条独立路径重跑：

- **路径一（harness 原样重跑）：16/16 场景符合预期，exit 0**；其中 Gate 1 的 10 项与归档 `gate_evidence.json` 的 exit 逐项一致（10/10 MATCH）；Gate 3 的 6 项亦全部一致。
- **路径二（独立重建，不复用 harness 构造器）：22/22 检查符合预期，差异 0**（10 项重建 + 3 项真实形状输入 + 9 项补充探针；CLI 两项另计，均符合预期）。

逐项核查（正向基准：`status=completed / conclusion=success / head_sha=39470aea… / name="sqlite-v1-validation (isolated, manual only)"`；基准 artifacts 列表 `total_count=1`、`artifacts=[{name=sqlite-v1-synthetic-artifacts, expired=false, workflow_run.id=46803951244}]`）：

| # | 测试 | 输入 | 预期 | 重跑 | 失败检查项（独立重建） | 恒真性 |
|---|---|---|---|---|---|---|
| 1 | G1-P1-valid-real-shape-pass | 真实响应形状（35 字段模板，**无 `artifacts_count` 键**）+ 非空列表 | exit 0 | 0 / 0 ✅ | 无 | 非恒真：同一 helper 在空列表下 exit 1；旧字段走私下仍 exit 1 |
| 2 | G1-P2-workflow-name-assert-pass | P1 + `--expected-workflow-name` 与 run `name` 相等 | exit 0 | 0 / 0 ✅ | 无 | 非恒真：N7 下 exit 1 |
| 3 | G1-N1-expired-artifact-reject | artifact `expired=true` | exit 1 | 1 / 1 ✅ | 仅 `artifact validity` | 非恒真，单项隔离失败 |
| 4 | G1-N2-name-mismatch-reject | artifact `name="other-artifact"`，`total_count` 仍为 1 | exit 1 | 1 / 1 ✅ | 仅 `artifact identity` | 非恒真：数量通过≠放行 |
| 5 | G1-N3-wrong-run-association-reject | artifact `workflow_run.id=999999999` | exit 1 | 1 / 1 ✅ | 仅 `artifact source-run association` | 非恒真，单项隔离失败 |
| 6 | G1-N4-total-count-zero-reject | `total_count=0`、`artifacts=[]` | exit 1 | 1 / 1 ✅ | `total_count >= 1` + `artifact identity` 两项 | 非恒真：空列表确实拒绝 |
| 7 | G1-N5-conclusion-failure-reject | run `conclusion="failure"` | exit 1 | 1 / 1 ✅ | 仅 `source run conclusion == success` | 非恒真，单项隔离失败 |
| 8 | G1-N6-head-sha-mismatch-reject | run `head_sha="000…0"`（40 个 0） | exit 1 | 1 / 1 ✅ | 仅 `source run head_sha == expected_head_sha` | 非恒真，单项隔离失败 |
| 9 | G1-N7-workflow-name-mismatch-reject | run `name="some other workflow"` + 断言期望主 workflow 名 | exit 1 | 1 / 1 ✅ | 仅 `source run workflow identity` | 非恒真，与 P2 正反向对 |
| 10 | G1-N8-missing-workflow-run-reject | artifact 对象整体缺失 `workflow_run` 键 | exit 1 | 1 / 1 ✅ | 仅 `artifact source-run association` | 非恒真，缺失关联时 fail-closed |

**逐项结论：10/10 全部符合预期；无一项恒真。** 除 N4（空列表天然同时触发数量与身份两项）外，每项反向输入均只触发其针对的那一项检查失败——断言之间相互隔离、无互相掩盖。

补充探针（不属于声称的 10 项，仅作 robustness 佐证，全部符合预期）：A1（20-A 真实 run #233 形状 + 文档 schema artifact 列表 → 通过；**旧 Gate 1 在此输入上恒失败，新 Gate 1 通过——为修复的最直接证据**）；A2（真实空 artifacts 响应 → 拒绝）；A3（run_meta 走私 `artifacts_count=1`、列表仍为空 → 拒绝，旧字段无法“挽救”空列表）；C1（`status=in_progress` → 拒绝）；C2（期望 SHA 全大写 → 通过，大小写不敏感）；C3（`total_count=1` 但 `artifacts=[]` → 拒绝）；C4（`total_count="1"` 字符串 → 拒绝）；C5（artifact 缺失 `expired` 键 → 拒绝）；C6（`workflow_run=null` → 拒绝）；C7（1 个匹配合格 + 1 个不匹配过期 → 通过）；C8（`--source-run-id abc` → 拒绝）；C9（run_meta 缺失 `head_sha` → 拒绝）；D1/D2（workflow 同款 CLI 参数端到端：真实形状 exit 0、空列表 exit 1）。

### 2.4 workflow 与本地测试使用同一份门禁代码

全树检索：`gate1_source_run_check.py` 仅有一条路径；`def validate` 全树仅 helper 一处；crossrun.yml L124 直接执行该文件；harness L50–L51 以 `STAGING / "gate1_source_run_check.py"` 定位、L130–L141 以 subprocess 调用同一文件（非 import 副本、非手写复刻）。**无第二份手写副本，无需 diff。**

### 2.5 观察项（不构成缺陷）与尚缺证据

- **O-B1：** `artifacts_count` 字面字符串未归零（helper 4 处、crossrun.yml 2 处注释，均为根因说明）。功能引用已消除；是否要求字面零出现请 GPT 裁决（本报告认为不应为此再起整改）。
- **O-B2：** artifacts 列表分页——curl 未带 `per_page`，默认每页 30 条；超 30 个且目标不在第一页时 Gate 1 fail-closed 拒绝（不误放行）。本仓库场景仅 1 个 artifact，无实际影响；可加 `?per_page=100` 或 `?name=…` 服务端过滤。非阻塞。
- **O-B3：** 未传 `X-GitHub-Api-Version` 头。GitHub 对缺省版本头有默认行为，所用字段在两个版本下均稳定。非阻塞。
- **O-B4：** workflow 身份断言为 opt-in（`expected_workflow_name` 选填、默认 `""`；不填时不做该断言）。Gate 2 的 artifact 名要求仍在下游兜底。符合 20-A“建议顺带加上”的定位；如 GPT 希望默认必断言，可改为必填。非阻塞。
- **O-B5：** 声称的 10 项无 `status != completed` 的反向场景（有 conclusion 失败 N5 与 head_sha 不符 N6）。补充探针 C1 证实 helper 对此正确拒绝。测试覆盖小缺口，不是代码缺陷；建议后续补一个该场景，不阻塞本次结论。
- **尚缺证据（均为云端执行类）：** Gate 1 云端实测；run #233 live 响应全文的本轮重取（403）；live 非空 artifacts 响应（本仓库不存在）；Python 3.11 环境下的门禁执行结果（本地为 3.12.3，执行方为 Windows/Git Bash；workflow 已 pin `python-version: '3.11'`，待云端执行后取得）；`RUN_META_FIELDS` 35 字段模板“逐字取自真实响应”的全称声称（仅 load-bearing 的 4 个被读字段已双重证实）。

**D-C1-1 结论：满足。** 修复后 R-C1 的 Gate 1 环节不再恒失败；R-C1 整体是否闭合取决于 D-C1-2 的结论与云端实测（见 §3、§8）。

---

## §3 D-C1-2：满足

**20-A 缺陷：** Job A 以 `sha256sum build/v1/snapshot.db > build/v1/SHA256SUMS` 生成清单（主 workflow L145），条目含 `build/v1/` 前缀；下载布局扁平后 Gate 3 与 Job B 的 `sha256sum -c` 恒失败（L201）。

### 3.1 修复路径：清单生成改为裸文件名（20-A 二选一中的第一条）

- validation.yml L157–L161：`working-directory: build/v1`，`sha256sum snapshot.db > SHA256SUMS`。旧 L145 形式已不存在（协调员独立复核：`sha256sum build/v1/snapshot.db` 可执行形式计数 0；唯一残留为 L151 注释，明确标注 "former"，说明旧命令形状）。
- Gate 3（crossrun.yml L154–L170）与 Job B（validation.yml L219–L222，`cd build/v1` + `sha256sum -c SHA256SUMS`）措辞未变，因清单形状已改而自然一致。
- 清单仍仅含 `snapshot.db` 一项（key file 0 处命中）；Gate 3 的 `test -s` 与 Job B 的上传/下载步骤与新扁平布局一致。crossrun.yml L148 注释将 Job A 命令意译为 `(cd build/v1 && …)`，实现用 `working-directory: build/v1`——语义等价。

### 3.2 本地 shell 重放（合成数据，GNU coreutils 9.4）

| 场景 | Gate 3 | Job B | 结果 |
|---|---|---|---|
| (a) 正确文件 | exit 0，`snapshot.db: OK`，清单恰 1 行 | exit 0 | ✅ 通过 |
| (b) 单字节篡改 | exit 1，`snapshot.db: FAILED` | exit 1 | ✅ 失败（正反向有效） |
| (c) 缺失快照或缺失清单 | exit 1（`test -s`） | exit 1（`sha256sum -c`） | ✅ 失败（正反向有效） |
| **旧缺陷复现**：同一合成快照，清单条目改回 `build/v1/snapshot.db` | exit 1，错误逐字与 20-A 记录一致（`sha256sum: build/v1/snapshot.db: No such file or directory`） | exit 1（`build/v1/snapshot.db: FAILED open or read`） | ✅ **旧缺陷确实存在过，修复针对的是真缺陷** |

### 3.3 尚缺证据

云端执行证据——两个 workflow 均未在 GitHub Actions 上跑过；扁平下载布局未在真实运行中观测；布局前提基于 upload-artifact@v4 文档化的最小公共祖先行为 + 本地模拟，**不得以本地结论代替云端运行**。

**D-C1-2 结论：满足。** 该缺陷位于 workflow shell 胶水层，不重新打开已关闭的 S2。

---

## §4 D-C3-1：满足（附残余记录项）

**20-A 缺陷：** 旧 52 字符固定值（SHA-256 前 16 位 `ece765ac290799cc`，值本身从未转录、未记录）原文出现在本提交的 `delivery20.md` L36 与 `localval20.md` L35，各 1 处，各自声称“0 处”；`token_hex`“共 4 处”计数不准确（实际 17 文件内共 12 处）；扫描无工具名/命令/原始输出、不可复现。

### 4.1 旧值已从当前交付文件中清理（全量扫描，不只看声称）

- 协调员对新 head 全树 144/144 文件做哈希扫描：**0 处命中**旧值（SHA-256 前 16 位 `ece765ac290799cc`；值本身未转录）。
- 两处旧位置已清理：`delivery20.md` 旧 L36 → 新 L38、`localval20.md` 旧 L35 → 新 L35，均改为前缀引用（合规引用）。
- 仅 9 行提及该前缀本身，均为合规引用。
- 协调员补充核查：`localval20.md` L43 有一处 52 字符子串，实为 64 字符快照 SHA-256 摘要的一部分（哈希前缀 `65b669a3c50c9e1a`，与旧值不同），不是旧值残留，也不是密钥。
- **历史提交未改写：** `delivery20.md` 在 39470aea 版重取（7,589 B，blob `656eb5c7456b…`），L36 旧值仍在——订正仅以跟进文档进行，符合要求。

### 4.2 扫描工具、命令、范围、退出状态、原始输出：真实可复现

- 具名工具已交付：`tests/secret_residue_scan.py`（8,064 B，blob `64609a8dfdbd…`）；命令/范围/退出状态已记录（修复前 exit 1、5 处命中；修复后 exit 0 + 反向控制）；输出 JSON 已交付（`SECURITY_SCAN_EVIDENCE.json`，1,045 B，blob `e4135940289d…`）。
- 分项 D 独立三重复现：(1) 干净范围 exit 0；(2) 植入 52 字符合成值 exit 1、1 处命中；(3) 以进程内推导的真实目标值复现——旧文件上恰 2 处命中（delivery20 L36 + localval20 L35）另加 3 处 `TEST_SECRET` 字面命中 = 执行方声称的修复前 5 处命中，新文件上 0 处。**与执行方声称完全一致。**
- 三处关联声称均已订正：提交 `11b22a1f` 自身 message NOTE 与 21 批交付报告 §2.4 第 5 项明确承认 39470aea 时点“0 处旧值残留”声称不实（2 处）；矩阵 §三与设计 §5.3 各得行内订正指引，原文保留。

### 4.3 `token_hex` 计数

- 第 4 批 17 文件内实际 **12 处**（分项 A 的 11 处为少计 1 处），本轮已统一为 12 处；21 批交付报告 §2.3 的“全仓复计 15 处”实际为 **21 处**（第 4 批 12 + 新文件 8 + 19 批矩阵既有 1）——见残余项 R-21-D-1。

### 4.4 残余记录项（无安全实质，不构成阻断）

| 编号 | 内容 |
|---|---|
| **R-21-D-1** | §2.3“全仓复计 15 处”实际为 21 处（第 4 批 12 + 新文件 8 + 19 批矩阵既有 1）；第 4 批分布“交付报告 2、矩阵 3”在新 head 已变为 3/2。计数在报告写成前跑过、写成后未重跑——与 M-20-A-3 同类的计数误差模式，在订正章节内复发。 |
| **R-21-D-2** | 无原始 stdout 日志归档；证据 JSON 缺少命令/退出码/时间戳/文件数字段。 |
| **R-21-D-3** | 范围文字“9 modified + 7 added”与实际不符（提交 A 为 9 改 + 11 增；净变更 9 改 + 12 增）。与 M-21-A-4 同源（见 §6.3）。 |
| **R-21-D-4** | 交付报告 §4.2 重复出现两次，且“最终分支 HEAD：e3900587”在最终 head 85386637 下已过期（见 M-21-A-3）。 |

### 4.5 协调员裁决：D-C3-1 定为“满足（附残余）”，不降级为“部分满足”

分项 D 在报告 §6 明确留出裁量权：如协调员认为订正章节内复发的计数误差值得降级，可据 R-21-D-1 改判“部分满足”。协调员裁决**不降级**，理由：

1. 四项修复要求逐项均已验证满足：旧值全量清理（144 文件 0 命中）、具名扫描工具 + 可复现命令/退出状态/原始输出、反向控制有效、报告一致性已订正。
2. 三项残余均为报告计数精度与证据留存形式问题（R-21-D-1 计数、R-21-D-2 无原始 stdout、R-21-D-3/R-21-D-4 文字），**无一触及安全实质**——旧值确实不在了，扫描确实能抓出来，反向控制确实有效。
3. GPT-21 明确指示：“如无实质阻断项，直接通过，不再增加整改轮次。”为计数误差再起一轮整改，与该指示相悖。
4. 计数误差复发模式已如实记录（R-21-D-1），作为后续交付的流程观察项；不因记录而降级本项结论，但请 GPT 在裁决中对该模式作提醒。

**D-C3-1 结论：满足（附残余记录项 R-21-D-1/D-2/D-3）。**

---

## §5 D-C3-2：满足

**20-A 缺陷：** 设计 §5.3 称 artifact 内密钥文件“仓库私有”，但仓库经 API 确认为公开（`repository.private: false`）。

### 5.1 核查结果

| 核查点 | 结果 |
|---|---|
| 设计口径 | §5.3 已逐字改为默认公开口径（“artifact 默认按公开处理…不依赖任何私密性防线”）；§4.2/§5.2/README 白名单已同步为实际 **3 项** |
| 真实数据/真实凭据禁入 artifact | §5.1/§5.2/§5.3 已写入禁令；上传白名单恰 3 条路径；上传前 nonce 检查；Gate 4 掩码 + 删除；PUBLIC 横幅均在位 |
| 不依赖仓库私有属性 | 设计不再以任何方式依赖 `private` 属性；“仓库私有”错误表述已清除 |

### 5.2 小注（不构成缺陷）

- 预推送扫描为程序性机制，未接入 workflow；crossrun workflow 尚未同步公开口径文字。
- 平台侧保护（secret scanning / push protection）诚实地留待建库后核查。

**D-C3-2 结论：满足。**

---

## §6 提交范围与回读记录：满足；M-19-1 已闭合

### 6.1 三提交完整变更范围（分项 A 独立核查）

- 递归树遍历 5 棵（39470aea：132 文件；11b22a1f：143 文件；e3900587：144 文件；85386637：144 文件；main 24b59e4c：96 文件）；逐文件取回重算 **53 次，全部 MATCH**（提交 A 的 20 个文件 @11b22a1f、交付报告 @e3900587 与 @head、17 个 39470aea 版对照文件、8 个基线核查文件 @head、2 个 main 文件）。
- 提交 A 恰 20 文件（11 增 + 9 改，0 删）；提交 B 恰 +1 交付报告文件；提交 C 恰 1 文件改动（交付报告）；净变更 21 文件（12 增 + 9 改，0 删）；`.github/` 零触碰；无范围外文件。
- F6 三文件、冻结三文件、frozen_ref 两模块、main tip/queue.json/main workflow 全部逐字节未变（§1.3）。

### 6.2 回读记录真实存在——M-19-1 闭合

- 21 批交付报告 §4.1 表（20 行，完整 40 位 blob，提交 A 完整 SHA）经独立重算 **20/20 MATCH**。
- 20 批交付报告附录 A（17-blob）在本轮 @39470aea 新鲜重算 **17/17 MATCH**。
- 提交 B 自身 blob 已核实；提交 C 的 §4.2 推送后记录真实，核心声称属实。
- **M-19-1（新交付报告 §6 承诺的回读附录表缺失）在 20 批与 21 批两份报告上均已闭合。**

### 6.3 小瑕疵（非阻塞）

| 编号 | 内容 |
|---|---|
| M-21-A-1 | §4.1 表仅一列 blob，无独立的回读列，标题却断言相等（内容已证实相等，形式缺一列） |
| M-21-A-2 | §4.2 重复出现两次 |
| M-21-A-3 | §4.2“最终分支 HEAD：e3900587”错误——实际最终 HEAD 为 85386637；`85386637` 在最终交付报告中出现 0 次 |
| M-21-A-4 | 交付报告 §2.1“9 modified + 7 added”与 §3“modified 9 + added 8”均与实际（9 改 + 11 增 = 20）及报告自身 §4.1 表不符——与 20-A 的 M-20-A-3 同类计数误差模式 |

**§6 结论：满足。** 四项小瑕疵均为文字/计数问题，随后续提交更正即可。

---

## §7 CI 与 D1 与 C-9：CI 满足；D1 不具备操作条件；C-9 正常

### 7.1 最新 CI（本批 4 个运行，#238–#241）

本轮公开 Actions API 文本抓取**成功**（不再 403），#241 的运行级措辞与作业级结论均经分项 E 亲自核实，无须浏览器补核（与 20-A 的方法偏差不同）。

| 运行 | 事件 | 头提交 | 时长 | 结论 |
|---|---|---|---|---|
| #238 | push | 11b22a1f | 28s | 运行级 success（作业级未核实——jobs API 403，未重试；见 §12） |
| #239 | PR | 11b22a1f | 50s | 运行级 success（作业级未核实；见 §12） |
| #240 | PR | e3900587 | 27s | 运行级 + 作业级 success（verify/stress 通过，queue 跳过） |
| #241 | PR | 85386637 | 24s（04:39:21–04:39:45Z） | **运行级 + 作业级 success**：verify success / stress success / queue skipped |

- #241 annotations：三轮各 170+53 零失败，stress 100/0 + 10/0，`zero_failures=True`，2 warnings + 7 notices；merge 提交 `252992ff…` 经 merge-ref 历史闭合。
- 运行总数 242（20-A 时 238；+4 = #238–#241 恰好）。
- **#241 无 push 运行不是缺失运行：** workflow 的 push 触发器 `paths` 排除 `docs/**`，而 85386637 经 compare API 核实恰改 1 个 docs 文件；与 18-A 的 e006e152（仅 PR 运行 #232）同为合规先例。
- verify-meta 的 215/645 仍为过期硬编码值（发射文件 blob `320ff0f17ec5…` 未变）；真实总数按 170+53 计为 **669**（3 × 223）。20-A 附录 A 浏览器核查记录 #237 的 verify 作业页步骤名仍为 "Three consecutive full regressions (170 + 45 = 215 per round, Python 3.11)"——215 过期的又一证据。
- 快照时点无在途运行：分支列表 30 条中 in_progress/queued/waiting 均为 0 命中；下一 schedule tick 为 04:53 UTC（审核结束后），D1 执行前须即时重查。

### 7.2 D1 前置条件：(a)–(e) 满足，仅缺 (f)

| 项 | 状态 |
|---|---|
| (a) 最新 head CI 全部完成 | 满足（#241 运行级 + 作业级均已核实；#238/#239 作业级残余见 §12，不影响最终 head 结论） |
| (b) 无在途任务 | 满足（快照时点 0 命中；执行时即时重查仍为必需，见 P-2） |
| (c) main queue.json 基线 | 满足（version 26，blob `4222bdc160ec…`，未变） |
| (d) main workflow 基线 | 满足（blob `209dfc7e…`，schedule 在位；D1 未执行） |
| (e) muse-review-poll 状态 | 满足（启用中，15 分钟周期，C-9 职责在位；最新一次 12:44:48 CST 成功，无告警） |
| **(f) 东旭本人确认（亲自操作 + 时间窗口）** | **未确认**——全文检索 `~/memory/2026-12-02.md`（779 行）：全部命中均为 GPT 安排指令或历史记录；L102 邮箱创建确认与 L552/L612 Grok 确认属无关任务 |

**D1 结论：不具备用户亲自操作条件；仅缺 (f)。** D1 路径仍为 GPT-18/GPT-19 确认的“指定 workflow 的 UI 停用”，绝不禁用整个仓库的 Actions；由东旭本人亲自操作，Muse 负责操作前后核查。

### 7.3 C-9 状态：正常，未跨越有效期

- state 文件 blob `66b98c7308c4…`（5,520 B）未变；`updated_at` 2026-12-02T00:25:00Z、`observed_as_of` 2026-12-02T00:20:35Z、count 4。
- 核查时点 12:48:55 CST 距首次过期（2026-12-03 08:20:35 CST）约 19 小时 31 分；**本验收未跨越该时间，未作任何修改**。
- muse-review-poll 启用中，15 分钟周期，C-9 职责在位；最新一次运行 12:44:48 CST 成功，无告警。
- main review.json 仍为空队列（blob `5112eb11…`，71 B）。
- D1 停用后过期告警为**预期行为**，不是故障（17-A 报告 §7.5 V-4）。

---

## §8 四个必须回答的问题

### 8.1 A. 四项最小缺陷是否全部关闭？——是

| 缺陷 | 结论 | 依据 |
|---|---|---|
| D-C1-1 | **满足** | 改查 artifacts 列表端点；`artifacts_count` 可执行读取 0 处；所读字段逐一经官方 schema + 20-A live 记录核实；workflow 与测试共用同一辅助脚本；10 项正反向测试两条路径重跑全部通过，无恒真 |
| D-C1-2 | **满足** | 清单生成改为裸文件名（L160）；Gate 3 与 Job B 本地正反向重放通过；旧路径缺陷已复现，证明修复针对真缺陷 |
| D-C3-1 | **满足（附残余 R-21-D-1/D-2/D-3）** | 新 head 全树 144 文件 0 处旧值命中；具名扫描工具 + 可复现命令/退出状态/原始输出；反向控制三重复现一致；三处关联声称已订正；历史未改写 |
| D-C3-2 | **满足** | 设计口径改为默认公开；白名单同步为实际 3 项；真实数据/真实凭据禁入规则已写入并可执行；不再依赖仓库私有属性 |

### 8.2 B. 是否具备独立测试仓库创建条件？——具备（技术层面）

20-A 的结论 C 为“不具备”，理由三条：(1) R-C1 未闭合；(2) R-C3 未闭合；(3) P-C5 前提未全部满足（S5 仍部分满足；E8 待闭合）。本轮逐条闭合：

1. **R-C1 闭合：** D-C1-1 与 D-C1-2 均已修复并通过复审（§2、§3）。检索 workflow 按原文已可在云端跑通（代码层；云端实测本身是申请执行后才做的事）。
2. **R-C3 闭合：** D-C3-1 扫描证据已闭合（§4）；D-C3-2 公开标准已落实（§5）。
3. **P-C5 前提：** 设计 §7 的前提为“S1–S7 相关阻断项全部关闭且经 Muse 复审通过”。对照裁决：S1/S2/S4/S6/S7 已关闭（GPT-19）；S3 技术验收已关闭（GPT-19）；**S5 的唯一实质内容在 18-A 时仅剩 E8 缺口**（18-A §2：E3/E4/E5/E6/E7 均按原编号补齐并实测通过；E8 仅验证只读路径）——**E8 已由 GPT-21 正式关闭**。S5 本身未在 19-A/20-A/21-A 任何一批中重新记分（各批范围均不含 S5），故本报告**建议 GPT 裁决：S5 随 E8 关闭而视为满足，无需另起整改轮次**（见 §9 第 1 项）。

**仍须满足的程序门槛（非缺陷）：** 建库与执行各须 GPT 一次独立、明示授权；建库授权不隐含执行授权（设计 §7 已声明）。

### 8.3 C. 是否具备后续云端执行申请条件？——具备

四项最小缺陷已全部关闭；检索 workflow 的两处恒失败缺陷均已修复且经本地正反向重放验证。**申请条件已具备；实际云端执行仍须 GPT 另行授权。** 首次云端跑通后，须对云端结果做独立复核，方可称“跨 run 检索已验证”——本地结论不得代替云端运行。

### 8.4 D. D1 是否具备用户亲自操作条件？——不具备

仅缺 (f) 东旭本人确认（亲自操作 + 时间窗口）。(a)–(e) 全部满足（§7.2）。待 GPT 通知东旭、东旭确认后，执行前仍须即时重查（HEAD、CI 全部完成、无在途任务、queue.json 与 workflow 基线、poll 状态），再由东旭本人亲自执行指定 workflow 的 UI 停用，Muse 负责操作前后核查（V-1–V-5）。

---

## §9 GPT 裁决事项

1. **S5 形式认定：** S5 的唯一实质内容（E8 缺口）已由 GPT-21 关闭；建议裁决 S5 随 E8 关闭而视为满足，无需另起整改轮次。如 GPT 要求形式上的重新记分，请明示。
2. **R-21-D-1 计数误差复发模式：** 同类计数误差在订正章节内复发（§4.3、M-21-A-4）。协调员已裁决不降级（§4.5）；请 GPT 在裁决中对该模式作提醒，要求后续交付在报告写成后重跑计数。
3. **D1 (f)：** 请 GPT 安排通知东旭确认亲自操作 + 时间窗口；确认后执行前即时重查，Muse 负责操作前后核查。
4. **独立测试仓库建库授权：** 技术条件已具备（§8.2）；请 GPT 给出建库的独立、明示授权（建库授权不隐含执行授权）。
5. **后续云端执行申请：** 申请条件已具备（§8.3）；实际云端执行请 GPT 另行授权。
6. **O-B1：** `artifacts_count` 字面字符串是否要求归零（现仅存于注释/docstring/打印字符串中的根因说明）。本报告认为不应为此再起整改，请 GPT 裁决。
7. **O-B4：** workflow 身份断言（`expected_workflow_name`）是否改为必填（现为 opt-in，默认 `""`）。如 GPT 希望默认必断言，可在建库后的首次云端执行前改为必填。
8. **215/645 过期元数据：** verify-meta 的 215/645 仍为过期硬编码（真实总数 669）。请 GPT 裁决是否在建库后的首次提交中更新（不建议为此单独起一轮整改）。
9. **F6 观测值过期：** 首次过期 2026-12-03 08:20:35 CST；本验收未跨越该时间。如后续工作跨越该时间，请 GPT 单独裁决刷新；Muse 不自行修改。

---

## §10 明确未核实事项

1. Gate 1 与跨 run 检索 workflow 的**云端实际执行**（真实 token + 真实 run + 真实 artifact）：未执行、未授权，无证据；本地结论不得代替。
2. run #233 / 任何 run 的 live 单 run 响应全文的本轮重取：未完成（公开 API 文本抓取两次 403，未重试）；沿用 20-A 记录 + 官方文档 schema 交叉印证。
3. 本仓库某 run 的 live 非空 artifacts 列表响应：不存在（本仓库现无带 artifact 的运行）；非空对象字段依据为官方文档 schema。
4. Python 3.11 环境下的门禁执行结果：本轮本地为 Python 3.12.3，执行方为 Windows/Git Bash；workflow 已 pin `python-version: '3.11'`，待云端执行后取得。
5. 平台侧保护（secret scanning / push protection）：留待建库后核查。
6. #238/#239 的作业级结论：jobs API 403，未重试（见 §12）；不影响最终 head #241 的结论。
7. 主 schedule 运行 #235 的结论：沿用 19-A API 核实 + 12:04 浏览器核查（GPT-21 已关闭该项）；本轮未重取主分支运行列表（API 403，未重试）。
8. `RUN_META_FIELDS` 35 字段模板“逐字取自真实响应”的全称声称：仅 load-bearing 的 4 个被读字段已双重证实，其余字段未逐字重验。

---

## §11 关键 SHA 清单

| 对象 | SHA（前 12 位）/ 完整值 | 大小 |
|---|---|---|
| PR #7 最终 head | `853866373e0e3cd77e34dde56fe5299be820aef5` | — |
| 提交 A `11b22a1f` | `11b22a1fb50e634b181f6896b9cbca755cac7fa0` | 20 文件 |
| 提交 B `e3900587` | `e39005873346441bd8cdfb165d84a4b1e67532f2` | +1 文件 |
| 提交 C `85386637` | `853866373e0e3cd77e34dde56fe5299be820aef5` | 1 文件改动 |
| merge-ref `252992ff` | `252992ffae2e747ed721e3cce9b365536df8b19f` | — |
| Gate 1 辅助脚本 | `fe03b29d202e8cd108eeb2ca87b9d344dc508e84` | 7,270 B |
| Gate 1/3 harness | `e21dc6c1030d265e47c2b445212b7d89eb1b7aed` | 14,275 B |
| crossrun workflow | `5a95b95c4d8f…` | 10,837 B |
| staging validation workflow | `1a1524556741…` | 12,540 B |
| 扫描工具 `secret_residue_scan.py` | `64609a8dfdbd…` | 8,064 B |
| 扫描证据 JSON | `e4135940289d…` | 1,045 B |
| 交付报告 @e3900587 | `82d09313a987179fcabd0b392338214fdc3748d4` | — |
| 交付报告 @85386637 | `efc0ccb1988dc53cf30f9038550b58018286f7be` | — |
| 旧固定合成测试值（仅元数据） | 长度 52 字符；SHA-256 前 16 位 `ece765ac290799cc`（值本身未记录、未转录） | — |
| F6/冻结/main 基线 | 见 §1.3 | — |

---

## §12 浏览器补充核查清单（留给主会话；本报告未声称以下浏览器级结论）

1. **#238（push，11b22a1f）作业级结论**：jobs API 403 未重试；核查 verify/stress/queue 各作业结论。
2. **#239（PR，11b22a1f）作业级结论**：同上。
3. **#235（main schedule）结论重查 + #242 是否出现**：主分支运行列表 API 本轮 403 未重试；核查 #235 结论仍为 Success、有无新增 schedule 运行、有无在途运行。
4. **e3900587 的变更文件清单**：compare API 403 未重试；核查提交 B 是否确为仅 +1 交付报告文件。
5. **#241 交叉核对（非必需）**：本轮已由公开 API 亲自核实运行级 + 作业级；浏览器核对仅作交叉验证。

---

## §13 方法与工作底稿索引

### 13.1 分项工作底稿

- `21a-parts/part-a-scope-readback.md`（28,516 B）+ `21a-parts/fetch-a/`（5 棵树遍历 + 53 次取回重算）+ `21a-parts/work-a/`
- `21a-parts/part-b-gate1.md` + `21a-parts/fetch-b/` + `21a-parts/work-b/`（harness 重跑日志、独立重建脚本与日志、取回件）
- `21a-parts/part-c-gate3.md` + `21a-parts/fetch-c/` + `21a-parts/work-c/`（shell 重放脚本与日志）
- `21a-parts/part-d-scan-public.md`（26,610 B，旧值原文出现 0 次）+ `21a-parts/fetch-d/` + `21a-parts/work-d/`（扫描脚本、日志、`controls/` 干净/植入/真实目标三组对照 JSON 与日志）
- `21a-parts/part-e-ci-d1.md`（34,134 B）+ `21a-parts/fetch-e/`（5 个重算文件 + 原始连接器响应）

### 13.2 协调员独立抽查（合成时）

1. PR #7 head 复核：`853866373e0e3cd77e34dde56fe5299be820aef5`，open，未合并（合成时）。
2. Gate 1 辅助脚本 blob `fe03b29d202e`（7,270 B）与分项 B 一致；`artifacts_count` 出现 4 次（均为注释/docstring/打印字符串），`.get("artifacts_count"` 可执行读取 0 次；`total_count` 9 次。
3. staging workflow blob `1a1524556741`（12,540 B）；L160 `sha256sum snapshot.db > SHA256SUMS`；L222 `sha256sum -c SHA256SUMS`；旧形式 `sha256sum build/v1/snapshot.db` 仅剩 L151 注释 1 处（标注 "former"）。
4. 旧值清理（哈希法）：`delivery20.md`（blob `280bd7ff2a86`）52 字符 token 行 0 处；`localval20.md`（blob `fe2b8579ec64`）L43 的 52 字符子串实为 64 字符快照 SHA-256 摘要的一部分（哈希前缀 `65b669a3c50c9e1a`，与旧值 `ece765ac290799cc` 不同），不是旧值残留。
5. 冻结/F6 抽查：`review_queue.py` `b7d9313f46ae`（15,879 B）、`state_of_record.json` `66b98c7308c4`（5,520 B）、`CONFIG.md` `e369e8d6fa61`（21,782 B）——全部与基线一致。
6. S5 实质内容追溯：18-A §2 载明 S5 部分满足的唯一剩余内容为 E8 缺口（E3–E7 均已实测通过）；E8 已由 GPT-21 正式关闭（§8.2）。

### 13.3 未做事项

未创建仓库、未执行云端 SQLite 验证、未停用 D1、未修改 main、未合并 PR #7、未启动 D4、未接 Gmail、未购买服务、未读取或披露任何真实凭据；测试密钥的值未转录进本报告（仅长度与哈希前缀等元数据）；未修改历史提交。

---

---

## 附录 A. 主会话 CI 补核（2026-12-02 13:07–13:08 CST，实时浏览器只读核查，未登录）

本附录由主会话追加，闭合报告 §12 的补核清单（#238/#239 作业级、#235 结论重查、e3900587 文件清单、#241 交叉核对）。核查方法与既往各轮一致：公开运行页的状态、作业图与注释；作业日志与作业摘要未登录不可见。

### A.1 核查结果：#238/#239 作业级全部 Success；#241 交叉核对一致

| 编号 | 事件 | 头提交 | Run ID | 结论 | verify | stress | queue |
|---|---|---|---|---|---|---|---|
| #238 | push | 11b22a1f（完整 SHA 已核实，verify-meta 均一致） | 46810641349 | **Success**（28s） | 7s 成功 | 24s 成功 | skipped |
| #239 | pull_request synchronize | 11b22a1f（页标题 @11b22a1；meta 记录的检出提交为 PR 合并提交 5d65c54d，属正常机制） | 46810646902 | **Success**（50s） | 9s 成功 | 23s 成功 | skipped |
| #241 | pull_request synchronize | 85386637（页头 @8538663；meta 记录的检出提交为 PR 合并提交 252992ff，属正常机制） | 46811416096 | **Success**（24s） | 17s 成功 | 22s 成功 | skipped |

三运行注释数字一致：2 warnings + 7 notices；每轮 TOTAL 170 例（6 模块）+ V24 TOTAL 53 例（1 模块），failed modules: none；verify-done“all 3 rounds passed with zero failures”；stress concurrency 100/0、regression 10/0、zero_failures=True。**三运行的 verify-meta 行仍含过期写死值 rounds=3、cases_per_round=215、total=645**；按注释实际数字，每轮真实总量为 170+53=223，三轮为 669。#241 的浏览器核对结果与本报告 §7.1 的公开 API 文本核实逐项一致。

### A.2 e3900587 变更文件清单

提交页核实：提交 e3900587 恰好改动 **1 个文件**——`docs/gpt-wb-20261202-21/DELIVERY_REPORT_GPT_WB_20261202_21.md`，119 additions、0 deletions；父提交为 11b22a1f；提交信息与本报告 §1.1 记录一致。与 §6.1 的“提交 B 恰 +1 交付报告文件”结论相符。

### A.3 在途任务与 main 定时运行

- **检查时刻没有任何运行在进行中**（列表首屏 #242 至 #218 全部显示 completed successfully，无 in-progress / queued / running 标记）。
- main 分支最新定时运行：#235 Scheduled（10s）复核为 Success；**新出现 #242** Scheduled（9s）亦为 Success，为列表第一条。列表页“243 workflow runs”为运行总数、不是编号（此前为 242，因 #242 出现而 +1）；最高运行号为 #242。#240 在列表中亦为 completed successfully（27s，与 §7.1 一致）。

### A.4 主会话补核结论

- **§12 清单已全部闭合**：#238/#239 的作业级结论与 annotations 数字已核实（均符合预期）；#235 结论已重查为 Success；#242 已出现并为 Success；e3900587 恰改 1 个文件已核实；#241 交叉核对与 API 核实一致。
- **D1 前置条件 (b)(c) 的残余限定随之闭合**（仅涉 11b22a1f 的 #238/#239 作业级）；(c) 的快照结论在 D1 执行前须立即再查一次，不得以本次补核代替执行前即时核查。
- **D1 仍不得执行**：剩余唯一缺口为 (f) 东旭确认亲自操作与时间窗口（未确认），不由本补核闭合。待 (f) 确认到达后，方可按 §7.2 可操作建议执行（由 GPT 通知用户）。

---
*报告结束。下一步：主会话浏览器补充核查（§12）、附录 A 追加、归档至 `docs/gpt-muse-20261202-11-review`、等 GPT 裁决。*
