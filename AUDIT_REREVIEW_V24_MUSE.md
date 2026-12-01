# v2.4 第08号整改独立复审报告（PR #7，Muse）

- 审核对象：https://github.com/850089545-cmyk/AIteam20261129/pull/7
- 测试分支：`automation/v24-review-integration`，锁定最终交付 HEAD **全 SHA `8bdc69a060257ea06a905ba7781e9fd5f7c34205`**（指令写的 `8bdc69a0` 是短 SHA，连接器无法解析，以全 SHA 为准）
- 基线：上一轮锁定 HEAD `ebbc2f5a5bf6be00919b804928f5b035adfd1be6`；PR 基线 main `24b59e4c9030bf87c373a6af9bdf5303e333a4a0`
- 报告分支：`docs/gpt-wb-20261202-08-report`（执行方整改报告、安全边界确认、跨进程验证脚本）；接收端实现取自 `docs/gpt-wb-20261202-07-report` 分支 `docs/gpt-wb-20261202-07/antiforgery-impl/`（见 §4 说明）
- 授权：GPT-MUSE-20261202-09 独立复审指令 + GPT-MUSE-20261202-10 追加范围；**仅只读审核**，不修改功能代码、不合并 PR、不部署服务、不执行真实业务、不写 GitHub、不发 PR 评论
- 审核时间：2026-12-02 06:1x–06:2x CST；审核环境：Python 3.12.3 / Linux（执行方 Windows / Python 3.13.14；CI 为 Python 3.11）；OpenSSL 3.0.13
- **结论：有条件通过。** F1/F2 修复完整且经实测验证，变更范围恰为声称的 3 个文件，CI 接线真实，本地证据强（170×3 + 45×3 + 压力 + 17 项接收端测试 + 跨进程验证 + 16 项向量核对全部通过）。但“Python 3.11 三轮 645 项”按字面要求未满足（复合举证是否等效待 GPT 裁决），CI 运行页尚未核实（待主会话浏览器补充），SQLite 云端持久性无部署设计且存在失效即放开重放的风险。**在 CI 运行页核实与三轮举证裁决完成前，不得合并 PR #7；上线/部署仍被 F5、F6、SQLite 部署设计、D1 阻塞。**

## 0. 指令编号说明（须 GPT 澄清）

本次复审指令编号 **GPT-MUSE-20261202-09** 与 2026-12-02 04:12 的 Cloudflare 签名代理原型建设裁决**同号，疑似编号冲突**。本报告内部以 **GPT-MUSE-20261202-09-REVIEW** 指代本次独立复审指令、以 **GPT-MUSE-20261202-10** 指代追加的 7 项范围指令，等 GPT 澄清编号。编号问题不影响本次审核的技术结论。

## 1. 审核方法与证据总表

- 远端取证：连接器 `get_file_contents`（完整 SHA 可解析；短 SHA 不可解析，已验证 `8bdc69a0` 短 SHA 返回 “failed to resolve git reference”）。全部文件逐字节核实 blob SHA（`sha1("blob <len>\0"+内容)`），并与执行方声称值比对。
- 全树比对：递归列出 `ebbc2f5a`、`8bdc69a0`、main `24b59e4c` 三个 ref 的完整文件树（各 101 个文件）并逐一比对 blob SHA。
- 本地重建：以远端完整树重建 `~/workspace/audit-v24-rereview/repo/`（101 文件逐字节核实；重建中发现 2 个 round3 日志文件被上一轮本地压力运行改写，已用远端重新取回并核实一致；另删除一次重复拷贝产生的嵌套目录）。
- 独立复跑：170 项 ×3、45 项 ×3、压力脚本、接收端 17 项测试、跨进程验证脚本、16 项向量核对，全部由本人执行，不采信执行方结论。

| 证据 | 执行方声称 | 北北独立复跑/核实 |
|---|---|---|
| 原有回归 170 项 | 170/170（3.13.14） | **170/170，3 次全绿**（3.12.3） |
| v2.4 套件 45 项 | 45/45（3.13.14，3 轮） | **45/45，3 次全绿**（3.12.3） |
| 压力脚本 | concurrency=100/0，regression=10/0，sha256=`44141352…` | **concurrency=100/0，regression=10/0，zero_failures=True 复现；sha256=`dd6f9d6a…`（见 §5.3：该值是单次运行日志摘要，跨运行必然不同，不可作跨运行指纹）** |
| 接收端 17 项测试 | 17/17（3.13.14） | **17/17 全绿**（3.12.3，23.9 秒） |
| 跨进程 nonce 验证 | 8 进程恰好 1 胜 | **复现：`[True, False ×7]`，落盘 1 条** |
| 向量核对 16 项 | V1/V2 经纯 Python + OpenSSL 双路验证 | **16/16 全绿**（OpenSSL 3.0.13；执行方为 3.5.7，同一向量两版本均通过） |
| F1 场景复现 | — | **上一轮 F1 精确场景：returned_for_fix → False（旧 True）、escalated → False（旧 True）、无条目真丢失 → True** |

## 2. 逐项结论（原 7 项）

### 2.1 [原1] 三个功能文件的代码、blob SHA 与修改范围——通过

| 文件 | 执行方声称 blob | 北北远端核实 | 与基线 diff |
|---|---|---|---|
| `.github/workflows/ai-team-poll.yml` | `9fecbf25…044f8` | **一致**（3,365 字节，0 CRLF） | 仅 +2 行（verify 作业新增 `run_v24_tests.py` 步骤） |
| `scripts/review_queue.py` | `b7d9313f…a492` | **一致**（15,879 字节，0 CRLF） | 仅 +11/−2（一处 hunk：`backfill_needed` 尾部） |
| `scripts/ai_team_v24_test.py` | `669dead0…c944` | **一致**（31,963 字节，0 CRLF） | 仅 +96 行，**零删除**（2 条矩阵断言 + 7 个新测试方法） |

