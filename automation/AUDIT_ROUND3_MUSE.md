# PR #6 第三轮独立验收审核报告（只读审核，仅新增本文件）

- 审核员：北北（Muse），独立审核，不直接采信执行方结论
- 对象：850089545-cmyk/AIteam20261129，PR #6，分支 `automation/plan-a-poll`
- 审核基线：**b525d3c0**（完整 SHA `b525d3c0dd2c1d5157f5644f55af5d735ded5324`，2026-12-01T12:18:03Z）
- 审核时间：2026-12-01 20:38–约 21:10 CST
- 审核依据：GPT 总负责人第三轮指令；`automation/ACCEPTANCE_CONDITIONS_C1_C5.md`（正式 C1–C5 原文，提交 f85f3be 归档）；`AUDIT_ROUND1_MUSE.md`；`AUDIT_ROUND2_MUSE.md`；`ROUND3_ACCEPTANCE_REPORT_C1_C4.md`；`C5_CI_VERIFICATION_REPORT.md`；`ROUND3_EVIDENCE_MAP.md`；`AUTOMATION_PROMPT_V23.md`；`AUTOMATION_PROMPT_V23_FULL.md`；`CONFIG_V23_DRAFT.md`；CI workflow、生产实现、测试代码及验证日志（全部直接从 GitHub 读取，见 §1）
- 纪律：未改生产代码、未改 `main`（HEAD 仍 `f119c49`）、未合并 PR、未恢复自动化、未执行真实业务任务；本轮在仓库内只新增本文件 `automation/AUDIT_ROUND3_MUSE.md`，写完即停止写入，等待 GPT 最终裁决。**未经 GPT 最终批准，不得上线。**

## 结论：有条件通过

**C1、C2、C5 已满足；C3 满足但参数须调整（§4）；C4 为阶段性交付、C4② 未最终通过；C6 仍未关闭。**

放行条件（全部满足前不得合并、不得切换 v2.3、不得重新启用自动化）：
1. **GPT 裁决 C4②**：授权把生产 `automation/CONFIG.md` 同步到 v2.3，或书面接受「`CONFIG_V23_DRAFT.md` 草案 + 生产 CONFIG 不切换」为满足 C4。
2. **C6 书面决定**：2 份旧结果文件缺 `task=`/`blob_sha=` 标记，接受“只靠台账兜底”并记录在案，或批准补标记。
3. **C3 参数调整**：`MAX_TASK_RUNTIME_SECONDS` 由 18000 改为 **14400**（依据 §4；只改一处常量 + 两处断言 + 三处文档），改完重跑全套与 CI；或 GPT 书面接受 18000 并记录 §4 所述重叠窗口。
4. **受控试运行计划获批后方可试运行**（§7）：合并 → 一轮有人盯守的 schedule 运行（只跑测试任务）→ 观察 → 再投放真实任务。

本报告不宣告 C1–C5 全部验收通过，不请求合并。

## 1. 审核基线与实际读取证据

### 1.1 基线核实
- 审核开始与结束时各查一次：分支 HEAD 均为 `b525d3c0dd2c1d5157f5644f55af5d735ded5324`，无新增提交、无并行写入；PR #6 `open` / `merged=false` / base `main f119c49`；`main` HEAD 仍 `f119c49e7a36ab9dbfa41d2d98373e05701b945c`。
- 基线后新增提交：`b3cd8fbd`（代码/测试补正）、`3035841f`（文档补正）、`ac965ea5`（补正批次压力日志）、`ffa33211`（SHA 回填）、`bdff0429`（CI 接线）、`8e1a9cc9`（契约更新，C5 验证对象 HEAD）、`b525d3c0`（C5 报告与证据落库，即本轮基线）。

