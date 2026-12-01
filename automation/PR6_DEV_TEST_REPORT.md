# PR #6 开发测试审查报告（2026-12-01，独立复核）

- 仓库：`850089545-cmyk/AIteam20261129`
- 测试分支：`automation/plan-a-poll`（PR #6，`open` / `merged=false` / `mergeable_state=clean`）
- **最终审查基准：`4427b55`**（HEAD；86 commits / 34 个变更文件 / +3988 行 / 7 条 PR 评论）
- 本次性质：**开发与离线测试**，不是每小时队列消费任务
- 执行边界（全程遵守）：未改 `main`、未合并 PR、未创建/修改/启用任何自动化、未修改 Secrets、未调用付费接口、未执行真实业务任务、未删除任何文件

> **版本基线说明**：审查开始时分支 HEAD 为 `9913737`（v2.1）。审查期间另一工作流并行提交了「修订六 / v2.2」（`702aeb9` … `4427b55`）。本报告已全部重新基于 `4427b55` 复核，早期在 v2.1 上发现的三项问题（恢复路径不可达、未来时间戳锁死租约、CONFIG 内部矛盾）**已由对方独立发现并在 v2.2 中修复**，本报告不将其重复计为新发现；下文 P0 问题是 v2.2 上**仍然存在**、且现有 24 项回归测试与 `V22_TEST_REPORT.md` 未覆盖的新缺陷。

## 0. 结论先行

**PR #6 目前不具备合并条件。** 代码与文档质量较 v2.1 明显提升（三套离线测试合计 85/85 通过、真实 API 409 有证据、缺陷清单如实标注），但仍有 **3 项阻断性缺陷** 和一批上线前必须闭环的待批准事项：

| 级别 | 编号 | 阻断项 |
|---|---|---|
| P0 | B1 | **v2.2 §4.1 门禁顺序使 `resume_in_progress` 不可达**：真实中断（§5 已写「进行中」）会命中门禁 4 `content_changed`，清掉 claim 后依赖「生产者重新入队」，而 `CONFIG.md` §2.3 与 `scan()` 明确禁止「进行中」入队 → 任务永久孤立（本次新发现） |
| P0 | B2 | **线上消费者仍是 v2**，分支是 v2.2；合并后 main 上的 CONFIG/v2.2 文档会与执行体长期不一致，且 v2 的残留 claim 死锁与时间戳结果名问题会被激活（`V22_TEST_REPORT.md` F3，需所有者授权切换） |
| P0 | B3 | **v2.2 的「中断恢复已通过」是自测口径偏松**：S1–S5 用的是已终态「待审核」任务，命中门禁 1 `recovered_after_execute`；24 项回归测试无一处覆盖「进行中 / content_changed / resume_in_progress」（全文检索为 0 命中） |
| P1 | B4 | `ai_team_poll.py`（C）与 `claim_lease_v22.py`（D）双实现未同步；新增 24 项测试未接入 CI（F1 / F2） |
| P1 | B5 | **Muse 中间审核仍未实现**：`MUSE_REVIEW_DESIGN.md` 是设计稿，无状态、无审核产物、无连接器、无升级、0 条 PR review（F4） |
| P2 | B6 | `CLOSURE_TEST_REPORT.md` 引用的 `.prompt-v2/closure_gen.py` / `failure_concurrency_harness.py` 不在仓库；24 载荷与 4/4 并发证据不可由 CI 复现 |
| P2 | B7 | 两份旧结果文件缺 `task=` / `blob_sha=` 标记且非确定性命名；`processed.json` 去重语义在生产者与消费者之间不一致；测试产物隔离仅方案未实施（F5） |

合并前最小闭环：**B1 修复 + 补真实中断回归用例 → B3 重跑真实链路 → B2 取得书面切换安排 → B4 同步双实现并接入 CI**。B5 建议拆独立 PR，但 PR #6 必须显式声明范围，不能继续用「闭环」表述。

---

## 1. v2 / v2.1 / v2.2 差异，以及消费者实际版本

### 1.1 版本链

