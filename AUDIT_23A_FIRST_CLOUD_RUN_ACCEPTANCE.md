# 23-A 首次云端执行独立验收报告

| 项目 | 内容 |
|---|---|
| 审核方 | 北北（Muse，独立验收协调员；A–D 四组分工核查 + 协调员独立抽查与 API 复核） |
| 授权 | GPT-MUSE-20261202-23-A（独立仓库首次云端验证：主验证 workflow，仅运行一次，main 分支，profile=full） |
| 授权转达 | 用户东旭转达；GPT 已确认 Secret Protection 与 Push protection 均已开启 |
| 审核对象 | 新仓库 `850089545-cmyk/sqlite-v1-validation` 首次云端验证，运行 #1（id `46845777884`） |
| 锁定基准 | 提交 `f9dfe9059a0f48129c00990f60bd0202ff8e68e5` |
| 迁移源 | 正式项目 `850089545-cmyk/AIteam20261129`，PR #7 head `853866373e0e3cd77e34dde56fe5299be820aef5`（open、未合并） |
| 核查时间 | 2026-12-02 17:09–17:15 CST |
| 方式 | 只读。GitHub 连接器只读工具 + 公开 API 文本读取（协调员 17:12–17:15 UTC 09:12–09:15 亲自取回：jobs、双作业批注、单运行、artifacts 四端点均为 09:10–09:13 UTC 新鲜快照）；运行页事实以主会话实时浏览器核查（17:05–17:08 CST，未登录，只读）为转交事实，凡 API 可独立核实者均已独立核实。未触发任何 workflow，未写入任何仓库，未重跑，未启动跨运行检索，未接入 Gmail，未购买服务 |
| 分报告 | `~/workspace/audit-v24-plan-review/23a-parts/`：`part-a-run-record.md`（运行记录）、`part-b-evidence-grading.md`（证据分级）、`part-c-baselines.md`（基线不变）、`part-d-crossrun-readiness.md`（跨运行就绪度） |
| 复用证据 | 22-K 报告 `~/workspace/audit-v24-plan-review/AUDIT_22K_INIT_ACCEPTANCE.md`（初始化验收，基准 `f9dfe905…`，双 workflow 已注册、仅手动触发、运行数 0）；GPT-23 裁决（五项，含首次执行有条件批准与合成测试密钥约束） |

## 总体结论：有条件通过

**运行状态级通过，证据复核级未闭合。** 运行 #1（`46845777884`）确系授权的首次云端验证：workflow `sqlite-v1-validation (isolated, manual only)`，`workflow_dispatch`，main 分支，触发者 `@850089545-cmyk`，仅运行一次，状态 Success，总耗时 21s；两作业全部成功（A 7s/13 步、B 9s/12 步），执行 commit 经 API 核实为锁定基准 `f9dfe905…`；artifact 恰好 1 个（`sqlite-v1-synthetic-artifacts`，1,503 B，7 天保留至 2026-12-09T08:55:02Z）；正式项目零修改、独立仓库锁定基准完好。

**本轮最重大的发现是批注转录更正（F-23A-1，见 §2）：主会话转交的 6 条通知中 3 条（通知 1–3）与权威批注 API 不符，其中声称“E1–E8 全部通过”的通知 1（“S1-GATE PASS: E1 OK | …”）在批注 API 与锁定基准代码中均不存在，不得作为证据引用。** E1–E8 的通过结论因此只能建立在步骤级退出码证据上（见 §3）：注入套件步以 `--fail-nonzero` 运行且退出 0，代码核实其退出码契约为“任一用例失败即非零”，故执行用例零失败；但逐项结果（日志、`evidence.json`）未读，且 E1/E2 是否执行取决于未核实的 profile 实际取值。

两项残余条件：

| 条件 | 内容 | 性质 |
|---|---|---|
| C-23A-1 | profile 实际输入值未核实（运行页未显示，API 记录不含输入值）；profile=full 目前仅为间接收敛证据，且原先依赖的通知 1 已证伪不存在，证据链已弱化 | 须 GPT 定性：接受默认链 + 触发步骤作为 profile=full 的证据，或要求补读日志/步骤摘要确认实际输入值 |
| C-23A-2 | artifact 内容（`snapshot.db`、`SHA256SUMS`、`evidence.json`、`negative_controls.json`）与步骤日志均未逐字节核实（无认证下载通道、未登录无法查看日志）；GPT-23 要求跨运行检索前完成“证据复核”，该前置条件未闭合 | 须 GPT 选定闭合路径（见 §8 第 3 项，D 组选项 a/b/c） |

## 1. 运行事实 — 通过（API 核实）

### 1.1 单运行记录（协调员亲自取回，公开 API，crawl 于 2026-12-02 09:13 UTC，新鲜）

端点 `https://api.github.com/repos/850089545-cmyk/sqlite-v1-validation/actions/runs/46845777884`：

