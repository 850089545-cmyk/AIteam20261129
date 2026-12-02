# E1/E2 插桩副本差异清单与证据效力分级标注（GPT-WB-20261202-17）

> **授权第 5 点的落地文档**：E1/E2 必须明确标注**机制模拟验证**，不得冒充生产宿主验证。
> 本文件随 E1–E8 证据一并提交，供 Muse 复审核对被测副本与冻结参考实现的差异。

## 1. 证据效力分级总表

| 用例 | 被测对象 | evidence_grade | 效力声明 |
|---|---|---|---|
| E1（`BEGIN IMMEDIATE`→`INSERT` 窗口崩溃） | **插桩副本** | `mechanism-simulation` | 只证明事务机制正确性：窗口内 kill -9 后无部分状态残留。**不是**生产宿主崩溃测试 |
| E2（`INSERT`→`COMMIT` 窗口崩溃） | **插桩副本** | `mechanism-simulation` | 同上 |
| E3–E8、重建演练 | 冻结参考实现（`sqlite_v1_inject.py` 中 `register_nonce` / `register_idem` / VACUUM INTO 快照） | `evidence-grade-frozen-reference` | 冻结语义原样运行 |
| Job B（V1–V3 跨 runner 恢复/重放） | 恢复自 artifact 的合成快照 | `evidence-grade-frozen-reference` | 快照恢复行为验证 |

## 2. 插桩副本与冻结参考实现的差异清单（完整性声明）

插桩副本 = 冻结参考实现 + **且仅**以下两处注入，其余逐字节相同：

| # | 注入点 | 注入内容 | 目的 |
|---|---|---|---|
| 1 | `BEGIN IMMEDIATE` 与 `INSERT` 语句之间 | `time.sleep(delay_hook)`（可控延迟），随后父进程对宿主 `SIGKILL` | 制造 E1 窗口：事务已开始、行未写入 |
| 2 | `INSERT` 与 `COMMIT` 语句之间 | 同上 | 制造 E2 窗口：行已写入但事务未提交 |

- 注入仅存在于 `sqlite_v1_inject.py` 的 `crash_mid_transaction()` 子进程路径（`CHILD_CODE`）；主验证路径（E3–E8）不经过任何注入代码。
- 子进程在窗口入口处写 marker 文件，父进程确认 marker 后 `SIGKILL`——保证崩溃时刻确实落在窗口内（可复核）。
- 差异清单即本表；证据 JSON 中每个用例的 `evidence_grade` 字段与本表一一对应，**workflow 步骤名与 `$GITHUB_STEP_SUMMARY` 重复声明该分级**。

## 3. 与生产宿主验证的边界（不得混淆）

| 维度 | V1 验证了 | V1 **未**验证 |
|---|---|---|
| 崩溃窗口 | 事务原子性机制（插桩副本） | 生产宿主进程崩溃/OOM/断电的真实时序 |
| 持久性 | `.backup`/`VACUUM INTO` 快照 + 恢复流程 | 云磁盘/宿主的持久性与在线率 |
| 重放 | UNIQUE 约束拒绝 + fail-closed 契约 | 生产接收端端到端链路（联调属第 3 批） |
| 新鲜度 | E7 旧快照恢复 fail-closed + 告警 | 24h 窗口在生产节拍下的实际暴露 |

「机制在云端隔离环境工作」≠「生产部署已验证」。生产部署批准属第 3 批（C-5/C-8），本轮不涉及。

## 4. 残余竞态标注（Muse §3.4）

接收端注册 idem 与审核方写 verdict 之间的秒级窗口内 DB 丢失 → 重建漏键。重建演练中：窗口内消息标记「未知」并**重新走验证流程而非默认接受**；该残余竞态的书面接受属 C-5（第 3 批），本轮仅标注。

## 5. 快照规范暂定声明

每小时 1 次、保留 31 份（24 小时 + 7 日）为 **C-4 暂定规范**，本轮授权明示**不代表批准生产部署或接受重放风险**。证据 JSON 顶层 `snapshot_policy_note` 字段固化此声明。