| 版本 | 位置 | 状态 |
|---|---|---|
| v1 | 历史 | 无 `claims`、直接改写 `queue.items`，已废弃 |
| **v2** | **自动化 `fe517472-…` 的 prompt 正文** | **实际部署、ACTIVE** |
| v2.1 | 分支历史 `6285823` → `4a59f20` | 已废弃（残留 claim 一律跳过、候选只遍历 `Q_ITEMS`、未来时间戳判活租约） |
| **v2.2** | 分支 `automation/AUTOMATION_PROMPT.md`（`03c450f`） | **仅文档，未部署** |

v2 → v2.1 的 12 项差异（逐字 diff `6285823…4a59f20`，205 行）：新增 `CLAIM_TTL_SECONDS=7200`、I11/I12、§2 空队列检查、§3 `classify_claim` 五分类与「进行中」、§3 仅 `status=executed` 去重、§4 续租/接管、§4.1 五道幂等门禁、§6 确定性结果名 + `task=`/`blob_sha=` 标记、§8 失败持久化、§9 补偿清理措辞、§11 摘要 `I1..I12`。

v2.1 → v2.2 的关键修订（`AUTOMATION_CONSISTENCY.md` 第 5 节）：新增 `CLOCK_SKEW_TOLERANCE_SECONDS=300`、I13 恢复不变式、§2.1 `CANDIDATES = Q_ITEMS ∪ recovery_candidates(Q_CLAIMS)`、§3.7 对 `residual_claim` 豁免 sha 检查、§3.6 不在筛选阶段跳过已执行项、新增 `scripts/claim_lease_v22.py` + 24 项回归、修正 CONFIG 四处矛盾。

### 1.2 消费者实际使用版本：**v2**（两次只读核对一致）

现有自动化 `fe517472-e9de-4251-88a1-44a29359143f`：

- 名称 `AI 团队方案 A｜每小时消费任务队列`，`ACTIVE`，`FREQ=HOURLY;INTERVAL=1`
- prompt 自称「本指令为 **v2**」，摘要模板 `方案 A 消费者 v2`，自检 `I1..I10`
- 无 TTL、无时钟容差、无 §2.1 / §4.1 / `recovery_candidates`
- §3 第 1 项「`Q_CLAIMS` 中存在相同 `(path, blob_sha)` → `skip: already_claimed`」
- §6 结果名 `results/<stem>-<UTC yyyymmddThhmmssZ>.md`（重跑会产生第二份结果）
- 硬编码 `TARGET_BRANCH = main`，并明确禁止自行改读测试分支、禁止创建/修改任何自动化

**本次未对该自动化做任何写入**（仅只读查看）。`CONFIG.md` §4.1、`AUTOMATION_CONSISTENCY.md`、`V22_TEST_REPORT.md` 中「当前执行 v2、v2.2 未部署」的表述属实。

**合并风险（B2）**：合并后 `CONFIG.md` §4.2 会出现在 main 并描述 v2.2 的恢复候选协议，而执行体仍是 v2 自包含 prompt，且其指令写着「协议说明见 `automation/CONFIG.md` 4.1；本指令正文自包含」——两者冲突时无仲裁。合并瞬间队列 v26 为空会走跳过分支，不会立刻写坏数据；但一旦有新任务入队，v2 的死锁与重复结果问题就会被激活。

---

## 2. claim / CAS / 重复执行防护 / 失败恢复 审查

### 2.1 已正确实现（保留）

- `claim_task()` 纯函数、输入不变、要求任务在 `items` 且 sha 匹配、`version` 恰好 +1；`complete_task()` 只允许本人清自己的 claim；`set_status()` 只改状态行 + blob sha CAS。
- `preserve_claims()` 生产者合并而非覆盖；`stabilize_detected_at()` 消除每 10 分钟空提交。
- v2.2 `recovery_candidates()` 修复了「生产者把 claimed 任务移出 items 后恢复不可达」（I13），并按 `(path, blob_sha)` 去重、绝不返回他人活租约；`claim_is_stale()` 对缺失/畸形/超容差未来时间戳返回 stale。
- `already_executed()` / `find_prior_result()` 两道幂等门禁 + 确定性结果名。
- `persist_failure.py` 从远端 tip 重算 `errors.md`/`health.json`，只暂存这两个文件，push 被拒带 CAS 重试 5 次，保留已有 `paused_at`；workflow 成功步骤只暂存 `queue.json` + `health.json`。本次用本地 bare origin 独立回放，2 并发 → count=2，3 并发 → count=3 / `paused=true` / `paused_at`，5 个 state 文件均保留。
- PR head 的 CI：`verify = success`，`queue = skipped`（非 schedule 事件，符合设计）。