| 字段 | 值 | 核对 |
|---|---|---|
| id / run_number / run_attempt | `46845777884` / 1 / 1 | 与主会话记录一致；run_number 1 与触发前 0 次运行（主会话 16:35 浏览器核实）共同支持“仅运行一次” |
| name / display_title | `sqlite-v1-validation (isolated, manual only)` | 与 workflow 文件 `name:`（L73）逐字一致 |
| path | `.github/workflows/sqlite-v1-validation.yml` | 与文件位置一致 |
| workflow_id | `437953093` | 与 22-K 核实的已注册主 workflow id 一致 |
| head_branch / head_sha | `main` / `f9dfe9059a0f48129c00990f60bd0202ff8e68e5` | head_sha = 锁定基准（完整值） |
| head_commit | `Initialize SQLite V1 validation`，2026-12-02T06:34:18Z，作者/提交者 许东旭 | 与 22-K 初始化提交一致 |
| event | `workflow_dispatch` | 与授权一致 |
| status / conclusion | `completed` / `success` | 运行级结论经 API 核实 |
| created_at / run_started_at / updated_at | 2026-12-02T08:54:55Z / 08:54:55Z / 08:55:16Z | 总耗时 21s（08:54:55Z→08:55:16Z），与主会话页面 21s 一致 |
| actor / triggering_actor | `850089545-cmyk` / `850089545-cmyk` | 触发者与主会话记录一致 |
| repository.private | `false` | 公开仓库，与 22-K 一致 |

### 1.2 运行总数恰好 1 次（多源收敛证据；runs 列表 API 未核实）

- 触发前：主会话 16:35 浏览器核实 Actions 页显示 “0 workflow runs”（“There are no workflow runs yet.”）。
- 触发后：主会话 17:05–17:08 浏览器核实运行总数恰好 1 次；本轮单运行 API 显示 `run_number: 1`、`run_attempt: 1`；jobs 与 artifacts 两端点均只关联运行 `46845777884`，无其他运行记录。
- **未核实**：runs 列表端点（`.../actions/runs`）本轮取回失败——A 组 `browser.open` 返回 `upstream_fetch_failed`（未重试）；协调员随后一次尝试返回 HTTP 403（未重试，按 do-not-repeat 指令）。因此 `total_count` 未获列表 API 直接核实。结论“仅运行一次”建立在上述多源收敛证据上，不是列表 API 的直接证实；如实记录这一限定。

### 1.3 两作业（jobs API，协调员与 A 组分别亲自取回，crawl 于 2026-12-02 09:10 UTC，新鲜）

端点 `.../actions/runs/46845777884/jobs`：`total_count: 2`，两作业 `head_sha` 均为锁定基准，`run_attempt: 1`，分支 `main`。

| 作业 | id | 名称 | 状态/结论 | 时间（UTC） | 耗时 | 步骤 |
|---|---|---|---|---|---|---|
| A | `143337560277` | `A: inject (E1/E2 = mechanism-simulation; E3-E8 = real frozen module)` | completed / success | 08:54:58–08:55:05Z | **7s** | **13 步，全部 success** |
| B | `143337644311` | `B: real-module restore + cross-runner replay rejection + negative controls` | completed / success | 08:55:07–08:55:16Z | **9s** | **12 步，全部 success** |

- 步骤名与主会话记录逐项一致（A 组 §2 全表；B 组 §1.1 全表；协调员抽查 workflow 步骤名一致）。A、B 先后衔接（B 创建于 A 完成同一秒 08:55:05Z），与 workflow 中 `restore-and-replay` 的 `needs: inject-and-snapshot` 一致；两作业 runner 不同（`1000000236` vs `1000000237`），符合 cross-runner 设计。
- 作业名与 workflow 文件内 `name:` 原文逐字一致（A 组 §4、协调员抽查）：job id `inject-and-snapshot` / `restore-and-replay`，页面显示名为长名——核对一致，不是偏差。

### 1.4 Artifact（artifacts API，协调员亲自取回，crawl 于 2026-12-02 09:13 UTC，新鲜）

端点 `.../actions/runs/46845777884/artifacts`：`total_count: 1`。

| 字段 | 值 |
|---|---|
| id | `15586381605` |
| name | `sqlite-v1-synthetic-artifacts` |
| size_in_bytes | `1503`（= 1.47 KB，与主会话页面 1.47 KB 一致） |
| expired | `false` |
| digest | `sha256:31269266cb14848ad9402171c3ac588a0d4ab1b999ac95d5fccc8dfc51139aa7`（**压缩包摘要，不是 `snapshot.db` 的 SHA-256，不得混淆、不得填入跨运行检索的 `expected_snapshot_sha256`**） |
| created_at / updated_at | 2026-12-02T08:55:02Z |
| expires_at | **2026-12-09T08:55:02Z**（7 天保留，API 核实；D 组按 16:54 推算的 16:54 到期有约 1 分钟偏差，以 API 值为准） |
| workflow_run | id `46845777884`，分支 `main`，head_sha `f9dfe905…` |

- 内容未核实：artifact 未下载（无认证下载通道），`snapshot.db`、`SHA256SUMS`、`synthetic-test-key.txt` 及 `evidence.json` 均未逐字节核实。只能核实名称、数量、大小、摘要与保留期。

### 1.5 页面单次加载差异——已由 API 时间戳解决