### 1.2 直接读取的证据（全部来自 GitHub，非执行方转述）
| 文件 | 字节 | 核实方式 |
|---|---|---|
| `automation/AUDIT_ROUND1_MUSE.md` | 10031 | 与我本地原件逐字节 diff，一致 |
| `automation/AUDIT_ROUND2_MUSE.md` | 18593 | 同上，一致 |
| `automation/ACCEPTANCE_CONDITIONS_C1_C5.md` | 7022 | 正式 C1–C5 原文，作为本轮唯一验收标尺 |
| `automation/ROUND3_ACCEPTANCE_REPORT_C1_C4.md` | 14369 | 通读；其中 C5 表述为授权前历史快照（C5 报告 §7 已声明不回溯改写） |
| `automation/C5_CI_VERIFICATION_REPORT.md` | 13918 | 通读；§4.4 能力边界如实 |
| `automation/ROUND3_EVIDENCE_MAP.md` | 12085 | 通读；含事实更正段，但 C5 行仍为授权前快照（见 §3 C5 注） |
| `automation/AUTOMATION_PROMPT_V23.md` | 18407 | §3.1 / §4 逐项核对代码 |
| `automation/AUTOMATION_PROMPT_V23_FULL.md` | 23953 | 全文核对；见 §3 C4 注（两处 I14 遗漏） |
| `automation/CONFIG_V23_DRAFT.md` | 13302 | 与 V23 / FULL / 代码逐项核对 |
| `automation/CONFIG.md`（生产） | 12891 | 含“当前执行 v2，v2.2 未部署”，未被切换（测试亦断言） |
| `.github/workflows/ai-team-poll.yml` | 3245 | 与接线前 73ccb1f 版逐行 diff（§3 C5） |
| `scripts/ai_team_poll.py` | 51502 | 租约/心跳/收尾/重叠函数逐行核对 |
| `scripts/cas_harness.py` | 7557 | 全文核对 |
| `scripts/run_all_tests.py` | 2600 | 6 模块动态计数，无硬编码 |
| 6 个测试模块 + `persist_failure.py` | — | 全套独立复跑（§1.3） |
| `automation/state/{baseline,processed,queue,health}.json`、`errors.md` | — | 基线 sha 逐项验算（§1.4） |
| `automation/state/round3-acceptance-logs/round3_stress.json` | 22412 | 摘要数字与验收报告逐项一致 |
| `automation/state/c5-logs/c5_*_evidence.json` | — | 8e1a9cc9 两次运行证据，内部一致 |

### 1.3 独立复跑（本地 Python 3.12.3，完整复现的仓库布局）
| 验证项 | 命令 | 结果 |
|---|---|---|
| 全套 | `python scripts/run_all_tests.py` | **153/153，退出码 0**，约 5 秒；模块 45+24+16+18+33+17 |
| C1① 单测 10 次 | `python -m unittest pr6_offline_audit_test.IsolatedConcurrency.test_single_winner_for_simultaneous_claims` | **10/10 OK** |
| C1② 模块 5 次 | `python -m unittest pr6_offline_audit_test` | **5/5 OK** |
| C1③ 全套 3 次 | `run_all_tests.py` ×3 | **3/3，153 项，退出码 0** |
| 压力验证 100/10 | `python scripts/run_stress_validation.py --concurrency-runs 100 --regression-runs 10` | **concurrency 100/0 failed（21 项/轮，2100 次执行），regression 10/0 failed（153 项/轮，1530 次执行），zero_failures=True，退出码 0**，约 61 秒 |

说明：我跑的是 Python 3.12.3；Python 3.11 由 CI 覆盖（§3 C5），本地与 CI 两侧均通过。

### 1.4 状态文件核实
- `baseline.json`：9 条，blob sha 与任务文件逐字节验算**全部一致**；6 个模拟任务全部 `never_queue: true`。
- `queue.json`：v26，items/blocked/claims 全部为空。
- `processed.json`：v7，5 条；其中 `zz-selftest-prompt-v2-fail.md` 为 `failed`（`boundary_blocked`），其余 executed；两条旧未来时间戳已是 04:11/04:22Z。
- `health.json`：`consecutive_failures: 0`，`paused: false`。
- `errors.md`：2 行历史记录（`boundary_blocked` 与 `recovered_after_execute`），无新增。

