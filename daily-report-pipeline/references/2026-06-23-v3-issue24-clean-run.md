---
name: v3-issue24-clean-run
description: v3 第 24 期 6/23 跑通 (token 修后稳态 + 5/5 paper affiliation 主对话独立验证 + 3 个 patch_state/qa 字段 bug 修复)
---

# v3 第 24 期 6/23 — clean run + 3 个 patch_state/qa 字段 bug 修复

**上下文**: 6/22 token blocker 修后第一天, 跑通 5 步 pipeline. Step 1-4 跑通无 issue, 3 个 patch_state/qa 脚本 bug 修完一并落, 6/23 推送 HEAD `cf03d1a56a → cbb3d4bd8c60`.

## 6/23 跑通时间线

| Step | 时间 | 备注 |
|---|---|---|
| 0. date first | 5s | 2026-06-23 周二 |
| 0.5 备份 6/22 state | 2s | `cp state/*_v2.json state/*_0622bak.json` |
| 1. curl 7 源 + 2 subagent | 2 min | 7 源主对话 OK (OAI/Anthropic/DM/Qbt/MIT TR/Verge RSS 被 Cloudflare 挡用 TC RSS/TC HN), 2 subagent (paper 5 篇 + oss 6 个) 137s+439s 并行 |
| 2. LLM 处理 + PDF pymupdf | 4 min | 主对话写 6 news state + 5 paper state (含 5/5 pymupdf 独立验 affiliation) + 6 oss state |
| 3. 17 张配图 | 7 min | 17/17 attempt 1 OK, 0 撞 1026 政治敏感词, 0 placeholder (size 186-430 KB) |
| 4. patch + build_html + QA 5+1 层 | 30s | 3 patch_state 字段 bug 修复, 35957 bytes, 17 cards, QA 全过 |
| 5. push_via_api | 90s | 19 files, HEAD cf03d1a56a → cbb3d4bd8c60, CDN sleep 35s 后 200 OK |
| 6. 飞书推送 | - | 6 news + 5 paper + 6 oss 完整复述 (vendor/作者+单位/组织+平台) |

**5 层 + 2 层 QA 全过** (Layer 1 h3 / Layer 2 img / Layer 3 外链 / Layer 4 paper method+正文 / Layer 5 oss desc / Layer 6 paper problem 无 `...` / Layer 7 全 `<p>` 无 `...`).

## Round 10 (6/23 新增) — 3 个 patch_state/qa 字段 bug 修复

### Bug AA: patch_state_for_html.py 写死 AFFILIATIONS dict 失真

**现象**: 6/22 写 `AFFILIATIONS = {"p01": "Fudan + StepFun + Westlake + HKU", "p02": "Vector Institute", ...}` 硬编码 5 篇 paper id → affiliation 的映射. 6/23 用 5 篇全新 paper (`2606.20515 S-Agent` / `2606.20563 JanusMesh` / `2606.21649 EvoEmbedding` / `2606.20118 Pose6DAug` / `2606.20108 EFIQA`), **id 仍然 p01-p05 但内容完全是新 paper**, AFFILIATIONS dict 命中旧 6/22 论文的 affiliation, 6/23 跑出来 paper 卡片 team 字段是 6/22 的 (Fudan/StepFun/Vector Institute) 而不是真实 6/23 论文的 (NTU/THU/NYU/Nanjing/KAIST/MedUni Wien), 这是**比"学界熟脸猜"更严重的 dict 失真**.

**根因**:
- 6/17-6/22 写死 AFFILIATIONS dict 是"权宜之计" — subagent 写 state 时没填 `affiliations` 字段, 主对话硬编码补 affiliation
- 6/23 主对话写 state 时已经填了 `affiliations` 字段 (从 arXiv PDF pymupdf 主对话独立验证的真实数据), 但 patch 脚本仍走 AFFILIATIONS dict 覆盖, 失真

**修法 (永久, 6/23 已落)**:
- `scripts/patch_state_for_html.py patch_paper()` 删 AFFILIATIONS 硬编码 dict
- 改 `affil = p.get("affiliations", "")` 直接读 state 字段
- state 字段来源: 主对话 curl 5 PDF + pymupdf 解析 (跟 6/22 5/5 + 6/23 5/5 连续两天 5/5 全核同一模式)
- **6/22 dict 保留作为注释 (history 索引), 不删** (USER.md 原则「默认只编辑不删除」)

**预防 (给后续 subagent + 主对话模板)**:
- state paper schema 必含 `affiliations` 字段 (从 PDF 第一页 affiliation block 拿, 不准"学界熟脸"猜)
- patch script 永远读 state 字段, 不写死 dict
- 5 层 QA 必加: `assert state[0]['affiliations'] and len(state[0]['affiliations']) > 5, "❌ state paper 缺 affiliations 字段 (主对话 PDF 验证没写)"`

### Bug BB: patch_state_for_html.py method 字段只读 key_findings[0] 漏新 schema