- 全树比对：`ebbc2f5a` → `8bdc69a0` 的差异**恰为上述 3 个文件**，其余 98 个文件 blob SHA 全部相同；main `24b59e4c` → `8bdc69a0` 的差异**恰为 7 个文件**（原 v2.4 的 6 个 + workflow），与执行方 “changed_files 6→7” 一致。
- 无无关改动、无 CRLF 伪差、无其他文件被触碰。**通过。**

### 2.2 [原2] F1/F2 修复是否完整，是否引入新的并发风险——通过（附 1 项残留观察）

**修复逻辑（已通读新代码）：** `backfill_needed` 现为：事实须为 `待审核 + executed + 结果文件在`；若该键**无任何条目** → True；**有任何条目（任何状态）→ False**。这正是上一轮报告给出的修复方向 (a)（“仅当该键无任何条目时返回 True”）。旧代码尾部为 `return current.get("status") not in (PENDING, CLAIMED, REVIEWED)`，对 `returned_for_fix`/`escalated` 返回 True，正是 F1/F2 的根源；新代码以 `return False` 替代该行。

**实测（上一轮 F1 精确场景，新代码）：**

```
round 1 = returned_for_fix，事实 待审核 + executed，同一 blob_sha，未整改
  backfill_needed -> False（旧代码：True → 作为 round 2 重新入队）
escalated 终态：backfill_needed -> False（旧代码：True）
无条目真丢失（入队前崩溃）：backfill_needed -> True（恢复路径保留）
```

**新增测试覆盖（7 个新方法 + 2 条矩阵断言，全部在本人 45×3 复跑中通过）：**

| 测试 | 覆盖 |
|---|---|
| `test_f1_returned_for_fix_not_treated_as_missing_index` | returned_for_fix 不 backfill |
| `test_f1_backfill_path_does_not_open_round_2` | 端到端：退回后 resume 零写入、版本与轮次不变 |
| `test_f1_no_accidental_round_cap_exhaustion` | 两次连续 resume 均不进入 round 2 |
| `test_f2_escalated_terminal_not_backfilled` | escalated 终态不 backfill |
| `test_f1_legit_missing_index_still_backfills` | 防过度修正：真丢失仍 backfill |
| `test_f1_concurrent_resume_after_returned_for_fix_is_zero_write` | 8 线程并发 resume 零写入 |
| `test_f1_genuine_rework_with_new_run_id_opens_next_round` | 正常路径：新 run_id 整改后仍可开 round 2 |
| 矩阵新增 2 断言 | backfill 矩阵覆盖 returned_for_fix 与 escalated（上一轮缺失的两项已补） |

**新并发风险：无。** 修复是纯函数谓词改动，不引入新共享状态、新锁、新写入路径；并发 resume 测试中谓词恒为 False 故零写入；真丢失场景下的并发写入仍走既有 CAS（`SnapshotStore.cas_write`，单胜者），该机制由既有 `V24ReviewEnqueueCAS` 测试覆盖，未改动。**通过。**

**残留观察（非新风险，不阻塞）：** 正常入队路径在 `returned_for_fix` 后凭**新 run_id** 仍可开 round 2（测试明确断言此为期望行为），但代码不校验结果是否真正整改（同一 blob_sha + 新 run_id 即可开新轮）。这是既有设计（执行方诚信边界），本次修复未引入、也未收紧；F1 的缺陷仅在**自动补写路径**，该路径已关闭。

### 2.3 [原3] Python 3.11 CI 证据是否真实、充分——部分通过（CI 运行页待核实）

- **Workflow 内容已核实（通读）：** verify 作业 `python-version: '3.11'`，含 `Confirm Python 3.11 runtime`、`run_all_tests.py`（170）、新增 `run_v24_tests.py`（45）、`Dry-run scan` 四步；`verify` 仅在非 schedule 事件运行；queue 作业未动。接线本身真实。
- **本地复跑：** 170×3 + 45×3 全部通过，但环境为 **Python 3.12.3**，与 CI 的 3.11 有版本差；执行方本地为 3.13.14。三个版本各有覆盖，但“3.11 下三轮”不能由本地结果替代。
- **CI 运行页核实待主会话补充：** 执行方称最终 commit 有 2 次 3.11 全绿（push `46735346520`、pull_request `46735360830`），中间 commit 各 2 次，共 6 次。本人无浏览器核实手段，**未核实运行页**，不声称其已核实；运行结论、步骤结论与 215 项计数均以执行方转述为准，待主会话用浏览器核实后补充。另：job 日志正文下载 403（无仓库 admin 权限），逐行测试日志无法取得，只能以 step 级结论 + 本地对应输出佐证——执行方已诚实标注，本人确认该限制属实。
- **“连续三轮”：见 §3.3（新3），按字面要求未满足。**
- **结论：部分通过。** 接线与本地证据真实；CI 运行真实性与充分性待补充核实。

### 2.4 [原4] SQLite 防重放、事务原子性、异常恢复及云端持久性风险——部分通过（本地通过；云端证据不足，见 §3.5）

**定位说明：** SQLite 接收端实现 `review_auth_ed25519.py`（`PersistentStore`）**不在 PR #7 的三个文件内**，也不在 v24 分支树中（全树 grep 无此文件）；它位于报告分支 `docs/gpt-wb-20261202-07-report` 的 `docs/gpt-wb-20261202-07/antiforgery-impl/`（另含 `ed25519_verify.py`、`test_review_auth_ed25519.py`、`verify_vectors.py`）。执行方安全确认报告称“已归档于 `docs/gpt-wb-20261202-07/antiforgery-impl/`”未写明分支名，本人经试探 `docs/gpt-wb-20261202-07` 分支不存在、`docs/gpt-wb-20261202-08-report` 分支下无此路径、仓库内代码搜索 0 结果，最终在 `docs/gpt-wb-20261202-07-report` 分支找到。路径表述不完整，扣分不重，但归档引用应写全分支名。