### 2.2 剩余缺陷

**D1（P0，本次新发现）`resume_in_progress` 在真实中断下不可达**

v2.2 §2.1 确实把残留 claim 变成候选，§3.7 也豁免了 sha 漂移。但 §4.1 的门禁**顺序**没有变：

```
#4 候选来自 residual_claim 且 T_SHA != item.blob_sha 且状态不是终态
   → content_changed：清 claim，结束；「生产者下一轮用新 sha 重新入队」
#5 任务文件状态为「进行中」→ resume_in_progress（前提是前 4 项都未命中）
```

真实中断发生在消费者 §5 把状态写成「进行中」之后：任务文件 blob sha 必然已不同于 claim 的 `blob_sha`，状态非终态 → **#4 一定先命中**，`resume_in_progress` 永远到不了。更严重的是 #4 的收尾承诺与实现相矛盾：`CONFIG.md` §2.3 明确「`进行中` … **它永远不是生产者的入队条件**」，`scripts/ai_team_poll.py` 的 `STATUS_ALLOWED = ("待办","待执行")` 也未改（`cc9e5d2`，与 v2.1 时同一 blob）。清掉 claim 后，任务停在「进行中」，`items=[]`、`claims=[]`，生产者每轮 `status_not_pending` 跳过 → **无人工介入则永久孤立**。

离线复现：`scripts/pr6_offline_audit_test.py::test_GAP_v22_in_progress_resume_is_unreachable_and_task_is_orphaned` —— 先 `set_status("进行中")` 制造真实中断态，再走 `v22_candidates()`（返回 1 条 `residual_claim` 候选，证明 I13 生效），按 §4.1 顺序求值得到 `content_changed` 而非 `resume_in_progress`，随后 `scan()` 返回 `status_not_pending`、队列 items 仍为空。

**修复建议（二选一，均在离线模型中验证可行）**：
1. 把门禁 #5（`status == 进行中`）提到 #4 之前；或对 `进行中` 明确豁免 `content_changed`，让任务直接续跑 §6。
2. 若坚持「内容已变则放弃」，则必须让生产者能带恢复标记重新入队「进行中」任务（带租约与最大恢复轮次），并同步修改 `CONFIG.md` §2.3 与 `scan()`；否则删除 #4 中「生产者下一轮用新 sha 重新入队」这句不成立的说明。

同时补一条真实中断回归用例：任务状态 `进行中` + sha 已变 + 残留过期 claim + 生产者已跑一轮 → 断言最终只产生 1 个结果文件、任务到「待审核」、claim 清空。

**D2（P0）自测口径覆盖不到 D1**

`V22_TEST_REPORT.md` S1–S5 的演练对象是已终态「待审核」的 `tasks/zz-selftest-claim-recovery.md`（台账已有 executed、结果文件已存在），命中门禁 1 `recovered_after_execute`，只做续租 + 留痕 + 清 claim，**未执行任务正文**。这验证了收尾路径，不是崩溃恢复路径。`scripts/ai_team_recovery_test.py` 的 24 个用例中，`进行中` / `content_changed` / `resume_in_progress` 出现次数为 0。因此「任务中断恢复：通过（v2.2 语义）」应限定为「空 items + 残留 claim 的候选可达性通过」，不宜写成完整闭环通过。

**D3（P1）双实现与 CI 缺口（V22 F1/F2）**

`scripts/ai_team_poll.py` 仍是 v2.1 参考实现（blob `cc9e5d2` 未变）：`claim_is_stale()` 仍把未来时间戳判为活租约，且无 `recovery_candidates()`；修复只在 `claim_lease_v22.py`。`run()` 不调用这些函数，所以当前生产者行为不受影响，但仓库同时存在两套语义不同的 claim 协议实现。另 `verify` 作业只跑 `ai_team_poll_test.py`，新增 24 项与本次 16 项均不在 CI 中。挂入 CI 需改 `.github/workflows/`，属硬边界，本次未修改，须所有者批准。

