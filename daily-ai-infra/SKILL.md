---
name: daily-ai-infra
description: "Generate AI Infra daily reports — chip (NVIDIA/AMD/Broadcom/华为昇腾/寒武纪/沐曦), optical interconnect (中际旭创/新易盛/Coherent/Lumentum), cluster/data center (CoreWeave/Together/Lambda/Oracle), and arXiv Infra papers (GPU architecture / interconnect / distributed training / inference engine / memory hierarchy). Forked from daily-report-pipeline's 5-step pipeline (collect → summarize+illustrate → render → upload → deliver). 11 cards per day (6 news + 5 papers, no OSS). Manual trigger only (AI Infra news density is moderate). Use when the user says '跑 AI infra 日报' / '做 AI infra' / 'AI infra daily' / 'AI 算力日报' / '做 AI infra 洞察日报'."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [content-pipeline, daily-report, github-pages, feishu, ai-infra, html-rendering]
    related_skills: [daily-report-pipeline, minimax-image-generator, feishu-file-delivery]
    forked_from: daily-report-pipeline (v3 第 1-24 期 SOP)
---

# Daily AI Infra Report

AI Infra (compute + interconnect + cluster) industry daily report. Forked from `daily-report-pipeline`'s 5-step pipeline + shared script patterns, with two key differences:

1. **Focused on AI Infra** — chip vendors (NVIDIA / AMD / Broadcom / Huawei Ascend / Cambricon / MetaX), optical interconnect (Innolight / Eoptolink / Coherent / Lumentum), cluster / data center (CoreWeave / Lambda / Together / Oracle Cloud), and arXiv Infra papers (GPU architecture / interconnect / distributed training / inference engine / memory hierarchy).
2. **11 cards per day** (6 news + 5 papers, **no OSS**) — AI Infra practitioners care about company moves and academic breakthroughs, not GitHub trending demos.

## When to Use

- "跑 AI infra 日报" / "做今天的 AI infra 日报" / "跑 AI infra"
- "AI infra daily" / "AI Infra Report"
- "AI 算力日报" / "光模块日报" (related verticals)
- Any AI Infra industry daily: collect chip/cluster news + arXiv infra papers → LLM-summarize with image prompts → render HTML → push to GitHub Pages → Feishu-send the link

**Do not** use for: AI tech/model daily (use `daily-report-pipeline` AI vertical), vehicle optical comms daily (use `daily-report-pipeline` vehicle-optical vertical), one-off document summaries, PPT/deck creation, ad-hoc research reports.

## Module structure (2 modules = 11 items)

- **News (6)** — 6 AI Infra company news items, spread across:
  - ≥1 chip vendor (NVIDIA / Broadcom / AMD / Huawei Ascend / Cambricon / MetaX / Iluvatar / Enflame / Biren / Moore Threads)
  - ≥1 optical interconnect vendor (Innolight / Eoptolink / Tianfu / HG Tech / Hisense Broadband / Coherent / Lumentum)
  - ≥1 cluster / data center (CoreWeave / Lambda / Together / Crusoe / Oracle Cloud / Equinix)
  - Remaining 3 slots flexible, but must NOT all be chip vendors
- **Papers (5)** — 5 arXiv Infra papers, spread across **≥3 of these 3 categories** (用户原话 2026-06-23 补充):
  - **第 1 类: 算子 / 框架 / 编译** (Inference Engine / Framework / Compiler) — kernel fusion / FlashAttention / GEMM 优化 / 自动并行 / vLLM / SGLang / TensorRT-LLM / MoE routing / 量化 (FP8/INT8/INT4) / 推测解码 / Triton / TVM / PyTorch / DeepSpeed / Megatron-LM / 编译 / roofline profiling
  - **第 2 类: GPU 效率优化** (Efficient GPU Utilization) — activation checkpointing / 显存复用 / pipeline bubble 消除 / 1F1B / ZB-H1 / comm-compute overlap / 训练稳定性 / mixed precision / 稀疏化执行 / GEMM autotuning
  - **第 3 类: 跨数据中心 / 系统层** (Geo-distributed / Cluster / Storage) — geo-distributed LLM training / 集群调度 (K8s / elastic / gang / fair) / **存算分离** (decoupled storage-compute) / **PD 分离** (prefill-decode disaggregation) / DDP / ZeRO / FSDP / checkpoint / 容错 / RDMA / RoCE / 推理服务化 / dataloader 优化

  完整关键词表见 `references/抓取器清单.md` §2.2。**5 篇不允许 ≥ 3 篇选同一类** (用户会骂「全是 X 类论文」)。**理想分布**: 1× 第 3 类 + 1× 第 1 类 + 1× 第 2 类 + 2× 自由 (但仍跨类)