## 2. P1–P7 遗留问题核查

| 首轮问题 | 本轮核查 | 判定 |
|---|---|---|
| P1 双实现 | 租约/恢复/心跳/重叠/收尾全部在 `ai_team_poll.py`（第 54–89 行常量，第 708–1330 行实现）；`claim_lease_v22.py` 纯 re-export，含新增 4 个重叠/收尾名称的 `assertIs` 同一对象测试；全套通过 | **通过** |
| P2 已部署仍是 v2 | 自动化 `fe517472-…` 仍 PAUSED、prompt 仍 v2（执行方自述，GitHub 侧无法核实；无反证）；v2.3 FULL prompt 已写成但未部署；S1–S5 式手工驱动未被自动化本体真实驱动替代 | **未变，仍是上线阻断项（§6）** |
| P3 隔离 | 基线 sha 全对（§1.4）；`scan()` 隔离先于 owner/status；dry-run 6 个模拟任务全拦；`processed.json` 时间戳与 status 已修正。残留：2 份旧结果文件缺标记（即 C6） | **通过，残留转 C6** |
| P4 Muse 自动审核 | 仍未实现；`MUSE_REVIEW_ACCESS_PLAN.md` 已归档（独立项目设计稿）。本轮不以 Muse 审核已实现为合并前提（首轮第 6 条放行条件原意） | **未实现，转立项** |
| P5 失败持久化真实 runner | workflow `if: failure()` + `persist_failure.py` 仍在；但 `queue` 作业只在 schedule 事件跑、只在 `main` 上跑，`main` 上的 workflow 仍是旧版——**真实 runner 上从未执行过**。CI 的 verify 作业不跑 queue（两次最终运行均为 skipped）。本地 bare-git 回放通过（2/3 并发） | **仍未验证，试运行首轮观察项** |
| P6 心跳/WORKER_ID | 心跳 600s / 续期上限 12 / 绝对超时 18000s / 唯一 run_id（UUID4）/ 三层重叠防护均已实现并测试通过。残留：`heartbeat_claim(enforce_policy=False)` 旁路参数存在但全仓库无调用；心跳执行依赖 WorkBuddy 按 prompt 每 600s 调用（代码只提供判定函数，不强制调用）；参数数值不一致见 §4 | **基本通过，参数转 §4** |
| P7 sha 级去重 | 设计不变；台账谓词统一，失败条目亦阻止重触发；旧结果仍只靠台账（C6） | **通过** |

## 3. C1–C6 逐项审核结论

### C1 并发稳定性 — 满足
- 正式条件要求：修快照 sha 错误；单测连续 10 次 10/10、模块连续 5 次 5/5、全套连续 3 次通过。
- 核实：`scripts/cas_harness.py` 的 `SnapshotStore` 只接受 `read()` 返回的不可变 `Snapshot`，手搓 sha / 重读当前 sha / 跨 store 的 sha 一律抛 `ForgedSha`，过期抛 `StaleSnapshot` 且零写入；`two_phase_race` 以读/写双屏障强制所有线程读同一原始快照，使竞争确定而非调度依赖；负向对照 `cas_write_current_sha` + `test_negative_control_current_sha_protocol_is_defective` 证明旧协议会让两个消费者同时成功——harness 确实能抓住第二轮指出的缺陷。
- 我独立复跑：单测 10/10、模块 5/5、全套 3 次 153/153、压力 100/10 零失败（§1.3）。第二轮的抖动测试已修好，不再抖。
- 边界：真实 GitHub API 同毫秒双写、Actions runner 上的连续压力验证仍未验证（离线 harness 只能证明协议逻辑，不能证明真实 API 行为）。

