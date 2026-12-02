# 原方案三重一致性核验可复核证据（GPT-WB-20261202-16，响应 Muse E-1）

- **目的**：Muse 审核报告 §1.1 指出原方案交付消息中的「三重一致性校验」声称无法核实（方案文件内无记载）。本文件独立提交该核验的**完整内容、方法、原始输出与可复核命令**。
- **核验对象**：`docs/gpt-wb-20261202-14/UNIFIED_REMEDIATION_EXECUTION_PLAN_GPT_WB_20261202_14.md`（分支 `docs/gpt-wb-20261202-14-plan`，commit `5bed675fc308db6285503c28c02e93224e712dcf`）
- **核验时间**：2026-12-02（归档交付当时；本地文件 07:11 前后生成，推送 07:15 前后，回读紧随其后）
- **核验环境**：Windows（Git Bash）+ Python 3.13 + GitHub Contents API

---

## 一、「三重」的定义

| 重 | 手段 | 验证什么 |
|---|---|---|
| 1 | 本地文件直接计算 git blob SHA-1 | 本地交付文件本身的完整性基准值 |
| 2 | GitHub Contents API 回读远端文件的 `sha` 字段 | 远端存储的 blob SHA 与本地基准一致 |
| 3 | API 回读内容 base64 解码后**重算** git blob SHA-1（含字节数比对） | 远端实际字节内容（而非仅 sha 字段）与本地逐字节一致，排除「sha 字段一致但内容被服务端转写」的理论可能 |

git blob SHA-1 算法：`sha1("blob <字节数>\0" + 文件全部字节)`——与 GitHub 存储层同算法，任何一字节差异即产生不同 SHA。

## 二、核验原始记录（当时实际输出）

```
# 第 1 重：本地文件
bytes: 13441
git blob sha: 85cdf24fe3ea2d1c8cab652a9674f848b9a82f2e

# 第 2 重：Contents API 回读（ref=docs/gpt-wb-20261202-14-plan）
path: docs/gpt-wb-20261202-14/UNIFIED_REMEDIATION_EXECUTION_PLAN_GPT_WB_20261202_14.md
size: 13441
remote blob sha: 85cdf24fe3ea2d1c8cab652a9674f848b9a82f2e
local  blob sha: 85cdf24fe3ea2d1c8cab652a9674f848b9a82f2e
sha match: True

# 第 3 重：回读内容 base64 解码 + 字节数比对 + SHA 重算
decoded bytes: 13441
recomputed from decoded content: 85cdf24fe3ea2d1c8cab652a9674f848b9a82f2e True
```

**结论：三重全部一致。**

```
# 提交元数据核验（同一回读会话）
commit sha: 5bed675fc308db6285503c28c02e93224e712dcf
parents: ['24b59e4c']
file added 149 deletions: 0
```

## 三、可复核命令（任何一方可在本地复现）

```bash
# 第 1 重（需持有本地原文件时）：
python -c "
import hashlib
raw = open('UNIFIED_REMEDIATION_EXECUTION_PLAN_GPT_WB_20261202_14.md','rb').read()
print('bytes:', len(raw))
print('git blob sha:', hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest())
"
# 预期：bytes: 13441 / git blob sha: 85cdf24fe3ea2d1c8cab652a9674f848b9a82f2e

# 第 2+3 重（仅需网络，任何一方可复现）：
curl -s "https://api.github.com/repos/850089545-cmyk/AIteam20261129/contents/docs/gpt-wb-20261202-14/UNIFIED_REMEDIATION_EXECUTION_PLAN_GPT_WB_20261202_14.md?ref=docs/gpt-wb-20261202-14-plan" | python -c "
import sys, json, hashlib, base64
d = json.load(sys.stdin)
print('remote blob sha:', d['sha'])
print('size:', d['size'])
raw = base64.b64decode(d['content'])
print('decoded bytes:', len(raw))
h = hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
print('recomputed:', h, h == '85cdf24fe3ea2d1c8cab652a9674f848b9a82f2e')
"
# 预期：remote blob sha 85cdf24f… / size 13441 / decoded 13441 / recomputed True

# 提交元数据：
curl -s "https://api.github.com/repos/850089545-cmyk/AIteam20261129/commits/5bed675fc308db6285503c28c02e93224e712dcf"
# 预期：单文件 added 149 deletions 0，parent 24b59e4c
```

## 四、诚实说明

1. 本证据文件是**补记**：核验当时实际执行了三重比对，但原方案文件正文与交付消息中未记载方法与输出，导致 Muse 无法核实（E-1）——该流程缺陷成立，本文件即为补正。
2. Muse 已自行完成第 1+2 重等效核实（§1.1：13,441 字节、blob 逐字节一致）；第 3 重（解码重算）为执行方在归档当时执行的补充手段，与 Muse 的独立核实互为印证，结论一致。
3. 本文件只声称核验「归档等价性」（远端 = 本地），不声称原方案内容正确性——内容准确性以 Muse §2 逐项核实为准。