**D4（P2）证据与数据一致性**

- `CLOSURE_TEST_REPORT.md` 引用的 `.prompt-v2/closure_gen.py`、`.prompt-v2/failure_concurrency_harness.py`、`.prompt-v2/closure/` 均不在仓库，24 载荷与 4/4 并发场景无法由 CI 复现（本次新增的本地 git 回放可作为替代实现）。
- `results/zz-selftest-e2e-20261130T061200Z.md`、`results/zz-selftest-prompt-v2-20261130T081300Z.md` 缺 `task=` / `blob_sha=` 标记且非确定性命名，`find_prior_result()` 定位不到，目前只靠台账兜底。
- 生产者 `scan()` 把 `processed.json` **所有**条目（含 `status=failed`、含无 `status` 的旧条目）都当已处理；消费者只认 `status=executed`（`already_executed()` 把缺失 `status` 默认为 executed）。当前 `processed.json` 首条 `tasks/zz-selftest-e2e.md` 就没有 `status` 字段。建议所有条目补显式 `status`，两侧共用同一判定函数。
- PR 描述正文中的「11 文件 / 30 测试 / workflow 全程未改 / 自动化跑 v1」已过时，但修订六已在开头加注「历史原文，不追溯改写」并在末尾补了修订六小节，**该问题已通过显式标注缓解**，无需追溯改写历史正文。
- PR 的 `get_reviews` / `get_review_comments` 均为空（0 条正式 review、0 条 review thread）；`V22_TEST_REPORT.md` 也注明仓库内未找到 GPT 书面审核留痕。上线审核仍缺正式书面意见。

---

## 3. Muse 中间审核：仍未实现，附接入方案与所需授权

### 3.1 核查结论

分支已新增 `automation/MUSE_REVIEW_DESIGN.md`（设计稿），完成了接入能力核查，结论与本次独立复核一致：**Muse 自动审核没有实现**。

- 代码中只有 `EXCLUDED_OWNERS = ("Grok","DeepSeek","Muse")`，语义是「Muse 的任务永不入队」，不是「Muse 来审核」。
- 状态机仍只到 `待审核` →（人工验收）→ `已完成`，无 `审核中 / 审核通过 / 退回修改 / 升级`。
- `queue.json` / `processed.json` 无 `reviewer` / `review_status` / `round` / `verdict`；无 `reviews/` 目录、无审核结果文件、无调度 Muse 的连接器或自动化。
- PR #6 仍是 0 条正式 review、0 条 review thread（再次核对）。
- 角色定义本身冲突：`AI_TEAM_BUSINESS_PLAN_V1.md` 与 `tasks/README.md` 定义 Muse 为「质检 / 交叉审核、退回修改、最多两轮后升级总经理」，`AI_TEAM_ORG_V1.md` 却定义为「专项创意/可视化，产品身份与能力待确认」。Issue #3 明确「Muse 的 GitHub 写入、审核工具能力需分别测试」「不视为已部署」。
- `MUSE_REVIEW_DESIGN.md` 已核查平台侧：无 Muse 连接器，检索到的 4 个候选均为媒体/创作类且部分需年费 API Key，不具备任务审核能力；GPT 侧也无主动接收通道。

**判定**：如果 Muse 中间审核是合并验收条件，构成阻断项 B5；若属后续阶段，PR #6 必须显式声明「Muse 审核不在本 PR 范围」，并把 `CLOSURE_TEST_REPORT.md` 的「跑通完整自动化闭环」降级为「执行链路闭环（不含质量审核）」。

### 3.2 建议接入方案（在现有设计稿基础上补齐工程契约）

**阶段 A：仓库内状态机与离线契约（不需要外部调用，可先在测试分支做）**

