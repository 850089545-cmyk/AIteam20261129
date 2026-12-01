# PR #6 第二轮独立审核报告（只读审核，提交前需东旭确认）

- 审核员：北北（Muse），独立审核，不直接采信执行方报告
- 对象：850089545-cmyk/AIteam20261129，PR #6，分支 automation/plan-a-poll，HEAD **d427f14**（2026-12-01T09:42:30Z）
- 审核时间：2026-12-01 17:57–约 18:30 CST
- 依据：首轮审核报告 `AUDIT_REPORT_PR6_v22.md`（2026-12-01，结论：不通过）、`automation/REMEDIATION_REPORT.md`、`automation/PR6_DEV_TEST_REPORT.md`（B1–B7）、`automation/AUTOMATION_PROMPT_V23.md`（v2.3 草案）、整改后代码与测试
- 边界：只读审核。未合并 PR、未改 `main`（HEAD 仍 `f119c49`）、未切换自动化指令、未重新启用每小时自动化、未执行真实业务任务、未改 `.github/workflows/`、未写入密钥。本报告提交到测试分支、在 PR 留结论，**须东旭确认本报告内容后才执行**。

## 结论：有条件通过

**PR #6 在以下 C1–C5 全部满足前不得合并、不得切换 v2.3、不得重新启用每小时自动化；条件满足后方可合并，合并后仍须先观察真实运行再投放真实任务。Muse 自动审核不在本 PR 范围，另行立项（方案见 §6）。**

先说清楚这不是“已经好了”：整改是真实的，首轮 7 个问题中有 3 个已在代码与状态文件层面真正修掉（P1 双实现、P3 隔离、B1 门禁顺序），离线 101 项我也在完整复现的仓库布局里跑通了 4 次。但 v2.3 只是一份 delta 草案、没有可直接切换的完整 prompt，自动化本体从未跑过 v2.3，CI 也还没接线；而且我复跑时抓到一个会抖的并发测试——“101/101”这个数字本身不稳。所以给“有条件通过”，条件就是下面 C1–C5。

## 0. 关于“六项”：先正名，再归档

整改报告坦承：仓库内**没有 Muse 首轮审核意见的书面留痕**（PR #6 评论 7 条均为 OWNER、0 条 review——该数字我因读取接口需写权限审批而未独立核实，沿用执行方自述）。它的“六项”是按 GPT 指令五项 + `PR6_DEV_TEST_REPORT.md`（B1–B7）+ V22 报告（F1–F5）建立的**可核查推定映射，不是 Muse 原文**。

我首轮的实际意见是 **7 项 P1–P7**（见 `AUDIT_REPORT_PR6_v22.md`），与六项映射不完全一一对应。为此，本轮把原始审核意见书面归档：提交包中包含 `automation/AUDIT_ROUND1_MUSE.md`（首轮报告原文照录，不改写），请 GPT / 执行方按原文补正映射出入。六项与 P1–P7 的对应关系见 §1。

## 1. 首轮问题复核（P1–P7 逐项）

