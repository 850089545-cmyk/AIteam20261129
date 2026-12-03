# 本地合成数据验证证据（GPT-WB-20261202-18）

- 环境：本机 Python 3.x / SQLite 3（Windows），`--fail-nonzero` 全程启用。
- 数据：**仅合成**（`TEST_SECRET` 派生），无生产密钥、无真实业务数据、无网络、无付费资源。
- 执行命令（均在 `automation/sqlite_v1_staging/` 下）：
  1. `python -m py_compile sqlite_v1_inject.py`
  2. `python sqlite_v1_inject.py --profile core --out-dir /tmp/v1core --fail-nonzero` → `CORE EXIT=0`，7/7
  3. `python sqlite_v1_inject.py --profile full --out-dir /tmp/v1full --fail-nonzero` → `FULL EXIT=0`，9/9
  4. `python sqlite_v1_inject.py --verify-against /tmp/v1full/snapshot.db --expected-nonce-count 5 --out-dir /tmp/v1verify --fail-nonzero` → `VERIFY EXIT=0`，3/3
  5. `python sqlite_v1_inject.py --negative-controls --expected-nonce-count 5 --out-dir /tmp/v1neg --fail-nonzero` → `NEG EXIT=0`，5/5

> 说明：core 档为中间检查（7/7），最终以 full 档为准。验证中修复了三处脚本自身缺陷：
> ① `verify_snapshot` 返回 tuple（尾随逗号）；② 损坏 DB 的 `integrity_check` 抛异常而非返回 False；
> ③ V3 曾直接写原快照（已改为副本）。修复后全部重跑通过。

---

## 1. full 档：9/9 PASS

```
[PASS] E3-post-commit-crash-persisted  (grade=evidence-grade-real-module)
[PASS] E4-normal-restart-persists-all  (grade=evidence-grade-real-module)
[PASS] E5-eight-process-nonce-contention  (grade=evidence-grade-real-module)
[PASS] E6-eight-process-idem-contention  (grade=evidence-grade-real-module)
[PASS] E7-stale-restore-observed-alert  (grade=evidence-grade-real-module)
[PASS] E8-write-failure-failclosed  (grade=evidence-grade-real-module)
[PASS] REBUILD-idem-from-review-json-noncerebuilt-labeled  (grade=evidence-grade-real-module)
[PASS] E1-crash-BEGIN-IMMEDIATE-to-INSERT  (grade=mechanism-simulation-instrumented-copy)
[PASS] E2-crash-INSERT-to-COMMIT  (grade=mechanism-simulation-instrumented-copy)
SUMMARY: {'total': 9, 'passed': 9, 'failed': 0}
```

证据文件：`LOCAL_FULL_EVIDENCE.json`（SHA-256 `a7653739a653bf856d119a6cd6fc56eacc8209b6acb099e033bd4c8c859402d7`）。

### 1.1 关键字段复核

| 字段 | 实测值 |
|---|---|
| `frozen_module.sha256` | `61655d32621dbceb349746567fd340ec7a77307afd6022e03447bb89b5cb99aa` |
| `frozen_module.sha256_locked_match` | `true` |
| `frozen_module.dependency_sha256` | `638822e892b8999fb917dd510a9add3680458aa24ba3b79a37c579ea2ab15d14` |
| `frozen_module.table_columns.nonces` | `['nonce','kid','task','review_round','registered_at']`（真实模块） |
| `frozen_module.table_columns.idem` | `['k','record','accepted_at']`（真实模块） |
| `frozen_module.pragmas` | `journal_mode=wal`、`synchronous_code=2`、`synchronous_is_FULL=true` |
| `snapshot_mechanism.selected` | `VACUUM INTO` |
| `snapshot.db` | 20,480 字节，SHA-256 `be41bf8f3b2e8de606c7a5673489fbb5af7b3f1e860441f8eb04547a93631cd7`，5 个 nonce |

### 1.2 S4 窗口与 delay_hook 实测

| 用例 | window | marker_enter.t | marker_armed.t | 实测延迟 | 设定 delay |
|---|---|---|---|---|---|
| E1 | `begin-insert` | 1796176292.930218 | 1796176293.2320976 | 0.3019s | 0.30s |
| E2 | `insert-commit` | 1796176293.6690104 | 1796176293.970621 | 0.3016s | 0.30s |

两例崩溃后无部分行、integrity ok、nonce 可重新提交。

### 1.3 S6 E7 观测告警

```
E7 alert = {
  "alert": "nonce_forgotten_by_stale_restore",
  "freshness_window_hours": 24,
  "observed_forgotten_count": 2,
  "observed_forgotten_sample": ["7fcb7b89…", "e51b646f…"],
  "observed_retained_count": 5,
  "snapshot_sha256": "33a97b2d907ce07e2a2f445bfc05338c7a5adc322bc1831b0b981d43c46c9239",
  "action": "re-verification required for forgotten nonces (fail-closed at protocol layer)"
}
no_loss_control_alert = null
```

告警字段全部来自观测差集；无损失对照组不产生告警（证明非预设）。

---

## 2. Job B：3/3 PASS

```
[PASS] V1-snapshot-real-module-schema-and-exact-count  (grade=evidence-grade-real-module)
[PASS] V2-restore-replay-rejected-and-unknown-accepted  (grade=evidence-grade-real-module)
[PASS] V3-observed-nonce-set-matches-expected-no-silent-loss  (grade=evidence-grade-real-module)
SUMMARY: {'total': 3, 'passed': 3, 'failed': 0}
```

证据文件：`LOCAL_JOBB_EVIDENCE.json`（SHA-256 `ce69147fd5c5e7eb9fd462a0d8062db85168a9eaa5e86c57cdf28246e955cd42`）。

V1 细节：`frozen_sha_match=true, file_nonempty=true, schema=真实列名, integrity=true, nonce_rows=5 (expected 5)`。
V2 细节：`known nonce replay rejected=true, unknown accepted=true, idem hit rejected=true, nonces after=6`。
V3 细节：`observed=5, missing=[], extra=[], alert=null, all expected nonces rejected=true`。

---

## 3. 反向控制：5/5 PASS（S2 反例证据）

```
[PASS] empty-db expected=FAIL failed checks=3/3
[PASS] corrupt-db expected=FAIL failed checks=3/3
[PASS] wrong-data-db expected=FAIL failed checks=3/3
[PASS] truncated-db expected=FAIL failed checks=3/3
[PASS] valid-control expected=PASS failed checks=0/3
SUMMARY: {'total': 5, 'passed': 5, 'failed': 0}
```

证据文件：`LOCAL_NEGATIVE_CONTROLS.json`（SHA-256 `5c0e354c66a1a4ef8d41d9a7ff54b4681d2ffbcc5c815e3f4c143c019ffad01b`）。

结论：空库、损坏、错数据、截断四类坏快照**全部**使 Job B 检查失败；有效快照通过。恒真断言问题已消除，且错误必然导致失败。

---

## 4. 边界声明

- 以上均为**本地合成数据机制验证**，不是云端/生产宿主验证。
- 未注册 workflow、未上传 artifact、未触发任何 GitHub Actions run、未创建云资源、未购买服务。
- 真实冻结模块仅以 SHA 锁定逐字节副本引用，**未修改原文件**。
- 已验收 F6 内容未改、main 未改、PR #7 未合并。
- 本轮完成后**停止写入**，等待 Muse 独立审核与 GPT 裁决。