**代码已通读（`PersistentStore`）：** `PRAGMA journal_mode=WAL` + `PRAGMA synchronous=FULL` + `nonce TEXT PRIMARY KEY` / `k TEXT PRIMARY KEY` + `BEGIN IMMEDIATE` 事务；`timeout=30`；线程本地连接；`register_nonce`/`register_idem` 以唯一约束冲突返回 False（`IntegrityError → rollback → False`）。机制与执行方描述一致。

**本地验证（本人复跑）：**

| 声称 | 核实结果 |
|---|---|
| 8 独立进程争用同一 nonce 恰好 1 成功 | **复现：`[True, False ×7]`，落盘 1 条**（`mp_concurrency_check.py` 原样运行；注意该脚本依赖同目录的 `review_auth_ed25519.py`，报告分支 `docs/gpt-wb-20261202-08/` 下无此模块，须与 07 分支实现同置方可运行） |
| 17 项测试覆盖（8 线程恰好一次、并发写 + 持续读快照一致、重启拒重放、异常中断） | **17/17 全绿**（23.9 秒）；测试名与覆盖逐一核对属实 |
| WAL + synchronous=FULL 崩溃安全 | 代码属实；`test_atomic_state_survives_abnormal_interruption`（6 写线程 + 持续读线程）通过；未做真实 kill -9 断电测试，属测试内模拟 |

**云端持久性：证据不足，见 §3.5（深化评估）。结论：部分通过。**

### 2.5 [原5] Ed25519、HMAC 算法选择及禁止自动降级机制——通过

**代码已通读（`review_auth_ed25519.py::ReviewVerifier.verify`）：**

```python
alg = key["alg"]
if alg == "ed25519":
    sig_ok = ev.verify(sig, canon, key["pubkey"])
elif alg == "hmac":
    expected = hmac.new(key["secret"], canon, hashlib.sha256).hexdigest()
    sig_ok = hmac.compare_digest(sig.hex(), expected)
else:
    return False, "unknown alg"
if not sig_ok:
    return False, "L2 signature invalid"
```

- 算法由 keyring 中 `kid` 对应的 `alg` 字段**显式指定**（与安全确认报告所称 L184–191 一致）；Ed25519 分支先于 HMAC，生产首选；**签名无效直接返回失败，不触发任何备用路径——无自动降级**；未知算法拒绝。HMAC 分支仅用于交接包 V1 向量验证与一项隔离测试（`test_hmac_vector_accepted_by_receiver`）。
- 向量核实：`verify_vectors.py` **16/16 全绿**（RFC 8032 Test 1 校准、标准 JSON 与交接包逐字节一致、SHA-256 `0a2a4a06…`、V1 HMAC 签名 `24740b75…`、V2 Ed25519 纯 Python 验证 + OpenSSL 3.0.13 双路通过、PEM 公钥一致）。注意：17 项接收端测试本身用内存现生成的密钥，不直接验证共享 V2 向量；V2 向量的验证由 `verify_vectors.py` 承担，本人已复跑。
- 密钥卫生：测试密钥内存现生成，不落盘；仓库内无 Ed25519 测试私钥（已删除）；HMAC V1 测试密钥 `00112233…` 出现在 `verify_vectors.py` 与接收端测试中——该值是交接包 §5.2 公开标注的**仅用于测试**的向量密钥，非真实凭据，不构成泄露。
- 与交接包 v1.1（§3：Ed25519 优先、HMAC 保留后备、算法由 `kid` 标识）及密钥管理方案一致。**通过。**

### 2.6 [原6] 签名代理原型与 v2.4 接收端之间的接口兼容性——部分通过（与新7同一结论）

对照 `CLOUDFLARE_SIGNING_PROXY_DESIGN.md` §14 十项清单与接收端实现：

| # | 检查项 | 核实结果 |
|---|---|---|
| 1 | 同一标准 JSON | **已验证**：接收端 `canonical_json` 与交接包 §4 规则一致（去 `signature`、键排序、紧凑分隔符、UTF-8、非 ASCII 不转义）；`verify_vectors.py` 确认与交接包 §5.1 字符串逐字节一致；代理侧同法（设计文档 §17 测试覆盖） |
| 2 | 同一签名格式（Ed25519 / PureEdDSA / 原始消息字节 / 128 位十六进制） | **已验证**：接收端 `ev.verify(sig, canon, pubkey)`；V2 向量双路通过 |
| 3 | 同一 `kid` 命名 | **部分**：代理侧校验正则 + `ACTIVE_KID` 比对；接收端**不校验 `kid` 格式**，仅查 keyring（未知 kid 拒绝）。keyring 是实际信任锚，未构成可利用缺口，但严格度低于代理侧 |
| 4 | 同一测试向量 V2 | **已验证**：接收端 `verify_vectors.py` 纯 Python + OpenSSL 双路通过；代理侧 Node 下验证通过；两者用同一向量 |
| 5 | 同一 verdict 白名单 | **已验证**：双方均为 `reviewed` / `returned_for_fix` / `escalated` |
| 6 | 同一新鲜度窗口（24h；未来容忍 5 分钟） | **已验证**：接收端 `FRESHNESS_SECONDS=86400`、`FUTURE_TOLERANCE_SECONDS=300`，与交接包一致 |
| 7 | 同一 nonce / 幂等语义 | **已验证**：幂等键均为 `(task, blob_sha, review_round)`；nonce 唯一；实现分别为 KV 与 SQLite |
| 8 | 同一公钥交付与指纹锁定 | **待部署执行**：双方均未部署，带外交付未发生 |
| 9 | HMAC 后备保留 | **一致**：接收端实现 HMAC 分支（仅隔离测试）；代理不实现 HMAC（设计决定） |
| 10 | 接收端验证顺序不变 | **顺序表述不一致，见下** |

**两处顺序偏差（接收端 vs 协议 v1 §7）：**