| 首轮问题 | 整改后核查 | 判定 |
|---|---|---|
| P1 双实现：修复只在 `claim_lease_v22.py`，`ai_team_poll.py` 仍旧 | 已修。`claim_is_stale()` 已有 300 秒未来时间戳守卫（我复核源码第 217–236 行）；`recovery_candidates()` 已在 `ai_team_poll.py` 内；`claim_lease_v22.py` 仅 57 行纯 re-export shim；`assertIs` 同一对象测试通过。注：文件名仍叫 v22 而内容已是 v2.3 实现，名不副实，建议改名或加注 | **通过** |
| P2 已部署仍是 v2；v2.2 无可执行代码；S1–S5 手工驱动 | 未修完。自动化 `fe517472-…` 的 prompt 仍是 v2（整改报告称已由所有者指令置为 PAUSED——该状态在 GitHub 侧无法独立核实，我未见到反证：main 仍 f119c49、无新增提交）；v2.3 只是 delta 草案，**没有可直接切换的完整 prompt**，CONFIG 仍是 v2.2 口径；自动化本体从未跑过 v2.3 | **未通过，转为条件 C4** |
| P3 测试与正式任务未隔离；台账未来时间戳；e2e 条目缺 status | 已修。我逐项验算：9 条基线 blob sha 与任务文件逐字节一致；6 个模拟任务全部 `never_queue: true`；`scan()` 在读 owner/status 前先隔离（`selftest_isolated`），dry-run 实测 6 个模拟任务全部跳过、items=[]；`processed.json` v6→v7，两条未来时间戳改为 04:11/04:22Z，首条补显式 `status: executed`。残留：2 份旧结果文件仍缺 `task=`/`blob_sha=` 标记（执行方已承认未改），目前只靠台账兜底 | **通过，残留转条件 C6（由所有者定夺是否接受）** |
| P4 Muse 自动审核不存在 | 未实现，执行方承认另行立项。本轮我按指令给出接入方案（§6），不计入合并条件，但 PR 须显式声明范围 | **未实现，转立项** |
| P5 失败持久化未在真实 runner 跑过 | 仍未验证。本地 bare-git 回放我复跑通过（2 并发→count=2，3 并发→count=3/paused=true，5 个 state 文件保留）；真实 Actions `if: failure()` 步骤、真实 schedule/queue 作业仍无运行记录 | **未验证，合并后观察** |
| P6 租约无执行中续租；WORKER_ID 写死单一身份 | 部分修。`heartbeat_claim()`、`execution_identity()`、`takeover_claim_with_identity()`、`cleanup_own_claim()` 已在代码中，相关测试通过。但：① V23 未规定心跳间隔与续租上限——活任务可无限续租，TTL 事实上失效；② `run_id = run-<sha256(worker\|path\|blob_sha)[:16]>` 是确定性派生，同一 worker 对同一任务版本重试会得到**同一个** run_id，不是“每次执行唯一”；③ WORKER_ID 仍写死，V23 未补重叠运行防护 | **部分通过，转为条件 C3** |
| P7 重复防护是 sha 级不是任务级；e2e 条目隐式 executed | 已处理。`ledger_status()`/`ledger_blocks()` 两侧共用同一判定，任何终态条目（含 failed）都阻止再次触发；e2e 条目已补显式 status。sha 级去重本身是设计（内容变了应重跑），现已在报告中显式说明，不再视为缺陷 | **通过** |

## 2. 独立复跑：101 项

我在完整复现的仓库布局里（scripts/、automation/、.github/、tasks/、results/、state 文件齐全）跑 `python scripts/run_all_tests.py`：

| 模块 | 结果（我本地 Python 3.12.3） |
|---|---|
| ai_team_poll_test | 45/45 |
| ai_team_recovery_test | 24/24 |
| pr6_offline_audit_test | 16/16（完整布局下） |
| ai_team_remediation_test | 16/16 |
| 合计 | **101/101，退出码 0；失败时退出码 1（我实测过）** |

三点必须说明：
- 我跑的是 Python 3.12.3；CI 用 3.11，执行方本地称 3.13。**3.11 未由我验证**，以 CI 绿灯为准。
- 完整布局下全套跑通 4 次。但 N1（§3）表明这个数字不稳——见下。
- 另有 3 项 `test_PENDING_*` 是诚实占位（断言“现状仍待处理”：新套件未入 CI、`.prompt-v2/` harness 缺失、旧结果缺标记），它们通过即表示“待处理项仍在”，不是虚报。

## 3. 新发现的问题

### N1（阻塞，条件 C1）：单赢并发测试是抖的，它的 harness 本身有错
`pr6_offline_audit_test.py::test_single_winner_for_simultaneous_claims`：两个线程共享同一 `Store`，写回时传的是**调用时刻的当前 sha**（`store.write(claimed, store.sha)`），而不是快照读到的 sha。正确的写法在另外两个同类测试里（recovery 与 remediation 测试都先 `snapshot, sha = store.read()` 再写回）。后果我实测：
- 单测单独跑：10/10 失败（双双 `ok`，应为一 `ok` 一 `conflict`）；
- 整个模块单独跑：5 次里 4 次失败；
- 经 `run_all_tests.py` 全套跑：4/4 通过。

