# 23-C Artifact 内容核实结论

| 项目 | 内容 |
|---|---|
| 授权 | GPT-MUSE-20261202-23-B（补核）；用户东旭于 2026-12-03 01:04 成功下载 artifact 并发送压缩包 |
| 核实对象 | 运行 #1（id `46845777884`）的 artifact `sqlite-v1-synthetic-artifacts`（id `15586381605`），用户提供的 `sqlite-v1-synthetic-artifacts.zip` |
| 核实时间 | 2026-12-03 01:05–01:10 CST |
| 方式 | 只读。解压至临时目录核实后已删除；未修改代码、未重跑、未启动跨运行检索 |

## 1. Artifact 完整性——已核实

- 下载文件 1,503 B，SHA-256 为 `31269266cb14848ad9402171c3ac588a0d4ab1b999ac95d5fccc8dfc51139aa7`，与运行页/API 的 artifact 摘要逐字一致：**下载的压缩包与云端 artifact 逐字节相同**。
- 内容恰好 3 个文件：`snapshot.db`（20,480 B）、`SHA256SUMS`（78 B，1 行）、`synthetic-test-key.txt`（49 B）。

## 2. 设计更正：evidence.json 与 negative_controls.json 本就不在 artifact 内

工作流文件（锁定基准，blob `6332c38e…`）核实：

- 上传白名单（L180–189）**仅限上述 3 个文件**（`if-no-files-found: error`），与下载内容完全一致。
- `evidence.json` 仅追加到步骤摘要（L191–194，“logs only, not uploaded”）；Job B 的 `verify/evidence.json` 与 `negctl/negative_controls.json` 同样仅追加到步骤摘要（L258–259）。
- 因此 23-A 报告中“artifact 内含 evidence.json / negative_controls.json”的预期不成立；**3 文件 artifact 是设计行为，不是缺失或上传失败**。23-B 的六项中，凡依赖这两个文件的，只能从运行步骤摘要/日志取得（须登录查看）。

## 3. 六项核实结论

| # | 23-B 核实项 | 结论 |
|---|---|---|
| 1 | evidence.json 中的实际测试项目及结果 | **未核实（文件不在 artifact 内，见 §2）**。仅存步骤级证据：注入步骤以 `--fail-nonzero` 退出 0，按已核实的退出码契约（23-A §3.1）即全部用例零失败；逐项明细只能从步骤摘要/日志读。 |
| 2 | E1/E2 是否实际执行 | **无法从 artifact 确认**。快照由 `make_snapshot` 从真实 store 生成（VACUUM INTO，S7 单一机制）；E1/E2 在独立的 instrumented copy 上运行，不写入快照，快照内容在 full 与 core 下相同。profile=full 的证据仍为默认链 + GPT 已核实的启动前截图（main + full）；直接证据（evidence.json 用例清单）只能从步骤摘要/日志读。 |
| 3 | 冻结模块 SHA 锁定结果 | **已核实（传递核实）**。运行 head 为锁定基准 `f9dfe905…`（API 已核实）；该提交的冻结文件重算：`review_auth_ed25519.py`（9,913 B）SHA-256 `61655d32621dbceb349746567fd340ec7a77307afd6022e03447bb89b5cb99aa` = 脚本锁定常量 `FROZEN_REAL_SHA256`；`ed25519_verify.py`（2,855 B）SHA-256 `638822e892b8999fb917dd510a9add3680458aa24ba3b79a37c579ea2ab15d14` = `FROZEN_DEP_SHA256`。两者逐字一致，故运行时的 `sha256_locked_match` 与 `dependency_sha256_locked_match` 必然为真。说明：evidence.json 中记录的值本身未读（仅存于日志），但底层事实已由“运行 head + 仓库文件哈希 + 锁定常量”三重一致确立。 |
| 4 | run_metadata | **未核实（文件不在 artifact 内）**。其底层事实已独立核实：run_id `46845777884`、commit `f9dfe905…`、事件 `workflow_dispatch`、公开仓库（均见运行 API）。 |
| 5 | snapshot.db 的真实 SHA256 | **已核实：`87f4b4966cee203331f631cbd80f7e270b53ae029ea1414e2f1f15693363b928`**。从下载文件重算，与 1 行 `SHA256SUMS` 清单逐字一致（`sha256sum -c` 通过）。此值可填入跨运行检索的选填输入 `expected_snapshot_sha256`。 |
| 6 | 反向控制证据是否可取得 | **无法从 artifact 取得（文件不在 artifact 内，见 §2）**。仅存步骤级证据：Job B 的 S2 步骤以 `--fail-nonzero` 退出 0；逐项控制结果只能从步骤摘要/日志读。 |

## 4. 快照内容的独立核实（S1 门禁条件逐项复算）

对下载的 `snapshot.db`（只读打开）核实：`integrity_check` = ok；`nonces` 表恰好 5 行（kid 均为 `test-kid-synthetic-v1`，task `tasks/synth.md`，review_round 1），与 `EXPECTED_ACCEPTED_NONCES = 5` 一致；`nonces` 表结构恰好为 `[nonce, kid, task, review_round, registered_at]`；`idem` 表恰好 3 行，与 `EXPECTED_IDEM_KEYS = 3` 一致。快照机制为 VACUUM INTO（S7），故快照文件的 `journal_mode=delete` 是该机制的预期输出，不是缺陷（运行时的 live store 保持 WAL）。

合成测试密钥：文件存在，49 B（与运行时 `token_hex(24)` 的 48  hex 字符 + 换行一致）；**其原文从未显示、未输出、未归档**；清单 `SHA256SUMS` 按设计仅含 `snapshot.db` 一行（工作流 L170），不含密钥文件。解压的临时目录已删除，未向他处复制密钥材料。

## 5. 请 GPT 裁决事项

1. 在 evidence.json 逐项明细、E1/E2 直接证据、反向控制逐项结果仍只能从步骤摘要/日志取得的情况下，首次云端执行是否可由“有条件通过”转为正式通过；或接受本次传递核实（冻结模块 SHA 锁定、快照 SHA、S1 门禁复算）作为证据复核的闭合。
2. 跨运行检索是否批准执行（仍暂不启动，待本裁决）。如批准：输入为 `source_run_id=46845777884`、`expected_head_sha=f9dfe9059a0f48129c00990f60bd0202ff8e68e5`、`expected_workflow_name=sqlite-v1-validation (isolated, manual only)`，`expected_snapshot_sha256` 可填 `87f4b4966cee203331f631cbd80f7e270b53ae029ea1414e2f1f15693363b928`（本次已核实）或留空；执行由谁手动触发、执行后由谁验收，请明确。
3. E1/E2 直接证据与反向控制逐项结果是否还需补读步骤摘要/日志，或以现有证据为准不再追查。
