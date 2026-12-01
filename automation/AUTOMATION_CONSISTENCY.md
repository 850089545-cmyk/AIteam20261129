# 现有每小时自动化 vs 仓库指令一致性核对（v2.2 更新）

- 首次核对：2026-12-01（UTC+8）
- **本轮更新：2026-12-01（v2.2）**，新增两项真实缺陷与待批准项，见第 5 节
- 自动化：`fe517472-e9de-4251-88a1-44a29359143f`，`AI 团队方案 A｜每小时消费任务队列`，状态 ACTIVE，`FREQ=HOURLY;INTERVAL=1`
- 对比对象：
  - A = 自动化 `fe517472` 当前部署的 prompt 正文（**v2**）
  - B = `automation/AUTOMATION_PROMPT.md`（**v2.2，未部署**；上一版 v2.1 已废弃）
  - C = `scripts/ai_team_poll.py`（生产者，PR #6 分支，仍为 v2.1 参考实现）
  - D = `scripts/claim_lease_v22.py`（本轮新增，v2.2 可执行参考实现）

## 结论

**不一致，且差异会影响安全闭环。** A 是 v2（不是更早报告里推断的 v1——owner 于 2026-12-01 曾授权更新过一次，但目标仍是 v2）。A 缺少 v2.1 起引入的租约/恢复/幂等机制，也缺少 v2.2 新增的恢复候选与时钟偏移保护，因此：

1. 中断后残留 claim 会被 A 在候选筛选阶段**永久跳过**，任务再也不会执行；
2. 中断发生在「结果已写、claim 未清」时，A 会用新的 UTC 文件名再写一份结果，产生**重复执行**；
3. A 的摘要模板不含 I11/I12/I13 自检，无法发现上述两类问题；
4. **本轮新发现**：即使把 A 换成 v2.1，恢复路径在真实生产者语义下**仍然不可达**；且未来时间戳会让租约被误判为活租约。因此 v2.1 不能作为部署目标，必须以 v2.2 为准。

A 与 B 一致的部分：REPO、TARGET_BRANCH=main、WORKER_ID、MAX_TASKS=1、三类 blob sha CAS、待审核终态、硬边界、失败必须经 API 持久落库、409 同轮不重试、main 上队列缺失时零写入跳过。

## 逐项差异（A=v2 已部署 / B=v2.2 未部署）

| # | 项 | A（已部署 v2） | B（v2.2，未部署） | 影响 |
|---|---|---|---|---|
| 1 | 版本声明 | v2，无 TTL / 时钟容差参数 | v2.2，`CLAIM_TTL_SECONDS=7200`、`CLOCK_SKEW_TOLERANCE_SECONDS=300` | 无租约概念，claim 是永久锁 |
| 2 | 不变式 I1 | 只允许追加/删除**自己**的 claim | 增加**续租自己过期 claim**、**接管他人过期 claim** | A 无法恢复 |
| 3 | 不变式 I11/I12/I13 | 均不存在 | 租约审计、执行前幂等门禁、**恢复候选集** | 无自检、无防重复、恢复不可达 |
| 4 | §2 预检第 4 步 | `Q_ITEMS` 空即结束，零写入 | 先构造 `CANDIDATES = Q_ITEMS ∪ recovery_candidates(Q_CLAIMS)`，空才结束 | 残留 claim 永远不清理 |
| 5 | §2 预检第 3 步 | 台账/基线缺失即结束，措辞清楚 | v2.1 曾写成「台账为空，但不要创建」，易被误读为允许空默认；v2.2 已改回明确「结束，零写入」 | 文档歧义（已修） |
| 6 | §3 候选筛选第 1 项 | **所有** claim 一律 `skip: already_claimed` | `classify_claim` 五分类分别处理 | **核心缺陷**：own_stale 被跳过 |
| 7 | §3 状态筛选 | 仅 `待办`/`待执行` | 增加 `进行中`（仅恢复场景） | 中断在「进行中」的任务被跳过 |
| 8 | §4 领取 | 仅「新增」与「复用」 | 续租 `renew_claim`、接管 `takeover_claim`，均带队列 sha CAS | 无法安全恢复 |
| 9 | §4.1 幂等门禁 | 不存在 | 5 道门禁 + 从 claim 派生候选的 `T_SHA` 处理 | 可能重复执行 |
| 10 | §6 结果命名 | `results/<stem>-<UTC>.md` | `results/<stem>-<sha12>.md` 确定性 + `task=`/`blob_sha=` 标记 | 重跑生成第二个结果文件 |
| 11 | §9 失败清理 | 409 → 「下一轮复用规则会接管」 | 409 → 「下一轮 §2.1/§4.1 接管」 | A 的断言为假 |
| 12 | §11 摘要 | 无「恢复候选」/「幂等门禁」行，自检 I1..I10 | 增加两行，自检 I1..I13 | 可观测性不足 |
| 13 | **§2.1 恢复候选构造** | 不存在；v2.1 也不存在 | `Q_ITEMS ∪ recovery_candidates(Q_CLAIMS)`，他人活租约不进入候选 | **v2.1 的修复仍不完整，本轮新发现** |
| 14 | **未来时间戳租约** | 无概念；v2.1 会把未来 `claimed_at` 判为活租约 | `claim_is_stale` 对超出容差的未来时间戳返回 stale | **本轮新发现**，见第 5 节 |

## 与生产者脚本 C 的一致性

