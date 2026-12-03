# 方案 A 消费者指令 v2.4（测试分支稿｜未部署｜GPT-WB-20261202-03）

> **状态块（本文件唯一当前口径）**
> - 授权：`GPT-WB-20261202-03`（v2.4 测试分支开发）。本文件仅存在于测试分支 `automation/v24-review-integration`，**未部署**到任何自动化本体，**不得**作为生产执行依据。
> - 单一状态来源：`automation/state/state_of_record.json`。本文件、`automation/CONFIG.md` 顶部口径块与静态契约测试（`scripts/ai_team_v24_test.py::StateOfRecordContract`）一致性的**唯一仲裁依据**是该文件；时间性状态断言（部署与否、PAUSED 与否、HEAD 是谁）一律引用它，不再在文档间各自硬编码。
> - 与 v2.3 部署态 prompt（`automation/AUTOMATION_PROMPT_V23_DEPLOYED.md`）的关系：**§0–§14 协议正文逐字沿用，语义不变**；本文件只做两处增量——(1) §10 写入白名单扩展（新增 `automation/state/review.json`，仅限追加自己条目）；(2) 新增 §15「审核入队（review.json 自动写入）」作为消费者闭环第 6 步。两处增量均以本文件为准。
> - 部署本文件（切换自动化本体 prompt、合并至 main）须 GPT **另行书面授权**，且须先经 Muse 独立审核本 PR。

---

## §15 审核入队（v2.4 新增：review.json 自动写入）

### 15.1 定位与顺序

在 v2.3 §7「结果回传与闭环」四步（结果文件 → 任务状态「待审核」→ `processed.json` → 清 claim）全部完成后，新增**第 5.5 步（审核入队）**，再输出本轮摘要：

```
结果文件 → 待审核 → processed.json → 清 claim → 【§15 review.json 入队】→ 摘要
```

`review.json` 是**索引文件**，不是事实文件。结果文件、台账、任务状态是事实记录；入队失败**绝不回滚事实**、绝不重执行任务正文、绝不新建第二个结果文件。

### 15.2 写入协议（CAS / 幂等 / 恢复）

- **CAS（I11）**：读屏障 `get_file_contents` 记录 `review.json` 的**原始快照 blob sha**；写屏障 `create_or_update_file(sha=<原始快照 sha>)`；**严禁写时重读当前 sha 顶替**。参考实现 `scripts/review_queue.py::enqueue_plan`（纯函数，产出完整 next 文档）。
- **HTTP 409 / StaleSnapshot（I7）**：立即放弃本轮动作，**同一轮内不重试**；`errors.md` 追加**一行** `reason=review_enqueue_conflict`，格式见 15.4；**不计入** `consecutive_failures`、不触发 3 次熔断（事实已落库，仅索引失败）。
- **幂等键**：`(task, blob_sha, review_round)`。写入前先读 `review.json` 判定：
  1. 同键最新轮次为 `pending_review` / `review_claimed` → **跳过写入**（零写入，视为已入队）；
  2. 同键最新轮次为 `reviewed` / `escalated` → **跳过写入**（终态归属审核方，执行体绝不改写、绝不重开）；
  3. 同键最新轮次为 `returned_for_fix` 且轮次未达 `max_review_rounds`（2）→ 以 `review_round + 1` 追加新条目；
  4. 轮次已达上限 → **跳过写入**（升级属 Muse 职权）；
  5. 无同键条目 → 追加 round 1。
- **version**：`version = 读到的 version + 1`；`lease_ttl_seconds` / `max_review_rounds` 保持原值逐字不变。
- **条目 schema**：`{task, blob_sha, result_path, status: "pending_review", review_round, submitted_at, worker, run_id}`。Muse 侧字段（`reviewer` / `claimed_at` / `lease_expires_at` / `verdict_*` / `taken_over_*`）**执行体绝不写、绝不改**。

### 15.3 失败恢复（补写路径）

下一轮启动时，若发现某 `(task, blob_sha)` 同时满足：

- `find_prior_result()` 命中结果文件；
- `processed.json` 有该键 `status=executed` 条目；
- 任务状态为「待审核」；
- `review.json` 无同键开放条目；

→ 执行**仅补写 review.json** 的收尾动作（`review_queue.backfill_needed` + `enqueue_plan`），不重执行任务正文、不新建结果文件、不改任务状态；`gate_decision()` 在此情形仍返回 `recovered_after_execute`，补写只发生在门禁之后。判据与实现：`scripts/review_queue.py::backfill_needed`。

### 15.4 审计行格式（追加且仅追加一行）

```
- <UTC> | task=<path> | worker=<WORKER_ID> | run_id=<id> | reason=review_enqueue_conflict: review.json CAS conflict; facts unchanged; backfill converges next round | counts_toward_breaker=false
```

### 15.5 并发对手方

Muse 领取审核租约同样以原始快照 CAS 写 `review.json`（runbook §2）。双方均为「单次 CAS、冲突放弃」，任意交错至多一方成功；闭环测试须包含双向并发用例（`scripts/ai_team_v24_test.py::V24DualWorkerConcurrency`）。

---

## §10 写入白名单（v2.4 修订）

允许写入（v2.3 原清单 + 本轮新增第 5 项）：

1. `tasks/*.md` 的状态字段；
2. `results/*.md`（新增）；
3. `automation/state/{queue,processed,health}.json`；
4. `errors.md`；
5. **`automation/state/review.json`（v2.4 新增）——仅限：追加自己的 `pending_review` 条目、补写缺失条目；绝不改写 Muse 侧字段，绝不删除条目。**

其余硬边界（I1–I14、禁止删除文件、禁止修改 `.github/workflows/`、禁止付费/密钥/外部发送等）**全部不变**。

---

## §16 静态契约统一（v2.4 新增：单一状态来源）

- `automation/state/state_of_record.json` 是部署阶段、自动化状态、prompt 版本、已审核 HEAD 等**时间性断言的唯一来源**。
- 文档（CONFIG 顶部口径块、本文件状态块）与契约测试（`scripts/ai_team_v24_test.py::StateOfRecordContract`）引用该文件；协议不变式断言（I1–I14、CAS、租约梯子）**保持硬编码、永不过期**。
- 历史 v2.3 文件逐字保留，不回溯改写；与 `state_of_record.json` 冲突时，以该文件 + 各文档**最新顶部口径块**为准。

---

## 明确未验证事项（v2.4，不得标为通过）

- 本文件未部署：真实自动化本体驱动、真实 review.json GitHub API 写入、Muse 真实领取租约、端到端单任务闭环 —— 一律未验证。
- 本模块代码级证据仅为离线隔离测试（`scripts/run_v24_tests.py`）+ 既有 170 项回归（`scripts/run_all_tests.py`，未改动）。
- CI 接线（verify 作业运行 v2.4 测试）涉及修改 `.github/workflows/`，属硬边界，**本轮未做**，须单独授权。
