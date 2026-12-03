# MUSE-21 修订文字 R-1、R-2、R-3（供 WorkBuddy 执行 WB-28）

**来源：** MUSE-21 审核报告（GPT-20261203-MUSE-21）§8.1，逐字转录。
**审核报告：** `~/workspace/audit-v24-plan-review/AUDIT_24MUSE21_WB27_READINESS_REVIEW.md`（46,701 字节）
**修订对象：** WB-27 受控测试就绪规范 V3.3（commit `31d8f18f48ec4eba4597b37dbab6c302eca8f0fe`，分支 design/cloud-hub-grok，文件 `docs/gpt-20261203-WB-27/CONTROLLED_TEST_READINESS_V3_3.md`）
**修订方式：** WorkBuddy 按以下文字修订 WB-27 文档，形成 WB-28；三项修订均为文档订正，不涉及架构变更，无须另行全面审核。
**阻断项：** R-CAS-01、P-D3-BLOCK、P-M1-BLOCK（条件性）均保持 OPEN。

---

## 修订 R-1：WB-27 §2 扫描处置矩阵重命名（纠正 O-1~O-4 编号冲突）

**问题：** WB-27 §2 的“O-1~O-4”重用了 MUSE-16/17 观察项 O-1~O-4 的编号，但 O-2/O-3/O-4 主题完全不同，将导致后续引用混淆。

- WB-27 O-1（SENDING 跳过）与 MUSE-16/17 O-1（SENDING 跳过规则）主题相同，编号一致，正确。
- WB-27 O-2（CLAIMING 跳过 + fence 校验）与 MUSE-16/17 O-2（nonce 载荷位置：POST 请求体 vs 出库文件）主题完全不同，编号冲突。MUSE-16/17 O-2 已由 V3.3 D-1 §2.2 解决，与 WB-27 O-2 无关。
- WB-27 O-3（QUEUED 允许 claim）与 MUSE-16/17 O-3（V3.1 §0.2 摘要表“TC-D1-01~09”引用笔误）主题完全不同，编号冲突。
- WB-27 O-4（终态及已消费 attempt 恒跳过）与 MUSE-16/17 O-4（TIMED_STATES / TIMEOUT_TARGET 未正式定义）主题完全不同，编号冲突。

**修订文字（按此执行）：**

将 WB-27 §2 全文中的编号“O-1”“O-2”“O-3”“O-4”分别改为“SCAN-1”“SCAN-2”“SCAN-3”“SCAN-4”，并在 §2.1 开头增加以下声明（逐字）：

> “本节 SCAN-1~SCAN-4 为全量扫描处置矩阵的编号，与 MUSE-16/17 观察项 O-1~O-4 无对应关系（仅 SCAN-1 的主题与 MUSE-16/17 O-1 相同，均为 SENDING 跳过规则；SCAN-2/SCAN-3/SCAN-4 分别为 CLAIMING、QUEUED、终态的扫描处置，与 MUSE-16/17 O-2（nonce 载荷位置）、O-3（V3.1 摘要表笔误）、O-4（TIMED_STATES/TIMEOUT_TARGET 未定义）无关）。引用时须用 SCAN 编号，不得简写为 O 编号。”

同时，将 WB-27 §0 摘要表 N-1 行、§2.2 表头、§2.3、§5.2 第 2 条、§8.3 第 3 项中的“O-1~O-4”“O-1”“O-4”等引用同步改为“SCAN-1~SCAN-4”“SCAN-1”“SCAN-4”。

**修订后效力：** 扫描处置矩阵内容不变，仅编号纠正；MUSE-16/17 O-1~O-4 的引用恢复唯一性。

---

## 修订 R-2：WB-27 §3.4 C-1~C-5 对应表订正（以 MUSE-19 原文为准）

**问题：** WB-27 §3.4 沿用 V3.2 §8 的推断主题（nonce 键名、标识映射、用例计数、T18 联合规范、状态/超时/核查），与 MUSE-19 原文（MUSE-18 C-1~C-5）不符。正确关系为：C-1~C-5 是 MUSE-18 对 WB-23 的条件（计数、巡检、O-1/O-2/O-4、T18 操作者、自述笔误）；M-1~M-6 是 MUSE-19 对双方一致性的条件（nonce 格式、标识对齐、映射表、T18 单一版本、超时表、运行记录方法）。两套编号不得混淆。

**修订文字（按此替换 WB-27 §3.4 全表）：**

将 WB-27 §3.4 全表替换为下表（逐字）：

