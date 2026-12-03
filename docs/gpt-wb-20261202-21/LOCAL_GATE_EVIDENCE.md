# 本地门禁实测证据摘要（GPT-WB-20261202-21 第五批：D-C1-1 / D-C1-2）

- 执行时间：2026-12-02（第五批整改后实测）
- 授权：GPT-WB-20261202-21（Muse 最终报告 `AUDIT_20A_CLOSING_ACCEPTANCE.md`，commit `746401e9`，阻断项 D-C1-1 / D-C1-2）
- 机器可读证据：本目录 `LOCAL_GATE_EVIDENCE.json`（16 场景全符合预期）
- 执行环境：Windows / Git Bash（bash + sha256sum 实际执行）；Python 直接调用
- **诚实标注：本轮为本地门禁实测（合成 API 样本 + 真实 shell 执行），不是云端验证；未触发任何 GitHub Actions 运行。云端执行仍须 GPT 另行授权。**

## 1. D-C1-1：Gate 1 改用 artifacts 列表端点（10 场景，正 2 / 反 8）

**修复内容**：`sqlite-v1-crossrun-retrieval.yml` Gate 1 不再引用单 run 端点从不返回的 `artifacts_count` 字段；新增第二次 API 调用 `GET /repos/{owner}/{repo}/actions/runs/{id}/artifacts`，校验逻辑抽入 `gate1_source_run_check.py`（workflow 与测试共用同一份代码）：
- 源运行：`status=completed`、`conclusion=success`、`head_sha == expected_head_sha`（可选 `expected_workflow_name` 身份断言，O-C1-1 纵深防御）；
- artifacts 列表：`total_count >= 1`（数量）→ 至少一个 `name == sqlite-v1-synthetic-artifacts`（身份）→ `expired == false`（有效期，7 天窗口）→ `workflow_run.id == source_run_id`（源运行关联）。

**合成样本依据（符合真实 API 结构，非虚构形状）**：
- 单 run 端点响应字段集逐字取自 run `46797978007` 的真实响应（2026-12-02 现场抓取；**该响应无 `artifacts_count` 字段**——即 D-C1-1 根因的再次确认）；
- artifacts 列表端点顶层 `{total_count, artifacts[]}` 取自同 run 真实响应；artifact 对象字段（`id`/`name`/`size_in_bytes`/`url`/`archive_download_url`/`expired`/`created_at`/`updated_at`/`expires_at`/`digest`/`workflow_run{id,repository_id,head_repository_id,head_branch,head_sha}`）依据 docs.github.com 2022-11-28 schema 官方示例（2026-12-02 取回）。本仓库现有运行均无 artifact（total_count=0），故非空样本以文档 schema 为准，如实标注。

**正反向实测**（harness `tests/test_gate1_gate3_local.py` 实际运行门禁代码，断言退出码）：

| 场景 | 预期 | 实测 |
|---|---|---|
| G1-P1 有效样本（真实响应形状，**无 artifacts_count 字段**） | exit 0 | exit 0 ✅ |
| G1-P2 可选 workflow 名断言匹配 | exit 0 | exit 0 ✅ |
| G1-N1 artifact 过期（expired=true） | exit 1 | exit 1 ✅ |
| G1-N2 artifact 名不匹配 | exit 1 | exit 1 ✅ |
| G1-N3 源运行关联错误（workflow_run.id ≠ source_run_id） | exit 1 | exit 1 ✅ |
| G1-N4 total_count=0 | exit 1 | exit 1 ✅ |
| G1-N5 源运行 conclusion=failure | exit 1 | exit 1 ✅ |
| G1-N6 head_sha 不匹配 | exit 1 | exit 1 ✅ |
| G1-N7 workflow 名断言不匹配 | exit 1 | exit 1 ✅ |
| G1-N8 workflow_run 对象缺失（关联未知） | exit 1 | exit 1 ✅ |

## 2. D-C1-2：裸文件名清单 + Gate 3 / Job B 校验路径实测（6 场景）

**修复内容**：主 workflow Job A 清单生成改为 `working-directory: build/v1` + `sha256sum snapshot.db > SHA256SUMS`（裸文件名条目，匹配 upload-artifact@v4 以最小公共祖先 `build/v1` 为根的扁平下载布局）；Gate 3（`cd retrieved && sha256sum -c SHA256SUMS`）与 Job B（`cd build/v1 && sha256sum -c SHA256SUMS`）命令不变，经实测在新清单下正确工作。

**实测**（在模拟扁平布局中实际执行 workflow 原文 shell 命令；合成快照 SHA-256 见 JSON `gate3_synthetic_snapshot_sha256`）：

| 场景 | 预期 | 实测 |
|---|---|---|
| G3-A1 Job A 新清单命令（裸文件名） | exit 0 | exit 0 ✅（清单条目为 `<sha>  snapshot.db`） |
| G3-B1 Gate 3 命令组（扁平布局，test -s + sha256sum -c） | exit 0 | exit 0 ✅ |
| G3-B2 Job B 命令（cd build/v1 && sha256sum -c） | exit 0 | exit 0 ✅ |
| G3-C1 篡改快照（第 100 字节取反） | exit ≠0 | exit 1 ✅（`snapshot.db: FAILED`） |
| G3-C2 快照缺失（test -s 失败） | exit ≠0 | exit 1 ✅ |
| G3-D1 旧 `build/v1/` 前缀清单（39470aea Job A 形状）在扁平布局上 | exit ≠0 | exit 1 ✅（缺陷复现，证明修复必要） |

实测注记：本机 Git Bash 的 sha256sum 输出为二进制标记（`*snapshot.db`），Linux CI 为文本模式（两空格）；缺陷复现场景（G3-D1）按 39470aea 时点 Job A 在 Linux 上产出的两空格格式构造（awk 构造，与方法无关），已在 harness 注释中如实标注。

## 3. 配套重跑（同一批次，全套件回归）

full 11/11、core 9/9、Job B 3/3、反向控制 6/6，全部 `--fail-nonzero` 退出 0（TEST_SECRET 运行时提供）；BASE_COMMIT 已按 P-C4 更新为 `39470aea`。证据：`LOCAL_FULL_EVIDENCE.json` / `LOCAL_CORE_EVIDENCE.json` / `LOCAL_JOBB_EVIDENCE.json` / `LOCAL_NEGATIVE_CONTROLS.json`。