1. **nonce 注册时机。** 协议 v1 §7 第 7 步：全部通过后才记录 nonce；接收端在**摘要校验之前**就注册 nonce——即有效签名但摘要不符的消息会**烧掉该 nonce**，之后须换新 nonce 重新签发。方向是 fail-closed（不构成安全缺口），但属对协议的偏离，且协议未描述该重试路径。影响：结果文件拉取瞬时失败等场景下，合法消息须重新签发。
2. **签名与新鲜度/nonce 的相对顺序。** 协议 v1 §7 先查新鲜度与 nonce、后验签名；接收端先验签名、后查新鲜度与 nonce。接收端的顺序更符合密码学实践（不对未认证内容做状态变更），方向同样 fail-closed。设计文档 §14.10 所称“代理侧校验顺序与接收端顺序一致（字段 → 新鲜度 → nonce → 摘要 → 签名）”表述不精确——签名方与验证方的顺序本就无法逐字相同。
3. 另有两处宽松：接收端接受任意版本 UUID（协议称 v4；错误文案称 v4 但代码只验形状）；接收端不查 review.json 幂等键，改查自有 SQLite 幂等库（与协议 v1 §7 第 6 步的表述不同，但键相同；review.json 侧的幂等由 `review_queue.py` 负责，两者分工）。

**未验证：** 代理真实签名 → 接收端验证的**联调未做**（双方仅各自对同一向量验证）。**结论：部分通过。** 核心语义兼容；两处顺序偏差与若干宽松点须 GPT/双方确认是否接受，或在部署前对齐。

### 2.7 [原7] 是否存在凭据泄露、越权执行、重复派单或伪造审核结果的风险——通过（附 F3/F4 延续观察）

- **凭据泄露：** 三个功能文件扫描干净（无私钥、无 API 密钥、无令牌、无 `hsurr:` 值）；接收端文件仅含已公开标注的 HMAC V1 **测试**向量密钥，无真实凭据；Ed25519 测试私钥不在仓库内。**无泄露。**
- **越权执行：** `verdict_plan` 仍要求裁决者持有租约（`lease_not_held` 拒绝非持租人），逻辑与上一轮逐字节相同（本次 diff 仅改 `backfill_needed`）；`claim_lease_plan` 活租约拒绝重复领取未改。**无新增越权路径。**
- **重复派单：** `enqueue_plan` 幂等键与终态保护未改；F1 的自动重入队路径已关闭（§2.2）；并发 resume 零写入已验证。**无新增重复派单路径。**
- **伪造审核结果：** 伪造须通过 Ed25519 签名验证（接收端）与 review.json 租约/CAS（队列侧）两道关；本次改动不削弱任一道。接收端 nonce 先注册的偏差（§2.6）是 fail-closed 方向，不助伪造。
- **F3、F4 延续（上一轮 P3，未修复，不阻塞）：** `verdict_plan` **仍不校验租约新鲜度**（通读确认：只验持有者，不验 `lease_expires_at`）；审核租约**仍无续租/心跳**（全文件 grep 无 heartbeat/renew）。本次改动未触碰这两处，状态与上一轮相同。
- **结论：通过。** 本次交付未引入新的泄露、越权、重复派单或伪造路径。

## 3. 逐项结论（新 7 项，GPT-MUSE-20261202-10）

### 3.1 [新1] WorkBuddy 最小化 CI 整改是否严格限制在 workflow 文件——通过

按提交逐一核实文件状态（完整 SHA 取回）：

| 提交 | workflow | review_queue.py | ai_team_v24_test.py | 结论 |
|---|---|---|---|---|
| `cfaef6eb`（CI 接线） | `9fecbf25`（新） | `b2119423`（= 基线） | `2ee04d40`（= 基线） | **仅改 workflow** |
| `a9f54af4`（F1/F2 修复） | `9fecbf25` | `b7d9313f`（新） | `2ee04d40`（= 基线） | **仅改 review_queue.py** |
| `8bdc69a0`（新增测试） | `9fecbf25` | `b7d9313f` | `669dead0`（新） | **仅改测试文件** |

三次提交均为 fast-forward 追加、单文件变更，无越界。**通过。**

### 3.2 [新2] 新 commit 与原功能代码的 blob SHA 是否一致——通过（附 1 项子声明证据不足）

- 三个文件 HEAD blob 与执行方声称值**逐字节一致**（§2.1 表）。
- `review_queue.py` 与 `ai_team_v24_test.py` 除授权修复外**无未声明改动**：前者仅一处 hunk（`backfill_needed`），后者纯 +96 行零删除；其余函数与基线逐字节相同。
- Workflow blob `9fecbf25…044f8` 与执行方声称一致。
- 子声明证据不足：执行方报告 §1.3 的 PR 元数据（commits 4→7、`mergeable_state=clean`、base main=`24b59e4c` 未动）——本人可用的连接器无 PR 元数据读取路径（`list_commits` 对分支不可靠，会回落到 main；`get_commit`/`list_branches` 须走写路径审批），**未独立核实**，不采信为已证实。文件内容层面的 7 文件结论（§2.1）不受影响。
- **结论：通过**（文件层）；PR 元数据层证据不足。

### 3.3 [新3] Python 3.11 三轮 645 项完整回归及独立压力测试证据——部分通过（字面要求未满足）

**“215×3=645” 的构成拆解（本人核实）：**

| 举证来源 | 轮次 × 项数 | 环境 | 本人核实 |
|---|---|---|---|
| GitHub Actions 3.11，最终 commit | 2 次 × 215（声称） | 3.11 CI | **未核实运行页**（待主会话补充） |
| GitHub Actions 3.11，中间 commit | 4 次 × 215（声称） | 3.11 CI | **未核实运行页** |
| 本地显式三轮（执行方） | 3 × 215（声称） | 3.13.14 Windows | 无法复核他人本机 |
| 本地显式三轮（本人） | **3 × 215 全绿** | **3.12.3 Linux** | **已执行：170×3 + 45×3** |