### C2 异常恢复 — 满足
- 正式条件要求：V23 §3 写明 `recovered_after_failed` 的 claim / 状态 / 台账 / `errors.md` 四动作；≥1 项离线测试且反向对照成立；`gate_decision()` 与文字逐项对齐。
- 核实：V23 §3.1 逐项写明**六个**动作（结果确认、台账更新、任务状态、claim 清理、`errors.md` 审计行、重复执行防护），比正式条件要求的四个更细；`FULL §3.3` 与 `CONFIG_V23_DRAFT §6` 同步；代码 `recovered_failed_closeout_plan()` / `apply_recovered_failed_closeout()` 我逐行核对：结果只读确认（`create_result=False`）、台账已有 failed 不追加、已有成功条目绝不覆盖、状态保持失败终态（被改回待办时纠正）、只清 `(path, blob_sha, worker, run_id)` 完全匹配的自己那条 claim、`errors.md` 追加一行且 `counts_toward_breaker=False`、收尾后 `gate_decision() != execute`（且 `task_terminal` 固定「待审核」、`never_mark_completed=True`）。
- 测试：`ai_team_acceptance_test.py::OfficialC2Closeout`（5 项，含反向对照：去掉任一动作即变红）与 `ai_team_round3_test.py::RecoveredAfterFailedCloseout`（9 项）全套通过。
- 两处如实记录的边界：
  1. 收尾的**调用**是 prompt 驱动的（V23 §3.3 / FULL §3.3 指令 WorkBuddy 调用），`run()`（生产者）内没有自动触发收尾的代码路径——测试证明的是函数正确，不是“消费者一定会调用”。试运行首轮须抽查一次真实 `recovered_after_failed` 是否走了收尾。
  2. `errors.md` 的去重是按**整行**去重，而行内含时间戳——同一任务若被反复遭遇（如 claim 清理 409 后残留），每次收尾都会追加一行。按次“仅追加一行”成立，按任务不保证只一行。这是可接受的审计日志行为，不是缺陷，但“仅追加一行”的表述应理解为每次收尾，不是每个任务。

### C3 心跳与租约 — 满足，参数须调整（见 §4）
- 正式条件四项全部在 V23 §4 写死并有测试：① 心跳间隔 / 续租上限（600s / 12 次 / 18000s）；② 唯一 run_id（方案 b：`new_run_id()` 每次尝试 UUID4，`execution_identity()` 降级为稳定 `scope_id`，文档明确写出“它明确不是『每次执行唯一』”）；③ WORKER_ID 重叠防护（三层：第 0 步 `worker_overlap_decision()` 零写入退出 + 队列 blob sha CAS + 调度层单点 PAUSED）；④ 对应离线测试通过（重叠 4 项 + 文档契约 4 项 + 租约策略测试，全套通过）。
- 数值关系与调整建议见 §4。**参数调整不推翻 C3 的满足判定**——正式条件要求的是“写死并测试通过”，四项都做到了；数值不一致是我独立计算发现的新问题，列为放行条件 3。

### C4 文档与配置 — 阶段性交付，未最终通过
- ① 完整可切换 v2.3 prompt：**满足**。`AUTOMATION_PROMPT_V23_FULL.md` 自包含（I1–I14、第 0–7 步、摘要模板、收尾与心跳），长度 23953 字节，测试断言其含 I1/I10/I14、各步骤与“未部署”标记。
- ③ N6 两处引用错误：**满足**。V23 §6 称 CI 方案在整改报告“第 8 节”，§0 称“Issue #5 仅 1 条评论”，均已订正并附订正说明。
- ② 生产 CONFIG 同步 v2.3：**未满足，但属受约束未做**。生产 `automation/CONFIG.md` 逐字未改（仍“当前执行 v2，v2.2 未部署”），只交付 `CONFIG_V23_DRAFT.md` 草案。按 GPT 指令：GPT 已批准配置草案作为阶段性交付，但未授权切换生产 CONFIG，**不得据此判定 C4 最终通过**。本轮亦不判定 C4 最终通过；待 GPT 裁决（放行条件 1）。
- 一致性核查：V23 §3.1 / §4、FULL §3.3 / §6、CONFIG_DRAFT §4.2–4.4 / §6、代码常量（600/12/18000）四方口径一致；`CONFIG_DRAFT §11` 与 `ROUND3_EVIDENCE_MAP §2` 的 C5 行仍写“等待授权、未执行”，属 C5 授权前的历史快照——C5 报告 §7 已声明不回溯改写，状态以 C5 报告为准（见 C5 注）。
- 小瑕疵（不阻塞，建议顺手订正）：FULL §11 摘要模板与 §12 差异表仍写“I1..I13”，而 §1 已是 I1..I14；`gate_decision()` 文档字符串写“v2.3 §4.1”，实际门禁在 §3/§3.1。