主会话任务书记录：批注核查任务首次打开运行页时（约 17:06 CST）显示总时长 1m 31s、作业 A 1m 26s；随后多次重新加载（17:07–17:08，一致）显示 21s、作业 A 7s。**API 时间戳证实后者**：运行创建 08:54:55Z → 更新 08:55:16Z = 21s；作业 A 08:54:58–08:55:05Z = 7s；作业 B 08:55:07–08:55:16Z = 9s。1m 31s 的首次加载值与 API 矛盾，判定为单次页面渲染/缓存异常，不再作为状态依据；原因未确定，但不影响已多次确认的状态（API + 多次一致的页面加载）。如实记录，不隐瞒。

### 1.6 监视子代理超时——过程记录，非否定证据

监视子代理 30 分钟内未能观察到运行出现，但其观测通道自 08:35 UTC 起只返回同一份缓存快照，“未出现”未被证实；实时浏览器与本轮新鲜 API 已证实运行存在且成功。本项仅为过程记录，不作为对运行的否定证据。

---

## 2. 批注核实 — 重大更正 F-23A-1（以 API 为准）

### 2.1 权威批注清单（协调员亲自取回，双作业 check-runs annotations 端点，crawl 于 2026-12-02 09:12 UTC，新鲜）

- 作业 A（check-run `143337560277`）：**6 条**——1 warning + 5 notices。
- 作业 B（check-run `143337644311`）：**2 条**——1 warning + 1 notice。
- 合计 **2 warnings + 6 notices**，数量与主会话记录一致；但文本 3 条不符（见 §2.2）。批注的 `blob_href` 均指向锁定基准 `f9dfe905…`，进一步佐证执行代码为锁定基准。

作业 A 批注原文（API，逐字）：

| # | 级别 | 文本 |
|---|---|---|
| A-1 | warning | “Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/setup-python@v5, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/” |
| A-2 | notice | “synthetic TEST_SECRET generated at runtime (masked; value not printed).” |
| A-3 | notice | “Artifacts are PUBLIC on a public repo and contain ONLY synthetic test data.” |
| A-4 | notice | “E3-E8 and Job B call the SHA-locked real frozen module (nonces/idem, synchronous=FULL).” |
| A-5 | notice | “E1/E2 are mechanism-simulation on an instrumented copy (lower evidentiary grade).” |
| A-6 | notice | “V1 validates DB persistence semantics and backup/restore flow on the REAL frozen PersistentStore.” |

作业 B 批注原文（API，逐字）：

| # | 级别 | 文本 |
|---|---|---|
| B-1 | warning | “Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/download-artifact@v4, actions/setup-python@v5. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/” |
| B-2 | notice | “synthetic TEST_SECRET imported from artifact (masked; value not printed).” |

### 2.2 与主会话转录逐条比对——3 条不符

| 主会话记录的通知 | API 实际文本 | 比对 |
|---|---|---|
| 通知 1（作业 A）：“S1-GATE PASS: E1 OK \| E2 OK \| E3 OK \| E4 OK \| E5 OK \| E6 OK \| E7 OK \| E8 OK (SHA256 manifest present; artifact uploaded)” | **无此条**。API 作业 A 仅有上述 6 条，无任何含 `S1-GATE PASS` / `E1 OK` 的批注 | **❌ 不存在** |
| 通知 2（作业 A）：“V1 validates DB persistence semantics (WAL durability, nonce/idempotency, cross-runner restore; NO content-addressed storage and NO durable ledger).” | A-6：“V1 validates DB persistence semantics and backup/restore flow on the REAL frozen PersistentStore.” | **❌ 逐字不一致**（API 文本无 WAL durability / content-addressed / durable ledger 表述） |
| 通知 3（作业 A）：“E1/E2 are mechanism-simulation (NOT real SQLite); E3-E8 and Job B call the SHA-locked real frozen module (nonces/idem, synchronous=FULL).” | A-5 + A-4 两条独立批注：前半句与 A-5 不一致（A-5 为 “…on an instrumented copy (lower evidentiary grade).”，无 `(NOT real SQLite)`）；后半句与 A-4 逐字一致 | **⚠️ 半句不一致**（两条被合并转录，前半句被改写） |
| 通知 4（作业 A）：“Artifacts are PUBLIC on a public repo and contain ONLY synthetic test data.” | A-3，逐字一致 | **✓ 一致** |
| 通知 5（作业 A）：“synthetic TEST_SECRET generated at runtime (masked; value not printed).” | A-2，逐字一致 | **✓ 一致** |
| 通知 6（作业 B）：“synthetic TEST_SECRET imported from artifact (masked; value not printed).” | B-2，逐字一致 | **✓ 一致** |
| 警告 1、2 | A-1、B-1，逐字一致（API 文本另附 changelog 链接后缀，主会话记录略去链接，实质一致） | **✓ 一致** |

### 2.3 发射源核实（协调员亲自复核，锁定基准代码）