这不是生产代码的错——另外两个写对的单赢测试稳定通过，单赢性质本身有证据——但这个测试不能作为证据：它时而通过时而失败，取决于线程调度。**CI 一旦接线 `run_all_tests.py`，它会随机变红。** 必须先修 harness（快照时捕获 sha），再重跑确认稳定，然后才能接 CI。

### N2（条件 C2）：`recovered_after_failed` 没有定义收尾动作，也没有测试
`gate_decision()` 新增返回 `recovered_after_failed`（台账 failed 条目命中时），但 V23 §3 只写“按台账状态收尾”，没写清 claim、状态、台账、errors.md 各自怎么办；全仓库 grep 只有代码与 V23 各一处命中，没有任何测试覆盖它。v2.2 时 failed 条目走终态分支，现在换了新分支却没配新动作——是 prompt/代码缺口。

### N3（条件 C3）：心跳无节拍、无上限；run_id 不是“每次执行唯一”
见 §1 P6。V23 §4 只说“周期性调用”，没给间隔、没给最大续租次数/总时限；`execution_identity` 对同一 `(worker, path, blob_sha)` 永远返回同一 run_id，重试与续跑无法区分。建议：心跳间隔写死（例如 TTL/4 即 30 分钟，且每次执行前先 heartbeat 校验）、`renew_count` 设上限（如 6 次≈半天，超限转人工）、run_id 改为每次领取时生成随机/时间戳后缀并持久化，崩溃续跑时沿用已持久化的 run_id。

### N4（条件 C4）：v2.3 不是完整 prompt，CONFIG 还停留在 v2.2
V23 文件自述是“协议草案（delta），不是可直接粘贴运行的完整 prompt”，完整切换稿须批准后另行生成；`CONFIG.md` 正文仍是 v2.2 口径（执行方承认待批准同步）。也就是说：现在**没有一份完整、可切换的 v2.3 指令**。合并 PR 前必须先生成完整稿并由我或 GPT 再核一次 delta 与正文无出入，CONFIG 同步到 v2.3。

### N5（建议，非阻塞）：`resume_in_progress` 不校验“只改了状态行”
门禁换序修掉了 B1 的孤立问题（真实中断回放测试 `test_interruption_recovery_produces_exactly_one_result` 我复核过：claim→进行中→生产者 tick→残留 claim 候选→`resume_in_progress`→恰好 1 个结果文件→待审核→清 claim，全链路成立）。但代价是：任务在“进行中”期间正文也被改了，`gate_decision` 只看状态就续跑，会按新正文执行、却顶着旧 claim sha。建议续跑前校验“除状态行外正文与 claim sha 一致”，不一致转人工；至少把这一取舍写进 V23。

### N6（文字）：两处引用错误
V23 §6 第 1 项称 CI 方案在整改报告“第 6 节”，实际在第 8 节；V23 §0 称“Issue 仅 5 个”，整改报告称“Issue #5 仅 1 条评论”，数字对不上。请一并订正。

## 4. 并发、重复执行、中断恢复、租约、隔离——分项结论

| 机制 | 结论 | 证据 |
|---|---|---|
| 并发冲突（队列 blob sha CAS） | 通过（有保留） | 两个写对的单赢测试稳定通过；真实 API 409 沿用首轮 S2 证据（本轮未重跑）；N1 的测试本身有错，不计入证据 |
| 重复执行防护 | 通过 | 确定性结果名 + `find_prior_result` + 统一台账判定；中断回放恰好 1 个结果文件；旧结果 2 份仍只靠台账（已声明） |
| 中断恢复 | 通过（函数级） | B1 根因已修，门禁换序 + 真实中断回放测试通过；**自动化本体真实驱动仍未验证** |
| 租约 | 部分通过 | 时钟容差、过期接管、他人活租约不可抢均有测试；心跳无节拍/上限、run_id 确定性问题见 N3 |
| 任务隔离 | 通过 | 前缀 + `never_queue` 双保护，sha 逐项验算，dry-run 6/6 隔离；改回待办+opt-in 仍进不了队列（测试覆盖） |
| 失败持久化 | 隔离环境通过，真实环境未验证 | 本地 bare-git 回放复跑通过；真实 runner 仍无记录 |

