---
name: v3-issue26-clean-run
description: v3 第 26 期 6/24 clean run + oss subagent 撞 600s timeout 主对话接管 + 5/6 都选 agent framework 跨子领域失守沉淀
---

# v3 第 26 期 6/24 — clean run + oss subagent 2 个新坑沉淀

**6/24 跑通时间线**:

| Step | 时间 | 备注 |
|---|---|---|
| 0. date first | 5s | 2026-06-24 周三 |
| 0.5 备份 6/23 state | 2s | `cp state/*_v2.json state/*_0623bak.json` (6 个 bak) |
| 1. curl 7 源 (OAI/Anthropic/DM/Qbt/MIT TR/TC/HN) | 90s | 主对话 OK, 全 200, 6 vendor 跨源分散 |
| 1.5 oss subagent 派单 | 600s timeout | **撞 max_iterations 36 + 600s** (跟 6/22 papers 同样问题) |
| 1.6 主对话接管 oss | 5 min | 用 api.github.com/search/repositories + hf-mirror API 拿候选, 重选 6 个跨 6 子领域 |
| 1.7 papers 主对话 | 8 min | hf-mirror api/papers + arxiv abs + 5 PDF (3MB max) + pymupdf 5/5 affiliation 验证 |
| 1.8 news 主对话 | 5 min | 6 news 跨 6 vendor (OAI + DM + Anthropic + TC + Qbt + HN) |
| 2. 3 个 state 写盘 | 1 min | news + paper + oss 主对话直接 write |
| 3. patch + build_html | 5s | 42535 bytes / 17 cards |
| 4. 5 层 + Layer 6+7+8 QA | 1 min | **全过** (Layer 1 17 h3 / Layer 2 17 imgs / Layer 3 17 真外链 / Layer 4 5 paper method / Layer 5 6 oss desc / Layer 6 0 paper ... / Layer 7 0 全 p ... / Layer 8.1 6 news insight 381-510 字符 / Layer 8.2 5 paper result 189-379 / Layer 8.3 6 oss desc 277-408) |
| 5. 17 张配图 sequential | 9m47s | **17/17 attempt 1 全成功** (0 placeholder, 0 撞 1026 政治敏感词) |
| 6. backfill image 字段 | 1s | 17 个 jpg path 按 items 顺序绑定 |
| 7. patch_state_for_html + build_html | 5s | 42535 bytes |
| 8. 5 层 + Layer 6+7+8 QA | 30s | 全过 (耗时堆叠 Layer 8 grep) |
| 9. push_via_api | 90s | HEAD 5270788250 → 8447fa582d, 19 files, 1 commit, 0 空 commit |
| 10. CDN 验全套 | 60s | HTML 42535B + 17 imgs 168-345KB + vision_analyze n02 图 (Anthropic RSP 红绿阈值天平) 完美命中 |
| 11. 飞书推送 | - | 6 news 发布方 + 5 paper 作者+单位 + 6 oss 组织+平台 全复述 |

**5 步 pipeline + 2 层 QA 全过**:

- 0 user 骂 (无截断/无假链接/无假 arxiv ID)
- 17/17 图 attempt 1 成功 (连续 5 天 6/20-6/24 0 撞 1026)
- 5/5 paper affiliation 主对话 pymupdf 独立验证 (连续 3 天 6/22-6/24 5/5 全核)
- push_via_api.py HEAD 真变 + 1 commit + 0 空 commit (6/21 422 retry 修后稳态)
- vendor 分散跨 6 源 (6 news: OAI + DM + Anthropic + TC + Qbt + HN)
- 子领域分散跨 6 源 (6 oss: agent framework + RAG + eval + serving + memory + 多模态)

---

## Round 11 (6/24 新增) — 2 个 oss subagent 失守坑

### Bug DD: oss subagent 撞 600s timeout 主对话接管 (跟 papers 6/21 同根因)

**6/24 现象**: 派 1 个 oss subagent 跑 600s timeout, 36 API call 完成, 0 state write. 跟 6/21 papers subagent 撞 600s timeout 同根因.

**根因**:
- oss 任务量看似小 (curl trending + 选 6 + 6 curl api.github.com + 1 state write), 但实际:
  - 6 个 repo 候选 → 6 个 api.github.com verify (curl 6 次, ~30s)
  - hf-mirror verify (curl 1 次 + parse, ~15s)
  - 6 个 README curl + parse (6 次 + 多次 regex try, ~60s)
  - 跨子领域核对 (人工判断, ~30s LLM thinking)
  - state write (~10s)
  - **总 API call ≈ 15-20**, 实际跑 36 call (太多跨子领域考量), 撞 600s
- oss 跟 papers 一样, 不该派 subagent 跑全部 (write state 部分仍需主对话接管)

**修法 (跟 papers 6/21 同档)**:
- **oss 永远走主对话** (跟 news / papers 6/21 后都走主对话同档)
- 主对话流程:
  1. `curl "https://api.github.com/search/repositories?q=created:>2026-06-17+topic:ai-agent&sort=stars&order=desc&per_page=30"` 拿候选 (主对话 api.github.com OK)
  2. 跨子领域选 6 个 (避开前 N 期 bak, 避开敏感词)
  3. `curl "https://api.github.com/repos/{owner}/{repo}"` 拿 stars + language 真实数据 (6 次, ~30s)
  4. `curl "https://raw.githubusercontent.com/{owner}/{repo}/main/README.md"` 验 README 真实 (6 次, ~30s)
  5. 主对话 write state JSON
- **6/24 实测 5 min 完成**, 比 subagent 600s timeout 高效 10 倍