**Total: 11 items per day** (vs AI tech's 23, vehicle-optical's 13).

## The 5-Step Pipeline

Same as `daily-report-pipeline` umbrella — for full details see `references/SOP.md`. Quick reference:

| Step | Action | Entry | Notes |
|------|--------|-------|-------|
| 1 | Data collection | Main thread: `terminal date +%Y-%m-%d` → curl chip/optical/cluster news sites → curl arxiv (API + HTML listing fallback) + HF papers | `references/抓取器清单.md` |
| 2 | LLM + state | Main thread direct write `state/news_items_v2.json` + `state/paper_summaries_v2.json` (no subagent — papers subagent hits 600s timeout, v3 第 21 期 6/21 永久修) | `references/字段定义.md` |
| 3 | Image illustration | `scripts/build_prompts.py ${DATE}` → `run_images_sequential.py` (v3 minimax-image-generator) → backfill `state.image` field | `references/SOP.md` §3 |
| 4 | Render | `python scripts/patch_state_for_html.py ${DATE}` → `python scripts/build_html.py ${DATE}` → 5-layer QA (必跑 `scripts/_qa_v22.py ${DATE}` 永久修 6/25 issue02 Bug II) | `references/SOP.md` §4 |
| 5 | Push + Feishu | `python templates/push_via_api.py ${DATE}` (REST API, default) → verify CDN → `send_message` with vendor + author list | `references/SOP.md` §5 |

## Hard rules (AI Infra-specific, beyond umbrella)

1. **Date-first** — `terminal date +%Y-%m-%d` first, every run (v3 5+ 撞坑, 跨 vertical 通用)
2. **11 cards = 6 news + 5 papers, NO OSS** — `scripts/build_html.py` 已剥离 OSS 段 (`<h2>开源热点</h2>` 不渲染), patch_state_for_html 不读 oss
3. **News vendor 分散硬规则** — 6 news ≥1 chip + ≥1 optical + ≥1 cluster, 不要 6 全选 NVIDIA 或 6 全选芯片厂
4. **Papers 5 篇 ≥3 个类别** — 用户原话 2026-06-23 明确: 算子/框架 (第 1 类) + GPU 效率 (第 2 类) + 跨数据中心/集群/存算分离/PD 分离 (第 3 类). 任何 1 类 ≥ 3 篇 = 用户骂「全是 X 类论文」. 完整选题指引见 `references/抓取器清单.md` §2.2
5. **affiliation 提取不"学界熟脸"猜** — arXiv PDF 第一页 affiliation block 原文 (pdftotext + pymupdf + arxiv html 实验版), 3 工具全失败降级 "待核"
6. **跑前必先 patch_state_for_html.py** — build_html.py `_load_ready()` 优先读 ready 缓存, 跳过 patch = 假阳性全过
7. **发"完成"消息前必验 CDN 全套** (HTML + 1+ 图, 用 HTML 真实引用文件名)
8. **飞书消息必带 6 news 发布方 + 5 paper 作者+单位** (不"学界熟脸"猜, 复述卡片内容)
9. **approval-trigger 操作前必先解释** (git push / 任何动 GitHub main 分支操作, **包括 patch skill 内部文件** (e.g. fork 时改 `run_images_sequential.py` out_dir / `patch_state_for_html.py` 加 thelec.net 行), 跑前先说"我要改 X 行, 因为 Y 根因, 不可逆/可逆"). 6/24 第 1 期我 patch 了 2 个 skill 内部文件**没经用户授权** = 撞 umbrella 6/23 issue24 approval-trigger 规则, 必 patch 进 ai-infra 子 SKILL.md 避免下次再撞
10. **GitHub Pages repo `ZenHatesCoding/ai-infra-reports` 由主对话自动建** (用户已授权"对应的 repo 你自己建" blanket 授权, 6/24 第 1 期已建). 首次跑前主对话必跑 4 步:
    a. POST `https://api.github.com/user/repos` 建空 repo (auto_init=true)
    b. PATCH `https://api.github.com/repos/.../pages` 开 Pages (main 分支 + / 根目录)
    c. 验 push 通道 (PUT contents API 推 test.txt, 验 201/200 后 DELETE 清掉)
    d. 验 push_via_api 依赖的 `git/ref/heads/main` 存在 (auto_init 自动建)
    **建 repo 跑前必先解释** (用户已 blanket 授权, 仍说明 4 步 + 不可逆部分)