## 5. CI 修改方案审核

方案（整改报告 §8）：只改 `verify` 作业两行，`python scripts/ai_team_poll_test.py` → `python scripts/run_all_tests.py`；权限 `contents: read` 不变；schedule、`queue` 作业、`if: failure()`、触发器全不动；任一模块失败即非零退出码（我实测退出码 1，CI 会变红）。

**结论：方案本身安全、合理、最小。** 但接线前必须先满足 C1（修抖动的单赢测试），否则 CI 会随机变红；接线后以 CI 在 Python 3.11 下的绿灯为准，不以本地 3.12/3.13 的数字为准。另注意 `pr6_offline_audit_test` 会读仓库内文件（`automation/CONFIG.md`、`results/`、CLOSURE 报告等），在 PR 分支的 CI 检出里这些文件都在，成立；但它同时依赖 `.prompt-v2/` 缺失等现状断言，现状一变测试语义就变，需在测试注释里写明。

## 6. Muse 自动审核接入方案（本轮交付，另行立项）

### 6.1 现实边界（先说不能什么）
- 我（Muse）没有 GitHub webhook / 事件触发，没有原生定时器；我能做的是：经 GitHub 连接器读写仓库（每次写操作须经批准），以及由本运行时的定时任务（cron）定期唤醒我。
- 因此“全自动审核”目前缺两块：① 一个能定期唤醒我的调度（本运行时 cron 可承担，需东旭批准建任务）；② 对 `reviews/`、`review.json`、任务状态字段的**常驻写授权**（现在每次写都要现批，全自动跑不起来，需单独的预授权机制，东旭与 GPT 须逐项批）。
- 在这两块解决前，唯一可行的就是**人工在环**：人把“待审核”结果交给我，我审完把意见写成文件/评论，人确认后落盘。

### 6.2 目标流程（分阶段）
```
WorkBuddy 执行 → 结果 results/<stem>-<sha12>.md → 状态「待审核」
  → Muse 领取审核（review 租约，见 6.3）→ 审核中
  → 审核通过 / 退回修改（≤2 轮）→ 审核记录 reviews/<stem>-<sha12>-muse-r<N>.md
  → 退回的由人确认后改回「待办」重新入队；第 2 轮仍退回 → 升级「待人工介入」
  → 「已完成」只能由人写，Muse 绝不写
```

### 6.3 工程契约（可直接落到 PR 之外的新立项）
1. **状态机**：`待审核 → 审核中 → 审核通过 / 退回修改 →（人改回待办）→ 待办…`；`退回修改` 满 2 轮 → `待人工介入`，`errors.md` 追加 `review_escalated`（不计熔断）。
2. **审核租约**：`automation/state/review.json`，独立于 `queue.json`（不碰 I1）：`{version, task, blob_sha, reviewer: "muse", round, verdict, run_id, lease_expires_at, review_ref, updated_at}`；写入沿用“读到 blob sha + version+1、409 同轮不重试”；领取时写 `run_id`（每次领取随机生成，**不**用确定性派生，避免 P6/N3 的复用问题）与 2 小时租约；超时未交卷可由另一审核者接管。
3. **审核记录**：`reviews/<stem>-<sha12>-muse-r<N>.md`，只新增不覆盖，正文含 `task=`、`blob_sha=`、`reviewer=`、`verdict=`、`round=`、逐条意见、证据链接、身份与时间戳；命名确定性，天然幂等。
4. **隔离**：生产者排除 `待审核/审核中/退回修改/待人工验收`；Muse 不可改 `queue.json` 的 `items/blocked/policy`、不可删文件、不可改 workflow、不可写密钥、不可批准高风险外部操作；Muse 的审核记录不得被 `find_prior_result()` 误命中（不同目录、不同标记）。
5. **离线测试先行**（新立项第一步）：状态机迁移表、review CAS 冲突、轮次上限、同一 `(task, sha, round)` 幂等、Muse 不可写终态、超时接管。全部纯离线跑通再谈真实调用。
6. **反馈 GPT**：现阶段无主动通道；审核结论只留痕在 PR/Issue 评论 + 文件链接，GPT 在后续会话由人提供链接后读取。实时推送需单独授权（涉及向外部系统发送数据）。