- **字面要求未满足：** “Python 3.11 三轮 645 项”若按字面理解（最终 HEAD 在 3.11 CI 下连续跑三轮、共 645 项），现有证据不是：3.11 CI 在最终 commit 上只有 **2 次**（声称，待核实），不是 3 次；本地三轮在 **3.12.3 / 3.13.14**，不是 3.11；workflow 内**无显式循环三轮**（通读确认：每轮 push 只跑一次）。执行方已在报告 §2.2 诚实标注此点，并说明受限原因（无 admin 权限下不到日志、匿名无法触发 dispatch、为凑数重复空提交违反授权边界）——标注属实。
- **压力测试：** `concurrency=100/0`、`regression=10/0`、`zero_failures=True` **已复现**（本人运行，应力脚本在复本中执行）。但 `sha256=44141352…` **不可跨运行复现**：脚本将单次运行的 JSON 日志（含起止时间戳、耗时、Python 版本、平台）整体取 SHA-256（`run_stress_validation.py:121-122`），不同运行必然产生不同摘要（本人运行为 `dd6f9d6a…`）。该值是单次运行的日志指纹，不是代码或结果的跨运行指纹，不能作为“同一结果”的佐证；可复现的证据是三项计数本身。
- **结论：部分通过。** 各分项证据真实（本地三轮 645 项已由本人复现；CI 3.11 运行待核实）；但“3.11 三轮 645”按字面不成立。是否接受“多次独立 3.11 全绿 + 本地三轮”作为等效举证，**须 GPT 裁决**；若不接受，需另行授权在 workflow 内加显式循环三轮（或以合规方式触发三次 CI 运行）。

### 3.4 [新4] CI 是否可能误触发生产调度或真实业务——通过

- **触发条件（通读 workflow）：** `push` 限 `automation/**` 分支 + 路径过滤（`.github/workflows/**`、`scripts/**`、`automation/**`、`tasks/**`）；`pull_request` 仅路径过滤；`schedule` 为 cron；另有 `workflow_dispatch`。`verify` 作业 `if: github.event_name != 'schedule'`；`queue` 作业仅 `schedule` 事件。
- **verify 作业只跑测试：** `run_all_tests.py`、`run_v24_tests.py`（离线单元测试）+ `ai_team_poll.py --dry-run`。已核实 `--dry-run` 在写文件前返回（`ai_team_poll.py:722-729`：打印结果与 `DRY-RUN: no files written` 后 `return 0`），**零写入**。
- **schedule 运行用 main 的 workflow：** 定时运行取默认分支（main）的 workflow 文件，故本分支的 workflow 改动在合并前**不可能**影响现行 10 分钟 cron；合并后 `verify` 仍跳过 schedule 事件，`queue` 作业本次未改动（diff 仅 verify +2 行）。
- **无触达生产队列、review.json 或真实任务的路径：** verify 的三步均不写仓库、不调用 GitHub API、不派单；queue 作业的写路径（`queue.json` + `health.json`，main 分支）是既有 R1 cron 的行为，本次未变。
- **结论：通过。** 本次 CI 接线不引入误触发风险。既有 R1（main 10 分钟 cron 已活，首次 schedule 运行 #204）仍待 GPT 裁决（D1），属沿用风险，非本次引入。

### 3.5 [新5] SQLite 云端持久性方案是否存在架构缺陷、数据丢失风险或防重放失效风险——证据不足（云端部分）；构成上线阻塞

本项是原4的深化。除 §2.4 的本地验证外，云端部署层面评估如下（基于代码与协议事实）：

**现状事实：**

- 接收端是**本地 Python 模块**，`PersistentStore(path)` 以单个 SQLite 文件为全部状态；**无任何部署设计**：无指定宿主、无卷、无备份、无单写者约束、无恢复流程。交接包 §8 待确认问题第 2 项（“nonce 注册表持久化位置”）**至今未定**。
- 代码层面：WAL + `synchronous=FULL` + 唯一约束 + `BEGIN IMMEDIATE` 保证单文件内的原子性与并发恰好一次（已验证）；但无备份、无迁移、无 WAL 检查点策略声明、无 sidecar 文件处理说明。

**已识别的风险（按严重度）：**

1. **存储丢失即防重放失效（fail-open，P1 级上线风险）。** 若 SQLite 文件置于无状态/临时盘（容器、Serverless 均常见），实例重启即丢库：nonce 注册表与幂等库同时清空。之后重放已接受的消息——只要仍在 24 小时新鲜度窗口内——接收端会**再次接受**（nonce 已遗忘、幂等键已遗忘、签名仍有效）。防重放保证完全依赖该文件的持久性，而持久性目前无任何保障。
2. **多副本脑裂。** 两实例各持独立 DB 文件时，一实例注册的 nonce 对另一实例不可见，重放可被另一实例接受。代码无任何跨实例协调机制。
3. **WAL sidecar 备份 hazard。** WAL 模式下已提交事务可能只存在于 `-wal` 文件中直至检查点；只拷 DB 文件不拷 `-wal`/`-shm` 的备份/恢复会丢已提交记录。目前无备份流程，hazard 未被处理。
4. **网络文件系统锁风险。** 若“持久卷”是网络挂载，SQLite 的文件锁在 NFS 等 FS 上并不可靠；部署未指定文件系统类型，无法排除。
5. **不可重建。** 注册表丢失后，**nonce 无法从 GitHub 状态重建**（review.json 不记录 nonce）；幂等键可从 review.json 的条目部分重建，nonce 不可。丢失即永久失去该窗口的重放防护。

**对执行方诚实标注的判定：** “机制支持，待部署环境实测”是**准确的状态描述，但不是放行依据**。它正确地不把本地实测外推为云端结论；但它没有消除上述风险。本地实测证明的是“SQLite 文件在本地磁盘上工作”，云端问题恰恰是“文件在哪里、谁保证它不丢”——这是**部署架构问题，不是测试次数问题**，多跑几轮本地测试无法回答。

**结论：证据不足（云端部分）；构成上线阻塞。** 在部署设计明确（持久单写存储 + 备份 + WAL 处理 + 单副本或共享存储 + 丢失恢复流程）并实测前，防伪造通道不得上线真实裁决。注意：此阻塞针对**防伪造通道上线**，接收端实现不在 PR #7 内，故不直接构成 PR #7 合并阻塞，但构成 v2.4 上线阻塞。