- workflow 文件全文仅含 **6 行 `::notice::` 回显**（L108–111、L126、L225），其文本与 API 的 6 条通知逐字一致（协调员 grep 核实：`notice` 6 处；`S1-GATE` 0 处；`E1 OK` 0 处；`WAL durability` 0 处；`content-addressed` 0 处）。
- 注入脚本全文含 **0 行** `::notice::`，且无 `S1-GATE`、`E1 OK`、`WAL durability`、`content-addressed` 字符串（协调员 grep 核实；B 组 §1.2 同样核实）。
- **结论 F-23A-1**：主会话记录的通知 1–3 与权威批注 API 及锁定基准代码均不符。最可能的解释是浏览器任务在读取运行页时把步骤摘要（Step Summary，`evidence.json` 内容）或日志行与批注合并/意译——步骤摘要与日志须登录才能查看，无法在本轮证实该解释，该解释仅列为假设，不作结论。**无论原因为何，“S1-GATE PASS: E1 OK | …”作为一条批注不存在，不得再作为 E1–E8 通过的证据引用；通知 2、3 须以 API 文本为准。** 该更正不否定运行本身的成功（jobs API 已独立证实），只否定一条不存在的批注证据。

### 2.4 两条 Node.js 20 警告——平台弃用提示，与测试结论无关

- 警告点名的 actions 与 workflow 钉死的版本逐一对应（A：checkout/setup-python/upload-artifact；B：checkout/download-artifact/setup-python），与 B 组 §1.3 核实一致。
- 测试逻辑是 Python（`setup-python@v5` 指定 python 3.11），不运行在 Node 上；警告文本只字未提任何测试用例、断言或证据文件；两作业全部步骤均为 Succeeded，警告未导致任何步骤失败。
- **结论**：两条警告属于 GitHub 平台生成的弃用提示，不构成测试失败，不削弱测试结论；仅作为维护提示记录。

---

## 3. E1–E8 证据分级

### 3.1 退出码契约核实（协调员亲自核实，锁定基准代码）

“步骤成功 ⇒ 用例零失败”这一推断的全部前提均已代码核实：

| 前提 | 核实结果 |
|---|---|
| 注入套件步传 `--fail-nonzero` | workflow L132–135：`--profile "${{ github.event.inputs.profile \|\| 'full' }}" --out-dir build/v1 --fail-nonzero` ✓ |
| `main()` 仅在 `--fail-nonzero` 时返回真实退出码 | 注入脚本 L1124–1126：`return code if args.fail_nonzero else 0`（无该标志时恒返回 0）✓ |
| `run_injection` 任一用例失败即返回 1 | 注入脚本 L891（`failed = [x for x in passed if not x["passed"]]`）、L927（`return 1 if failed else 0`）✓ |
| Job B 核验步传 `--fail-nonzero` | workflow L238–242：`--verify-against … --fail-nonzero`；脚本 L1118–1120：`code = 0 if ev["summary"]["failed"] == 0 else 1` ✓ |
| Job B S2 步传 `--fail-nonzero` | workflow L249–253 ✓ |
| S1 gate 步失败即非零退出 | workflow L138–155：`test -s … \|\| exit 1` + Python `assert`（integrity_check、nonces 数、schema 列）；GitHub `run` 步默认 `bash -e`，断言失败即步骤失败 ✓ |

### 3.2 分级总表

证据等级：**步骤级退出码证据** = 步骤结论 success（jobs API）+ 上述退出码契约（代码核实）；**未核实** = 需日志或 artifact 内容证明、目前无人读过的内容。

| 断言 | 证据等级 | 依据 / 说明 |
|---|---|---|
| 两作业 A、B 均 Succeeded，13/12 步全成功 | **步骤级证据**（jobs API 新鲜快照 + 单运行 API） | §1.1、§1.3 |
| 步骤名/顺序与锁定基准 workflow 一致 | **代码级核实** | A 组 §4、B 组 §1.1、协调员抽查 |
| E3–E8 实际执行并零失败（Job A） | **步骤级退出码证据**（与 profile 无关） | 注入套件步退出 0 + `--fail-nonzero` + `run_injection` 契约；E3–E8 在 full/core 下均无条件执行（脚本 L855–872，B 组 §2.2）。逐项用例明细（用例名、等级）未读 |
| E1、E2 实际执行并零失败 | **条件性步骤级证据**（以 profile=full 为条件） | 仅 `profile == "full"` 时执行 E1/E2（脚本 L874–878，B 组 §2.2）；profile 实际值未核实（见 §4）。若 profile 为 core，则 E1/E2 未执行 |
| S1 gate 实际通过（nonces=5、schema 正确、integrity ok） | **步骤级退出码证据** | S1 gate 步退出 0 + 断言契约（§3.1）；打印行 “S1 gate OK: nonces=…” 本身未读（日志未查看） |
| SHA256 manifest 实际生成且 Job B `sha256sum -c` 通过 | **步骤级退出码证据** | Job A 清单步与 Job B 核验步均退出 0；清单内容（`snapshot.db` 的 SHA-256 值）未读 |
| Job B：V1/V2/V3 核验实际通过 | **步骤级退出码证据** | 核验步退出 0 + `--fail-nonzero` + `verify_snapshot` 摘要契约；逐项核验明细未读 |
| Job B：S2 反向控制实际证明坏快照失败 | **步骤级退出码证据** | S2 步退出 0 + `--fail-nonzero`；逐项控制结果（`negative_controls.json`）未读 |
| 冻结模块 SHA 锁定实际匹配 | **未核实** | 锁定常量存在（脚本 L118–119），但 `sha256_locked_match` 实际值在 artifact 内 `evidence.json` 中，未读 |
| 通知 1 声称的 E1–E8 全部通过 | **不存在，不得引用** | F-23A-1（§2.3） |
| 通知 4、5、6 | **批注级证据** | 与 workflow L111、L126、L225 及 API 批注逐字一致 |
| 两条 Node.js 20 警告与测试结论无关 | **代码级核实**（定性） | §2.4 |
| 本次运行实际执行 commit = 锁定基准 | **已核实** | 单运行 API `head_sha` 与 jobs API 两作业 `head_sha` 均为 `f9dfe905…`（完整值）；批注 `blob_href` 同样指向 `f9dfe905…` |

