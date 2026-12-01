# 自动化错误记录

只追加，不删除。每行格式：`- UTC时间 | 错误原因`。连续 3 次失败后 `health.json` 会置 `paused=true`，所有扫描暂停，需人工确认后恢复。单次运行内不重试。

暂无错误记录。
- 2026-11-30T08:22:00Z | task=tasks/zz-selftest-prompt-v2-fail.md | worker=workbuddy-hourly-01 | reason=boundary_blocked: task asks to modify .github/workflows/, refused
- 2026-12-01T07:31:00Z | task=tasks/zz-selftest-claim-recovery.md | worker=workbuddy-hourly-01 | reason=recovered_after_execute: v2.2 selftest, residual future-ts claim renewed then released, task body NOT executed (no failure count)