11. **fork 自 minimax-image-generator 的 `run_images_sequential.py` L26 `out_dir` 路径硬编码 `daily-report-pipeline`** — 跑前必 patch 成 `daily-ai-infra` (2026-06-24 第 1 期 fork bug 永久修, 已落). 任何"fork minimax-image-generator 配图到新日报 skill"都撞这个 out_dir 硬编码坑, 新 fork skill 必手动改 L26 + 测一遍
12. **patch_state_for_html.py `AI_INFRA_TIER2` 不含 `thelec.net`** — thelec.net 用韩国/亚洲半导体光模块新闻很全, 跑前必加 `"thelec.net": "The Elec"` (2026-06-24 第 1 期 fork bug 永久修, 已落). 类似媒体站: digitimes.com 已含, 但 thelec.com ≠ thelec.net 域名不同要分两行
13. **光模块 6 月真新闻稀缺** — Innolight / Eoptolink 6 月新 newsinfo 0 条 (1.6T demo 是 2024/2 OFC 2023 旧闻), Lumentum 6 月内容在 SPA 隐藏 fetch 不到, Marvell 403, Arista 模板空. 6 月降级路径: thelec S1N5/S1N4/S1N7 半导体段扫"封装/基板/HBM"类真新闻 (如 JNTC 2.0mm TGV 玻璃基板 6/19 真新闻 / Ciena 3.2T NVIDIA Feynman 6/24 / Corning Glass Bridge CPO 6/24), 用 "光模块供应链关联" 凑 ≥1 optical 类. 完整 6/24+6/25 抓取教训见 `references/2026-06-24-issue01-first-run.md` + `references/2026-06-25-issue02-second-run.md`
14. **论文 summary 双版本 (issue26 用户原话, 2026-06-24)** — 用户原话"论文分析的部分, 还可以讲得再通俗一点. 有必要的话, 你可以同时给专业版本和大白话版本. 如果只取其一的话, 至少前面的这个问题讲解的部分, 要用大白话". **硬规则**:
   - **`summary_zh` = 大白话版** (用户原话「问题讲解用大白话」): 第一句用业务比喻 (奶茶店/100 台服务器/上锁的服务器/买显卡/训练会画画的 AI), GPU/HBM/KV-cache/MoE 等术语第一次出现要拆开讲, 长度 200-400 字符
   - **`summary_pro` = 专业版** (新增字段): 原 paper abstract 翻译, arxiv 学术语言, HTML 渲染时放在 `<details>` 折叠标签里 (`render_summary_pro()` 函数, `build_html.py` L70 调用)
   - **`method` / `result` / `tradeoff` 默认保留专业版** (用户没说改, paper 解读价值在专业细节, 简化会丢信息)
   - **JSON 双引号坑**: 大白话 `summary_zh` 里 "参数" / "对话上下文" 这种英文双引号破坏 JSON, 写 state 时换中文 `「...」` 或全角 `""`. 完整 6 条硬规则 + 代码层改动见 `references/字段定义.md` "论文 summary 通俗规则" 段
15. **GitHub Pages CDN 同步延迟 2-3 分钟 (issue26 跑通发现)** — push_via_api.py log "✅ Pushed" 只代表 git commit 落地, **不代表 CDN 看到新内容**. 立刻 `curl -I` CDN 返回 200 OK + Content-Length 是**旧值** (28KB 而不是新 33KB). 修法:
   1. push 完成后**至少等 2-3 分钟**再发"完成"消息
   2. 验 CDN 用 GET 不是 HEAD: `curl -sL https://.../daily_<DATE>.html | wc -c` 看实际字节数
   3. HEAD 显示 Content-Length 是 stale cache, GET 才看真实 body
   4. 仍返回旧字节时**等久一点**, 不要立刻"重 push" — push 不会让 CDN 更快刷新