### C5 CI 验证 — 满足
- 正式条件要求：批准并应用 CI 接线方案，PR head 在 GitHub Actions / Python 3.11 上拿到 `verify=success`。
- 接线最小性：我逐行 diff 接线前（73ccb1f）与接线后（bdff0429）的 workflow——改动确为 verify 作业内 4 行（删旧单模块命令 2 行，加 `python --version` 回显与 `run_all_tests.py` 2 个 step）；其余字节逐字不变：schedule cron、触发器、权限 `contents: read`、concurrency、queue 作业（`ref: main`、只加两个文件、`if: failure()`、`persist_failure.py`）、dry-run step 全在；且 `bdff0429` 与最终 `b525d3c0` 的 workflow 逐字节相同（契约更新提交未碰 workflow）。
- 最终 HEAD 两次运行（GPT 指令指定，我经实时浏览器独立核实）：
  | Run ID | 事件 | Head | 结论 | verify | queue |
  |---|---|---|---|---|---|
  | 46644764095 | push | b525d3c | **Success** | Success（5 秒） | skipped |
  | 46644775651 | pull_request（synchronize #6） | b525d3c | **Success** | Success（8 秒） | skipped |
  两次运行均为 `ai-team-poll.yml`，各 1 条 Node.js 20 弃用警告，不影响结论。8e1a9cc9 的两次运行（46644024593 / 46644031999，均为 success）仅由执行方归档的证据 JSON 佐证（内部一致：job ID、step 名、起止时间与 C5 报告逐项吻合），我未用独立渠道复核——但它们已被最终 HEAD 的两次运行取代，C5 的判定以最终 HEAD 为准。
- 首次失败与四项契约断言修改：合理性评价见 §5。
- Python 3.11：workflow 固定 `python-version: '3.11'`，新增 `python --version` 回显 step；两次最终运行的 verify 均为 success；本地 3.12.3 全套 153/153 亦通过。六个模块、153 项（45+24+16+18+33+17）、安全边界（`contents: read`、无 `secrets.`、cron、dry-run）证据充分。
- **CI stdout 无法取得是否影响正式验收：不影响。** 理由：① 连接器 46 个工具中没有 Actions 日志读取工具，匿名 REST 取日志返回 403（执行方已如实记录，我亦复核该端点返回 403）；② `verify` step 的 `success` 结论本身就是 CI 对“`run_all_tests.py` 退出码为 0”的判定——非零退出会使 step 与 job 失败；③ 同一入口脚本、同一 HEAD（b525d3c0）由我本地独立复跑 4 次以上均为 153/153、退出码 0，且 `run_all_tests.py` 用 `countTestCases()` 动态计数、无硬编码总数；④ 两次最终运行的 head SHA、事件、job 结论均由我经实时浏览器独立核实，与执行方证据一致。残留缺口很窄：无法从 CI 自身输出中读到 `TOTAL: 153` 这一行。建议（非阻断）：后续 workflow 改动时把 TOTAL 行写入 step summary 或 annotation，或由管理员授权下载 Actions 日志作为上线档案。

### C6 两份旧结果文件 — 仍未关闭
- `results/zz-selftest-e2e-20261130T061200Z.md` 与 `results/zz-selftest-prompt-v2-20261130T081300Z.md` 仍缺 `task=`/`blob_sha=` 标记（我直接 grep 核实：0 行；另两份新结果各有 2 行）；测试 `test_PENDING_legacy_results_still_lack_markers` 通过即表示该状态仍在。补写涉及覆盖历史结果文件，需授权，本轮未动。**合并前须有所有者书面决定**（接受台账兜底并记录在案，或批准补标记）。按第二轮定义 C6 不阻塞合并，但必须先有决定——列为放行条件 2。