1. 状态机扩展：`待办/待执行 → 进行中 → 待审核 → 审核中 → (退回修改 ≤2 轮 | 审核通过) → 待人工验收 → 已完成`。Muse 只产出 `verdict`，**绝不写「已完成」**、不得批准高风险外部操作（对齐 Issue #3）。
2. 新增 `automation/state/review.json`（独立于 `queue.json`，避免触碰 I1）：`version` / `task` / `blob_sha` / `reviewer` / `round` / `verdict` / `review_ref` / `updated_at`；写入沿用「读到 blob sha + version+1、409 同轮不重试」协议。
3. 新增 `reviews/<stem>-<sha12>-muse-r<N>.md`，只新增不覆盖，正文含 `task=`、`blob_sha=`、`reviewer=`、`verdict=`、`round=`、逐条意见、证据链接、身份与时间戳。命名确定性，天然幂等。
4. 生产者排除 `待审核 / 审核中 / 退回修改 / 待人工验收`；`退回修改` 由人改回 `待办` 后重新入队，sha 变化自然生成新队列项。
5. 升级：第 2 轮仍 reject → 置 `待人工介入`，`errors.md` 追加 `review_escalated`（不计熔断），不得自动判通过。
6. **离线测试（现有设计稿未列）**：状态机迁移表、CAS 冲突、轮次上限、同一 `(task, sha, round)` 幂等、Muse 不可写终态、Muse 不可改 `items/blocked/policy`、审核记录与 `find_prior_result()` 不互相误命中。全部纯离线，先跑通再谈真实调用。

**阶段 B：真实调用（必须先授权，本次一律未做）**：由现有每小时自动化或经授权的新调度器在发现 `待审核` 时调用经确认的 Muse 通道，回写 `review.json` 与 `reviews/`；若 Muse 无法自动调用，退化为「人工把审核意见贴到 PR/Issue，消费者只读取结论」的半自动模式（这也是 `MUSE_REVIEW_DESIGN.md` 阶段 0/1 的口径，注意 PR/Issue 评论只是**留痕**，不是主动通知 GPT）。

### 3.3 需要的授权（请仓库所有者逐项确认）

1. **产品身份与通道**：明确「Muse」具体是哪个产品/账号、通过什么调用（官方 API / WorkBuddy 专家或连接器 / 人工代跑），先解决三份文档之间的岗位定义冲突。
2. **外部调用与费用**：是否允许新增连接器或外部服务调用；若走付费 API 需单独预算与付费授权（本次明确禁止，未调用）。候选连接器中有需年费 API Key 的产品。
3. **自动化变更**：是否允许修改现有自动化 `fe517472-…` 的 prompt（切换 v2.2 + 审核阶段），或新建驱动审核的定时任务。本次禁止启用新自动化，未做任何自动化写入。
4. **写权限范围扩展**：当前白名单只允许 `tasks/*.md` 状态字段、`results/*.md` 新增、`automation/state/{queue,processed,health}.json`、`errors.md`。新增 `review.json` / `reviews/` / `审核人` 字段需明确批准，并确认用现有 GitHub 身份还是独立审计身份。
5. **审核规则正式批准**：最多两轮退回、之后升级总经理、Muse 不得自行批准高风险操作、`已完成` 只能由人写入。
6. **数据外发**：确认任务/结果内容可发送给外部模型审核（业务方案要求密钥不入库、外部发送需审批）；若要主动推送给 GPT，需单独授权 webhook / 外部发送。
7. **CI 与范围决策**：把 `reviews/` 挂进 CI 需改 workflow（硬边界）；建议 Muse 审核拆独立 PR，不并入调度基础链路。

---

## 4. 本次离线测试结果

全部在测试分支本地克隆执行，**无网络业务调用、无真实任务执行、无付费接口、无自动化变更、无 main 写入**。

| 项目 | 命令 / 位置 | 结果 |
|---|---|---|
| 分支原有套件 | `python scripts/ai_team_poll_test.py` | **45/45 通过**（0.767s） |
| 修订六新增套件 | `python scripts/ai_team_recovery_test.py` | **24/24 通过** |
| **本次新增审计套件** | `python scripts/pr6_offline_audit_test.py` | **16/16 通过**（约 9.2s） |
| 合计 | 三套 | **85/85 通过** |
| 真实任务文件 dry-run | `python scripts/ai_team_poll.py --root . --dry-run` | `items=[] blocked=[] claims=[]`，`payload_unchanged=True`，零写入 |
| 失败持久化并发回放 | 本地 `git init --bare` + 并发 clone，跑 `persist_failure.py` 原文 | 2 并发 → errors 2 行 / count=2 / `paused=false`；3 并发 → errors 3 行 / count=3 / `paused=true` / `paused_at` 存在；5 个 state 文件均保留，无删除 |
| CI 现状（只读） | PR head 的 check run | `verify=success`、`queue=skipped`；`queue` 作业从未在 schedule 下运行 |