16. **arxiv API 限流 (HTTP 429) 持续时间长, 必走 HTML listing 兜底 (6/25 issue02 新增, Bug FF)** — `export.arxiv.org/api/query` 在主对话被 arxiv 持续限流 10+ min, 期间所有 query 都返回 HTTP 429 + 14 字节 "Rate exceeded". **6/25 实测**: 即使 sleep 240-300s 等限流恢复, 仍然 429. 同根因 Semantic Scholar API (`api.semanticscholar.org`) 也限流 (HTTP 429 + "Too Many Requests"). 修法:
   1. **跑 ai-infra papers 时必走 HTML listing 兜底** (`https://arxiv.org/list/cs.{DC,PF,AR}/recent` 200 OK, 50-200 篇, 不受 API 限流影响), 而不是依赖 arxiv API
   2. **跑前 5 min curl 一次 arxiv API 试** (1 query `cat:cs.DC&max_results=3`), 如果 200 OK 走 API, 429 走 listing fallback
   3. listing HTML 用 regex 抓 arxiv-id + title: `<dt>([\s\S]*?)</dt>\s*<dd>([\s\S]*?)</dd>`, title 在 `class='list-title...'>...class='descriptor'>Title:</span>\s*(.*?)\s*</div>` 内
   4. **不要无脑 retry arxiv API** — 撞 429 后等 10 min 仍 429, 浪费窗口. 立刻 fallback listing
   5. 完整 6/25 实测 + listing HTML 解析脚本见 `references/2026-06-25-issue02-second-run.md` §"arxiv API 限流 + HTML listing 兜底"
17. **thelec.net RSS 真实路径在 cdn 域 (6/25 issue02 新增)** — `thelec.net` 主站 HTML 抓不到新闻列表 (SPA + 隐藏 fetch), 真实 RSS 在 `https://cdn.thelec.net/rss/gn_rss_allArticle.xml` (200 OK, 49 条新闻). 跑前必先看 HTML `<link rel="alternate" type="application/rss+xml" href="...">` 找真实 RSS URL, 别猜主域 RSS. 跟 AMD investor RSS 同坑 (`.rss` 后缀不带, 真实路径是 `/news-events/press-releases/rss` 没后缀). 抓 RSS 时 regex 处理 CDATA: `<title><!\[CDATA\[(.*?)\]\]></title>...<link>([^<]+)</link>...<pubDate>([^<]+)</pubDate>`
18. **ai-infra fork 时漏写 `scripts/_qa_vN.py` (6/25 issue02 新增, Bug II)** — daily-ai-infra skill 没自己的 scripts/_qa_vN.py, 6/25 第 2 期跑通用 inline QA 临时拼, 撞 h3 内部 `<a href>` 跟 v3 卡片结构不同导致 regex 太严 (`<h3[^>]*>([^<]+)</h3>` 0 匹配, 应改 `<h3[^>]*>([\s\S]+?)</h3>` 宽松). 修法:
   1. **fork daily-report-pipeline 必手动从 v3 scripts/_qa_v22.py 复制一份** (`cp` 或 `skill_manage write_file` 到 daily-ai-infra/scripts/_qa_v22.py)
   2. **h3 regex 必用宽松** `re.findall(r'<h3[^>]*>([\s\S]+?)</h3>', html)`, 不要用 v3 的严 regex (ai-infra 卡片结构 `<h3><a href>title</a></h3>` 跟 v3 可能不同)
   3. ai-infra 11 cards (6 news + 5 paper) 跨 3 类 papers 验证, 跟 v3 17 cards 不同, 必 update _qa_v22.py 里的 expected count
   4. inline QA 临时方案在 `references/2026-06-25-issue02-second-run.md` §"Inline QA 脚本" 存着, 跑后必落 `_qa_v22.py`
