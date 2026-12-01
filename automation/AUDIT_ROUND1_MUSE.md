# PR #6 独立审核报告（只读）

- 审核员：北北（Muse），独立审核，不采信 WorkBuddy 测试结论为准绳
- 对象：850089545-cmyk/AIteam20261129，PR #6，分支 automation/plan-a-poll，HEAD 765283b，base main f119c49
- 时间：2026-12-01 16:44–约 17:10 CST
- 范围：只读。未修改仓库、未合并 PR、未启用/切换自动化、未执行真实业务任务、未写入密钥。

## 结论：审核不通过

**PR #6 现状不得合并，v2.2 不得部署。** v2.2 指令文本与新增参考实现 `scripts/claim_lease_v22.py` 本身基本正确，离线 69/69 由本人独立复跑通过；但作为一个可合并、可部署的系统，它不通过。已部署的消费者仍是 v2（有已证实的死锁与重复执行缺陷），v2.2 未部署、未进 CI、未同步进生产者脚本，测试与正式任务未隔离，Muse 自动审核不存在，生产链路从未真实跑通过。

“需要补充验证”的是真实自动化驱动、真实 Actions runner 上的失败持久化、极端并发等项；“不通过”的是已存在于待合并代码中的缺陷（双实现、隔离缺失）与未实现的 Muse 审核。

## 本人独立复核通过的项（有证据）

1. **离线测试 69/69，本人本地复跑通过**（Python 3.12.3）：`ai_team_poll_test.py` 45/45，`ai_team_recovery_test.py` 24/24。注意：两套测试测的是两个不同模块（见问题 P1）。
2. **v2.1 两项真实缺陷属实**：本人用旧 `ai_team_poll.py` 复现——未来时间戳 `claimed_at=2026-12-01T20:00:00Z` 在 `now=07:00Z` 时，旧 `claim_is_stale()=False`、`classify=own_fresh`（锁死）；新 `claim_lease_v22.py` 为 `True`/`own_stale`，且 `recovery_candidates()` 返回该候选。缺陷 B 与缺陷 A（只遍历 Q_ITEMS 导致恢复不可达）均成立。
3. **S1/S3/S4/S5 的 blob sha 与报告逐字一致**（本人按提交回读）：S1 队列 `6f3c845b…` v24，含未来时间戳残留 claim；S3 `5bc2fa9e…` v25；S4 errors `359ff614…`；S5 `4222bdc1…` v26，三空收敛。main HEAD 仍 `f119c49`，`automation/state/queue.json` 在 main 上不存在。
4. **S2 真实 409 有旁证、未独立复现**：报告引用的 409 文本（过期 sha `8180d3ab…` 被拒，当前 sha `6f3c845b…`）与“无 S2 提交、S1 快照未被覆盖”一致；但按只读边界，本人未做写尝试复现该 409，故记为“引用、可信、未独立复现”。
5. **生产者合并逻辑正确**：`run()` 不调用任何 claim 辅助函数（本人核查源码），只调用 `preserve_claims()` 合并 claims；`scan()` 的负责人/状态/基线/台账/敏感词筛选与 CONFIG §2 一致；`REQUIRED_STATE` 仅为 baseline/processed，不含 queue.json。

## 具体问题

### P1（阻塞）：双参考实现，待合并的生产者脚本仍含 v2.1 缺陷
`scripts/ai_team_poll.py` 的 `claim_is_stale()` 仍无时钟容差（未来时间戳判活租约），且无 `recovery_candidates()`；`claim_task()` 要求任务必须在 `items` 中，残留 claim 任务根本领不到。修复只存在于新增的 `scripts/claim_lease_v22.py`，而 CI 的 verify 作业只跑 `ai_team_poll_test.py`（45 项测旧模块，未来时间戳用例缺失，所以 45/45 仍能通过）。“69/69”混了两个模块，不等于待合并的生产者脚本已是 v2.2。合并前必须把修复合入 `ai_team_poll.py` 并让新测试进 CI，否则任何照旧脚本抄实现的后来者都会重新引入缺陷。

### P2（阻塞）：已部署消费者仍是 v2，v2.2 从未被自动化本体执行
自动化 `fe517472-…` 跑 v2：残留 claim 一律跳过（死锁）、无幂等门禁（结果已写、claim 未清时重跑会生成第二个结果文件）、结果用 UTC 时间戳命名。S1–S5 是 WorkBuddy 手工驱动 GitHub API，不是每小时自动化触发。v2.2 消费者没有可执行代码，只是一份 prompt 文本——正确性完全依赖 LLM 在 7 次分离的 API 写之间遵守 I1–I13，没有原子性保障。切换指令需所有者批准，本轮未做；合并 PR 本身也不会切换指令，合并后仍跑 v2。

### P3（阻塞）：测试与正式任务未隔离，合并后 R1 立即生效
6 个 `zz-selftest-*` 模拟任务全部不在 `baseline.json`（基线仅 3 个历史文件）；`zz-selftest-duplicate-claim.md` 也不在 `processed.json`。当前仅靠“状态为终态”拦住，一旦有人把任一模拟任务改回“待办/待执行”（sha 随之改变），生产者会当新任务入队并执行。隔离方案 A/B/C 均只写了文档，未实施。另：`processed.json` 中两条 `executed_at` 仍是 `12:11:00Z` / `12:22:00Z` 的未来时间戳（UTC+8 墙上时间加 Z），与队列已修正的 `07:30:00Z` 不一致；`errors.md` 顶行写“暂无错误记录”却接着列了 2 行。另有两份旧结果文件（时间戳命名、无 `task=`/`blob_sha=` 标记）无法被 v2.2 第二道幂等门禁定位，只能靠台账旧 sha 兜底。

