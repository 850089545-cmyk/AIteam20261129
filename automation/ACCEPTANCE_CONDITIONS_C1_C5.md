# PR #6 正式验收条件 C1–C5（第二轮独立审核，有条件通过）

- 仓库：`850089545-cmyk/AIteam20261129`｜分支：`automation/plan-a-poll`（PR #6，open / 未合并）
- 来源：第二轮独立审核报告 `automation/AUDIT_ROUND2_MUSE.md` §8（2026-12-01）
- 状态：GPT 总负责人已接受“有条件通过”结论，暂不批准上线。**C1–C5 全部满足前不得合并 PR、不得切换 v2.3、不得重新启用每小时自动化。**
- 验收方：独立审核（Muse）复核 + GPT 总负责人裁决；执行方（WorkBuddy）整改后逐项举证，审核方独立复验，不得只采信执行方自述。

## C1 — 修抖动的单赢并发测试，101/101 不再抖

**条件内容**
`scripts/pr6_offline_audit_test.py::test_single_winner_for_simultaneous_claims` 的 CAS 模拟有错：写回时传的是调用时刻的当前 sha（`store.write(claimed, store.sha)`），而不是快照读到的 sha。改为快照时捕获 sha（与 `ai_team_recovery_test.py`、`ai_team_remediation_test.py` 的正确写法一致：`snapshot, sha = store.read()` 再 `store.write(claimed, sha)`）。生产代码不改（单赢性质本身已有两个写对的测试覆盖）。

**验证方法**
1. 独立审核在干净检出里跑：`python scripts/pr6_offline_audit_test.py IsolatedConcurrency.test_single_winner_for_simultaneous_claims` 连续 10 次，10/10 通过；
2. `python scripts/pr6_offline_audit_test.py` 整个模块连续 5 次，5/5 通过；
3. `python scripts/run_all_tests.py` 全套连续 3 次，101/101 通过、退出码 0。
三项全部通过才算 C1 满足。任一项失败即不满足。

**本轮现状**：未满足。第二轮复跑：单测 10/10 失败、模块 5 次里 4 次失败、全套 4/4 通过——数字随执行方式抖动。

## C2 — `recovered_after_failed` 写明收尾动作并补测试

**条件内容**
在 `automation/AUTOMATION_PROMPT_V23.md` §3 中写明：当 `gate_decision()` 返回 `recovered_after_failed`（台账有 failed 条目）时，消费者依次做什么——是否清 claim、任务状态是否改动、台账是否追加、`errors.md` 追加什么内容（不计熔断与否）。并补至少 1 项离线测试覆盖该分支（failed 台账 + 任务被改回待办 → 不执行正文、按规定收尾）。

**验证方法**
1. 独立审核通读 V23 §3，确认 4 个动作（claim、状态、台账、errors）逐项有写、无歧义；
2. 新测试在 `python scripts/run_all_tests.py` 全套里通过，且反向对照成立（去掉收尾动作，测试变红）；
3. `gate_decision()` 返回值与 V23 §3 的文字逐项对齐，无“只在代码里有、prompt 里没有”的分支。

**本轮现状**：未满足。V23 只写“按台账状态收尾”，全仓库仅代码与 V23 各一处命中，无测试覆盖。

## C3 — 心跳写死节拍与上限，澄清 run_id 语义

**条件内容**
1. 在 V23 §4 写死心跳间隔（建议：TTL/4，即 30 分钟）与续租上限（建议：`renew_count` 上限 6 次，约半天；超限转人工，不得无限续租）；
2. 澄清或修正 `execution_identity()`：现为 `run-<sha256(worker|path|blob_sha)[:16]>`，同一 worker 对同一任务版本重试会得到同一个 run_id——它不是“每次执行唯一”。二选一：(a) 在 V23 中写明 run_id 是“(worker, 任务版本) 身份”而非“每次执行实例”，并说明重试沿用同一 run_id 是有意的；或 (b) 改为领取时生成随机 run_id 并持久化，崩溃续跑沿用已持久化的 run_id；
3. WORKER_ID 重叠运行防护：写明同一时刻只允许一个实例使用 `workbuddy-hourly-01` 的强制手段（或改为每次运行生成唯一 worker 实例号并写进 claim，`own/other` 判定随之调整）。

