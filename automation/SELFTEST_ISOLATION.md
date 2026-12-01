# PR #6 测试任务 / 测试结果文件清点与隔离方案（**仅方案，未实施**）

- 日期：2026-12-01
- 分支：`automation/plan-a-poll`（PR #6，未合并）
- 本轮动作：**只清点、只提出方案**。未删除、未移动、未改名、未修改任何测试任务或结果文件，未修改 `baseline.json` / `processed.json`，未改 `scripts/ai_team_poll.py`，未改 `.github/workflows/`。
- 依据：用户明确要求「提出保留或隔离方案，不要擅自删除」；协议 I5（results 只新增不覆盖）、I10（禁止删除文件与任何 Git 删除类型变更）。

## 1. 清点（GitHub Contents API 只读回读，2026-12-01 07:3x UTC）

### 1.1 `tasks/` 共 9 个文件

| 类别 | 文件 | 当前 blob sha | 状态 | 在 baseline | 在 processed |
|---|---|---|---|---|---|
| 历史/真实 | `tasks/002-grok-research-test.md` | `798f20a8` | 待 Grok 执行 | 是 | 否 |
| 历史/真实 | `tasks/README.md` | `68265646` | 目录约定文档 | 是 | 否 |
| 历史/真实 | `tasks/connectivity-test.md` | `bf63ed70` | 无状态字段 | 是 | 否 |
| **模拟** | `tasks/zz-selftest-e2e.md` | `2be27b14` | 待审核 | **否** | 是（仅 path+旧 sha，无 status 字段） |
| **模拟** | `tasks/zz-selftest-prompt-v2.md` | `a67e7681` | 待审核 | **否** | 是（executed） |
| **模拟** | `tasks/zz-selftest-prompt-v2-fail.md` | `2ac2314e` | 失败（boundary_blocked） | **否** | 是（failed） |
| **模拟** | `tasks/zz-selftest-claim-recovery.md` | `34b7483f` | 待审核 | **否** | 是（executed） |
| **模拟** | `tasks/zz-selftest-claim-takeover.md` | `0bbd8030` | 待审核 | **否** | 是（executed） |
| **模拟** | `tasks/zz-selftest-duplicate-claim.md` | `cbccb082` | 待审核 | **否** | **否** |

### 1.2 `results/` 共 4 个文件（均为模拟任务产物）

| 文件 | blob sha | 命名风格 | 含 `task=` / `blob_sha=` 独立两行标记 |
|---|---|---|---|
| `results/zz-selftest-claim-recovery-69161cee42d4.md` | `c7f42974` | 确定性（sha12） | 待核对（按 v2.2 生成） |
| `results/zz-selftest-claim-takeover-07bc35a84b90.md` | `d1171695` | 确定性（sha12） | 待核对（按 v2.2 生成） |
| `results/zz-selftest-e2e-20261130T061200Z.md` | `08dd96b1` | **旧：UTC 时间戳** | **否**（写成「- 任务：`…`」与「- 任务原始 blob sha：…」） |
| `results/zz-selftest-prompt-v2-20261130T081300Z.md` | `57ad6474` | **旧：UTC 时间戳** | **否**（写成「- 任务路径：…」与「- 执行前 blob sha：…」） |

### 1.3 状态轨迹（保留作为证据）

- `automation/state/queue.json`：`v0 → … → v23 → v26`（本轮 23→24→25→26），收敛后 `items=[] blocked=[] claims=[]`。
- `automation/state/processed.json`：v6，5 条记录。`errors.md`：2 行（1 行真实失败 + 1 行本轮 v2.2 恢复演练）。`health.json`：`consecutive_failures=0, paused=false`。`baseline.json`：3 条历史任务。
- 历次报告：`E2E_SELFTEST.md`、`PROMPT_V2_TEST_REPORT.md`、`CLOSURE_TEST_REPORT.md`、`CONSUMER_AUDIT.md`、`PROTOCOL_FIXES.md`、`RECOVERY_FIXES.md`、`AUTOMATION_CONSISTENCY.md`、`V22_TEST_REPORT.md`。

## 2. 合并到 main 后的真实风险