## 4. C3 参数最终建议

### 4.1 参数与独立计算（以代码为准，非转述）
| 参数 | 值 | 代码位置 |
|---|---|---|
| `CLAIM_TTL_SECONDS` | 7200 秒（2 小时） | `ai_team_poll.py:55` |
| `HEARTBEAT_INTERVAL_SECONDS` | 600 秒（10 分钟） | `:81` |
| `MAX_LEASE_RENEWALS` | 12 次 | `:85` |
| `MAX_TASK_RUNTIME_SECONDS` | 18000 秒（5 小时） | `:89` |

代码语义（我逐行核对 `lease_policy_decision()` / `heartbeat_claim()`）：判定顺序为 `not_owner` → `run_id_mismatch` → **`timeout_exit`（runtime 超限或续期耗尽）** → `stale` → `heartbeat_too_soon` → `renew`；超时优先于 stale。每次成功续租：`claimed_at` / `last_heartbeat_at` 更新为当前时间，`lease_expires_at = 心跳时间 + 7200`，`renew_count + 1`。

### 4.2 时间线（任务 t=0 领取，理想心跳节拍）
| 时刻 | 事件 |
|---|---|
| t=600, 1200, …, 7200 秒 | 第 1–12 次续租（每次 `renew_count` +1） |
| t=7200 秒 | 第 12 次续租完成，`renew_count=12`，`lease_expires_at=14400` |
| **t=7800 秒（2 小时 10 分）** | 第 13 次心跳：`renewal_budget_exhausted` → `timeout_exit`，合作良好的 worker 在此自行退出并写 `失败（lease_timeout_exit）` |
| t=14400 秒（4 小时） | 若 worker 在 7200 秒后未再心跳，租约到期变 stale，他人可接管 |
| t=18000 秒（5 小时） | 绝对上限——但只在“worker 尝试心跳”时才会被判定 |

### 4.3 结论：三个数不成梯子，18000 是按建议值算出来的
- **实际可持续运行时间（合作 worker）：约 7800 秒**，不是 18000 秒。12 次续租在 7200 秒耗尽，第 13 次心跳即超时退出。
- **续租耗尽时间：7200 秒**；**租约失效时间：14400 秒**（最后一次续租 + TTL）。
- **18000 秒只在建议值下才自洽**：第二轮建议值是间隔 1800 秒（TTL/4）、上限 6 次——6×1800=10800 秒续租窗口，最后一次续租在 10800 秒，租约失效恰为 10800+7200=**18000 秒**。18000 是按建议值算出来的上限，却被原样配给了 600/12 的实现值。
- **风险窗口 [14400, 18000+] 秒**：一个卡住不心跳的 worker，租约在 14400 秒过期后可被他人接管，而它自己的 18000 秒上限只有在“它尝试心跳”时才生效——卡住的 worker 不心跳，就不会自行退出。于是可能出现两个 worker 同时执行同一任务。后果有界：结果文件名只由 `(path, blob_sha)` 决定（第二份结果会被幂等跳过）、状态写入有 CAS、台账门禁会挡住已终态任务；最坏是重复执行与台账重复条目，不是重复结果或数据丢失。但窗口真实存在。