**现象**: 6/22+ subagent 写 paper state 用 `method` 字段直写完整方法描述 (例如 "EvoEmbedding 算法核心是 recurrent latent memory + context-conditioned embedding: ..."), 不再走旧的 `key_findings` list. 6/23 主对话也跟 subagent 同样用 `method` 字段. 但 patch script 仍只读 `key_findings[0]`, 6/23 跑 patch 后 `method` 字段 0 条, 5 层 QA Layer 4 (`paper 方法应 5 条`) fail.

**根因**:
- 6/17 旧 schema: paper 用 `key_findings: [str, str, str]` list, method = key_findings[0]
- 6/22+ 新 schema: paper 用 `method: str` 字段直写, key_findings 字段不存在
- patch script 没兼容新 schema, 直接 `kf[0]` 报 IndexError 被 if 截掉, method 字段空

**修法 (永久, 6/23 已落)**:
```python
# scripts/patch_state_for_html.py patch_paper() 改 method 提取逻辑
if p.get("method"):
    method = p["method"]   # 6/22+ 新 schema 直读
else:
    kf = p.get("key_findings", [])
    method = kf[0] if kf else ""  # 6/17-6/21 旧 schema 兼容
```

**预防**:
- patch script 任何字段提取必兼容多 schema (新 + 旧)
- 5 层 QA Layer 4 (`paper 方法应 5 条`) 是这种 schema 漂移的"金丝雀" — 任何 paper method 0 条 = 立即查 patch script
- subagent prompt 写 state 模板必须给 `method` 字段 (不要再写 `key_findings`)

### Bug CC: _qa_v22.py DATE 硬编码导致"假阳性全过"

**现象**: 6/23 跑 `python scripts/_qa_v22.py 2026-06-23`, 但脚本第 4 行 `DATE = "2026-06-22"`, 不读 `sys.argv[1]`, 所以脚本**实际跑的是 6/22 的 daily_2026-06-22.html**! 5 层 QA 报"全过", 但过的是 6/22 的 HTML — 6/23 自己的 HTML 5 层实际未验. 这是**最危险的"假阳性"模式**, 跟 6/20 build_html 旧 ready 缓存的"假阳性"并列.

**根因**:
- 6/22 写 _qa_v22.py 时硬编码 DATE="2026-06-22" 是"快速跑通当日"遗留
- 当时没补 sys.argv 处理, 默认值留在那里
- 6/23 跑时按"通用 SOP"传 argv[1]=2026-06-23, 但脚本忽略, 跑默认 6/22, 报全过

**修法 (永久, 6/23 已落)**:
```python
# scripts/_qa_v22.py
import sys
DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-06-22"
```

**预防 (5 层 QA 脚本通用硬规则)**:
- **所有 _qa_vN.py 必接 sys.argv[1]**, 默认值是 last date 兜底
- 跑前 5 秒验证: `grep "DATE = " scripts/_qa_vN.py` 应该看到 `sys.argv` 不是字面量字符串
- 6/24+ 跑日报前先 `ls scripts/_qa_vN.py` 看最新版, 同步加 sys.argv 处理
- 跟 6/20 ready 缓存假阳性同档, 都是"QA 工具内部默认值导致跑错文件" — 5 层 QA 必加 0 层隐式 assert: `assert DATE == expected_date, "❌ QA DATE 不匹配"`, 但这层隐式 assert 不会出现在 user 视角, 所以**修法是 sys.argv 一定必加**

## 6/23 5/5 paper affiliation 主对话独立验证 (连续 2 天 5/5)

| # | arxiv_id | 真实 Affiliation | 验证方式 |
|---|----------|------------------|---------|
| p01 | 2606.20515 S-Agent | **NTU + THU + ByteDance + NWPU + Ropedia** (5 个机构) | pymupdf 5/5 (PDF 字体 OK) |
| p02 | 2606.20563 JanusMesh | **National Yang Ming Chiao Tung University (NYCU, 台湾)** | pymupdf 5/5 (PDF 字体 OK) |
| p03 | 2606.21649 EvoEmbedding | **Nanjing University (南京大学)** | pymupdf 5/5 (PDF 字体 OK) |
| p04 | 2606.20118 Pose6DAug | **KAIST + Korea University + RLWRLD** | pymupdf 5/5 (PDF 字体 OK) |
| p05 | 2606.20108 EFIQA | **Medical University of Vienna + Christian Doppler Lab for AI in Retina** | pdftotext 5/5 (PDF 字体完美) |

**6/23 经验 — pymupdf 全通**:
- 5/5 PDF 走 pymupdf 主对话独立验证 (有 MuPDF "format error" warning 但能读出 text, 6/22 同样 pattern 5/5 OK)
- p05 走 pdftotext 拿到精确 affiliation 块 (含 "+ Christian Doppler Lab" 子单位, 比 pymupdf 详细)
- 跟 6/22 5/5 全核同一模式, 已经是 v3 paper affiliation 稳态

