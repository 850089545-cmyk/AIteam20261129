# GPT-WB-20261202-10 CI 证据归档（供 Muse/北北独立复审）

- 验收基准 commit：`a0c74e111a6f1a8deea94fb0ca0c87dc26dde4db`
- 仓库：`850089545-cmyk/AIteam20261129`
- 测试分支：`automation/v24-review-integration`
- 证据来源：GitHub 公开 check-run annotations API（非本地推定）

## 1. Run / Job 状态（PR #7 `get_check_runs` 回读）

```
Run 46760519449 (push)
  queue  job 143047560178  completed / skipped
  verify job 143047558296  completed / success  22:30:54Z -> 22:31:05Z
  stress job 143047557641  completed / success  22:30:53Z -> 22:31:11Z

Run 46760530959 (pull_request)
  queue  job 143047768589  completed / skipped
  verify job 143047766880  completed / success  22:31:14Z -> 22:31:32Z
  stress job 143047766450  completed / success  22:31:13Z -> 22:31:33Z
```

## 2. verify job annotations（check-runs/143047558296/annotations 原文）

```
[notice] verify-meta
commit=a0c74e111a6f1a8deea94fb0ca0c87dc26dde4db run=46760519449 event=push python=Python 3.11.18 rounds=3 cases_per_round=215 total=645

[notice] verify-round-1
round=1 TOTAL: 170 cases across 6 modules | failed modules: none V24 TOTAL: 45 cases across 1 module(s) | failed modules: none

[notice] verify-round-2
round=2 TOTAL: 170 cases across 6 modules | failed modules: none V24 TOTAL: 45 cases across 1 module(s) | failed modules: none

[notice] verify-round-3
round=3 TOTAL: 170 cases across 6 modules | failed modules: none V24 TOTAL: 45 cases across 1 module(s) | failed modules: none

[notice] verify-done
all 3 rounds passed with zero failures

[warning] (GitHub Actions 平台)
Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/setup-python@v5.
```

## 3. stress job annotations（check-runs/143047557641/annotations 原文）

```
[notice] stress-meta
commit=a0c74e111a6f1a8deea94fb0ca0c87dc26dde4db run=46760519449 event=push python=Python 3.11.18 concurrency_runs=100 regression_runs=10

[notice] stress-summary
SUMMARY: concurrency=100/0 failed, regression=10/0 failed, zero_failures=True, sha256=60da596106e37432

[warning] (GitHub Actions 平台)
Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/setup-python@v5.
```

## 4. 功能文件 blob SHA 未变（写入前后对比）

| 文件 | 基线（写入前） | 最终（写入后） |
|---|---|---|
| `scripts/review_queue.py` | `b7d9313f46aee5c7b5b95cc3742e3a7ae924a492` | `b7d9313f46aee5c7b5b95cc3742e3a7ae924a492` |
| `scripts/ai_team_v24_test.py` | `669dead00e23c4def6113a5a972a21bd0be1c944` | `669dead00e23c4def6113a5a972a21bd0be1c944` |
| `scripts/run_stress_validation.py` | `ef693fbb37da0abc274c73e6b43ecb1f3ede9259` | `ef693fbb37da0abc274c73e6b43ecb1f3ede9259` |

两次 commit 的 `files` 列表均仅含 `.github/workflows/ai-team-poll.yml`：
- `505fec5f`：`+69 / -5`
- `a0c74e11`：`+19 / -7`

## 5. 不可读证据（明确标注，不得推定）

| 项 | 实测 | 处理 |
|---|---|---|
| job 日志正文 | `GET .../actions/jobs/{id}/logs` → `403 Must have admin rights to Repository.` | 未绕过；不据此推定通过 |
| check-run output | `title=null, summary=null, text=null` | 未据此推定通过 |
| step summary HTML | 公开页面 HTML / 嵌入 JSON 中均无摘要内容 | 未据此推定通过 |
| 平台数据时间 | 页面显示 UTC 22:27–22:31（2026-12-01Z），本地 CST 2026-12-02 06:27–06:31 | 时区差，如实记录 |

通过结论仅基于：公开 annotations 原文 + job conclusion + 功能文件 blob 未变。

## 6. 复现入口（供审核方自行核验）

```
https://api.github.com/repos/850089545-cmyk/AIteam20261129/check-runs/143047558296/annotations
https://api.github.com/repos/850089545-cmyk/AIteam20261129/check-runs/143047557641/annotations
https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46760519449
https://github.com/850089545-cmyk/AIteam20261129/actions/runs/46760530959
https://github.com/850089545-cmyk/AIteam20261129/commit/a0c74e111a6f1a8deea94fb0ca0c87dc26dde4db
```