### 4.4 最终建议：保留 600/12，把上限改为 14400
- **保留 600 秒间隔与 12 次上限**：心跳更密、超时退出更早（7800 秒 vs 建议值的 12600 秒），整体更严格；且 600/12 已通过全部 153 项测试与 100/10 压力验证，改间隔要重测续租时序，得不偿失。
- **把 `MAX_TASK_RUNTIME_SECONDS` 由 18000 改为 14400**：14400 = 最后一次续租（7200 秒）+ TTL（7200 秒），即租约可能失效的最早时刻。改后梯子自洽：续租窗口 7200 < 租约失效 14400 = 绝对上限——worker 的自限退出永远不晚于他人可接管它的时刻，重叠窗口消失。
- 改动范围很小：一处常量 + `ai_team_acceptance_test.py` 两处断言（第 219、226 行断言 18000）+ V23 §4.1、FULL §6.6、CONFIG_DRAFT §4.2 三处文档数字。改完重跑全套与 CI。
- 替代方案（不推荐）：改用建议值 1800/6/18000——梯子也自洽，但心跳变粗、超时退出推迟到 12600 秒，且要重测续租时序，无收益。
- **若 GPT 不采纳**：书面接受 18000 并记录 §4.3 的重叠窗口，试运行期间人工盯守超过 2 小时的长任务。无论如何，**不得声称“任务最长可跑 5 小时”**——合作 worker 的实际上限是 2 小时 10 分。

## 5. C5 测试契约修改的合理性评价

首次接线后两个 run（46643106175 / 46643116281）的 verify 均为 failure；修复提交 `8e1a9cc9` 只改了 4 个测试断言，未改生产代码与 workflow。我把接线前（bdff0429）与接线后（b525d3c0）的三个测试文件逐行 diff，并逐项复核新旧断言：

| 测试 | 旧断言（授权前） | 新断言（授权后） | 评价 |
|---|---|---|---|
| `ai_team_acceptance_test.py`：`test_production_config_and_workflow_are_unchanged` → `test_production_config_unchanged_and_c5_wiring_bounded` | workflow 含单模块命令、不含 `run_all_tests.py` | workflow 含 `run_all_tests.py`、不含单模块命令；并**新增** `python-version: '3.11'`、`if: github.event_name != 'schedule'` 等全部安全边界断言 | 合理：只翻转了被 C5 授权明确推翻的两条，其余保留并加强 |
| `ai_team_round3_test.py`：`test_workflow_is_untouched` → `test_c5_wiring_is_limited_to_the_verify_step` | 同上，另加不含 `ai_team_round3_test.py` | 含 `run_all_tests.py`、不含单模块命令、不含 `ai_team_round3_test.py`；新增 cron、`ref: main`、dry-run 断言 | 合理：同上 |
| `pr6_offline_audit_test.py`：`test_workflow_static_safety_contract_unchanged` → `test_c5_workflow_static_safety_contract_still_holds` | 含单模块命令 | 含 `run_all_tests.py`、不含单模块命令；新增 `python-version: '3.11'` 断言；其余 9 项安全断言逐项保留 | 合理：同上 |
| `pr6_offline_audit_test.py`：`test_PENDING_offline_suites_await_workflow_approval` → `test_c5_all_offline_suites_are_wired_via_the_single_entry_point` | workflow 不含任何模块名（待批准） | 含 `run_all_tests.py`、不含任一单个模块名；并断言 `run_all_tests.py` 的 MODULES 含全部 6 个模块 | 合理：由“禁止”翻转为“必须”，且**加强**为正向断言 6 模块全在套件内 |

- **未删任何测试、未跳过任何断言**：接线前后各模块用例数逐项核对——45 / 24 / 16 / 18 / 33 / 17，与最终一致；4 个测试只是改名 + 翻转被授权推翻的断言。
- **失败根因属实**：我直接验证——对当前已接线 workflow，旧断言的 `assertIn` 单模块命令与 `assertNotIn` `run_all_tests.py` 均不成立，旧测试必然失败；失败是授权状态变更所致，不是被测代码缺陷。
- **结论**：四项修改属于随授权状态变更的合理适配，不是降低验收标准；修改后的断言集合比修改前更严（新增 Python 版本、事件分支、6 模块全覆盖三项正向约束）。

## 6. 剩余风险及上线阻断项

