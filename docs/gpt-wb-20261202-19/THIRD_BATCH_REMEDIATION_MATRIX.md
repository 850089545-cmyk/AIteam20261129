# 第三批定向整改对照表（GPT-WB-20261202-19）

- 授权：**GPT-WB-20261202-19**（2026-12-02）
- 裁决依据：Muse 验收报告 `AUDIT_18A_BATCH2_ACCEPTANCE.md`，commit **`0bad4e4dc6922706db2d9cb4edc49fb765a39666`**（11 项裁决中须执行方整改的条目）
- 整改基准：**`e006e1523f5589a8a393435259b96e9ffc099a93`**（PR #7 head；实施前经连接器 `list_commits` 核验远端 HEAD 仍为该值）
- 原则：仅整改剩余问题，**不重新打开已关闭事项**（F6 已验收关闭，未触碰；已验证满足项未重做）

---

## 一、逐项对照表

| # | Muse 判据 | 授权要求 | 整改落地 | 位置 |
|---|---|---|---|---|
| R-S3 | 交付报告 S3 无条件 ✅ 须降级；同一性标准待裁决 | 接受 07-report 已审核原件为标准；补历史提交与完整 SHA；说明两工作区时间戳差异；交付报告明确「与已审核原件逐字节一致，原始本地出处未获独立核实」；不重复上传原件 | ① 新增专项证据文档（含 07-report 引入提交完整 SHA `6a2c938a…`/`f287b7f2…`、blob 全 40 位、时间戳差异四点说明）；② 第二批交付报告追加附录 A（S3 ✅ 降级 + M3 归属订正，不改动原文）；③ SHA 清单新增 `identity_standard` 块；④ README S3 行表述降级；⑤ 独立仓库设计 §2.1 同步订正 | `docs/gpt-wb-20261202-19/S3_EVIDENCE_CORRECTION.md`；`docs/gpt-wb-20261202-18/DELIVERY_REPORT…18.md` 附录 A；`frozen_ref/FROZEN_MODULE_SHA256.json`；staging `README.md` §4；`INDEPENDENT_TEST_REPO_DESIGN.md` §2.1 |
| R-E8a | E8 磁盘写满未模拟 | 增加 ENOSPC 隔离模拟，不实际填满宿主磁盘 | 新增 **E8b** 子用例：`PRAGMA max_page_count` 封顶隔离测试库 → 填充至容量 → 探测写入触发**真实 SQLite `SQLITE_FULL`**（`OperationalError: database or disk is full`）；宿主磁盘从不填满（仅 ~20 KB 隔离文件）；实测：填充写入与探测写入均失败、探测 nonce 未被接受、种子行完好、integrity ok、解除上限后探测可接受。诚实标注：物理成因模拟、错误类别真实；需隔离库临时 `journal_mode=DELETE`（生产为 WAL） | `sqlite_v1_inject.py` `EnospcFault` / `e8b_enospc_isolated_failclosed`；LABELING §8 |
| R-E8b | 「映射为 rejected」仅为文字主张，无代码 | 在测试调用层实现明确 rejected 映射并实际验证；区分测试调用层与未来生产调用层；保留只读路径 | 新增 **E8c** 子用例 + `harness_caller_register_nonce` 包装器：显式代码契约 `True→accepted` / `False·IntegrityError→rejected(duplicate)` / **任何其他 `sqlite3.Error→rejected(write_failure_fail_closed)`**；4 场景实测匹配（重复/新 nonce/只读/ENOSPC），grade=`test-harness-caller-contract`；LABELING §8 与代码 docstring 双处声明**测试专有、非生产调用层**（生产调用层属未授权的后续工作）；只读路径保留为 **E8a**（原用例重命名，grade 不变） | `sqlite_v1_inject.py` `harness_caller_register_nonce` / `e8c_caller_contract_rejected_mapping` / `e8a_write_failure_readonly_failclosed`；LABELING §8 |
| M1 | 旧表结构/损坏库崩溃式失败，无结构化证据 | 异常必须产生明确 FAIL 证据 + 非零退出；不静默通过；不崩溃无报告 | ① `safe_scalar` 守卫（缺表/错表返回 None → V1 显式 FAIL）；② V2/V3 块加 `sqlite3.Error` 捕获 → 记录 FAIL 详情；③ `evidence.json` 恒写出；④ 反向控制新增第 5 类坏快照 **old-schema-db**（旧列结构），实测 3/3 检查 FAIL、报告完整、exit 1 | `sqlite_v1_inject.py` `verify_snapshot` / `run_negative_controls` |
| P-C1 | 跨 run 检索未设计；artifact 命名不一致；长期落点未定 | 指定源 run-id 方案 + 最小 `actions: read` 权限 + 源运行/代码版本/artifact 身份/完整 SHA-256 校验；不得用当前 run 跨 job 传递冒充；临时快照 7 天，长期脱敏证据 ≥90 天，不长期公开原始 DB | 设计 §3.2 重写：跨运行检索 job（显式 `source_run_id` 输入、`actions: read` 最小权限、运行时 `GITHUB_TOKEN`、源 run completed/success/head_sha 校验、artifact name/expired/size 校验、`sha256sum -c` 完整校验、任一不符显式 FAIL 不回退冒充）；artifact 名固定、跨运行寻址靠 run-id；§3.3 三层保留（7 天临时 / ≥90 天脱敏+哈希归档 / 原始 DB 不长期公开）；同 run 跨 job 传递保留但证据标注隔离 | `INDEPENDENT_TEST_REPO_DESIGN.md` §3.2–3.3、§4.1 |
| P-C2 | 冻结模块来源证据效力待定 | 按 S3 裁决订正来源及证据效力 | 设计 §2.1 重写：同一性标准 = 07-report 已审核原件（blob 与引入提交全 40 位）；证据效力上限如实记录（原始本地出处未独立核实）；初版"三重校验"降格为"副本自洽校验"，不得再作"与原始模块一致"引用 | `INDEPENDENT_TEST_REPO_DESIGN.md` §2.1 |
| P-C3 | 测试密钥明文无论证；无扫描/推送保护/日志排除 | 测试密钥优先运行时临时生成；补提交前扫描、平台推送保护、日志及 Step Summary 排除；不得提交真实凭据 | 设计 §5.3 新增：运行时临时生成（`secrets.token_hex` 进 runner 内存，不入库不落盘持久）；提交前敏感信息扫描（关键字 + 实际值，结果记入提交说明）；启用 secret scanning + push protection；日志/Step Summary 白名单排除规则（禁密钥派生材料与完整 DB 转储）；真实凭据一律禁止；历史明文合成密钥的处置说明 | `INDEPENDENT_TEST_REPO_DESIGN.md` §5.3 |
| P-C4 | run_id/版本字段未写；`base_commit` 硬编码与实际不一致 | 实际写入 run_id、运行事件、代码提交 SHA、Python/SQLite/平台版本及快照哈希 | 脚本实现 `run_metadata()`：`run.run_id`（GITHUB_RUN_ID / local 标注）、`run.run_event`、`run.commit_sha`（GITHUB_SHA / local-uncommitted）、`run.repository`、`run.python_version`、`run.sqlite_version`、`run.platform`；三处 evidence（注入/验证/反向控制）全部写入；快照哈希：注入侧 `snapshot.sha256+bytes`、验证侧 `artifact_snapshot.sha256+bytes`（实算）；`expected_base_commit` 常量改为交叉核对用途并写明更新责任（设计 §6.1） | `sqlite_v1_inject.py` `run_metadata()` 及三处 evidence；`INDEPENDENT_TEST_REPO_DESIGN.md` §6 |
| P-C5 | 建库/执行须 GPT 授权 | 明确建库和执行必须分别获得 GPT 授权 | 设计 §7 明确：建库授权与执行授权为**两次独立、明示**授权，建库授权不隐含执行授权；均以 Muse 对 P-C1–P-C5 复审通过为前提 | `INDEPENDENT_TEST_REPO_DESIGN.md` §7 |
| R-D1 | 设计 §1.2「四个文件」计数错误 | 一并订正 | 改为「六个文件」（workflow、注入脚本、标注文档、frozen_ref 三件）并留订正说明 | `INDEPENDENT_TEST_REPO_DESIGN.md` §1.2 |
| R-D2 | 暂存 workflow 文件头两路径并列易混淆 | 一并订正 | yml 文件头重写：明确 (i) main 单文件 与 (ii) 独立仓库为**互斥**路径（二选一、互不授权），并注明独立仓库路径的检出路径差异与 P-C5 授权前提 | `sqlite-v1-validation.yml` 文件头 |
| R-D3 / M2 | `snapshot_policy_note` 字段不存在；设计 §6 字段与实现不一致 | 一并订正 | LABELING §7 订正：删除该字段声明，指明暂定声明的实际记录位置（README §4.1 与 workflow 注释），不为对齐文字注入未验证元数据；设计 §6 改为与实现一致的已实现字段表 | `E1E2_SIMULATION_LABELING.md` §7；`INDEPENDENT_TEST_REPO_DESIGN.md` §6 |
| M3 | 交付报告把自身列入 019f7195 变更集 | 相关文字不一致订正 | 第二批交付报告附录 A.2 订正归属表述（13 文件属 019f7195；报告自身为 e006e152 唯一新增） | `DELIVERY_REPORT…18.md` 附录 A |
| M6 | `joined_child` 死代码 | 建议随后续提交修复 | 已删除（仅保留实际使用的 `wait_kill` / `joined_child_followup`） | `sqlite_v1_inject.py` |