### P4（阻塞）：Muse 自动审核不存在
仓库与设计稿自述一致，本人核查 `MUSE_REVIEW_DESIGN.md` 及相关文档后确认：无 Muse 接口、无自动化、无 `reviews/` 目录与模板、无“审核通过/退回修改”状态、无反馈 GPT 的通道；`tasks/` 中无任何该状态任务。当前唯一可行的就是人工流程（人把结果交给 Muse、人写审核记录）。把 Muse 写进自动审核链路前，必须先确认 Muse 产品身份、API/连接器入口、计费与最小权限，并新建独立自动化——每一步都需单独授权。

### P5（需补充验证）：失败持久化未在真实 Actions runner 上跑过
`scripts/persist_failure.py` 的逻辑本人通读后认为设计正确（从远端 tip 重算、只暂存 errors.md/health.json、有界重试 5 次、回滚前校验 commit 主题），但报告自述只在本地 bare origin 回放过等价 git 语义，未在真实 runner 上执行。`queue` 作业至今全部 `skipped`，schedule 触发、队列写回与自动提交均未验证。另：`ai_team_poll.py` 里的 `record_failure()` 仍按本地副本算熔断计数（旧的不安全路径），在 Actions 下会被 `persist_failure.py` 的远端重算覆盖——本地与 Actions 两条路径并存，容易误导。

### P6（需补充验证/设计缺口）：租约无执行中续租，WORKER_ID 无防重叠保障
- TTL 7200 秒，但 v2.2 §6 执行期间没有任何续租/心跳：执行超过 2 小时，claim 过期后可被他人接管，而原执行体仍在工作；幂等门禁只能拦住“已有结果/已记台账”的重跑，拦不住“两个执行体同时在 §6 干活”。
- `WORKER_ID=workbuddy-hourly-01` 是写死的单一身份，prompt 只说“同一时刻只应有一个实例”，无任何强制手段；一次延迟重叠运行会把对方的 claim 判为 `own_fresh` 直接接手。
- 残留 claim 的垃圾回收有缺口：任务文件被删（§3 读失败跳过）或走敏感分支后状态变为“待人工确认”（§3.1 不清 claim），claim 会永久残留，`preserve_claims()` 会一直原样携带它。

### P7（次要）：重复执行防护是 sha 级，不是任务级
`already_executed()` 与 `find_prior_result()` 都以 `(path, blob_sha)` 为键；任务文件一经编辑（sha 变），两道门禁同时失效，任务会被当新任务重跑。这是设计使然（内容变了应重跑），但须明确写进报告：防重复 ≠ 防“同一任务改一字后重跑”。另 `zz-selftest-e2e.md` 的 processed 条目缺 `status` 字段，代码默认按 executed 处理——是隐式假设，不是显式记录，应补写。

## 通过/未通过/未验证对照

| 项 | 结论 |
|---|---|
| v2.2 指令文本与 `claim_lease_v22.py` 一致性 | 通过（抽查关键函数与 I1–I13 均对齐） |
| 离线 69/69 | 通过（本人复跑），但测的是两个模块，见 P1 |
| 真实 API 409 / S1–S5 sha | 通过（S1/S3/S4/S5 回读一致；S2 409 有旁证未独立复现） |
| 生产者 preserve_claims 合并 | 通过 |
| 已部署 v2 消费者 | 不通过（死锁 + 可重复执行，见 P2） |
| 生产者脚本同步 v2.2 | 不通过（P1） |
| 新测试进 CI | 不通过（verify 只跑旧测试，见 P1） |
| 测试/正式任务隔离 | 不通过（P3，未实施） |
| Muse 自动审核 | 不通过（未实现，P4） |
| 失败持久化真实 runner | 未验证（P5） |
| schedule/queue 作业真实运行 | 未验证 |
| 真实业务任务端到端 | 未验证 |
| 极端并发（同毫秒双写） | 未验证 |
| 执行中续租 / WORKER_ID 重叠 | 未验证，设计有缺口（P6） |

## 建议的放行条件（按顺序）

1. 把 `claim_lease_v22.py` 的修复合入 `ai_team_poll.py`，消除双实现；把 `ai_team_recovery_test.py` 接入 CI verify（需改 workflow，须批准）。
2. 实施隔离方案 A（基线追加 6 个模拟任务当前 sha）+ C（生产者 `zz-selftest-` 前缀白名单）；更正 `processed.json` 两条未来时间戳，补写 e2e 条目的 status。
3. 补租约执行中续租/心跳与 WORKER_ID 重叠防护，或把 TTL 与单任务最长执行时间的关系写死并验收；补残留 claim 垃圾回收（读失败/敏感分支后清理）。
4. 在测试分支用自动化本体（不是手工驱动）跑通一次完整消费链路，再在真实 runner 上验证 `persist_failure.py`。
5. 上述通过后，先切换 v2.2 指令（须所有者批准），观察至少一轮真实运行，再合并 PR #6。
6. Muse 自动审核单独立项：先确认产品身份与接入能力，再谈自动化；合并 PR #6 不应以 Muse 审核已实现为前提。

## 审核边界说明

- PR 的 review comments / reviews 数量本人未独立核实：读取需走写权限审批，本轮只读未触发；V22 报告自述为 0 条。
- S2 的 409 未独立复现（复现需写尝试，超出只读范围）。
- 未检查 PR #6 之外的分支与 main 上其他文件。
