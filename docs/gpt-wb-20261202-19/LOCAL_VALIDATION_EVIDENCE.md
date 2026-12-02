# 本地合成验证证据摘要（GPT-WB-20261202-19）

- 执行时间：2026-12-02（UTC ~02:37–02:41）
- 环境（evidence.json `run` 字段实测）：Python 3.13.14、SQLite 3.53.1、平台 win32（本地；workflow 侧 pin Python 3.11 + ubuntu，云端结果待执行后取得）
- 数据：全部合成（测试密钥派生），无生产密钥、无真实业务数据、无网络、无付费资源
- 机器可读证据：本目录 `LOCAL_FULL_EVIDENCE.json`（9,452 B）/ `LOCAL_JOBB_EVIDENCE.json`（1,614 B）/ `LOCAL_NEGATIVE_CONTROLS.json`（1,626 B），LF 行尾

## 1. 结果总览

| 套件 | 命令 | 结果 | 退出码 |
|---|---|---|---|
| full 档 | `--profile full --out-dir … --fail-nonzero` | **11/11 PASS** | 0 |
| core 档 | `--profile core …` | **9/9 PASS** | 0 |
| Job B | `--verify-against …/snapshot.db --expected-nonce-count 5 …` | **3/3 PASS** | 0 |
| 反向控制 | `--negative-controls --expected-nonce-count 5 …` | **6/6 PASS** | 0 |

## 2. 本批新增/整改用例的关键实测

### E8b — ENOSPC 隔离模拟（grade: mechanism-simulation-fault-injected）

- 机制：`PRAGMA journal_mode=DELETE`（隔离测试库临时切换）+ `PRAGMA max_page_count` 封顶 → 大行填充至容量 → **真实 SQLite `SQLITE_FULL`**。
- 实测 detail：填充写入停止于 `OperationalError: database or disk is full`；探测写入失败于同一错误类别；探测 nonce 未被接受（`probe NOT accepted during fault=True`）；种子行完好；integrity ok；解除上限后探测重试成功（DB 完全可用）；**宿主磁盘从未填满**（隔离文件 ~20 KB）。
- 诚实边界：物理成因（磁盘空间）为模拟；错误类别与 store 失败语义真实；`journal_mode=DELETE` 仅限该隔离测试库（生产为 WAL）。

### E8c — 测试调用层 rejected 映射（grade: test-harness-caller-contract）

实测 4 场景全部匹配：

| 场景 | 映射结果 | 期望 | 匹配 |
|---|---|---|---|
| duplicate-nonce | rejected / duplicate | rejected/duplicate | ✅ |
| fresh-nonce | accepted / None | accepted | ✅ |
| readonly-db | rejected / write_failure_fail_closed（`OperationalError: attempt to write a readonly database`） | 同 | ✅ |
| enospc-fault | rejected / write_failure_fail_closed（真实 `SQLITE_FULL`） | 同 | ✅ |

契约文本：`True→accepted`；`False`/`IntegrityError→rejected(duplicate)`；**任何其他 `sqlite3.Error→rejected(write_failure_fail_closed)`**。**测试专有，非生产调用层**（生产调用层行为未验证，属未授权后续工作）。

### E8a — 只读路径（保留，grade: evidence-grade-real-module）

异常逃逸（`OperationalError: attempt to write a readonly database`）、无已接受状态、无部分提交——与第二批一致，未重做判据。

### M1 — 旧表结构失败报告（回归场景 old-schema-db）

旧列结构 DB（`nonces(nonce,kid)` 单行）实测：**3/3 检查显式 FAIL**（V1 schema `{'nonces': ['nonce','kid'], 'idem': []}`、nonce_rows=1≠5；V2/V3 标记 unusable FAIL）、`evidence.json` 完整写出、exit 1——**不再崩溃、不再静默、不缺报告**。其余四类坏快照（空/损坏/错数据/截断）仍全部 3/3 FAIL，valid-control 0/3 FAIL（PASS）。

## 3. 运行事实与快照哈希（P-C4 实测样例）

- `run`：`run_id=local-20261202T024116Z`（本地运行显式标注）、`run_event=manual-local`、`commit_sha=local-uncommitted`、`python_version=3.13.14`、`sqlite_version=3.53.1`、`platform=win32`、`expected_base_commit=e006e1523f5589a8a393435259b96e9ffc099a93`
- `snapshot`：`sha256=5c4ced9ad2cf890f9a9561bc6d2bd74eddc5b6c7b9f569b9416f15c00523fecb`、20,480 字节、机制 `VACUUM INTO`
  - *订正（R-C6，GPT-WB-20261202-20）：本节原写快照 SHA `056ef646…`，与归档证据 `LOCAL_FULL_EVIDENCE.json` 实际记录的 `5c4ced9a…` 不一致。原因：初稿取自第三批开发期间的一次中间运行，而最终归档的 JSON 出自其后另一次完整复跑（两次合成本地运行的快照因时间戳行不同而哈希不同，均为 20,480 字节、5 nonce、全部用例 PASS）。现已订正为归档值，以归档 JSON 为准；中间运行快照未归档、不可复核，作废。*
- 冻结模块运行期复核：`sha256_locked_match=true`（`61655d32…`）、依赖 `638822e8…` 匹配、表列与 `synchronous=2(FULL)` 断言通过

## 4. 开发过程中发现并修复的问题（全部复跑确认）

1. E8c 期望解析笔误（`accepted` 无 `/` 分隔）→ `partition("/")` 修复。
2. 进度处理器注入方案异常被 sqlite3 包装为 `interrupted`，证据表述不诚实 → 改为 `max_page_count` 封顶产生**真实 `SQLITE_FULL`**，证据如实。
3. `max_page_count` 编辑笔误（f-string 断行/参数顺序）→ 修正。
4. 编辑器误替换 `class Case:` 定义 → 当场发现并恢复。
5. M6 死代码 `joined_child` 删除。
