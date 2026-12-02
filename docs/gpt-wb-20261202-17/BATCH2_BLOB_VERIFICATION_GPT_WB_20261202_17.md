# GPT-WB-20261202-17 第一批交付 — 第二批文件 Blob SHA 回读核验附录

本附录归档第二批文件（SQLite V1 暂存材料 + §14.10 草稿 + 交付报告）的 blob SHA
回读核验结果，补全交付报告 §2.2 表中「推送后核验」项。

## 提交

- 第二批提交：`34e5c04922401dd621a8890ed660fb59863a4224`（基线 `073de1cb…`）
- 本附录提交：见分支 HEAD

## Blob SHA 核验表（Contents API 目录回读 = 本地 hash-object）

| 文件 | 远端 blob SHA（Contents API 回读） | 核验结果 |
|---|---|---|
| `automation/sqlite_v1_staging/E1E2_SIMULATION_LABELING.md` | `beecab0fc8b3e730087c6c0078811bb09183b9fe` | 一致 |
| `automation/sqlite_v1_staging/README.md` | `7d048374e52ea193a5d916f959aead5e24867d50` | 一致 |
| `automation/sqlite_v1_staging/sqlite-v1-validation.yml` | `007813ebe4d95b81abed919181ead6d434f74bb3` | 一致（本地已对齐：第 5 行 `§2`→`section 2`，语义等价） |
| `automation/sqlite_v1_staging/sqlite_v1_inject.py` | `00b07c66ed15cb58ce67699ed0544c7378e6b5ad` | 一致 |
| `docs/gpt-wb-20261202-17/SECTION_14_10_CORRECTION_DRAFT_GPT_WB_20261202_17.md` | `2e87c35700b6048fe84a65b7bcc98e4d80471850` | 一致 |
| `docs/gpt-wb-20261202-17/F6_SQLITE_DELIVERY_REPORT_GPT_WB_20261202_17.md` | `b9a5d0209422606a12dba43a273e272e74dc6297` | 一致（远端版为规范版：§1.4 转录失误方向描述与 §1.1 用例计数 45→53 已在推送稿中订正；本地已对齐远端） |

## F6 批次（第一批）blob SHA（复述，详见交付报告 §1.1）

| 文件 | blob SHA |
|---|---|
| `automation/CONFIG.md` | `e369e8d6fa61caa6293476a236be897489d00b12` |
| `automation/state/state_of_record.json` | `66b98c7308c4f69715e447fe6df1e13dc05fb5c9` |
| `scripts/ai_team_v24_test.py` | `4c4422ffb7faece94ee52c311039b1a839c282b8` |

核验方法：本地 `git hash-object` → 连接器 `push_files` → Contents API 回读 SHA
比对；CONFIG.md 另经 `git cat-file` 字节级 `diff` 确认与本地目标零差异、与
基线 blob `297823b6` 的差异仅为九处 F6 补记。