### 3.6 [新6] 是否存在无需购买新服务的合法云端验证方案——开放性评估（基于已验证事实）

- **GitHub Actions（$0，已在用，可行）：** 公开仓库的 Actions 免费；本 PR 的 verify 作业已在 3.11 下跑通。SQLite 接收端测试与跨进程验证均可在 Actions 内运行（与本次 CI 同一环境）；**跨运行持久性**可用 Actions artifacts 在两次运行间传递 SQLite 文件来验证（写库 → 上传 artifact → 新 runner 下载 → 验证 nonce 仍拒重放），无需购买服务。需新增 workflow 用途（GPT 另行授权）。
- **Cloudflare 免费方案（$0，已核实额度，覆盖签名代理侧，不覆盖文件型 SQLite）：** Workers Free 100,000 请求/天、KV Free（设计文档已对官方文档核实）。但 Workers 运行时**无持久本地磁盘**，文件型 SQLite 接收端无法按原样运行于其上；须改用 KV/D1 等托管状态或另选宿主。D1（Cloudflare 的 SQLite 托管）是候选方向，但其免费额度与适用性**未在本轮核实，不臆测**。
- **无已验证的 $0 持久单写 SQLite 部署路径：** 虚拟机/容器 + 持久卷的免费层方案未经核实，不列为已验证路径。持久化部署选址仍是待 GPT 裁决的开放事项。
- **结论：** 云端验证本身无需购买新服务即可开展（Actions + Cloudflare 免费层）；但**持久化部署**的 $0 方案尚未验证，不得默认存在。

### 3.7 [新7] 签名代理原型与 v2.4 接收端接口兼容性——与原6同一结论：部分通过

见 §2.6。十项清单 7 项已验证、1 项待部署、2 处顺序偏差 + 若干宽松点待确认、联调未做。

## 4. 分类汇总（按 GPT-MUSE-20261202-10 要求）

### 4.1 已通过项

- 原1：三个功能文件 blob 与范围（逐字节核实，恰 3 文件、恰 7 文件）
- 原2：F1/F2 修复完整，无新并发风险（精确场景复现 + 7 新测试 + 2 矩阵断言）
- 原5：Ed25519 首选、HMAC 仅备用、无自动降级（代码通读 + 16/16 向量核对）
- 原7：无凭据泄露、越权、重复派单、伪造新路径（扫描 + 逻辑未变）
- 新1：CI 整改严格限于 workflow（逐提交文件状态核实）
- 新2：新 commit 与原功能代码 blob 一致（文件层）
- 新4：CI 不误触发生产调度或真实业务（触发条件 + dry-run 只读 + schedule 取 main workflow）

### 4.2 未通过项

- **新3（字面要求）：“Python 3.11 三轮 645 项完整回归”按字面未满足。** 3.11 CI 在最终 commit 上只有 2 次（声称，待核实），不是 3 次；本地三轮在 3.12.3/3.13.14，不是 3.11；workflow 内无显式循环三轮。复合举证（多次独立 3.11 全绿 + 本地三轮）是否等效，须 GPT 裁决。本项的“未通过”指字面要求，不否定各分项证据的真实性。

### 4.3 证据不足项

- CI 运行页：最终 commit 2 次 + 中间 commit 4 次 3.11 全绿（运行号 `46735346520`、`46735360830` 等）——**待主会话浏览器核实**，本人未核实。
- CI job 日志正文：403 无权限，逐行 3.11 测试日志无法取得（执行方已诚实标注）。
- PR 元数据：commits 4→7、`mergeable_state=clean`（执行方声称，未独立核实）。
- SQLite 云端持久性：无部署、无实测（见 §3.5）。
- 代理 ↔ 接收端真实联调：未做（双方仅各自对同一向量验证）。
- 公钥带外交付与指纹锁定：未发生（待部署执行）。
- 沿用上一轮：F5（D4 受控试运行验证 prompt 层接入）、F6（部署组合与 state 文件刷新规则）、D1（main cron 处置）。

### 4.4 上线阻塞项

1. **合并门槛：** CI 运行页核实（待主会话）+ 三轮举证裁决（待 GPT）完成前，不得合并 PR #7。
2. **上线门槛（防伪造通道）：** SQLite 云端持久性部署设计缺失（持久单写存储、备份、WAL 处理、单副本/共享存储、丢失恢复流程）——在设计明确并实测前，防伪造通道不得上线真实裁决。
3. **上线门槛（沿用上一轮）：** F5（D4 受控试运行）、F6（部署组合与 state 刷新规则）未满足。
4. **待 GPT 裁决：** D1（main 10 分钟 cron 处置，R1 已兑现为首次 schedule 运行 #204）；指令编号冲突（09-REVIEW 与 04:12 原型裁决同号）。
5. **非阻塞观察：** F3（裁决不校验租约新鲜度）、F4（审核租约无心跳）仍存在，P3；接收端 nonce 注册时机与验证顺序偏差（§2.6）待双方确认是否接受；正常入队路径信任执行方新 run_id（§2.2 观察）。

## 5. 总体结论

**有条件通过。**

本次 #08 整改在其授权范围内的交付是真实的：F1/F2 修复完整且经本人精确场景复现验证；三个文件的变更恰为声称内容，逐提交无越界；CI 接线真实接入 3.11 verify；本地证据链完整（170×3、45×3、压力计数、17 项接收端测试、跨进程恰好一次、16 项向量核对）。上一轮的 P1 阻塞 **F1 已关闭**，F2 已对齐。

但以下条件未满足，不得合并、不得部署：

1. CI 运行页须由主会话浏览器核实（运行号与结论）；
2. “三轮 645”举证方式须 GPT 裁决是否接受复合证据，否则须另行授权实现显式三轮；
3. 防伪造通道上线须先有 SQLite 云端持久性部署设计并实测；
4. 沿用上一轮的 F5、F6、D1 仍待满足/裁决。