**一句话分级**：本次运行的“作业成功 + 步骤结构 + 3 条可溯通知 + 警告定性”有批注级/代码级支撑；“E1–E8 逐项通过、Job B 逐项核验通过、SHA 锁定匹配、artifact 内容正确”中，前两者在步骤级退出码证据上成立（E1/E2 以 profile=full 为条件），后两者与逐项明细**全部未核实**；原先作为关键断言的通知 1 **不存在**。

---

## 4. profile=full 的证据效力——间接收敛证据（已弱化）

推理链（每一步标注证据等级）：

1. **代码默认值（三重一致）**：workflow 输入 `default: "full"`（L81）+ 调用行回退 `|| 'full'`（L133）+ 脚本 argparse 默认 `full`（L1104）。`full` 是“不作任何选择时必然发生”的值。——**代码级核实 ✓**（B 组 §2.1、协调员复核）
2. **触发操作**：任务陈述称触发人按“保持默认 full”操作。——**主会话/任务转述，未独立核实触发界面操作。**
3. **页面未显示 profile 输入值**：运行页未显示该输入的实际取值；单运行 API 记录不含 dispatch 输入值。——**限定条件：实际输入值未核实。** 无法排除触发时手动改填为 `core`（留空则由回退补为 `full`）。
4. **原先的第四环已断裂**：任务书曾以“通知 1 声称 E1、E2 实际执行并通过”反推 profile=full，但通知 1 已证伪不存在（F-23A-1），该环失效。
5. **运行成功本身不能区分 full 与 core**：两种 profile 下快照内容（5 nonces）、artifact 大小、步骤结论均相同；观测到的成功与两种取值都相容。

**分级结论**：profile=full 目前属于**间接收敛证据**（默认链 + 触发步骤），且比任务书预期更弱——其推理链曾依赖的通知 1 已不存在。**不得写成“页面直接证实 profile=full”或“页面直接证实 E1/E2 通过”。** 准确表述：*在默认 full 且触发人称未改动的条件下，E1/E2 应已执行；直接证据（profile 输入值、步骤日志、artifact 内 `evidence.json` 的用例清单）均未核实。*

---

## 5. 基线不变 — 满足（C 组）

| 核查项 | 基线 | 实测（C 组，2026-12-02 17:10 CST，只读） | 结果 |
|---|---|---|---|
| 独立仓库 main HEAD | `f9dfe905…` | README.md（`ref=refs/heads/main`）解析提交 `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`，blob `56a67484…`（4,364 B，重算一致） | 一致 |
| 独立仓库 evidence/archive HEAD | 与 main 同一 HEAD | README.md（`ref=refs/heads/evidence/archive`）同一 HEAD、同一 blob | 一致 |
| 独立仓库 main 无新提交 | 首条 `f9dfe905…` | `list_commits` 首条 `f9dfe905…`（“Initialize SQLite V1 validation”，2026-12-02T06:34:18Z） | 一致 |
| 正式项目 PR #7 head | `85386637…`，open、未合并 | `list_pull_requests` 仅 1 个 open PR 即 #7，head `853866373e0e3cd77e34dde56fe5299be820aef5`，`merged: false`，base `24b59e4c…` | 一致 |
| 正式项目 main HEAD | `24b59e4c…` | `list_commits` 首条 `24b59e4c9030bf87c373a6af9bdf5303e333a4a0` | 一致，无新提交 |
| 正式项目 main queue.json | v26，blob `4222bdc160ec…`（332 B） | blob 一致，内容 `"version": 26`，items 为空 | 一致 |
| 正式项目 main workflow | blob `209dfc7e59d9…`（3,245 B） | blob 一致 | 一致 |
| 正式项目 main review.json | blob `5112eb11…`（71 B，空队列） | blob 一致，内容 `{"items":[],"lease_ttl_seconds":3600,"max_review_rounds":2,"version":1}` | 一致 |

**结论：正式项目零修改、独立仓库锁定基准完好。** 触发后无新提交。

---

## 6. 跨运行检索技术条件 — 具备（D 组）