| 编号 | 实际主题（MUSE-19 原文，MUSE-18 C-1~C-5） | 承载章节 | 状态 |
|---|---|---|---|
| C-1 | 修正 WB-23 §9.2 计数错误（§6 为 30 非 31；编号用例总数 77 非 78+） | V3.3 §4（D-3，133 计数）+ 本稿 §3（逐条映射表） | 已解决（133 计数独立验证正确；WB-23 §9.2 表格为历史记录，不再引用） |
| C-2 | 补齐 C-1 巡检可靠性测试用例（漏跑检测、补偿扫描、告警） | V3.1 TC-C1-01~06（6 例）+ 本稿 §3.1 映射 | 已解决（V3.1 TC-C1-01~06 已覆盖三类） |
| C-3 | 落实 MUSE-16/17 观察项 O-1、O-2、O-4 | O-1：本稿 §2（SCAN-1，内容正确）；O-2：V3.3 §2.2（已解决）；O-4：须补定义（见 R-3） | 部分解决（O-1/O-2 已解决；O-4 待 R-3） |
| C-4 | 澄清 T18 执行操作者与 Grok 运行记录核查方法 | V3.2 §5.2（操作者）+ V3.3 §7（D-6，查询入口） | 已解决 |
| C-5 | 修正 WB-23 文档“本轮不上传”自述 | WB-23 为历史记录；V3.3 §10.2 / 本稿 §8.2 表述准确 | 已解决（实质；WB-23 文本保留） |

并在表下增加以下声明（逐字）：

> “上表以 MUSE-19 完整报告原文（MUSE-20 已随邮件附上）为准。V3.2 §8 / 本稿原 §3.4 的推断主题（nonce 键名、标识映射、用例计数、T18 联合规范、状态/超时/核查）实际为 M-1~M-6 的主题，与 C-1~C-5 无关，特此纠正。两套编号不得混淆。”

**修订后效力：** C-1~C-5 对应关系以 MUSE-19 原文为准；MUSE-20 §3.4 的状态结论（8 项已解决、M-4 待采纳、C-3/M-3 部分解决）继续有效。

---

## 修订 R-3：补 TIMED_STATES 与 TIMEOUT_TARGET 形式化定义（解决 MUSE-16/17 O-4）

**问题：** V3.1 §3.5 伪代码引用的 TIMED_STATES 与 TIMEOUT_TARGET 未正式定义（MUSE-16/17 O-4，自 MUSE-15 遗留）；V3.2 §6.3 超时表定义了实质内容，但标识符本身未形式化定义；WB-27 §2 亦未补该定义。

**修订文字（按此增补为 WB-27 §2.4，或 V3.4 附录）：**

> **§2.4 TIMED_STATES 与 TIMEOUT_TARGET 形式化定义（补 MUSE-16/17 O-4）**
>
> **TIMED_STATES**（定时状态集合，V3.1 §3.5 伪代码引用）：指具有超时上限的非终态集合，即 `TIMED_STATES = {CLAIMING, SENDING, REQUEST_ACCEPTED, REQUEST_REJECTED, EXECUTING, RESULT_UNKNOWN}`。QUEUED（无独立超时，由巡检心跳覆盖）与 NEEDS_GPT_DECISION（无自动超时，人工门控）不在该集合内；三终态（EXECUTED_SUCCESS、EXECUTED_FAILED、CANCELLED）亦不在该集合内。
>
> **TIMEOUT_TARGET**（超时目标映射，V3.1 §3.5 伪代码引用）：指从定时状态到超时后目标状态的映射，即 `TIMEOUT_TARGET = {CLAIMING → RESULT_UNKNOWN（经 T30，fence 旧 epoch，不回 QUEUED）, SENDING → RESULT_UNKNOWN（经 T7）, REQUEST_ACCEPTED → RESULT_UNKNOWN（经 T13）, REQUEST_REJECTED → NEEDS_GPT_DECISION（经 T16）, EXECUTING → RESULT_UNKNOWN（经 T14）, RESULT_UNKNOWN → NEEDS_GPT_DECISION（经 T15）}`。超时判定严格用 `timeout_at` 绝对时刻，大于才触发；收到可信回传重置 `timeout_at`；超时只迁移+停止，绝不重发。
>
> 上述定义与 V3.2 §6.3 全 11 态超时表一致；如有冲突，以 V3.2 §6.3 超时表为准。

**修订后效力：** MUSE-16/17 O-4 关闭；V3.1 §3.5 伪代码的两个标识符有明确定义；C-3 的 O-4 部分就此解决。

---

## 执行检查清单（WB-28 完成后自查）

- [ ] R-1：WB-27 §2 的 O-1~O-4 已全部改为 SCAN-1~SCAN-4；§2.1 开头已增加逐字声明；§0 摘要表 N-1 行、§2.2 表头、§2.3、§5.2 第 2 条、§8.3 第 3 项的引用已同步改为 SCAN 编号；全文无残留“O-1~O-4”扫描矩阵引用。
- [ ] R-2：WB-27 §3.4 全表已替换为上表（逐字）；表下已增加逐字声明；C-1~C-5 主题与 MUSE-19 原文一致。
- [ ] R-3：TIMED_STATES 与 TIMEOUT_TARGET 定义表已增补（WB-27 §2.4 或 V3.4 附录）；定义与 V3.2 §6.3 超时表一致。
- [ ] 三项阻断项 R-CAS-01、P-D3-BLOCK、P-M1-BLOCK（条件性）均保持 OPEN。
- [ ] 仅修订文档，未实施代码、未修改 main、未调用 Webhook、未运行测试、未执行正式业务。