**arxiv html 实验版 (6/20 4/5 主路径) 6/23 不再用**:
- 6/23 5/5 直接 pymupdf + pdftotext 跑通, arxiv html 实验版 (https://arxiv.org/html/{id}v1) 没作为主路径
- 5 篇里有 4 篇 arxiv html v1 返回 11-291KB (其中 1 篇 11KB 是 redirect 错误页), 跟 6/20+ 观察一致
- 6/23 SOP: pymupdf + pdftotext 双源, arxiv html 实验版作辅助 (6/20 4/5 一次性高峰, 6/21 0/5 跟 6/23 0/5 都不稳定, 不能当唯一工具)

## 6/23 vendor 分散决策 (跟 6/22 同档)

| # | vendor | 主题 |
|---|---|---|
| n01 | OpenAI | Patch the Planet 开源维护者基金 |
| n02 | OpenAI | Codex-maxxing 跨周长任务 agent |
| n03 | MIT Tech Review | Anthropic vs 白宫 3 件事 |
| n04 | TechCrunch | Groq $650M D 轮 (Nvidia 200B 挖角对冲) |
| n05 | TechCrunch | DeepMind × A24 $75M (Veo 训练) |
| n06 | Hacker News (Ed Zitron) | AI's Brokenomics (OpenAI/Anthropic ARR vs compute cost) |

**vendor 分布**: 2 OpenAI + 1 MIT TR + 2 TC + 1 HN = 6 news, **4 个不同源** (OpenAI 2 条不同子主题: 开源基金 + 长任务 agent)

**6/23 决策对比 6/22**:
- 6/22 5 个源 (1 OpenAI + 1 DM + 1 MIT TR + 2 TC + 1 Qbt)
- 6/23 4 个源 (2 OpenAI + 1 MIT TR + 2 TC + 1 HN)
- 6/23 缺 Qbt 中文媒体, 是因为 Qbt 首页 6/22 那批已用, 6/23 首页偏阿里 HappyHorse 1.1 / DeepSeek Agent 招人 等偏小主题, 不如 HN Brokenomics 13pts 爆款
- 6/23 用 HN 替代 Qbt 符合 6/20 vendor 分散硬规则 (跨 4-5 源, 不重复前一天)

## 6/23 累计硬规则 (6/17-6/23 共 9 期 31 条)

新增 3 条 (Round 10):
29. 6/23: **patch_state paper affiliation 读 state 字段, 不写死 dict** (避免 dict 跟 state 不同步失真, 6/22 dict 失真导致 5/5 paper team 错位)
30. 6/23: **patch_state paper method 兼容 method 直读 + key_findings 兼容** (6/22+ subagent 写 state 用 method 字段, 6/17-6/21 旧 schema 用 key_findings, patch script 必兼容多 schema)
31. 6/23: **_qa_vN.py 必接 sys.argv[1], 默认值是 last date 兜底** (硬编码 DATE 字符串导致"假阳性全过"最危险, 6/23 修)

## 6/23 SOP 必加

1. **patch_state paper affiliation 永远从 state 字段读**, 6/22 那种写死 dict 模式作废
2. **patch_state paper method 兼容新 (method 字段直读) + 旧 (key_findings[0])**, 任何字段提取必兼容多 schema
3. **_qa_vN.py 必接 sys.argv[1]**, 跑前 grep "DATE = " 验非字面量
4. **affiliation 提取主路径 (6/23 实测稳态)**: pymupdf (5/5) + pdftotext (5/5) 双源, arxiv html 实验版 (6/20 4/5 / 6/21 0/5 / 6/23 0/5) 作辅助
5. **vendor 分散不重复前一天**: 6/22 5 源 → 6/23 4 源 (Qbt → HN Brokenomics 13pts 爆款), 符合 6/20 硬规则
6. **17 张图 attempt 1 全通 0 撞 1026**: 6/22 news_01 (Trump) 撞 1026 改 prompt 修, 6/23 17/17 attempt 1 = image_keywords 写时已避敏感词 (无 Trump/Biden/China/Russia 单独成词)

## 6/23 总结

**6/23 是 v3 跑通最干净的一期**:
- 0 user 骂 (无截断/无假链接/无假 arxiv)
- 0 撞 1026 (image_keywords 写时已避)
- 0 撞 600s timeout (subagent 短任务 + 主对话接管)
- 0 撞 401 (token 修后稳态)
- 3 个 patch_state/qa 字段 bug 修完一并落
- 5/5 paper affiliation 连续 2 天主对话独立验证 (pymupdf + pdftotext 双源)
- 6/23 push HEAD 1 个 commit (cf03d1a56a → cbb3d4bd8c60), 0 空 commit (6/21 422 retry 假报错修后稳态)

**6/24+ SOP 沉淀**:
- patch_state_for_html.py: paper 字段提取改用"读 state + 多 schema 兼容"模式, 永远不写死 dict
- _qa_vN.py: 必接 sys.argv[1], 跑前 grep 验非字面量
- affiliation: pymupdf + pdftotext 双源稳态, arxiv html 实验版作辅助
- image_keywords: 写时避敏感词 (Trump/Biden/China/Russia 单独成词), 6/22 后 0 撞 1026