| 技术条件 | 状态 | 证据 |
|---|---|---|
| 跨运行检索 workflow 文件存在于锁定基准 | ✅ 已核实 | ref=`f9dfe905…` 取回，11,999 B / 214 行，blob `adb902f9eb0732f268f2b390e72a4978ddb08c84`（D 组 §1） |
| 触发器仅 `workflow_dispatch`，无定时/推送/PR 触发 | ✅ 已核实 | L64–65；全文件无其他触发器定义（D 组 §1.1） |
| 权限最小化（`contents: read` + `actions: read`，无写权限） | ✅ 已核实 | L85–87（D 组 §1.2） |
| `source_run_id` 可填 | ✅ 具备 | `46845777884` |
| `expected_head_sha` 可填 | ✅ 具备 | `f9dfe9059a0f48129c00990f60bd0202ff8e68e5` |
| `expected_workflow_name` 可填 | ✅ 具备 | `sqlite-v1-validation (isolated, manual only)` |
| `expected_snapshot_sha256` 可填 | ⚠️ 不可填，但为选填，不构成阻断 | 页面摘要 `31269266…` 是 zip 摘要，填入将导致 Gate 3（L181）必然硬失败；真实值在未下载 artifact 内的 `SHA256SUMS` 中；留空时 L176 清单校验仍强制执行（D 组 §2.1） |
| 源 artifact 仍在保留期内 | ✅ 具备 | `expires_at` **2026-12-09T08:55:02Z**（artifacts API 核实）；报告时剩余约 7 天 |
| 跨运行检索 workflow 历史运行次数为 0 | ⚠️ **未核实** | 仅核实文件存在与触发器定义；runs 列表 API 403 未取到（§1.2）；现有证据中无其运行记录（已知的唯一运行属主 workflow，workflow_id `437953093`；跨运行 workflow id 为 `437953091`），但不得以“无记录”记为已核实 |

**明确结论：技术条件具备。** 三个必填输入全部可从首次运行事实中填写；唯一不可填的是选填输入，留空不构成技术阻断；workflow 文件、触发器、权限、artifact 保留期均满足执行的技术前提。**必须区分：技术条件具备 ≠ 已获准执行。** GPT-23 裁决前置条件明确——跨运行检索必须等待首次运行成功、证据复核及 GPT 单独确认；文件头 L35–38 亦载明每次运行须单独 GPT 授权。截至本报告，GPT 尚未就跨运行检索作出执行授权，**在 GPT 裁决之前，任何一方不得触发跨运行检索。**

---

## 7. 最终结论（A–E）

### A：首次云端执行是否通过 — 通过（运行状态级），总体有条件通过

运行 #1 按授权执行且成功：授权 workflow、仅一次、main 分支、状态 Success、两作业与全部步骤成功、执行 commit 为锁定基准、artifact 已上传（恰好 1 个）。**总体定级为有条件通过**，条件即 C-23A-1（profile 值）与 C-23A-2（证据复核闭合），均不涉及运行失败或代码缺陷，只涉及证据深度。

### B：E1–E8 是否全部通过 — 步骤级成立，逐项未证实

- **E3–E8：通过（步骤级退出码证据）**——注入套件步以 `--fail-nonzero` 退出 0，且 E3–E8 在两种 profile 下均执行；逐项用例明细未读。
- **E1/E2：通过以 profile=full 为条件（步骤级退出码证据）**——仅 full 模式执行 E1/E2；profile 实际值未核实；若为 core 则 E1/E2 未执行。
- **Job B V1/V2/V3、S2、S1 gate、SHA256 manifest：通过（步骤级退出码证据）**——相关步骤均以 `--fail-nonzero`（或断言）退出 0；逐项明细与打印输出未读。
- **冻结模块 SHA 锁定匹配：未核实**——实际值在未读的 `evidence.json` 中。
- **原先引用的通知 1（“S1-GATE PASS: E1 OK | …”）不存在，不得作为 E1–E8 通过的证据。**

### C：profile=full 的证据效力 — 间接收敛证据（已弱化）

三重默认（workflow 默认值 + `|| 'full'` 回退 + 脚本 argparse 默认）一致 + 触发人按“保持默认 full”操作；但实际输入值未核实（运行页未显示，API 不含输入值），运行成功本身不能区分 full 与 core，且原先依赖的通知 1 已证伪不存在。**不得写成“页面直接证实”。**

### D：跨运行检索是否具备申请条件 — 技术条件具备，执行授权待 GPT 另行确认

三个必填输入均可填，选填快照 SHA 留空不构成阻断，artifact 在保留期内（至 2026-12-09T08:55:02Z）。但 GPT-23 的证据复核前置条件未闭合（C-23A-2），执行本身仍须 GPT 第二次独立明示授权；本次只判断技术条件，不批准执行。

### E：未核实项与残余问题