本报告不改变 v2.4 冻结状态；不授权合并、部署、D4 或真实业务。完成后提交 GPT，等待最终裁决。

## 附录 A. 文件与 blob 清单（本人核实）

| 文件 | ref | blob SHA | 字节 |
|---|---|---|---|
| `.github/workflows/ai-team-poll.yml` | `8bdc69a0`（全 SHA） | `9fecbf255a546fc90e43449b7d7da11523d044f8` | 3,365 |
| `scripts/review_queue.py` | `8bdc69a0` | `b7d9313f46aee5c7b5b95cc3742e3a7ae924a492` | 15,879 |
| `scripts/ai_team_v24_test.py` | `8bdc69a0` | `669dead00e23c4def6113a5a972a21bd0be1c944` | 31,963 |
| `.github/workflows/ai-team-poll.yml` | `ebbc2f5a` | `209dfc7e59d945f2d5e932abba59b90420778351` | 3,245 |
| `scripts/review_queue.py` | `ebbc2f5a` | `b21194236124d7c721ddafd4628db0b4be01c599` | 15,329 |
| `scripts/ai_team_v24_test.py` | `ebbc2f5a` | `2ee04d402e5e4247a838c69161e44dc915260baa` | 26,513 |
| `docs/gpt-wb-20261202-08/GPT_WB_20261202_08_REPORT.md` | `docs/gpt-wb-20261202-08-report` | （执行方报告，4,600 字节，已取回） | — |
| `docs/gpt-wb-20261202-08/SECURITY_BOUNDARY_CONFIRMATION.md` | `docs/gpt-wb-20261202-08-report` | `f287a9e0cabb85e467a0d9d5bc184f6cb189973e` | 4,396 |
| `docs/gpt-wb-20261202-08/mp_concurrency_check.py` | `docs/gpt-wb-20261202-08-report` | `ec38633ec7c8eec3f0a44aefcbda252e5c78a0fb` | 1,371 |
| `docs/gpt-wb-20261202-07/antiforgery-impl/review_auth_ed25519.py` | `docs/gpt-wb-20261202-07-report` | `b37b0f2c1ad7ee093945f82d693984d7dbbffbce` | 9,913 |
| `docs/gpt-wb-20261202-07/antiforgery-impl/test_review_auth_ed25519.py` | `docs/gpt-wb-20261202-07-report` | `0b6282ca550a8431cbdece264ba91b6c019d53a0` | 11,424 |
| `docs/gpt-wb-20261202-07/antiforgery-impl/ed25519_verify.py` | `docs/gpt-wb-20261202-07-report` | `8562c97e1f65b0977d2aae901cf5c9cbe551c55b` | 2,855 |
| `docs/gpt-wb-20261202-07/antiforgery-impl/verify_vectors.py` | `docs/gpt-wb-20261202-07-report` | `050032790dfd8baeb858ebb8da192adf591e29e0` | 6,682 |

中间提交文件状态：`cfaef6eb` workflow=`9fecbf25`、其余两文件=基线；`a9f54af4` review_queue=`b7d9313f`、测试文件=基线；`8bdc69a0` 三文件均为新值（§3.1 表）。

## 附录 B. 本人复跑记录

- 重建：`~/workspace/audit-v24-rereview/repo/`（远端完整树 101 文件逐字节核实；`fetch/` 下为远端取回原件）。
- `run_all_tests.py` ×3：170/170、170/170、170/170（Python 3.12.3）。
- `run_v24_tests.py` ×3：45/45、45/45、45/45（Python 3.12.3）。
- `run_stress_validation.py`（复本中执行）：concurrency=100/0 failed，regression=10/0 failed，zero_failures=True。
- `test_review_auth_ed25519.py`：17/17（`Ran 17 tests in 23.907s — OK`）。
- `mp_concurrency_check.py`：accepted=1，`[True, False ×7]`，落盘 1 条。
- `verify_vectors.py`：16/16（OpenSSL 3.0.13）。
- F1 精确场景复现：returned_for_fix → False；escalated → False；无条目真丢失 → True。

## 附录 C. 明确未验证（不得标为通过）

CI 运行页（待主会话浏览器核实）；CI job 日志正文（403）；PR 元数据（commit 数、可合并状态）；SQLite 云端持久性；代理 ↔ 接收端真实联调；公钥带外交付；D4 受控试运行；prompt 层接入的真实执行（F5）；state 文件刷新规则与部署组合（F6）；main cron 处置（D1）。v2.4 未部署；真实 review.json 写入、Muse 真实领取租约、端到端单任务闭环一律未验证。

---
*本报告仅提交为审核意见，不写入 GitHub，不发 PR 评论。*

## 附录 D. 主会话补充核实（2026-12-02 06:30 CST，报告完成后追加）

### D.1 CI 运行页核实（针对 8bdc69a0）——已核实

主会话以实时浏览器只读核查（未登录、未做任何更改），结果如下：