- C 的 `classify_claim` / `renew_claim` / `takeover_claim` / `already_executed` / `find_prior_result` / `CLAIM_TTL_SECONDS` 与 B 的 v2.1 部分对齐；45/45 离线测试通过。
- C 的 `preserve_claims` 仍是「合并而非覆盖」，与 B 的 I1 一致。
- **A 与 C 不一致**：A 的「直接跳过 claim」与 C 的 `preserve_claims` 组合后，claimed 任务从 items 移除、又被候选筛选跳过，形成死锁。
- **C 与 D 不一致（本轮新增，待同步）**：C 的 `claim_is_stale()` 仍有「未来时间戳 = 活租约」缺陷，且没有 `recovery_candidates()`。C 是生产者脚本，`run()` **不调用**这些 claim 辅助函数（已核实），因此不影响当前生产者行为；但作为消费者协议的参考实现，它必须与 v2.2 对齐。本轮**未整体重写 C**（730 行），改为新增自包含模块 D 承载修复语义，并在测试报告中把「合并前把 D 同步回 C」列为**需所有者批准的待办**。

## 第 5 节：本轮两项新缺陷（2026-12-01，v2.2）

### 5.1 中断恢复在真实生产者语义下仍不可达

- v2.1 的 §3 候选筛选只遍历 `Q_ITEMS`。
- 生产者 `preserve_claims()` 会把 claimed 任务从 `items`/`blocked` 移出，队列变成 `items=[] + 一条残留 claim`。
- v2.1 §2 第 4 步只在「自己的残留 claim 且任务已终态」时做清理，否则输出「队列为空，跳过」。
- 因此任务处于 `待办` / `进行中` 的中断场景**仍然死锁**。`CLOSURE_TEST_REPORT.md` 的 R1–R9 恢复演练没有先跑「生产者重扫把任务移出 items」，测的是理想态，与真实并发语义不符。
- 修复：v2.2 §2.1 引入 `recovery_candidates()` 构造候选集，新增 I13；`scripts/claim_lease_v22.py` 提供实现，`ai_team_recovery_test.py` 的 `test_full_producer_then_recovery_path` 直接复现并验证该链路。

### 5.2 未来时间戳把租约锁成永久活租约

- v2.1 `claim_is_stale()` 用 `(now - at).total_seconds() >= ttl`。`claimed_at` 若是未来时间，差值为负，claim 被判 `*_fresh`（活租约），不可续租也不可接管。
- 现网证据：本轮读取的 `queue.json` 的 `generated_at = 2026-12-01T12:22:00Z`，而当时真实 UTC 约 `06:55Z` —— 写入方把 UTC+8 墙上时间加了 `Z` 后缀。同一写入方随时可能把未来时间写进 `claimed_at`；若每次续租都用同一个错误时钟，任务会被永久锁住。
- 修复：v2.2 引入 `CLOCK_SKEW_TOLERANCE_SECONDS = 300`，超出容差的未来时间戳视为无效租约（stale，可恢复），并要求所有时间戳用真实 UTC 生成。

### 5.3 CONFIG.md 的内部矛盾（本轮已修）

| 位置 | 旧表述 | v2.2 口径 |
|---|---|---|
| §2 第 3 项 / §5 | 状态仅 `待办`/`待执行`；结果 `results/<ID>-<UTC>.md` | 恢复场景允许 `进行中`；结果 `results/<stem>-<sha12>.md` 确定性命名 |
| §4 | 「进行中」超过 30 分钟标 `阻塞-需人工介入` | 租约 `CLAIM_TTL_SECONDS=7200`（2 小时），过期后由消费者续租/接管，不写「阻塞」状态 |
| §4.1 实现状态 | 指向 v2.1「已实现并验证」 | 改为 v2.2「指令已修订、未部署」，并区分 C/D 两个参考实现 |

## 建议（需所有者批准，本轮均未执行）

1. **切换自动化指令**：把 A（`fe517472-…`）的 prompt 整体替换为 `automation/AUTOMATION_PROMPT.md` **v2.2**，保持 `TARGET_BRANCH = main`。这是「修改现有自动化指令」，按用户要求**先报告、等待批准**；本轮未创建、未修改、未启用任何自动化。
2. **批准脚本同步**：把 `scripts/claim_lease_v22.py` 的修复合入 `scripts/ai_team_poll.py`，消除 C/D 双实现。
3. **批准 CI 接入**：把 `scripts/ai_team_recovery_test.py` 挂入 `.github/workflows/ai-team-poll.yml` 的 `verify` 作业。该路径受硬边界保护，本轮**未修改 workflow**；24 项新测试目前仅由人工本地执行，未被 CI 覆盖。
4. 合并 PR #6 后，首轮应观察到：main 上队列文件存在且生产者入队；消费者摘要出现 `恢复候选` / `幂等门禁` 字段与 I1..I13 自检。
5. 在 v2.2 真正部署并产生真实运行记录前，上线状态仍应标注为**「部分启用」**。

---

> **状态补记（2026-12-01，GPT 上线前最终整改指令；本文件为历史快照，正文与数字不回溯改写）**：C3 最大租期已按 Muse 第三轮 §4 建议收紧为 **14400**（保留 600 / 12，并补边界与并发实测）；C4 已获授权在**测试分支**把 `automation/CONFIG.md` 更新至 v2.3（`main` 生产配置未改、v2.3 未部署，**C4 未最终通过**）；C5 CI 接线已完成；C6 两份历史结果文件已保留原文并补真实来源/状态标记。当前口径以 `automation/CONFIG.md`、`automation/C4_CONFIG_CONSISTENCY_CHECK.md` 与 `automation/FINAL_REMEDIATION_REPORT_C3_C4_C6.md` 为准；Muse 原文见 `AUDIT_ROUND1_MUSE.md` / `AUDIT_ROUND2_MUSE.md` / `AUDIT_ROUND3_MUSE.md`（提交 `d1cfbbe2`）。