本次新增的 16 项覆盖：

- 8 项静态 / 差分契约：v2.2 指令完整性、CONFIG 部署状态与待办项、workflow 权限与失败步骤与无 Secrets、**新测试套件未入 CI**、**C/D 双实现对未来时间戳判定不一致**、**v2.2 指令与 CONFIG 对「进行中重新入队」表述冲突**、`.prompt-v2/` 证据脚本缺失、旧结果文件缺标记。
- 6 项 v2.2 消费者模型：空 items + 残留 claim 可恢复（正向）、生产者 tick 后候选仍存在（正向）、他人活租约不进入候选、**D1 真实中断不可达复现**、门禁换序修复方案的模型验证、幂等门禁与去重语义漂移。
- 2 项本地 git 真实并发回放。

其中 6 项以 `test_GAP_*` 命名，是**特征化测试**：断言当前存在的缺陷行为以保持 CI 绿色，同时把缺陷写进测试名与注释；修复后应反转断言并改名，不得长期保留。

**测试结论**：离线层面无回归，失败持久化 CAS 语义经独立回放成立；但离线测试无法证明自动化执行体行为，也无法替代对 D1 这类协议层设计缺陷的修复。

---

## 5. 合并条件清单

| # | 条件 | 现状 |
|---|---|---|
| 1 | 修复 D1（门禁顺序 / 重新入队语义），补真实中断回归用例并重跑 | ❌ 本次新发现 |
| 2 | 用「状态已改进行中 + 生产者已跑一轮 + claim 过期」的真中断跑端到端，确认只产生 1 个结果文件 | ❌ 现有 S1–S5 为已终态任务 |
| 3 | 取得切换自动化 `fe517472-…` → v2.2 的书面授权与切换窗口安排（或约定切换前不投放真实任务） | ❌ 需所有者授权，本次未做 |
| 4 | 把 `claim_lease_v22.py` 同步回 `ai_team_poll.py`，消除 C/D 双实现 | ❌ V22 F1 |
| 5 | 把 `ai_team_recovery_test.py` 与本次审计套件接入 `verify`（需批准改 workflow） | ❌ V22 F2 |
| 6 | 提交 `.prompt-v2/` 载荷生成器 / 并发 harness 或采用本次本地 git 回放，并纳入 CI | ❌ |
| 7 | 统一 `processed.json` 去重语义、补齐旧结果标记、实施测试产物隔离 | ❌ 隔离仅方案（V22 F5） |
| 8 | 明确 Muse 审核范围归属与授权（推荐拆独立 PR）；补充正式书面审核意见 | ❌ 0 条 PR review |
| 9 | 合并后首轮真实 `schedule` Actions run、`queue` 作业、v2.2 自动化真实驱动、真实业务任务链路 | ❌ 均未在合并前验证，列为上线观察项 |

**PR #6 判定：不具备合并条件。** 最小可合并集合为 1、2、3、4、5；6–8 建议同批或紧随处理；第 9 项是合并后的上线验证，不能作为合并前「已通过」的证据。

---

## 6. 本次改动的文件（仅测试分支）

| 文件 | 说明 |
|---|---|
| `scripts/pr6_offline_audit_test.py` | 新增 16 项离线审计测试：静态/差分契约、v2.2 消费者状态机模型与 GAP 复现、修复方案模型验证、本地 git 并发回放 |
| `automation/PR6_DEV_TEST_REPORT.md` | 本报告 |

生产脚本 `scripts/ai_team_poll.py`、`scripts/claim_lease_v22.py`、`scripts/persist_failure.py`、`.github/workflows/ai-team-poll.yml`、状态文件、`main` 分支、PR 状态、自动化配置与 Secrets **均未修改**。`scripts/__pycache__/` 等运行产物未提交。
