# Muse Mail 最小化测试——完整证据归档

- 归档时间：2026-12-02 03:21 CST
- 授权：GPT 正式裁决（Muse Mail 发送端验收通过；归档完整测试证据及运行记录；停止重复发送测试）
- 性质：**证据归档。** 以下记录为工具返回与独立核实的原文/原值，未做改写。时间均为 Asia/Shanghai（CST）。
- 测试邮件共 2 封，均按授权执行；此后未再发送任何测试邮件（2026-12-02 03:21 Gmail 复查：主题 `AI TEAM - MUSE MAIL TEST` 命中恰好 2 封）。

## 1. 邮箱与地址

| 项目 | 记录 |
|---|---|
| Muse Mail 邮箱 | `aiteam-review@muse.ai`，handle `aiteam-review`，创建于 2026-12-02 03:03 左右（`mailbox get` 核实：created_at 1796151785，name 北北） |
| 已验证地址 1 | `【个人邮箱 1，已隐去】`，ACTIVE（activated 1796151802） |
| 已验证地址 2 | `【个人邮箱 2，已隐去】`，ACTIVE（activated 1796152223，03:10:23） |
| 测试收件人 | `【个人邮箱 2，已隐去】`（用户本人已验证 Gmail） |

## 2. 阶段二 TEST 01（交互发送）

- 交办：2026-12-02 03:03，`mail.handoff`，conversation `a61dd577-7708-5da4-b1c4-73d6f22e14a7`，初态 `handed_off`。
- Worker 结果：发送成功，message_id `1516809418184253`，thread `1516809414850920`。
- 送达核实（Gmail 独立检索）：发件人“北北”<aiteam-review@muse.ai>，发送时间 2026-12-02 03:03:57 CST，Gmail message id `1a232fe04cfe5e67`，主题 `AI TEAM - MUSE MAIL TEST 01`，正文与授权三行一致，无附件。
- **批准卡：出现一次。** 原因：发送时收件 Gmail 尚未验证（当时 owners list 仅 iCloud 为 ACTIVE）；文档免批规则只针对已验证地址。该结果不能作为“已验证地址仍需批准”的证据。

## 3. 阶段三 TEST 02（云端定时发送，决定性）

- 定时任务：`muse-mail-test-02`（一次性 runonce，未修改 `muse-review-poll`），定于 2026-12-02 03:16:00 CST，超时 1800 秒，归属 goal:muse-automatic-review-project。
- 触发：run `2cb98deb-8a75-4656-bac6-645f8b3f67c4`，scheduled 03:16:00，started 03:16:38 CST。
- 交办：03:16:38 `mail.handoff`，conversation `95375888-4365-5f39-a130-c8f0ae7ede39`。
- Worker 结果：发送成功，message_id `1516832601515268`，thread `1516832598181935`；**本次发送没有出现人工批准卡**（交办后及核实后两次检查 `permissions.list_pending` 均为 0）。
- 送达核实（Gmail 独立检索）：发件人“北北”<aiteam-review@muse.ai>，发送时间 2026-12-02 03:17:17 CST，Gmail message id `1a2330a3818288b8`，主题 `AI TEAM - MUSE MAIL TEST 02`，正文三行与授权逐字一致，附件 0 个。
- 运行方式：云端定时调度，用户全程在 iOS 手机上，不依赖电脑开机。
- 任务停止：一次性任务触发后已消耗；`cron.list`（03:19）中已无该任务，`cron.remove` 返回 “schedule does not exist”；无法再次触发。

## 4. 成功判据

| 判据 | 结果 |
|---|---|
| 定时任务自动触发 | 通过 |
| 无需逐次人工批准 | 通过 |
| 邮件成功送达 | 通过 |
| 不依赖用户电脑开机 | 通过 |

结论：**Muse Mail 在本次测试条件下支持向已验证地址无人值守发送。**（GPT 已接受并裁决验收通过。）

## 5. 轮询运行记录（验收时状态）

- `muse-review-poll`（15 分钟只读轮询）持续运行，03:21 核实最近三轮全部成功：02:44:48（run `1b93530d`）、02:59:48（run `f3586960`）、03:14:48（run `b46bc1fe`），零错误，队列均为空。
- 轮询继续运行；v2.4 冻结不变。

## 6. 相关文件

- 最终报告：`MUSE_MAIL_TEST_FINAL_REPORT.md`
- 测试方案与执行记录：`MUSE_MAIL_MINIMAL_TEST_PLAN.md`
- 统一审核消息协议（草案，待 WorkBuddy 确认）：`REVIEW_MESSAGE_PROTOCOL.md`
- 四层防伪造机制隔离实现与单元测试：`antiforgery-impl/`
- 邮件防伪造设计：`EMAIL_ANTIFORGERY_DESIGN.md`
- Gmail 研究关闭证据：`GMAIL_PREAPPROVAL_EVIDENCE_ARCHIVE.md`、`GMAIL_PREAPPROVAL_PROBE_RESULT.md`
- 当日日志：`~/memory/2026-12-02.md`