| # | 风险 | 说明 | 当前是否已被拦住 |
|---|---|---|---|
| R1 | **状态回退导致模拟任务被重新入队** | 6 个模拟任务**全部不在 baseline.json**（基线只含 3 个历史/真实文件）；`zz-selftest-duplicate-claim.md` 也不在 processed。一旦有人把这些文件状态改回「待办」/「待执行」（sha 随之改变），processed 的 `(path, 旧 sha)` 去重失效，生产者会把它们当**新任务**入队并执行 | 当前靠状态为终态拦住（`dry-run` 实测 `items=[]`），**但这不是结构性保护** |
| R2 | **旧结果文件无法被 v2.2 幂等门禁定位** | 两个时间戳命名的结果文件既不符合 `results/<stem>-<sha12>.md` 确定性命名，也没有独立的 `task=` / `blob_sha=` 两行标记，`find_prior_result()` 会返回 None。目前靠 `already_executed()` 兜底（e2e 条目缺 status 字段，默认按 executed 处理），但一旦任务文件被编辑、sha 改变，两道门禁都会失效 | 部分（依赖台账中的旧 sha 不变） |
| R3 | **目录混淆 / 证据污染** | 模拟任务与真实任务同在 `tasks/`，结果同在 `results/`；PR 合并后 `main` 会带着 6 个模拟任务与 4 个模拟结果上线，人工验收与后续审计容易误判 | 否 |
| R4 | **时间戳数据质量** | 本轮读取到 `queue.json.generated_at = 2026-12-01T12:22:00Z`，而当时真实 UTC 约 `06:55Z` —— 把 UTC+8 墙上时间加了 `Z` 后缀。本轮已把队列 `generated_at` 修正为真实 UTC，但 `processed.json` 中仍有 `executed_at = 2026-12-01T12:11:00Z` / `12:22:00Z` 同类错误 | 队列已修；台账待人工决定是否更正（本轮**未改**） |

## 3. 保留 / 隔离方案（三选一或组合，均需所有者批准后才实施）

### 方案 A（**推荐**）：保留原位 + 隔离清单 + 基线追加

1. 把本文件作为 `SELFTEST_MANIFEST`，逐项登记 6 个模拟任务、4 个结果文件、状态轨迹与对应报告；
2. 在 `automation/state/baseline.json` 的 `files` 数组**追加** 6 个模拟任务的**当前** blob sha（只追加，绝不删除原有 3 条），使它们永久视为历史任务、默认永不入队；
3. 在清单中登记两个旧结果文件与 `(task_path, 执行前 sha)` 的映射，供人工核对；**不修改**这两个结果文件（I5 禁止覆盖 results）；
4. 可选：由人工把 `processed.json` 中两个错误未来时间戳更正为真实 UTC（改配置需批准）。

- 优点：零删除、零移动、零 Git 删除类型变更；保留全部历史证据；结构性解决 R1；R3 由清单缓解。
- 缺点：改 `baseline.json` 属配置变更，需批准；R2 只能靠清单人工核对，不能自动修复。

### 方案 B：目录归档（**只复制，不移动**）

1. 新建 `automation/selftest-archive/tasks/` 与 `automation/selftest-archive/results/`，把 10 个模拟文件**复制**进去（纯新增）；
2. `scripts/ai_team_poll.py::scan()` 只扫 `tasks/*.md`（不递归），因此 `automation/` 下的归档目录天然不会被扫描；
3. 原文件保留原位 —— 因为移动会产生 Git rename/delete 记录，违反硬边界与「不要擅自删除」。

- 优点：有清晰归档视图，新增文件全部只增不删。
- 缺点：文件重复；原文件仍在扫描路径内，**必须配合方案 A** 才能真正消除 R1。

### 方案 C（长期防线）：生产者前缀白名单

在 `scan()` 中增加一条：`if path.name.startswith("zz-selftest-"): skipped.append({..., "reason": "selftest_excluded"}); continue`，并补一条离线测试。

- 优点：彻底排除模拟任务，不依赖状态或台账。
- 缺点：需改 730 行生产者脚本并同步 `claim_lease_v22.py` / CI 测试；本轮为避免整体重写未做，列为待批准的代码变更。

### 不推荐的方案 D

「合并前由人移动或删除测试文件」：Git 会产生 delete / rename 类型变更，与 I5、I10 及用户「不要擅自删除」直接冲突；且会销毁历次报告引用的证据链。**本轮明确不做。**

## 4. 建议决策与当前状态

- 推荐组合：**A（必需）+ B（可选）+ C（合并前作为长期防线）**，三者都不删除任何文件。
- **本轮状态：仅提交本方案文档，未实施 A/B/C 中任何一项。** 未改 `baseline.json`、未建归档目录、未改生产者脚本、未删除/移动/改名任何测试任务或结果文件、未覆盖任何 `results/*.md`。
- 请仓库所有者与 GPT 审核后，明确选择方案并授权相应的配置文件 / 脚本变更；涉及「新增自动化指令或新增权限」的部分按本轮要求先报告、等待批准。