### 6.4 分阶段落地
| 阶段 | 内容 | 状态 |
|---|---|---|
| 0 人工在环 | 人把结果交给我审，我出意见，人落盘 | **现在就能做** |
| 1 半自动留痕 | 约定 `reviews/` 模板与 `review.json` 格式；仍由人上传我的输出 | 需批准模板与目录 |
| 2 全自动 | 确认 Muse 身份与调用通道 → 定时唤醒（cron）→ 预授权写范围 → 接入 CI → 端到端验证 | 未实现，每步单独授权 |

### 6.5 需先解决的授权（沿用 PR6_DEV_TEST_REPORT §3.3，逐项确认）
Muse 产品身份与岗位定义冲突（三份文档说法不一，先定岗再定权）；外部调用与费用；自动化变更/新建定时任务；写权限扩展到 `review.json`/`reviews/`；审核规则正式批准（≤2 轮、升级、Muse 不批高风险操作、`已完成` 只能人写）；数据外发授权；CI 与范围决策（建议拆独立 PR，不并入调度基础链路）。

## 7. 未验证清单（不得虚报通过）
v2.3 自动化本体真实驱动；真实 schedule/`queue` 作业；真实业务任务链路；失败持久化真实 runner；极端同毫秒双写；Python 3.11 下的 CI 绿灯；每小时自动化 PAUSED 状态（执行方自述，GitHub 侧无法核实）；PR 评论 7 条全 OWNER / 0 条 review（执行方自述，我因读取接口需写权限审批未独立核实）；S2 真实 409 沿用首轮证据，本轮未重跑。

## 8. 放行条件（C1–C6，全部满足前不得合并）
1. **C1** 修 `test_single_winner_for_simultaneous_claims` 的 CAS harness（快照时捕获 sha），全套在隔离跑与全套跑下各稳定通过 3 次以上，101/101 不再抖。
2. **C2** 在 V23 中写明 `recovered_after_failed` 的收尾动作（清 claim？留状态？errors.md 记什么？），并补测试。
3. **C3** 在 V23 中写死心跳间隔与续租上限，澄清 run_id 语义（确定性派生≠每次执行唯一），或改为领取时生成并持久化的随机 run_id。
4. **C4** 生成完整可切换的 v2.3 prompt（v2 正文 + delta 合并稿），CONFIG 同步到 v2.3，订正 N6 两处引用错误；完整稿须再核一次。
5. **C5** 批准并应用 CI 接线方案（§5），PR 上拿到 Python 3.11 的 `verify=success`。
6. **C6** 所有者定夺 2 份旧结果文件：接受“只靠台账兜底”并书面记录，或批准补标记（涉及覆盖历史文件）。

满足 C1–C5 后方可合并；合并后：先观察一轮真实 schedule 运行，再单独批准切换 v2.3 与重新启用自动化，观察一轮真实消费，再投放真实任务。Muse 审核按 §6 另行立项。

## 9. 提交包（待东旭确认后才提交到测试分支）
1. 本报告 → `automation/AUDIT_ROUND2_MUSE.md`
2. 首轮审核意见原文归档 → `automation/AUDIT_ROUND1_MUSE.md`（`AUDIT_REPORT_PR6_v22.md` 照录）
3. Muse 自动审核接入方案 → `automation/MUSE_REVIEW_ACCESS_PLAN.md`（§6 全文单列）
4. 在 PR #6 留一条评论：结论“有条件通过”，附 C1–C6 与报告链接；不请求合并（Request changes 与否由东旭定）。

以上 4 项一律在东旭确认本报告内容后才执行；未经 GPT 总负责人及用户授权，不合并 PR、不改 main、不重新启用自动化、不执行真实业务任务。