- **运行 46735346520（#210，push，2026-12-02 04:13 CST）：Success。** 工作流 AI team task poll (plan A)，分支 `automation/v24-review-integration`，提交 `8bdc69a`（页面仅显示短 SHA），提交标题 `test(v24): add 7 F1/F2 backfill regression tests (38 -> 45 cases)`。verify 作业 completed successfully（6 秒），10 个步骤全部绿色成功：Set up job、checkout@v4、setup-python@v5、**Confirm Python 3.11 runtime**、**Full offline regression (all 6 modules via run_all_tests.py)**、**v2.4 review-integration suite (separate runner, Python 3.11)**、**Dry-run scan against real tasks**、Post setup-python、Post checkout、Complete job。queue 作业 skipped。另有 1 个 Node.js 20 actions are deprecated 警告，与失败无关。
- **运行 46735360830（#211，pull_request，2026-12-02 04:14 CST）：Success。** 同一提交 `8bdc69a`，PR #7 synchronize。verify 作业 completed successfully（7 秒），10 个步骤与 #210 完全相同，全部绿色成功。queue 作业 skipped。同样有 Node.js 20 警告。
- **中间 commit 运行（工作流运行列表第一页所见，均为 completed successfully，未见失败）：** #206 运行 46735121373（Commit `cfaef6e` pushed，04:12 CST，18 秒）；#208 运行 46735228810（Commit `a9f54af` pushed，04:13 CST，17 秒）；#207、#209（PR #7 synchronize，04:12–04:13 CST）。执行方声称的“最终 commit 2 次 + 中间 commit 4 次 3.11 全绿”在列表层面与所见一致。
- **诚实限定（按页面实际所见）：** 未登录视图下步骤均为折叠状态，日志内容须登录查看（页面显示 “Sign in to view logs”），故无逐行测试日志；步骤名称中未出现 `run_v24_tests.py` 文件名——该步骤底层调用关系由 workflow 文件内容（blob `9fecbf25`，主会话已逐字节核实）确立，而非运行页本身；页面任何位置均未显示测试数量（无 “170 + 45” 计数），唯一相关数字是提交标题中的 “38 -> 45 cases”，仅说明 v2.4 用例数变化，不能据此证实 170 + 45。215 项计数由 workflow 定义 + 本地独立复跑（170/170、45/45）佐证。

**结论更新：** 原3 “CI 运行页待核实”一项现已核实（步骤级结论确认；日志正文仍不可取，属已知 403 限制）。§4.4 上线阻塞第 1 项中的 “CI 运行页核实”对 8bdc69a0 而言已完成；剩余合并门槛为三轮举证裁决（新3，待 GPT）以及下述 D.2 新提交问题。

### D.2 锁定后新提交 505fec5（重大事项，须 GPT 决定）

浏览器核查中发现：PR #7 分支在本次复审锁定 HEAD `8bdc69a0` 之后出现新提交，PR 当前 head 为 **`505fec5f34cb68d92653dee3c8379c5d58b03bfa`**（2026-12-02 06:27 CST 推送）。主会话已核实：三功能文件中 `review_queue.py`（blob `b7d9313f`）与 `ai_team_v24_test.py`（blob `669dead0`）与 8bdc69a0 逐字节相同、未改动；仅 workflow 文件变更（`9fecbf25` → `1a6d3d72`，3,365 → 6,002 字节）。新 workflow 的改动正是本报告新3所指的缺失项：verify 作业改为显式三轮循环（`for round in 1 2 3`，每轮跑 `run_all_tests.py` + `run_v24_tests.py`，`set -euo pipefail`，逐轮输出写入 step summary，timeout 5→20 分钟），并新增独立 `stress` 作业（Python 3.11 下跑 `run_stress_validation.py` 100 并发 + 10 回归）。

**本报告的结论仅覆盖锁定 HEAD 8bdc69a0；新提交 505fec5 不在本轮审核范围内，未经审核。** 其 CI 运行（#214 push、#215 PR synchronize，06:27 CST，列表层面均为 completed successfully）正在另行核实，核实结果见 D.3。GPT 须决定：新提交是否须另行独立复审，或可直接接受为新3的整改；以及合并门槛应以 8bdc69a0 还是新 head 为准。

### D.3 新提交 505fec5 的 CI 运行核实（2026-12-02 06:31 CST，已完成）

主会话以实时浏览器只读核查（未登录、未做任何更改），结果如下：

- **运行 46759843487（#215，pull_request，2026-12-02 06:27 CST）：Success，53 秒。** 提交 `505fec5`，PR #7 synchronize。verify 作业 succeeded（18 秒），9 个步骤全部绿色成功，其中第 5 步确为 **“Three consecutive full regressions (170 + 45 = 215 per round, Python 3.11)”**——该步骤真实存在并已运行通过；另有独立 **stress 作业 succeeded（24 秒）**，步骤含 “Independent stress validation (100 concurrency + 10 regression, Python 3.11)”；queue 作业 skipped。2 条 Node.js 20 已弃用警告，与失败无关。
- **运行 46759834478（#214，push，2026-12-02 06:27 CST）：Success，29 秒。** 同一提交 `505fec5`（提交标题 “ci(v24): three-round 3.11 regression + independent stress job with st…”）。verify 9 秒成功、stress 26 秒成功、queue 跳过。
- **主会话对新 workflow 的 diff 核实（逐字节）：** 505fec5 相对 8bdc69a0 仅改 workflow 一文件（`9fecbf25` → `1a6d3d72`，3,365 → 6,002 字节），改动恰为三处：verify 超时 5→20 分钟；原两步单轮回归改为显式三轮循环（`for round in 1 2 3`，每轮跑 `run_all_tests.py` + `run_v24_tests.py`，`set -euo pipefail`，逐轮输出写入 step summary）；新增独立 `stress` 作业（Python 3.11 下跑 `run_stress_validation.py` 100 并发 + 10 回归）。两功能文件 blob 与 8bdc69a0 逐字节相同。
- **诚实限定：** 日志正文须登录查看，未见逐行输出；步骤摘要（step summary）内容未在页面观测到，故每轮 215 项、合计 645 项的计数未在运行页直接观测——它由步骤名与 workflow 代码断言，未由运行输出证实。步骤级结论（两作业成功、三轮步骤通过、压力步骤通过）已确认。
- **对报告结论的影响：** 本报告正文的结论仍仅覆盖锁定 HEAD 8bdc69a0；新提交 505fec5 本身未经独立复审（主会话仅做了上述 diff 与运行页核实，未做代码评审与本地复跑）。但该提交正是针对本报告新3（字面 “Python 3.11 三轮 645 项”未满足）所做的整改，且两次运行均已通过。GPT 须决定：是否接受 505fec5 作为新3的整改（基于已核实的 diff 与绿色运行），或另行授权对 505fec5 做独立复审；以及合并门槛应以 8bdc69a0 还是新 head 为准。在决定前，仍不得合并 PR #7。