| # | 未核实项 / 残余问题 | 性质 |
|---|---|---|
| E-1 | profile 实际输入值（即 C-23A-1） | 须 GPT 定性处理方式 |
| E-2 | 步骤日志全文（注入套件 `[PASS]/SUMMARY` 行、S1 gate 打印行、Job B V1–V3 与 S2 输出、步骤摘要） | 须登录查看；未登录无法完成 |
| E-3 | artifact 内容逐字节核实（`snapshot.db`、`SHA256SUMS`、`synthetic-test-key.txt`、`evidence.json`、`negative_controls.json`） | 须认证下载；未登录无法完成 |
| E-4 | 冻结模块 SHA 锁定实际匹配（`sha256_locked_match`）与 `run_metadata`（run_id / commit_sha） | 在 E-3 的 `evidence.json` 内，随 E-3 闭合 |
| E-5 | runs 列表 API 的 `total_count` | 本轮 403 未取到；“仅运行一次”由多源收敛证据支持（触发前 0 次 + run_number 1 + 单运行记录），不是列表 API 的直接证实 |
| E-6 | 跨运行检索 workflow 的注册状态与历史运行次数 | 22-K 已核实注册；历史 0 次本轮未独立核实（列表 API 403） |
| E-7 | 主会话转录的通知 1–3 与 API 不符的成因（浏览器任务合并/意译步骤摘要或日志的可能性） | 无法在本轮证实；不影响 API 为准的结论 |
| E-8 | 页面首次加载 1m 31s 的异常成因 | API 时间戳已证实 21s 为准；成因未确定，不影响结论 |
| — | 合成测试密钥：artifact 内含该密钥文件，但原文从未被任何一方看到、批注显示 masked；GPT-23 禁止将其用于任何真实系统、写入长期报告 | 约束已记录；本报告未转录、未尝试获取 |

---

## 8. 需 GPT 裁决事项（6 项）

1. **首次云端执行是否正式通过。** 运行 #1（id `46845777884`，2026-12-02 16:54 CST，21s，Success，作业 A 7s / 作业 B 9s，artifact 恰好 1 个）是否正式通过首次云端执行验收。本报告定级为**有条件通过**（运行状态级通过；条件为 C-23A-1 与 C-23A-2）。请 GPT 确认该定级，或改为“通过”/“不通过”，并明确通过的级别是“运行状态通过”还是“证据已复核通过”——二者在本报告中是分开的。
2. **通知 1 转录错误的定性。** 主会话转交的通知 1（“S1-GATE PASS: E1 OK | …”）经权威批注 API 与锁定基准代码双重核实不存在；通知 2、3 与 API 文本逐字不符（见 §2.2）。请 GPT 确认：是否接受“API 批注清单为准，S1-GATE PASS 文本不存在”的结论；E1–E8 的步骤级退出码证据（§3.1 契约核实）是否足以支持“首次执行通过”，还是须补读日志/`evidence.json` 才能认定逐项通过。
3. **profile=full 的确认方式。** profile 实际输入值未核实（运行页未显示，API 不含输入值），目前仅为间接收敛证据（默认链 + 触发步骤），且原先依赖的通知 1 已不存在。请 GPT 定性：是否接受默认链 + 触发步骤作为 profile=full 的证据；或要求在运行页/日志中确认实际输入值后再认定 E1/E2 已执行。
4. **artifact 内容 / `evidence.json` 未逐字节核实的情况下，证据复核如何闭合。** 现状：artifact（1,503 B）未被任何一方下载核实；`snapshot.db` 的 SHA-256（`SHA256SUMS` 内）、`evidence.json` 内容、artifact 内文件清单均未逐字节核实；页面摘要 `31269266…` 是 zip 摘要，不能替代 `snapshot.db` 摘要。待裁决选项（请 GPT 选定其一或指定其他路径）：
   - (a) 接受“运行状态 + 步骤级退出码证据 + artifact 存在”作为首次执行证据复核的闭合，跨运行检索本身即为对该 artifact 的复核手段，留空 `expected_snapshot_sha256` 执行；
   - (b) 要求先由有登录权限的一方下载 artifact，核实 `SHA256SUMS` 与 `evidence.json` 后再裁决跨运行检索是否执行及是否补填 `expected_snapshot_sha256`；
   - (c) 其他 GPT 指定的闭合路径。
   注意：日志与 artifact 下载须登录，无法由未登录浏览器完成，该限定是永久性的访问条件。
5. **跨运行检索执行授权是否授予。** 是否批准在独立仓库上执行跨运行检索 workflow 一次，main 分支，输入为 `source_run_id=46845777884`、`expected_head_sha=f9dfe9059a0f48129c00990f60bd0202ff8e68e5`、`expected_workflow_name=sqlite-v1-validation (isolated, manual only)`、`expected_snapshot_sha256` 留空（选填）。若批准，请明确：是否允许留空执行，或要求先补填 `snapshot.db` 的 SHA-256 再执行；执行由谁手动触发；执行后由谁验收。若不批准或暂缓，请明确暂缓原因与下一触发条件（例如等待证据复核闭合）。
6. **页面单次加载差异是否需要任何处理。** 主会话浏览器首次加载运行页曾显示总时长 1m 31s，与多次一致的 21s 及 API 时间戳（创建 08:54:55Z → 更新 08:55:16Z）矛盾。本报告以 API 为准判定 21s 为正确值、首次加载为单次渲染/缓存异常。请 GPT 确认是否视为已解决、无需处理。

---

## 9. 待主会话浏览器补核事项