**验证方法**
1. 独立审核通读 V23 §4，确认间隔、上限、run_id 语义、重叠防护四项逐项有写；
2. 对应离线测试通过：心跳超上限拒绝续租、不同 run_id 不能续租他人租约、同一任务版本重试的 run_id 行为与文档一致；
3. `python scripts/run_all_tests.py` 全套通过。

**本轮现状**：未满足。V23 只写“周期性调用”，无间隔、无上限；run_id 确定性派生未在文档中澄清。

## C4 — 生成完整可切换的 v2.3 prompt，CONFIG 同步到 v2.3

**条件内容**
1. 以 v2 正文为底稿，把 V23 delta 合并成一份**完整、可直接粘贴运行的 v2.3 prompt**（含全部安全边界 I1–I13、摘要模板、心跳与收尾动作），不得只留 delta；
2. `automation/CONFIG.md` 正文同步到 v2.3（现状仍是 v2.2 口径）；
3. 订正第二轮报告 N6 两处文字错误：V23 §6 第 1 项称 CI 方案在整改报告“第 6 节”（实际第 8 节）；V23 §0 “Issue 仅 5 个”与整改报告“Issue #5 仅 1 条评论”数字对不上。

**验证方法**
1. 独立审核逐条比对完整 v2.3 prompt 与 V23 delta + v2 正文：delta 每一项都在正文中有对应文字，无遗漏、无冲突；
2. CONFIG §2/§4/§4.1/§5 与 v2.3 prompt 的状态机、结果命名、租约、门禁顺序逐项一致；
3. N6 两处引用错误已订正（grep 复核）。

**本轮现状**：未满足。V23 自述是 delta、不是完整 prompt；CONFIG 未同步。

## C5 — 批准并应用 CI 接线方案，PR 上拿到 Python 3.11 的 verify 绿灯

**条件内容**
按整改报告 §8 方案改 `.github/workflows/ai-team-poll.yml`：`verify` 作业唯一改动，把 `python scripts/ai_team_poll_test.py` 换成 `python scripts/run_all_tests.py`；权限 `contents: read` 不变；schedule、`queue` 作业、`if: failure()` 步骤、触发器全不动。改动本身须经所有者批准（硬边界）。

**验证方法**
1. PR head 的 CI `verify` 作业在 GitHub Actions（Python 3.11）上 `success`，且日志含逐模块数量（45 / 24 / 16 / 16）与 `TOTAL: 101 cases`；
2. 独立审核确认 workflow diff 只有上述两行，无权限、无 schedule、无 queue 作业改动；
3. C1 已先满足（否则 CI 会随机变红，绿灯不可信）。

**本轮现状**：未满足。workflow 未改动（方案仅提出）；本地复跑是 Python 3.12.3，3.11 未验证。

## C6（说明，不属 C1–C5）— 2 份旧结果文件
`results/zz-selftest-e2e-20261130T061200Z.md`、`results/zz-selftest-prompt-v2-20261130T081300Z.md` 缺 `task=`/`blob_sha=` 标记且非确定性命名，`find_prior_result()` 定位不到，目前只靠台账兜底。由所有者定夺：书面接受“只靠台账兜底”并记录在案，或批准补标记（涉及覆盖历史结果文件）。C6 不阻塞合并，但必须在合并前有书面决定。

## 满足后的顺序
C1–C5 全部满足 → 独立审核复验通过 → GPT 裁决 → 方可合并 PR #6。合并后：先观察一轮真实 schedule 运行，再单独批准切换 v2.3 与重新启用自动化，观察一轮真实消费，再投放真实任务。任一步未通过即停下，不得跳步。