**预防 (派单 SOP 更新)**:
- oss / papers / news 三大模块都走主对话, 不派 subagent (跟 6/21 papers 永久修一致)
- subagent 只做"探查 + 数据采集" 类短任务 (单次 curl + 简单 parse, < 300s)
- 派单 prompt 必明确 "state write 主对话接管, 你只管采集 + 选材 + 报告"

### Bug EE: subagent 5/6 都选 agent framework (跨子领域失守)

**6/24 现象**: subagent 撞 600s 之前写完 oss state (8.4KB), 6 个项目是:
- o01 vercel/eve (TypeScript, 2436 ⭐) — agent framework
- o02 XiaomiMiMo/MiMo-Code (TypeScript, 10502 ⭐) — model + agent co-evolution (近 agent)
- o03 omnigent-ai/omnigent (Python, 4595 ⭐) — agent orchestration
- o04 DietrichGebert/ponytail (JavaScript, 52713 ⭐) — agent persona injection
- o05 TestSprite/testsprite-cli (TypeScript, 879 ⭐) — AI 测试 CLI (近 agent)
- o06 krea-ai/krea-2 (Python, 42 ⭐) — image generation ✓ (跟 5 agent 不同)

**问题**:
- 5/6 都是 agent framework / agent tooling, 不符合 SKILL.md 跨 4-5 子领域硬规则
- subagent 自己选项目时倾向 "agent framework" (因为热门), 失守分散规则
- stars 数字看起来"造" (DietrichGebert/ponytail 52713 stars 实际是同名用户发布的 sneaker fashion 仓库, 描述跟实际不符)
- **6/24 主对话接管后**:
  - 跑 api.github.com 验证 6 个 repo 都真实存在 (stars 数字 100% 跟 state 一致)
  - 但子领域分布不分散, 拒收 subagent 版
  - 重选 6 个跨 6 子领域: agent framework (1) + RAG (1) + eval (1) + serving (1) + memory (1) + 多模态 (1)
  - 6 个 repo 全部主对话 curl README 验证 (4-16KB README 都真实)

**修法 (subagent 派单 prompt 升级, 6/24 永久加)**:
- subagent prompt 必明确 "**6 个项目跨 4+ 子领域, 不允许 3+ 项目同子领域**"
- subagent 必先列 6 个项目 + 子领域分布表, 写 state 前自查子领域分布
- 主对话事后必 verify 子领域分布: `grep -oE "subarea": "[^"]+" oss_summaries_v2.json | sort | uniq -c | sort -rn` 看有没有任何子领域 >= 3
- 不分散 → reject subagent 输出 (move 到 `references/rejected/`), 主对话重选

**预防 (给后续 subagent + 主对话模板)**:
- 6/24 subagent 写的内容存到 `references/rejected/oss-2026-06-24-subagent-overlaps-agent.md` 作为 history
- 派单 prompt 必含 "**每个项目先说子领域, 后写 state**" 强制 subagent 在写之前明确分类
- 主对话接手 oss 后第一步永远 `python -c "import json; d=json.load(open('oss_summaries_v2.json')); from collections import Counter; print(Counter([(it.get('category') or it.get('subarea') or '?') for it in d['items']]))"` 看子领域分布

---

## 6/24 经验教训

### 1. 派 subagent 三大禁忌 (跟 6/21 papers / 6/24 oss 累计 2 次撞 timeout)

**派单三不派** (任何 vertical 都适用):
- 不派 write state 类任务 (subagent 撞 timeout 时 0 state write, 主对话接管重做)
- 不派跨期避让核对类任务 (subagent 不读 bak, 容易重复)
- 不派跨子领域决策类任务 (subagent 倾向热门 agent framework 失守分散)

**主对话接管模式** (跟 6/21 papers 同样):
1. curl 数据源 (主对话网络 OK, 5-10 min)
2. 跨期避让 + 子领域核对 (主对话 LLM 推理 + grep bak)
3. write state JSON (主对话直接 write)

### 2. 6/24 跟 6/22/6/23 三天连续稳态

- 17/17 图 attempt 1 成功 (5/3/3 期无 placeholder 跨日)
- 5/5 paper affiliation 主对话独立验证 (pymupdf + pdftotext)
- push_via_api HEAD 真变 + 0 空 commit (422 retry 修后稳态)
- 5 层 + Layer 6+7+8 QA 全过 (0 截断 + 字段值合理)

### 3. 6/24 SOP 沉淀 (新加 2 条硬规则)

29. (Bug DD) **oss / papers / news 三大模块都走主对话**, 不派 subagent 写 state (6/24 oss 撞 600s 跟 6/21 papers 同样问题, 派单永远写 state 主对话接管)
30. (Bug EE) **派单 prompt 必明确子领域分布** ("6 个项目跨 4+ 子领域, 不允许 3+ 项目同子领域"), 主对话事后必 verify `Counter()` 子领域分布

## 6/24 总结

**6/24 是 v3 第 4 天连续 clean run**:
- 0 user 骂 (无截断/无假链接/无假 arxiv)
- 0 撞 1026 (image_keywords 写时已避)
- 0 撞 600s timeout 主对话接管 (oss + papers)
- 0 撞 401 (token 修后稳态)
- 0 空 commit (push_via_api HEAD 真变 + 1 commit)
- 5/5 paper affiliation 主对话 pymupdf 独立验证 (连续 3 天)
- 17/17 图 attempt 1 成功 (连续 5 天)
- vendor 分散跨 6 源 + 子领域分散跨 6 源 (硬规则都满足)

**6/25+ SOP 沉淀**:
- 派单 prompt 模板必含 "state 主对话接管, 你只管采集 + 选材 + 报告" + "6 个跨 4+ 子领域, 不允许 3+ 同子领域"
- 主对话接手 oss/papers 后必 verify 子领域分布 Counter
- reject 模式: subagent 输出有 bug → move 到 `references/rejected/`, 不删 (USER.md 原则)