**上线阻断项（任一未解决即不得上线）**
1. C4② 未裁决（放行条件 1）。
2. C6 未书面决定（放行条件 2）。
3. C3 上限未调整为 14400 且未获 GPT 书面接受 18000（放行条件 3）。
4. v2.3 未部署、生产 CONFIG 未切换、自动化仍 v2 且 PAUSED——切换与重新启用均需另行授权，不在本轮结论内。
5. 真实运行零记录：真实 schedule Actions run、queue 作业写队列、自动化本体真实驱动、真实业务任务、真实 GitHub API 同毫秒双写、真实 runner 上的 `if: failure()` 持久化、真实长任务心跳链路——**全部未验证**。离线测试与 CI 只能证明逻辑，不能证明生产行为。

**剩余风险（不阻断受控试运行，但须写进试运行计划）**
- C2 收尾的调用是 prompt 驱动而非代码强制（§3 C2 注 1）；试运行首轮须抽查一次真实 `recovered_after_failed` 是否走了收尾。
- C3 重叠窗口 [14400, 18000+] 秒（§4.3），直至上限改为 14400。
- `heartbeat_claim(enforce_policy=False)` 旁路参数存在，全仓库无调用；后续调用方若误用即绕过全部租约策略——建议删除该参数或在注释中标明禁止生产调用。
- `resume_in_progress` 不校验“只改了状态行”（第二轮 N5）：进行中任务正文被改后仍会按新正文续跑、顶着旧 claim sha；试运行前应在 V23 中写明该取舍或补校验。
- 历史文档状态滞后：`ROUND3_EVIDENCE_MAP.md` 与 `ROUND3_ACCEPTANCE_REPORT_C1_C4.md` 的 C5 行仍写“等待授权、未执行”（C5 报告 §7 已声明不回溯改写）；读者若只读证据映射会误判 C5 未做——建议在两处各加一行指向 C5 报告的指针。
- `MUSE_ROUND1_P1_P7_ARCHIVE.md` / `MUSE_ROUND2_REPORT_ARCHIVE.md` 两份检索留痕的前提（“原文不可得”）已被 f85f3be 推翻，文件自身已声明不伪造原文；建议各加一行指向真实归档的指针，避免后人阅读时误当原文。
- FULL §11 / §12 的 “I1..I13” 与 `gate_decision()` 文档字符串的 “§4.1” 两处引用滞后（§3 C4）。
- Muse 自动审核未实现；合并与试运行不以它为前提（另行立项）。
- PR #6 的评论与 review 数量我未独立核实（读取接口需写权限审批）；不影响本轮技术结论。

## 7. 是否具备受控试运行条件

**具备，前提是放行条件 1–3 先解决，且试运行按以下边界执行。**

受控试运行的含义（本轮定义）：合并 PR #6 后，切换 v2.3 prompt 与生产 CONFIG、重新启用自动化——每一步单独授权；先只跑测试任务（`zz-selftest-*` 除外、须是真实待办任务的试运行副本或新任务），单任务、有人盯守第一轮 schedule 运行，全程记录；观察一轮真实消费链路（领取→进行中→心跳→待审核→台账→清 claim）与一次真实失败持久化后，再决定是否投放真实业务任务。

具备的理由：C1/C2/C5 已满足，C3 机制完整（仅一处常量待调），隔离与门禁经独立复跑验证，CI 在 Python 3.11 下对最终 HEAD 两次绿灯，失败熔断与 `if: failure()` 链路在代码与 workflow 层面完整。不具备全面上线的理由：§6 阻断项 1–5 全部指向“生产行为零记录”——离线证据再多也不能替代第一轮真实运行。

## 8. 最终结论：有条件通过

- C1：**满足**。C2：**满足**。C3：**满足，参数须调整（14400）**。C4：**阶段性交付，未最终通过**（② 待 GPT 裁决）。C5：**满足**（最终 HEAD 两次运行独立核实均为 success）。C6：**仍未关闭**。
- 总体：**有条件通过**。放行条件 1–4（§结论）全部满足前，不得合并、不得切换 v2.3、不得重新启用自动化、不得投放真实业务任务。
- 本报告提交后停止写入，等待 GPT 最终裁决。未经 GPT 最终批准，不得上线。