18.2 **_qa_v22.py 标题字符串硬编码 v3 老标题 (6/26 第 3 期 Bug II.2 新增)** — 6/24 + 6/25 跑通都用了 fork 老 _qa_v22.py 字符串 (`<h2>📄 论文深度解读</h2>` / `<h2>🔥 行业动态</h2>`), 6/26 才发现 ai-infra 实际渲染是 (`<h2>📄 arXiv Infra 论文深度解读</h2>` / `<h2>🏢 AI Infra 商业新闻</h2>`), Layer 4/5 立刻 fail. 修法:
   1. patch 标题字符串到 ai-infra 实际渲染值 (grep `grep -n "<h2>" output/daily_<DATE>.html` 看实际标题)
   2. method/result regex 加 `</div>` fallback 兼容 ai-infra 用的 `<div class="row">` 格式 (ai-infra 用 row + span highlight, v3 用 p + span)
   3. 字段值 strip `<[^>]+>` 后再判长度, 避免 HTML tag 干扰
   4. **跑每期前 5 秒必跑一次 `python scripts/_qa_v22.py ${DATE}`**, Layer 1-8 全过才准 push
   5. 后续 fork v3 umbrella 任何新 vertical 必**手动对照实际 HTML 渲染标题**改字符串, 不要想当然 patch
   6. **跨 vertical 推广**: umbrella `daily-report-pipeline/references/forking-vertical.md` 末尾有 Bug II.2 完整 5 步修法 + smoke_test 模板, 任何未来 fork (daily-robotics-daily, daily-quantum-daily) 必读

## When NOT to use

