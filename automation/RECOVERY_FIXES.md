# 方案 A 闭环修复记录（v2.1，2026-12-01）

目标：以跑通完整自动化闭环为唯一目标，修复「残留 claim 无法恢复」与「失败持久化并发覆盖」两类问题。
范围：仅 PR #6 测试分支 `automation/plan-a-poll`。未改 main、未合并 PR、未执行真实业务任务、未调用付费 API、未新建或启用自动化。

## 修复 1：claim 从「永久锁」改为「可恢复租约」

### 根因

v2 的候选筛选第 1 项是「`Q_CLAIMS` 中存在相同 `(path, blob_sha)` → 一律 `skip: already_claimed`」。
而生产者 `preserve_claims()` 会把 claimed 任务从 `items` 中移除、只保留 claim。
两者叠加形成死锁：中断后残留的 claim 让任务既不在 items、又被候选筛选跳过，**永远无法恢复**。
v2 第 4.2 步「自己的残留 claim 直接复用」实际上不可达，因为候选筛选永远先把它跳过。

第二个缺陷：结果文件用 UTC 时间戳命名。中断发生在「结果已写、claim 未清」时，下一轮会生成另一个文件名，造成**重复执行**。

### 改动

`scripts/ai_team_poll.py` 新增 6 个纯函数 / 常量：

| 名称 | 作用 |
|---|---|
| `CLAIM_TTL_SECONDS = 7200` | 租约 2 小时（两个每小时周期）；过期可续租/接管，未过期绝不抢占 |
| `parse_ts` / `claim_is_stale` | 解析 `claimed_at`；缺失或格式错误按过期处理，杜绝无时间戳的永久锁 |
| `classify_claim` | 返回 `none` / `own_fresh` / `own_stale` / `other_fresh` / `other_stale` |
| `renew_claim` | 同 worker 续租：version+1，写 `claimed_at` + `renewed_at`，其余 claim 逐字保留 |
| `takeover_claim` | 仅接管**他人过期** claim：version+1，写 `taken_over_from` / `taken_over_at`；函数内置过期校验，防止调用方漏判 |
| `already_executed` / `find_prior_result` | 两道执行前幂等门禁：台账已有 executed、或结果文件（按 `task=`/`blob_sha=` 标记及确定性文件名）已存在，均不再执行正文 |

`automation/AUTOMATION_PROMPT.md` 升级 v2 → v2.1：

- 新增 `CLAIM_TTL_SECONDS` 参数、I11 租约不变式、I12 幂等不变式；
- I1 扩展为允许续租自己过期 claim、接管他人过期 claim；
- §3 候选筛选改为 `classify_claim` 五分类；状态筛选增加 `进行中`（仅恢复场景）；
- §4 领取改为「新增 / 复用 / 续租 / 接管」四路，均带队列 sha CAS；
- 新增 §4.1 幂等门禁五道判定（recovered_after_execute / recovered_after_result / recovered_after_terminal / content_changed / resume_in_progress）；
- §6 结果文件改为确定性命名 `results/<stem>-<sha12>.md`，正文必须有 `task=` 与 `blob_sha=` 两行；
- 摘要模板增加 `幂等门禁` 字段与 I11/I12 自检。

## 修复 2：失败持久化并发安全

### 根因

原 workflow 失败步骤：`git add automation/state && git commit && git push || { git pull --rebase --autostash --no-edit && git push; }`

1. `git add automation/state` 会把整个目录暂存：失败路径上的本地陈旧 `queue.json` / `processed.json` / `baseline.json` 可能被提交，覆盖并发写入者；
2. `consecutive_failures` 由 runner 的**本地陈旧** `health.json` 计算，两个并发失败都写 1，丢失一次计数；
3. `errors.md` / `health.json` 同时被改会触发 rebase 冲突，rebase 中断 → push 不执行 → 失败记录在 runner 销毁后消失。

### 改动

- `scripts/ai_team_poll.py` 新增 `emit_failure()`：把失败原因写入 `GITHUB_OUTPUT` 的 `failure_message`，失败步骤无需从本地文件推断。
- 新增 `scripts/persist_failure.py`：
  - 每次尝试都 `git fetch`，从 **远端 tip** 读取 `errors.md` / `health.json` 并重算增量（乐观 CAS）；
  - 只 `git add -- automation/state/errors.md automation/state/health.json`，其余状态文件永不暂存；
  - push 被拒后校验 HEAD 确为本脚本提交，再 `reset --soft HEAD~1` → `reset --mixed FETCH_HEAD` 对齐远端，最多重试 5 次；
  - `append_error` 按整行去重；`bump_health` 保留已有 `paused_at`；
  - 不执行任务、不调用任何 API、不删文件、不碰 `.github/workflows/`。
- workflow 成功步骤也收窄为只暂存 `queue.json` + `health.json`；失败步骤改为调用上述脚本。

## 验证摘要

- 离线测试 33 → **45/45 通过**（新增 ClaimRecovery 8 项、PersistFailureLogic 4 项）。
- 真实 git + bare origin 并发回放 4 个场景全部通过：2 并发失败 → errors 2 行 / count=2；3 并发失败 → errors 3 行 / count=3 / paused=true / paused_at 存在；远端已先记 1 次 → 本地陈旧副本仍算出 2；本地 baseline.json 缺失 → 仅两个文件被提交且远端 baseline 存在。
- PR #6 测试分支真实 API 三类场景 24 个载荷全部成功，SHA 与本地预算逐字一致；2 次过期快照写入被 GitHub 真实 409 拒绝；最终队列 v23 `items/blocked/claims` 全空；14/14 blob 与远端字节一致，再跑一次生产者 `changed=false`。
- 详见 `automation/CLOSURE_TEST_REPORT.md`。

## 仍需注意

- `persist_failure.py` 的重试上限是 5 次；极端高并发下仍可能耗尽，届时应人工检查 `health.json` 与 `errors.md` 并重置。
- 本轮没有验证 workflow 失败步骤在**真实 GitHub Actions runner** 上的执行（本地 bare origin 回放是等价 git 语义，但不是 Actions 本体）。