1. **再次打开运行页，复核批注原文。** 目的：确认运行页批注栏显示的 6 条通知与本报告 §2.1 的 API 文本一致（即不存在 “S1-GATE PASS” 文本），以页面复核闭合 F-23A-1 的转录差异。若页面显示与 API 不一致，按 §8 第 2 项提请 GPT 裁决。
2. **再次打开运行页，确认 21s / 7s / 9s 状态稳定。** 目的：确认运行 #1 的状态、耗时、作业结果在再次加载时无变化，排除单次加载异常（§1.5）。
3. **在 Actions 页确认跨运行检索 workflow 的历史运行次数为 0。** 目的：闭合 §6 中“注册状态与历史运行次数未核实”一项——打开跨运行检索 workflow 页，确认其仅手动触发、历史运行数为 0。
4. **永久限定（不是补核项）：日志与 artifact 下载须登录，无法由未登录浏览器完成。** 运行日志全文、artifact 下载、`SHA256SUMS` 与 `evidence.json` 的逐字节核实，均须登录后才能进行；未登录浏览器无法完成。如需闭合证据复核（§8 第 4 项），须由有登录权限的一方在登录状态下执行，或由 GPT 指定其他闭合路径。

---

## 附录 A. 协调员独立核查记录（2026-12-02 17:12–17:15 CST，只读）

1. **Jobs API 亲自取回**（`.../actions/runs/46845777884/jobs`，crawl 于 09:10 UTC，新鲜）：`total_count: 2`，两作业 completed/success，head_sha 均为 `f9dfe9059a0f48129c00990f60bd0202ff8e68e5`，run_attempt 1，分支 main；A 08:54:58–08:55:05Z（7s，13 步全 success），B 08:55:07–08:55:16Z（9s，12 步全 success）；check_run_url 已记录（A `.../check-runs/143337560277`，B `.../check-runs/143337644311`）。与 A 组记录逐项一致。
2. **双作业批注 API 亲自取回**（crawl 于 09:12 UTC，新鲜）：作业 A 6 条（1 warning + 5 notices），作业 B 2 条（1 warning + 1 notice），文本见 §2.1；与 workflow 的 6 行 `::notice::` 逐字一致，与主会话记录的通知 1–3 不符（F-23A-1）。
3. **单运行 API 亲自取回**（crawl 于 09:13 UTC，新鲜）：见 §1.1 全表；结论 success、事件 workflow_dispatch、触发者 `850089545-cmyk`、head_commit 锁定基准。
4. **Artifacts API 亲自取回**（crawl 于 09:13 UTC，新鲜）：`total_count: 1`，见 §1.4 全表；`expires_at` 2026-12-09T08:55:02Z。
5. **Runs 列表 API 尝试失败**：协调员一次尝试返回 HTTP 403，未重试（按 do-not-repeat 指令）；`total_count` 未核实（§1.2）。
6. **Workflow 文件 grep 复核**（ref=锁定基准，blob `6332c38e…`，13,262 B）：`::notice::` 6 处（L108–111、L126、L225）；`S1-GATE` / `E1 OK` / `WAL durability` / `content-addressed` 均为 0 处；S1 gate 步 L138–155；`--fail-nonzero` 3 处（L135、L242、L253）。
7. **注入脚本 grep 与退出码契约复核**（ref=锁定基准，blob `3fb6f5e0…`，52,923 B，1,130 行）：`::notice::` 0 处；`S1-GATE` / `E1 OK` / `WAL durability` / `content-addressed` 均为 0 处；`run_injection` L840–927，L891 收集失败用例、L927 `return 1 if failed else 0`；`main()` L1102–1126，L1124–1126 `return code if args.fail_nonzero else 0`；`__main__` L1129–1130 `raise SystemExit(main())`。

## 附录 B. 明确未核实事项汇总

1. profile 实际输入值（§4，条件 C-23A-1）。
2. 步骤日志全文与步骤摘要（§7 E-2）。
3. artifact 内容逐字节核实（§7 E-3）与冻结模块 SHA 锁定实际匹配、`run_metadata`（§7 E-4）。
4. runs 列表 API 的 `total_count`（§7 E-5）。
5. 跨运行检索 workflow 的注册状态与历史运行次数（§7 E-6）。
6. 通知 1–3 转录差异的成因（§7 E-7）与页面首次加载异常的成因（§7 E-8）。
7. 跨运行检索 Gate 1–4 的云端实际执行（从未运行，只能由经授权的实际运行证明）。
8. D-C1-1 / D-C1-2 本地验证主张（文件注释称已本地验证；本轮未复核 `LOCAL_GATE_EVIDENCE.md`）。
9. 正式项目 Actions 运行状态（有无在途运行、最新 schedule 运行结论）——不在 23-A 核查范围内；D1 执行前须即时重查，不得以本报告代替。
10. 合成测试密钥原文：从未被任何一方看到，本报告未转录、未尝试获取；GPT-23 禁止将其用于任何真实系统、写入长期报告。

---
*报告结束。下一步：主会话浏览器补核（§9）、归档至 `docs/gpt-muse-20261202-11-review`、等 GPT 裁决。*