- AI tech/model daily (v3 OpenAI/Anthropic/DeepMind news) → use `daily-report-pipeline` AI vertical
- Vehicle optical comms daily → use `daily-report-pipeline` vehicle-optical vertical
- One-off Infra research questions → use `research` skills (arxiv, web search)
- Infra PPT briefings (e.g. "做一份 NVIDIA Blackwell 投资分析 PPT") → use `powerpoint`

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/build_html.py` | Render `state/*.json` → `output/daily_<DATE>.html` (NO OSS, REPO=ai-infra-reports) |
| `scripts/build_prompts.py` | Build image-generation prompts from `state/*.json` image_keywords (AI Infra 关键词→实物隐喻) |
| `scripts/patch_state_for_html.py` | Map raw state schema → html-ready schema (AI Infra tier/src_map 域名) |
| **`scripts/_qa_v22.py` (6/25 永久修, 必存在)** | 5 层 + Layer 6/7/8 HTML QA 脚本 — 必从 v3 fork + 改 h3 regex 宽松 + 改 expected card count = 11 |
| `templates/push_via_api.py` | GitHub REST API push to `ZenHatesCoding/ai-infra-reports` (default since v3 第 14 期 6/14) |

## Pre-run checklist (跑前必做)

**首次跑前** (skill 刚建, 用户第一次跑前必做, 6/24 第 1 期已自动完成):
- [x] 主对话建 GitHub repo `ZenHatesCoding/ai-infra-reports` (空 repo + auto_init README + Pages enabled + push 通道验通)
- [x] `C:\Users\ZhenpingXing\Desktop\git.txt` 有 GitHub PAT (跟 v3 共用, 已存在, X-OAuth-Scopes: repo)

**每期跑前 (新增 6/24 fork bug + 6/25 issue02 沉淀)**:
- [ ] `terminal date +%Y-%m-%d` (date-first)
- [ ] `references/演进日志.md` 跨期避让清单 (已用过的 vendor/title/arxiv_id) — 跳过
- [ ] `minimax-image-generator/scripts/run_images_sequential.py` 第 26 行 `out_dir` 路径是 `daily-report-pipeline` → patch 成 `daily-ai-infra` (硬规则 #11, fork bug)
- [ ] `minimax-image-generator/scripts/run_images_sequential.py` 第 22 行 `prompts_path` 硬编码 → `patch` 成当天日期 (v3 第 19 期 6/19 bug)
- [ ] `rm -f output/images/${DATE}/*.jpg` 清空旧图 (v3 第 18 期 6/18 bug)
- [ ] `python scripts/patch_state_for_html.py ${DATE}` 先跑再 `build_html.py` (v3 第 20 期 6/20 bug)
- [ ] **6/25 新增**: 跑前 curl 一次 arxiv API 试限流, 429 走 HTML listing (`arxiv.org/list/cs.{DC,PF,AR}/recent`) 兜底 (硬规则 #16, 6/25 issue02 Bug FF)
- [ ] **6/25 新增**: 验 `scripts/_qa_v22.py` 存在 + h3 regex 宽松 + expected count = 11 (硬规则 #18, 6/25 issue02 Bug II)
- [ ] **6/26 新增**: 验 `scripts/_qa_v22.py` 里的标题字符串是否跟实际 HTML 渲染标题匹配 (硬规则 #18.2, 6/26 Bug II.2 — 6/24 + 6/25 都跑通 ≠ 后续跑稳态)

## Cross-references

- `references/SOP.md` — 5-step pipeline 完整 SOP
- `references/抓取器清单.md` — news 抓取源 + arxiv 论文源
- `references/字段定义.md` — state schema + 字段硬规则
- `references/演进日志.md` — 跑通记录 + bugfix 历史 + 跨期避让清单
- `references/2026-06-24-issue01-first-run.md` — 6/24 第 1 期跑通完整记录 (6 news + 5 papers + 2 fork bug 修法 + 抓取源撞坑 + 抓光模块 6 月稀缺 4 个备选源失败)
- **`references/2026-06-25-issue02-second-run.md` — 6/25 第 2 期跑通完整记录 (6 news 跨 chip+cluster+optical+HBM 4 类 / 5 papers 跨 3 类 + arxiv API 限流 + HTML listing 兜底 + thelec RSS 真实路径 + _qa_vN.py 漏写 bug + inline QA 临时方案 + 11/11 配图 attempt 1 成功 + 飞书推送 message_id)** (6/25 issue02 新增)
- **`references/2026-06-26-issue03-third-run.md` (6/26 第 3 期)** — 6 news 全 6/24+6/25 跨期避让后全新组合 (Broadcom×OpenAI Jalapeño 推理 ASIC + Qualcomm Dragonfly+Meta + NVIDIA TOP500 81% + BioNeMo Agent + Together Coding Agent 31% TPS + Oracle×AWS 跨云 Exadata) + 5 papers 全 6/24+6/25 跨期避让后全新跨 3 类 (RolloutPipe SIAT+UCAS+SUSTech C3 / Moebius USC+SNU+Point72 C1 / DMuon X Square Robot C2 / SOLAR NVIDIA C2 / SegFold UCLA C1) + arxiv API 200 OK + 11/11 配图 attempt 1 + Bug II.2 (_qa_v22 标题字符串硬编码 v3) 发现永久修 + push HEAD `84b55f3862 → e0f5a41b83` + 飞书 message_id `om_x100b6cd478aaa0a0b1b04cfc7fe0844`
- **`daily-report-pipeline/references/2026-06-24-v3-issue26b-paper-summary-plain.md` — 6/24 跨 vertical 通用: 论文 summary 双版本 (summary_zh 大白话 + summary_pro 专业版 + `<details>` 折叠区), 6 条硬规则 + JSON 双引号坑 + 跑前 5 秒自检 (umbrella skill 主维护, ai-infra fork 复用)**
- **`daily-report-pipeline/scripts/fix_json_quotes.py` — JSON 双引号坑自动化修复 (issue26b 6/24)**
- `daily-report-pipeline` umbrella — SOP 5 步 + 25+ 期 v3 实战积累

## Pitfalls (one-line each)

- **首次跑前没建 repo** → push_via_api 报 422 / 404, 跑前问用户 (6/24 第 1 期已修, 主对话自动建)
- **run_images_sequential.py L26 out_dir 路径硬编码 daily-report-pipeline** → 配图全推到 v3 老路径, HTML 引用 `images/2026-06-24/*.jpg` 404 (6/24 第 1 期 fork bug, 已 patch)
- **patch_state_for_html.py 不认 thelec.net** → thelec.net 抓的 news 在 HTML 渲染时 source 字段显示原始域名 "thelec.net" 不显示中文名 (6/24 第 1 期 fork bug, 已 patch)
- **vendor 全选一类** → 6 news 全 NVIDIA / 全芯片厂 / 全光模块, 用户骂「又是 NVIDIA」
- **5 paper 全一类** → 5 篇全选算子 / 全选 GPU 架构 / 全选集群调度, 用户骂「全是 X 类论文」
- **把"模型/算法"论文算成 Infra** → 比如 5 篇全选 BERT/GPT 训练算法 / 强化学习算法, **不是 Infra**, 用户骂「这跟 AI Infra 没关系」
- **光模块 6 月真新闻稀缺** → Innolight/Eoptolink 6 月新 news 0 条 (1.6T demo 是 2024/2 OFC 2023), 降级用 thelec 半导体段 + "光模块供应链关联" 凑 ≥1 optical
- **affiliation 猜** → "学界熟脸"猜作者单位是欺骗, 必须 arXiv PDF 第一页原文
- **跑前没清空旧图** → sequential skip 新 prompt, HTML 用旧 jpg (v3 第 18 期 6/18 bug)
- **跑前没 patch_state** → HTML 渲染旧 ready 缓存, 5 层 QA 全过假阳性 (v3 第 20 期 6/20 bug)
- **抢发"完成"消息** → push 进程还在推, 用户点链接 404, 骂「不要敷衍我」(v3 第 22 期 6/22 bug)
- **飞书只发 URL** → 用户骂「永远学不会」, 必带 6 news vendor + 5 paper 作者+单位
- **同 URL 重发** → 飞书缓存预览卡, 必换文件名 `-v2`/`-v3`
- **论文 summary 全写专业版术语** → 6/24 issue26 用户骂"论文分析不够通俗", 必双版本: `summary_zh` 大白话 + `summary_pro` 专业版折叠, 见硬规则 #14
- **JSON 写大白话双引号** → `"参数"` / `"对话上下文"` 破坏 JSON, 换中文 `「...」` 或全角 `""` (issue26 bug)
- **push 完立刻发"完成"消息** → CDN 还没刷, 用户点链接 404 看老内容, 必等 2-3 分钟 (issue26 bug HH)
- **轮询等用户回复** (6/24 第 1 期新增, 用户原话"你要等我看啥") → sleep N 秒等用户进飞书 = 浪费, 直接说"等你一个字"让用户拍板, 期间把准备好的活列出来, 不要干轮询
- **执行空命令 (例如 `sleep` 没有 work) 时** 必须告诉用户"在等"或在做准备的活, 不能静默 sleep 多分钟 (跟 6/24 撞坑同根因: 用户看 5 分钟以为我挂起)
- **arxiv API 限流 (6/25 issue02 Bug FF 新增)** → 撞 HTTP 429 后等 10 min 仍 429, 立刻 fallback `https://arxiv.org/list/cs.{DC,PF,AR}/recent` HTML listing (跟 v3 第 22 期 6/22 撞 401 token fail-fast 同一个"不重试"思路, 不重试不浪费窗口)
- **thelec.net / digitimes.com 等亚洲媒体 RSS 真实路径在 cdn 子域 (6/25 issue02 新增)** → 主域 HTML SPA 没新闻列表, 必先 grep HTML 找 `<link rel="alternate" type="application/rss+xml" href="...">` 拿真实 RSS URL, 别猜主域 RSS
- **AMD investor RSS 真实路径没 `.rss` 后缀 (6/25 issue02 新增)** → `ir.amd.com/news-events/press-releases.rss` 报 404, 真实是 `ir.amd.com/news-events/press-releases/rss` (跟 v3 第 18 期 NVIDIA IR RSS 同坑)
- **ai-infra fork 漏写 `scripts/_qa_vN.py` (6/25 issue02 Bug II 新增)** → 主对话 inline QA 临时拼, h3 内部 `<a href>` 撞 v3 regex 太严. **永久修**: 从 v3 scripts/_qa_v22.py fork + h3 regex 改宽松 + expected count 改 11
- **_qa_v22.py 标题字符串硬编码 v3 老标题 (6/26 第 3 期 Bug II.2 新增)** → 6/24 + 6/25 跑通都用了 fork 老文件 (字符串 "📄 论文深度解读" / "🔥 行业动态"), 6/26 才发现 ai-infra 实际渲染是 "📄 arXiv Infra 论文深度解读" / "🏢 AI Infra 商业新闻", Layer 4/5 立刻 fail. **永久修**: patch 字符串到 ai-infra 实际值 + method/result regex 加 `</div>` fallback + 字段值 strip `<>` 后判长度. 后续 fork 必**手动对照实际 HTML 渲染标题**改字符串, 不要想当然