## 二、未触碰事项（不重新打开已关闭事项）

- **F6 三文件**（CONFIG.md / ai_team_v24_test.py / state_of_record.json）与冻结功能代码（review_queue.py / AUTOMATION_PROMPT_V24.md / ai-team-poll.yml）：零改动。
- 已验证满足项（S1/S2/S4/S6/S7、E1–E7 判据）：未重做、未重写；E8a 为原只读用例保留重命名。
- main、PR #7 合并、D1、D4、Gmail、独立仓库建库、云端执行：全部未触碰（D1 由 GPT 另行协调，非本轮开发任务）。
- 215/645 meta 常量、`risk_ref`、`queue_json_version`、D8 文字：维持后续维护清单（215/645 更新属 GPT 裁决事项 11，本轮未动）。

## 三、本地验证结果（合成数据，全部本地执行）

| 套件 | 结果 | 退出码 |
|---|---|---|
| full 档（E1,E2,E3–E7,E8a,E8b,E8c,REBUILD = 11 用例） | **11/11 PASS** | 0 |
| core 档（9 用例） | **9/9 PASS** | 0 |
| Job B（V1–V3） | **3/3 PASS** | 0 |
| 反向控制（5 坏快照必败 + 1 有效对照必过，含新增 old-schema-db） | **6/6 PASS** | 0 |

证据文件：`LOCAL_FULL_EVIDENCE.json` / `LOCAL_JOBB_EVIDENCE.json` / `LOCAL_NEGATIVE_CONTROLS.json`（本目录）。
