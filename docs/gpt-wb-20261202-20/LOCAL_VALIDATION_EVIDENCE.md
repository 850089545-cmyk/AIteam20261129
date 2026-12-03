# 本地合成验证证据摘要（GPT-WB-20261202-20 第四批）

- 执行时间：2026-12-02（UTC，第四批整改后重跑）
- 环境（evidence.json `run` 字段实测）：Python 3.13.14、SQLite 3.53.1、平台 win32（本地；workflow 侧 pin Python 3.11 + ubuntu，云端结果待执行后取得）
- 数据：全部合成（运行时提供的 TEST_SECRET 派生），无生产密钥、无真实业务数据、无网络、无付费资源
- 机器可读证据：本目录 `LOCAL_FULL_EVIDENCE.json`（9,761 B，SHA-256 `557c25d5…`）/ `LOCAL_JOBB_EVIDENCE.json`（1,614 B，`79a59762…`）/ `LOCAL_NEGATIVE_CONTROLS.json`（1,626 B，`6e10cc02…`），LF 行尾；**三份证据内均无密钥材料**（已扫描确认）

## 1. 结果总览

| 套件 | 命令（TEST_SECRET 经环境提供） | 结果 | 退出码 |
|---|---|---|---|
| full 档 | `--profile full --out-dir … --fail-nonzero` | **11/11 PASS** | 0 |
| core 档 | `--profile core …` | **9/9 PASS** | 0 |
| Job B | `--verify-against …/snapshot.db --expected-nonce-count 5 …` | **3/3 PASS** | 0 |
| 反向控制 | `--negative-controls --expected-nonce-count 5 …` | **6/6 PASS** | 0 |

## 2. E8 最终闭合证据（R-B0 / R-B1）

E8b（`mechanism-simulation-fault-injected`）实测关键字段：

- `journal_mode_at_fault = "wal"` —— **R-B0 生效**：全程保持生产一致的 WAL 模式，无 DELETE 切换；
- 填充写入停止于 `OperationalError: database or disk is full`（真实 SQLITE_FULL）；探测写入同一错误类别；探测 nonce 未被接受；种子行完好；integrity ok；
- **R-B1 (i)**：`multi_tx_error = "OperationalError: database or disk is full"`，多行事务（BEGIN IMMEDIATE + 2 大行）在 SQLITE_FULL 处中止后 rollback，multi 行零残留、fill 行计数不变 —— 多行原子性断言通过；
- **R-B1 (ii)**：解除封顶后探测 nonce 接受一次、同 nonce 重放返回 `False` —— 恢复后语义断言通过；
- 宿主磁盘从未填满（隔离文件 ~20 KB）；detail 与 `mechanism` 字段均注明 "WAL mode kept, R-B0"。

E8a：只读路径保留，detail 已按 M-B2 改为 "no accepted state"。E8c：4 场景映射全部匹配，不变。

## 3. R-C3 密钥实现验证

- 无 TEST_SECRET 环境运行脚本：立即 stderr 明确报错并退出（无硬编码回退）——实测通过；
- 设置 TEST_SECRET 后全部套件正常运行；
- 提交前安全扫描（R-C7，结果留痕于提交说明）：**【订正指引 R-21 / D-C3-1】** 本节扫描为断言式，无工具/命令/原始输出；第 2 项“0 处”声称与本文件下方的旧值原文自相矛盾（39470aea 时点实为 1 处）。已于 21 批次以具名工具重扫并存证：
  1. `TEST_SECRET` 硬编码赋值字面量（引号形式）：可执行代码层 **0 处**；
  2. 旧固定合成值（52 字符带连字符，SHA-256 前 16 位 `ece765ac290799cc`；原文已于 21 批次从本文件删除——本行原引旧值全文，39470aea 时点实为 1 处，位于本文件本行）；
  3. `token_hex`：【订正 M-20-A-3】第四批 17 文件内共 **12 处**（原写“共 4 处”计数不实；均非密钥值）；
  4. 证据 JSON 内密钥材料：**0 处**；
  5. 平台 secret scanning / push protection：仓库未建，建库后核查（R-C7 后置项）。

## 4. 运行事实与快照哈希（P-C4）

- `run`：本地运行显式标注（`local-*` / `manual-local` / `local-uncommitted`）、`python_version=3.13.14`、`sqlite_version=3.53.1`、`platform=win32`、`expected_base_commit=ccc536914ccaf5209428584abce683bc95550358`（已按 P-C4 更新责任更新为第四批基准）
- `snapshot`：`sha256=d390fbb75637677c20b3cdfb4b4cfea8a86a19606b211f160917b2eae52fe591`、20,480 字节、机制 `VACUUM INTO`（与归档 `LOCAL_FULL_EVIDENCE.json` / `LOCAL_JOBB_EVIDENCE.json` 双侧实算一致）
- 冻结模块运行期复核：`sha256_locked_match=true`（`61655d32…`）、依赖 `638822e8…` 匹配、表列与 `synchronous=2(FULL)` 断言通过

## 5. 跨运行检索 workflow（R-C1，静态验证）

`sqlite-v1-crossrun-retrieval.yml` 本轮仅静态验证（YAML 结构、权限声明、四道 Gate 逻辑走查），**未触发任何云端运行**（授权禁止）。四道 Gate：源运行元数据校验（API）→ run-id 定向下载 → SHA-256/身份校验 → 真实模块恢复验证；任何失败显式 FAIL 不回退。云端实测证据属 Muse §9 清单第 7 项，待授权执行后取得。
