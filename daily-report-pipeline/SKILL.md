---
name: daily-report-pipeline
description: "Generate vertical-specific daily industry reports (AI news, vehicle optical comms, etc.) as HTML uploaded to GitHub Pages with a Feishu link. Class-level umbrella covering the shared 5-step pipeline (collect → summarize+illustrate → render → upload → deliver). Each vertical is a sub-skill in `references/verticals/`. Use when the user says \"跑日报\" / \"做今天的 X 日报\" / \"跑 v3 日报\" / \"做 V3 AI 洞察日报\" / \"跑车载光通信日报\"."
version: 1.5.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [content-pipeline, daily-report, github-pages, feishu, html-rendering, multi-vertical]
    related_skills: [minimax-image-generator, powerpoint, feishu-file-delivery]
    absorbed_skills: [ai-tech-daily-v3, vehicle-optical-daily]
---

# Daily Report Pipeline

Class-level workflow for any "vertical X daily report" — produces an HTML report rendered from a small JSON state file, uploaded to GitHub Pages, and delivered as a Feishu message with the CDN link. Currently three verticals are supported (see `references/verticals/`):

- **AI tech daily** (v3) — 6 vendor news + 6 media headlines + 5 arXiv papers + 6 OSS projects, **cron-able** (high news density). See `references/verticals/ai-tech.md`.
- **Vehicle optical comms daily** — 6 industry news + 4 standards dynamic + 3 patents. **Manual trigger only** (low news density). See `references/verticals/vehicle-optical.md`.
- **AI infra daily** (standalone skill `daily-ai-infra/`) — 6 chip/optical/cluster news + 5 arXiv infra papers, no OSS. Manual trigger. See `daily-ai-infra/SKILL.md`.

If the user asks for a *new* vertical ("做一个 X 行业日报"), follow the **5-step pipeline** below and copy `references/verticals/ai-tech.md` as the starter template — only the data sources and module counts change. **For module-divergent verticals (dropping/adding a whole module), fork to a standalone skill instead** — see "Adding a new vertical" below for Mode A vs Mode B and `references/forking-vertical.md` for the 3-place pitfall checklist.

## When to Use

- "跑日报" / "做今天的 v3 AI 日报" / "跑车载日报" / any X-vertical daily report
- "Run today's AI daily" / "Generate vehicle optical daily"
- Any content pipeline that: collects from N RSS/HTML sources → LLM-summarizes with image prompts → renders HTML → pushes to GitHub Pages → Feishu-sends the link

**Do not** use for: one-off document summaries, PPT/deck creation, ad-hoc research reports. Use `powerpoint`, `web-document-acquisition`, or `research-paper-writing` instead.

## The 5-Step Pipeline (universal)

| Step | Action | Entry | Details |
|------|--------|-------|---------|
| 1 | Data collection (date-first + main-thread bare curl for ALL modules, subagent only for short fetch tasks) | Main: `terminal date +%Y-%m-%d` → curl OpenAI/Anthropic RSS (Safari UA), DeepMind/DeepSeek HTML, Google Patents for vehicle-optical, arxiv abs + PDF (pymupdf affiliation), api.github.com (oss stars verify), hf-mirror api/papers. Subagents: NONE for state-writing tasks. (6/21 papers 600s + 6/24 oss 600s 撞两次后, news + papers + oss 全部模块都走主对话, 不派 subagent 写 state) | `references/抓取器清单.md` + vertical-specific source list |
| 2 | LLM processing + image illustration (delegated to `minimax-image-generator`) | **Two-round LLM subagent split (proven pattern)**: round-1 raw fetch subagent (curl + select 5/6 items + write raw JSON to Temp); round-2 LLM-reading subagent (read raw JSON + write Chinese精读 fields to state). News goes in main thread (subagents hit `max_iterations: 50` 2x in a row on news) | `references/配图与LLM处理.md` + vertical-specific schema |
| 3 | Render | **`python scripts/patch_state_for_html.py <DATE>` 先跑** → 再 `python scripts/build_html.py <DATE>` | patch_state_for_html.py 把 raw state 映射成 html-ready schema 写到 `state/*_html_ready.json`; build_html.py 的 `_load_ready()` 优先读 ready 缓存, 跳过 patch = 用旧 ready 渲染, 5 层 QA 全过但内容是昨天的 |
| 4 | Upload GitHub Pages | **`templates/push_via_api.py` REST API (default, with retry+backoff) + git CLI (fallback)**. REST API is now the default (was git CLI, kept hitting lock bugs 3 runs in a row on 6/11/12/13); REST API also hit transient SSL on 6/14, added `gh_api()` retry (3 local + 30s batch rerun) | `references/upload-pipeline.md` §1.4 |
| 5 | Feishu-send link | `send_message(target="feishu", ...)` with CDN URL | `references/HTML与上传.md` last section |

## Content rendering principles (apply to all verticals, every field)

> Cross-cutting rules that govern how **every text field** gets rendered — applies to news / paper / oss / patent / standards / anything. Captured 6/22 after v3 第 23 期 bug (`patch_state_for_html.py` 硬截 200 字 + `...`, 5/5 paper 全部中招, 用户骂「表演日报」). **These rules prevent the bug class, not just the bug**.

1. **脚本层永远不硬截断字段** —— `[:200] + "..."` / `[:500] + "..."` / `textwrap.shorten()` 等等带省略号的截断都是 bug 信号. LLM 写多少字段就渲染多少, 字段走**全文**, **不要脚本预截**.
2. **字段长度 = HTML CSS 控, 不靠 Python 控** —— `line-clamp` / `max-height` / `overflow: hidden` / 自然换行, 让浏览器决定. 写脚本截字符串就是夺了浏览器的权.
3. **「目标长度」是给 LLM 的参考, 不是给脚本的硬上限** —— `references/论文精读字段定义.md` 的「problem 50-100 字」是 LLM 写 state 时的**目标** (写 50-100 OK、写 120-150 也 OK, LLM 觉得需要更详细就写). 任何 scripts 看到目标长度就当 hard cap 截断 = bug.
4. **「字段含 `...`」 = LLM/人都看得出来的「信号不对」** —— 跑日报前 5 秒自检:
   ```bash
   grep -oE 'style="color:#ccc;\">[^<]+\\.\\.\\.' output/daily_<DATE>.html  # 任何字段结尾 ...
   grep -oE '<p[^>]*>[^<]{50,}\\.\\.\\.</p>' output/daily_<DATE>.html      # 任何段尾 ...
   ```
   任一命中 = 回去查哪个 scripts 在硬截.
5. **QA 必加「字段无 `...`」assert** —— `_qa_vN.py` 必含 Layer: `assert no 渲染字段结尾 '...'`, 否则 5 层 QA 仍可全过但用户看到全 `...`.
6. **scripts 里搜 `[:\\d+] ?\\+ ?[\"']\\.\\.\\.[\"']` 这种「切片+加省略号」pattern = 全是历史遗留** —— 跑日报前 5 秒扫一遍, 全部改成全文 + HTML CSS 控长.
7. **「论文 problem 字段」必大白话 + 同步提供专业版 (issue26b, 2026-06-24 用户原话)** —— "论文分析的部分, 还可以讲得再通俗一点. 有必要的话, 你可以同时给专业版本和大白话版本. 如果只取其一的话, 至少前面的这个问题讲解的部分, 要用大白话". 跨 vertical 通用 (AI tech / vehicle-optical / AI Infra), 完整 6 条硬规则 + 代码层改动 + 跑前 5 秒自检 + JSON 双引号坑见 `references/2026-06-24-v3-issue26b-paper-summary-plain.md`. **必跑 `python scripts/fix_json_quotes.py <state.json>` 验证 JSON 有效性** (大白话版里英文 `"参数"` 破坏 JSON). 字段定义层改: `problem` 字段名 → 业务比喻开场, GPU/HBM/KV-cache/MoE 等术语第一次出现拆开讲, 50-150 字 (umbrella) 或 200-400 字 (AI infra fork).
4. **「字段含 `...`」 = LLM/人都看得出来的「信号不对」** —— 跑日报前 5 秒自检:
   ```bash
   grep -oE 'style="color:#ccc;">[^<]+\.\.\.' output/daily_<DATE>.html  # 任何字段结尾 ...
   grep -oE '<p[^>]*>[^<]{50,}\.\.\.</p>' output/daily_<DATE>.html      # 任何段尾 ...
   ```
   任一命中 = 回去查哪个 scripts 在硬截.
5. **QA 必加「字段无 `...`」assert** —— `_qa_vN.py` 必含 Layer: `assert no 渲染字段结尾 '...'`, 否则 5 层 QA 仍可全过但用户看到全 `...`.
6. **scripts 里搜 `[:\d+] ?\+ ?["']\.\.\.["']` 这种「切片+加省略号」pattern = 全是历史遗留** —— 跑日报前 5 秒扫一遍, 全部改成全文 + HTML CSS 控长.

**已知反例** (已修, 6/22 v3 第 23 期 + 6/23 v3 第 24 期):
- `scripts/patch_state_for_html.py:96-97` 旧代码: `if len(problem) > 200: problem = problem[:200] + "..."` —— 5/5 paper 100% 中招, 用户骂"表演日报". 修法: `problem = p.get("summary_zh", "")` 走全文, 旧代码保留为注释 (history 索引), 不删 (USER.md 原则「默认只编辑不删除」).
- `scripts/patch_state_for_html.py` `patch_news` 旧代码: `insight = summ[-150:].split("。")[0] + "。"` —— 6/6 news 中招, 用户骂"灯泡 💡 后面那段文字被截掉了". 修法: `insight = n.get("insight", "")` 直接读 state.insight 字段, 旧代码保留为注释.

**所有 vertical 的所有字段都适用** (news summary / paper problem/method/tradeoff/result/team / oss desc_zh / patent claim / standards body): 全文 + CSS 控长, 不脚本预截.

### 🚨 `patch_state_for_html.py` 字段映射原则 (6/23 issue24 沉淀, 跨 vertical 通用)

issue23 (paper problem) + issue24 (news insight) 都是同根因: **patch script 不尊重 state 字段, 自己造值** (从其他字段截 / 拼 / split).

**铁律**:
- patch script 的字段映射 = **读 state 自身字段**, **不算不算不截**
- state 写啥就渲染啥, **patch 不准自己造值**
- 适用所有 vertical (news/paper/oss/patent/standards), 任何 patch_state_for_html.py 子函数
- 跑日报前 5 秒扫一遍 patch 脚本, 看有没有 `[字段][:\d+] + ...` / `.split().[0]` / `[:N].split("。")` 之类的"算字段"pattern, 全是历史遗留, 全部改成 `field = state.get("field", "")` 全文

## Hard rules (apply to all verticals)

### 🚨 Date-first (user has yelled about this 5+ times across 06-07, 06-08, 06-14, 06-15, 06-16)

**First action on "做今天/今天 X 日报" is `terminal date +%Y-%m-%d`. Don't ask, don't trust session context.** Session timestamp ≠ real date.

### 🚨 交付前必做成品层 QA (v3 第 17 期 6/17 新增, 用户骂「你他妈自己看过吗」)

**State 全过 ≠ HTML 渲染正确**。6/17 v17 验收清单第一层全过、CDN 200、HTML 18107 字节推上去，**但 17 个 h3 标题全空、6 张图 src 重复成 `images/images/...` 全 404、paper 4 个字段 3 个空**。用户骂完才知道。

**build_html.py 跑完 + 推 CDN 前必跑第二层 + 第三层 QA**（不跑不准飞书）：

1. **HTML 文本层**（grep 5 行 + assert）—— 见 `references/验收与边界.md` 第二层
   - h3 标题非空（state 写 `repo` 不会自动映射到 build_html 读的 `name`）
   - img src 不重复（`/images/images/` 是 bug 信号）
   - 抽样 5 张图 curl 200 + size > 10KB
   - paper 4 个字段（方法/效果/团队/取舍）非空
   - oss 卡片 desc 非空
   - **paper 链接必查** — `arxiv.org/abs/p0X` (X=1-5) 出现 = build_html 用了 `id` 字段, 假链接 (6/18 v2 新增)
2. **CDN 200**（curl `https://ZenHatesCoding.github.io/ai-daily-reports/daily_<DATE>.html` Content-Length > 30KB）
3. **浏览器视觉抽样**（`browser_navigate` + `browser_console` 跑 img complete + `browser_vision` 截图）—— 见 `references/验收与边界.md` 第三层

**所有 assert 失败 / CDN Content-Length < 30KB / 浏览器 broken > 0 = 不准 push + 不准飞书**。

补一句：v3 SOP 里这个验收**之前只查 state 层**（json 字段），6/15 6/16 都漏过没查渲染层。**「没自审就交付」是用户 6/17 主要反馈点**。

**已固化为 5 层 QA 脚本**: `scripts/_qa_v18.py` —— 跑 `python scripts/_qa_v18.py` 一次过 5 层, 6/18 v2 跑通时实际产出 27674B 17 cards 0 假链接。

### 🚨 HTML 渲染层必自己抽查渲染结果 (v3 第 24 期 6/23 issue24 Round 2 沉淀, 用户骂「做出来的时候难道不应该看一眼吗」)

**5 层 QA 全过 ≠ 内容合理**。6/23 issue24 v2 修复 news insight 字段后, 跑 `_qa_v22.py` 5 层全过, **但 5/5 paper `result` 字段全空** (patch_state paper result 从 `key_findings[1:3]` 取, state 没这字段, patch 后空字符串, build_html 渲染 `<div class="row"><span class="highlight">📊 效果：</span></div>` —— 5 层 QA "method 字段 5 条 + oss desc 6 条" 全过, 但 user 看到 paper 卡片效果栏空)。用户原话: "做出来的时候难道不应该看一眼吗"。

**根因**:
- 5 层 QA 查的是**结构**(h3 数 / img 数 / 外链非假 / paper method 字段非空 / oss desc 字段非空), 不查**字段值是不是合理**
- patch_state 字段映射 bug 会导致**字段渲染为空但 QA 仍全过** —— "假阳性"模式
- 自动化 QA 不能替代**人眼看渲染结果**

**硬规则 (推 CDN 前 30 秒必做, 不跑不准 push)**:
1. **grep HTML 抽样 5 个核心字段实际渲染内容**, 不只是"非空" — 看具体值是不是合理:
   ```bash
   # news insight 字段 (开头 + 长度)
   grep -oE '💡 [^<]{30,}' output/daily_<DATE>.html | head -3
   # 期望: 6 条都从 "OpenAI 从..." / "Codex 从..." 之类完整开头, 不接 ", 包括 GPT..."
   
   # paper result 字段 (开头 + 长度)
   grep -oE '📊 效果：</span>[^<]{20,}' output/daily_<DATE>.html | head -3
   # 期望: 5 条都从具体 benchmark 名 + 数字开头, 不是空的
   
   # paper problem 字段 (无 ... 截断)
   grep -oE '<p style="color:#ccc;">[^<]+' output/daily_<_DATE>.html | grep -v '...$'
   
   # oss desc 字段 (长度合理)
   grep -oE 'desc_zh"[^>]*>[^<]{50,}' output/daily_<DATE>.html | head -3
   ```
2. **任何字段渲染空 / 长度 < 50 字符 / 开头是 "..." 之类断片** = 立刻回去查 patch_state 字段映射, **不准 push**
3. **不要只信 `_qa_vN.py` 全过的 log** — 它查的是结构, 你查的是内容, 两者独立

**5 层 QA Layer 8 (新加, 6/23+ 强制)**: 字段值合理性抽样
```python
# _qa_vN.py 加 Layer 8: 抽查 5 个核心字段的实际渲染内容, 不只是非空
import re
sample_checks = {
    'news insight': (r'💡 ([^<]+)', 6, 100),     # 期望 6 条, 每条 >= 100 字符
    'paper result': (r'📊 效果：</span>([^<]+)', 5, 50),  # 期望 5 条, 每条 >= 50 字符
    'paper method': (r'⚙️ 方法：</span>([^<]+)', 5, 30),
    'oss desc': (r'class="desc"[^>]*>([^<]+)', 6, 80),
}
for field, (pat, expected_count, min_len) in sample_checks.items():
    matches = re.findall(pat, html)
    short = [m for m in matches if len(m) < min_len]
    assert len(matches) >= expected_count, f"❌ Layer 8 FAIL: {field} 期望 {expected_count} 条实际 {len(matches)}"
    assert len(short) == 0, f"❌ Layer 8 FAIL: {field} 有 {len(short)} 条 < {min_len} 字符 (内容可疑, 回去查 patch_state 字段映射)"
```

**6/23 实测**: v2 修了 insight (6 条 369-576 字符全合理), 但 result 字段我**没自己 grep 看**就推了 — 5/5 result 字段空, 用户点开看到 paper 卡片效果栏全是 `📊 效果:` 后空白。**修了 v3 后, 抽 grep `📊 效果：</span>[^<]{20,}` 才看出来 result 是空**。

**用户态度 (沉淀)**: 用户**逐字读**日报, 看到任何字段空白/截断/异常都会立即发火。"5 层 QA 全过" 是**自动化保底**, **人眼抽样看渲染结果** 是**必要人工环节**, 两者独立, 不能用一个替代另一个。

### Image-illustration is delegated (don't reinvent)

All image generation goes through `minimax-image-generator` skill. **Do not** generate images inline — the skill handles quota exhaustion (SVG placeholder, never blocks the pipeline) and the 1033-system-error sequential runner (`scripts/run_images_sequential.py` + 25s backoff). Always pass `image_keywords` (list[str] or str — both accepted since 6/8 fix) extracted from content (entity words + physical-object metaphors + multi-line "no X" constraints to avoid garbled text).

### State.json is concurrent-sensitive

Before `write_file` on a state JSON, run `read_file` first (subagent boundaries are not inherited; the warning "sibling subagent modified files the parent never read" fires on direct write of files touched by sibling subagents). Read-then-write prevents silent overwrite.

### 🚨 News state image 必填 backfill (v3 第 17 期 6/17 新增)

**`build_html.py` 会校验 `image` 字段非空, 但 subagent 写 state 时只填 `image_keywords` 不填 `image` (image 是配图跑完后才有的 jpg path)**。新流程:

1. **subagent 任务里**显式说 "`image` 字段留空, 不要预填占位字符串"
2. **主对话跑完 gen_images.py 后**, **backfill** state:
   ```python
   for state_name, prefix, count in [
       ('news_items_v2', 'news_items_v2', 6),
       ('paper_summaries_v2', 'paper_summaries_v2', 5),
       ('oss_summaries_v2', 'oss_summaries_v2', 6),
   ]:
       d = json.load(open(STATE / f'{state_name}.json', encoding='utf-8'))
       for i, it in enumerate(d['items']):
           if it.get('id'):
               it['image'] = f'{prefix}_{i:02d}.jpg'
       json.dump(d, open(STATE / f'{state_name}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
   ```
3. **绑定按 `items` 数组顺序** (不是 id 也不是 title) —— gen_images.py 输出按 prompt 顺序写 `*_00.jpg`、`*_01.jpg`...

**没 backfill 跑 build_html.py = "6 news 缺 image" 报红 + 中断**。详见 `references/2026-06-17-v3-issue17-bugfixes.md`。

### 🚨 MiniMax 1026 input_new_sensitive fallback (v3 第 22 期 6/22 新增)

**现象**: 配图 sequential 跑 17 张时, **含政治/人名/政府/出口管制** 的 prompt (如 `Trump, Anthropic, export control, national security, government policy`) 第 1 次 attempt 撞 MiniMax 1026 `input new_sensitive`. 3 次 retry 同一 prompt **全部 1026 fail**.

**修法 (单 prompt 模式, 不要 restart 整个 sequential 浪费配额)**:
```python
import json, subprocess, time
from pathlib import Path

prompts_path = Path(r"C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_<DATE>.json")
out_dir = Path(r"C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-report-pipeline/output/images/<DATE>")
script = r"C:/Users/ZhenpingXing/AppData/Local/hermes/skills/minimax-image-generator/scripts/gen_images.py"

# 找 fail 的 prompt, 改 image_keywords 替换敏感词为抽象词
prompts = json.load(open(prompts_path, encoding='utf-8'))
for p in prompts:
    if p['id'] == 'news_items_v2_<DATE>_01':  # 撞 1026 的那条
        NO_X = "Abstract photorealistic scene, soft cinematic lighting, painterly style, no text whatsoever, no logos, no letters, no characters, no symbols, no watermark, no captions, no labels, no annotations, no diagrams, no charts, no graphs, no flowcharts, no equations, no formulas, no pseudocode, no data visualization. 16:9"
        # 关键: 替换所有敏感词为抽象词 (避免人名/政府/政策/出口)
        p['prompt'] = f"Editorial illustration: AI company, regulatory oversight, policy review, corporate impact, business consequences, abstract scene, . {NO_X}"

# 写回 + 单 prompt 跑
json.dump(prompts, open(prompts_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
tmp_json = Path(r"C:/Users/ZhenpingXing/AppData/Local/Temp/_one_prompt.json")
one = [p for p in prompts if p['id'] == 'news_items_v2_<DATE>_01']
json.dump(one, open(tmp_json, 'w', encoding='utf-8'), ensure_ascii=False)
subprocess.run(['python', script, '--input', str(tmp_json), '--output', str(out_dir)], timeout=120)
```

**6/22 实测**: news_01 (TC Trump vs Anthropic) 3 次 retry 同一 prompt 全 1026 fail, 用 `AI company, regulatory oversight, policy review, corporate impact, business consequences` 替换后 attempt 1 成功. **16/17 + 1 修复 = 17/17**.

**预防 (image_keywords 写时就避免敏感词)**: 
- ❌ 避免: `Trump, Biden, China, Russia, US government, export control, national security, war, military, regulation` 单独成词
- ❌ 避免: 真实人名 (`Trump`, `Musk`, `Zuckerberg`) + 政策词组合
- ✅ 用抽象词: `AI company, regulatory, policy, corporate impact, business consequences`

**1026 ≠ 2056**: 1026 = input sensitive (prompt 撞政治/人名/暴力), 2056 = quota exhausted (走 SVG placeholder). 两个**不能混**. 详见 `references/minimax-image-api.md`.

### 🚨 Papers/Oss subagent 撞 max_iterations=50 不写盘 (v3 第 22 期 6/22 新增)

**现象**: 1 个 subagent 同时跑 papers (5) + oss (6) 在限时 300s 撞 max_iterations=50 API call 上限, **state JSON 没写出**, 跟 6/21 撞 600s timeout 同样问题. 即使任务设限时 300s, subagent 在 `terminal call × 5 PDF download + 5 abs fetch + 3 html 实验版 + 2 vision_analyze + 5 oss verify + 1 state write` 流程下极易撞 50 call.

**修法 (主对话接管 pattern, 跟 6/21 同样)**:
1. **派 subagent 之前**主对话**先 curl HF papers JSON** (hf-mirror.com/api/papers?date=2026-06-22) 拿 50 条候选 + 按 upvotes 排序 + 筛 5 个不同子领域
2. **主对话直接拉 5 abs + 5 PDF + 3 html 实验版**, vision_analyze affiliation
3. **主对话直接 write state JSON** (不要再 subagent 写)

**判断标准**:
- subagent 任务里要 5+ arxiv abs fetch + 5+ PDF download + 3+ HTML 实验版 + 2+ vision_analyze + 1 state write ≈ 15+ terminal/curl call + 2 vision call = **17+ LLM-driven tool calls**, 极易撞 50
- 限时 < 400s + 多 subagent 派发 = 高概率撞
- **修法**: 把数据采集部分在主对话做, subagent 只做"LLM 处理" (读 + 写 state)

**6/22 实测**: subagent 跑 max_iterations=50 exit_reason='max_iterations', 0 state write. 主对话接管后跑完 (拉 5 abs + 5 PDF + 3 html + 2 vision + 写 paper state + 写 oss state).

### 🚨 飞书日报推送必须带作者/单位 (v3 第 17 期 6/17 Round 4 新增, 用户骂 3 次)

**HTML 渲染正确 ≠ 飞书消息复述了卡片内容**。6/17 v17 推飞书时只发标题 + 一行简介，**没把 6 news 发布方 / 5 paper 作者+单位 / 6 oss 组织+平台**复述到消息里，用户骂「他妈永远学不会」+「你就在骗我」(我根据学界熟脸猜了 Princeton/NYCU，没去 arXiv 拉 PDF 核对 = 欺骗)。

**强制复述模板**（飞书消息正文，**不是 HTML 卡片里**）：

- 6 news：**发布方** (OpenAI / Anthropic / DeepMind / MIT Tech Review / ...)
- 5 paper：**作者名单 + 真实单位**（从 arXiv PDF 第一页 affiliation block 拿原文，**不许"猜"**）
- 6 oss：**组织 + 平台** (从 url 提取 owner)

**作者单位硬规则**（不许猜的硬约束）：

1. 拉 `https://arxiv.org/pdf/{arxiv_id}` PDF
2. `pdftotext -l 1` 抽第一页（损坏则用 `pymupdf` 转 PNG + `vision_analyze`）
3. 找 `¹ / ² / ³` 数字上标对应的 affiliation 行（典型格式：`1University X, 2Company Y`）
4. 飞书推送里**逐条列**：`Nick Jiang¹, Isaac Kauvar² → ¹Stanford, ²Anthropic`
5. **没拉到原文的 paper** 标「PDF 未拉取，作者单位待核」——**不要自己猜**
6. **PDF 解析 3 工具全失败** (pdftotext + pypdfium2 + pymupdf) → 降级为「待核」, 6/18 v2 跑通时本环境 arxiv PDF 全部 Data format error, 5 篇 paper 全部标"待核", **绝不"学界熟脸"猜**
7. **subagent pymupdf 报告 ≠ 主对话核实** (6/19 实测): subagent 在另一个 shell 环境, pymupdf 能解析 PDF 拿到 affiliation, **但主对话 pdftotext 失败时, subagent 报告要标 "subagent 报告未独立验证"** —— 不能直接当核实
8. **arxiv HTML 实验版是第 3 提取工具** (6/20 新增): `https://arxiv.org/html/{id}v1` 拿 affiliation block, 实测 4/5 正确, 跟 subagent pymupdf 报告**双源交叉**是 6/20 5/5 全核的关键

详细命令链见 `references/arxiv-affiliation-extraction.md`。

### 🚨 "重跑" = 5 步 pipeline 完整跑, 不是修补 (v3 第 18 期 v2 6/18 晚上新增, 用户骂"别你妈修修补补了")

用户说"重跑" / "重做" / "全部重跑" = **5 步 pipeline 完整跑一次**:

1. 数据采集 (curl 重抓 + subagent 重选)
2. LLM 处理 (state 全重写)
3. 配图 (rm 旧图 + 跑配图)
4. 渲染 (build_html 重跑)
5. push + 飞书 (v2 文件名)

**禁止**:
- 跳过 1-3 步直接复用旧 state 修 build_html 算"修补" — 用户骂点
- 3 步全跑 ≠ 重跑, 必须 5 步全跑

**判断流程**:
- "重跑" / "重做" / "全部重跑" → 5 步全跑
- "修一下" / "改 X" / "把 Y 改 Z" → 单步修复
- "再发一次" / "重发链接" → 只重 push + 飞书, 不重做内容

### 🚨 不要自作主张"换源"做内容变更 (v3 第 18 期 v2 6/18 晚上新增, 用户骂"谁让你换源的")

**修链接 bug** = build_html 字段映射 / 拼错 / 缺 arxiv_id 等**技术修复**, 状态不变。
**换源** = 内容决策 (把 1 个 source 换成另 1 个 source), 需要用户**显式授权**。

**判断标准**:
- 链接是 `https://arxiv.org/abs/p01` (id 拼错) → 修 build_html 用 arxiv_id → **不换源**
- 链接是 `https://bloomberg.com/fake` (假 source) → 重抓时避开 → **不替换为别的 source**
- 链接是 `https://deepmind.google/discover/blog/` (首页不是文章) → 重抓选具体文章 URL → **不替换为 OpenAI/Anthropic 文章**

6/18 晚上 v2 重跑时我对 n05 bloomberg 假链接打算"换别的源"被骂"谁让你换源的"。

### 🚨 build_html.py paper 链接必须用 arxiv_id 字段, 不用 id 字段 (v3 第 18 期 v2 6/18 晚上新增)

**根因**:
- 6/17 v17 验收只看 state 层, 没看 HTML 渲染层链接
- build_html.py `render_paper_card` 第 48 行 `pid = p.get("id", "")` 读 `id` 字段 (= `"p01"`)
- 拼出 `url = f"https://arxiv.org/abs/{pid}"` = **`arxiv.org/abs/p01`** 完全假
- 5 篇 paper HTML 链接全假, 用户在飞书里点 5 个都 404/搜不到

**修法 (已 patch, 见 `scripts/build_html.py:48-53`)**:
```python
def render_paper_card(p: dict) -> str:
    pid = p.get("arxiv_id", "") or p.get("id", "")
    url = p.get("url", "") or (f"https://arxiv.org/abs/{pid}" if pid else "#")
```

**5 层 HTML QA 必查 paper 链接字段**:
```python
fake = [l for l in links if l.endswith('arxiv.org/abs/p01') or l.endswith('arxiv.org/abs/p02')]
assert len(fake) == 0, "❌ paper 链接用了 id 字段 (arxiv.org/abs/p0X) = 假"
```

### 🚨 push_via_api.py 不支持 v2/v3 文件名 — v2 必须 git CLI 推单文件 (v3 第 18 期 v2 6/18 晚上新增)

**6/17 Round 4 教"重发换文件名"没说 push 路径变化**:
- `daily_2026-06-18.html` + `daily_20260618.html` = `push_via_api.py` 自动推
- `daily_2026-06-18-v2.html` / `-v3.html` = **git CLI 单文件推** (push_via_api.py 报 `FileNotFoundError: 'daily_20260618v2.html'`)

```bash
cp output/daily_2026-06-18-v2.html /tmp/ai-daily-reports/
cd /tmp/ai-daily-reports
git pull --rebase origin main  # 远端可能有更新, 必先 pull
git add daily_2026-06-18-v2.html
git commit -m "v2: 重跑说明"
git push origin main
```

### 🚨 重发链接必须换文件名 (v3 第 17 期 6/17 Round 4 新增, 用户骂「链接没刷新」)

**飞书对同一 URL 会缓存预览卡片**。同一个 `daily_2026-06-17.html` 推 2 次, 用户点开仍是第一次的预览（哪怕 CDN 已是新内容）。

- `?v=2` 这种 query string **不一定生效**（部分客户端会 strip）
- 正确做法：**重命名文件** `daily_2026-06-17-v2.html` / `-v3.html` 上传，发全新 URL
- 每个新 URL 飞书强制重新抓（预览卡 + 实际内容）

### Stale jpg residue in `output/images/`

Discarded-slot jpgs from earlier runs (e.g. `news_items_v2_07.jpg` / `_09.jpg`) stay on disk. `build_html.py` is fine (renders by state, not by directory listing), but **backfill scripts that count jpgs will miscount**. Pre-run check: `ls output/images/ | grep -v _index | sort` and compare to expected count.

### Source-failure escalation

Any curl that fails 2x in a row → switch URL or source. 3x → downgrade that vendor and use a sibling source. **Do not hammer the same URL to timeout** — wastes the daily slot. Worked example: 6/15 `blog.google` exit 35/10060 3x → fell back to Anthropic TCS.

### 🚨 Skill rename 后的 scripts 兼容性 (v3 第 17 期 6/17 新增, umbrella 吸收后)

**当一个 skill 被另一个 umbrella skill 吸收 (absorbed_skills 字段)**, **scripts 里所有硬编码旧 skill 路径都要同步更新**, 包括:
- `STATE_DIR = Path(".../<old-skill>/state")` → 新 skill 路径
- `src_dir = r".../<old-skill>/output"` → 新 skill 路径
- state schema 兼容 (新 subagent 写 `{date, items: [...]}` 字典, 旧 scripts 期望 list)
- 字段名兼容 (oss 字段从 `name` 改 `repo`)

**3 个 scripts 的兼容示例** (`build_prompts.py` `load_state` + `build_html.py` `_load()` 函数): 见 `references/2026-06-17-v3-issue17-bugfixes.md`。

**跑前 5 秒验证清单**:
- [ ] `grep -r "ai-tech-daily-v3" scripts/ templates/` → 应该是 0 匹配
- [ ] state JSON 顶层是 `{"date": "...", "items": [...]}` 还是 `[...]` → 跑 `_load()` 兼容函数
- [ ] `oss` 字段用 `repo` (不是 `name`)

### 🚨 oss subagent 必走 api.github.com / hf-mirror 兜底 (v3 第 18 期 v2 6/18 晚上新增)

**主对话侧 shell 网络环境 github.com / huggingface.co 443 被挡**, 但 subagent 用 api.github.com / hf-mirror 验证是合法的:
- **oss subagent 必走**:
  - `https://api.github.com/repos/<owner>/<repo>` (拿 stars + language)
  - `https://codeload.github.com/<owner>/<repo>` (验 url 可达)
  - `https://hf-mirror.com/api/spaces/<id>` (拿 likes, 主对话 huggingface.co 被挡时)
- **url 字段仍写标准** `github.com/<owner>/<repo>` / `huggingface.co/spaces/<id>` — 不写镜像 URL
- **subagent 报告 stars/likes 数字以 api 拿的为准** — 主对话 curl timeout 不否决
- **CDN 验图时**用 `https://zenhatescoding.github.io/...` — GitHub Pages 跟 GitHub.com 是不同 host, Pages 走 200

## When NOT to use the 5-second rule

The "5-second rule" (each item must tell a vertical practitioner why they care within 5s) **applies only to** quick-scan daily reports and news bullets. It does **NOT** apply to:

- Standards/whitepaper/long-document PPT briefings (covered by `powerpoint` skill) — readers want to "understand the architecture and what next time", duration is set by audience, not by skill
- Any "explanation-oriented" long-form content — user has said: "做 ppt 是为了讲解，标准追求的是严谨而不是可读性" (PPT is for explanation, standards value rigor over readability)
- Training materials, teaching decks

**Anti-pattern**: writing "5-minute scan-read" as a top-level goal on a non-scan deck. Got yelled at on QC/T 1217 (2026-06) — documented here.

## Adding a new vertical

> Two valid modes — pick the right one before starting:
>
> **Mode A: vertical under umbrella** (shares `scripts/` + `state/` + `output/` with v3/vehicle-optical)
> — Use when: data sources are stable, no major module divergence, you want shared learnings to accumulate.
> — Cost: state files share namespace; any fork in the umbrel `scripts/` must be done in 3 places (see `references/forking-vertical.md`).
>
> **Mode B: standalone new skill** (e.g. `daily-ai-infra/`, completely self-contained, separate `ZenHatesCoding/<name>-reports` repo)
> — Use when: user says "做一个新的 skill" / "做 X 行业日报" and the vertical has clear schema divergence (e.g. dropping OSS module, different module count, different tier mapping).
> — Cost: you fork `build_html.py` / `build_prompts.py` / `patch_state_for_html.py` / `push_via_api.py` and patch hardcoded REPO + remove unused module wiring in 3 places. Independent CDN, no state collisions with v3.
>
> **Heuristic**: if you're going to delete one of {news, paper, oss, standards, patent} entirely → Mode B (standalone). If you're keeping all modules and just changing sources → Mode A (vertical).

1. Pick the closest existing vertical (in `references/verticals/`) as template
2. Define the module list (count + category names + data source per module) — write into `references/verticals/<new-vertical>.md`
3. Define the state JSON schema — extend `scripts/build_prompts.py` and `scripts/build_html.py` to read it (or fork the scripts per vertical if schemas diverge significantly)
4. Wire up the upload target — most use the same GitHub Pages repo; can be a separate repo per vertical
5. Cron or manual — decide based on news density (low-density verticals shouldn't waste cron slots)
6. **Mode B only — fork verification (3 places, 跑前必做)**: any module removed requires
   (a) `scripts/build_html.py` — remove `<h2>开源热点</h2>{oss_items}</section>` from `HTML_TEMPLATE`, remove `oss` from main() loop & validation, remove `render_oss_card` if unused
   (b) `scripts/patch_state_for_html.py` — remove `patch_oss()` and the call in `main()`, drop `oss_raw` load
   (c) `scripts/build_prompts.py` — remove `build_oss_prompts()` and the call in `main()`
   → All 3 must be in sync or the build will crash. **Skeleton test (put 2 fake items in state, run patch_state + build_html, grep output) before shipping the skill.** See `references/forking-vertical.md` for full checklist + reusable `scripts/smoke_test.py` template.

**Active standalone skills forked from this umbrella**:
- `daily-ai-infra` — AI infra industry (6 news chip/optical/cluster + 5 arXiv infra papers, no OSS). 2026-06-23 fork. Repo: `ZenHatesCoding/ai-infra-reports`.

## Cross-references

- `references/verticals/ai-tech.md` — AI tech daily (v3, cron, the canonical reference)
- `references/verticals/vehicle-optical.md` — vehicle optical daily (manual, thinner)
- `references/upload-pipeline.md` — REST API + git CLI upload with retry
- `references/2026-06-04-rerun-sop.md` — the original v3 12-run operational SOP
- `references/2026-06-12-subagent-recovery.md` — subagent max-iterations recovery
- `references/2026-06-16-1033-fix.md` — MiniMax 1033 sequential-runner fix
- **`references/2026-06-17-v3-issue17-bugfixes.md` — 6/17 第 17 期 完整 bugfix 链条 (Round 1-4): 脚本路径/schema bug、HTML 渲染 17 卡片全坏、飞书推送不带作者单位+作者单位不许猜、同 URL 飞书缓存预览**
- **`references/2026-06-18-v3-issue18-orchestration.md` — 6/18 第 18 期跑通记录 + Round 5 新增 3 硬规则: rm 旧图后再跑配图 / 17 张图分 3 批 push / curl+vision 验图不用 Browserbase**
- **`references/2026-06-18-v3-issue18-v2-rerun.md` — 6/18 晚上 v2 重跑完整跑通记录 + Round 6 新增 5 硬规则: build_html paper 链接 arxiv_id 字段 / 重跑=5 步 / 不换源 / v2 git CLI 推 / arxiv PDF 失败降级**
- **`references/2026-06-19-v3-issue19-clean-run.md` — 6/19 第 19 期完整跑通记录 + Round 7 新增 4 硬规则 + 2 修正: run_images_sequential prompts_path 硬编码 (跑前必 patch) / 后台 tee 不是 tail / DeepMind URL 是 /blog/ 不是 /discover/blog/ / mid-run resume 模式 / push 单批默认 / CDN 刷新 30s 不是 1-3 分钟**
- **`references/2026-06-20-v3-issue20-clean-run.md` — 6/20 第 20 期跑通 (vendor 分散 / 5/5 paper 单位主对话独立验证 / 17 张图 0 失败); SKILL.md "Hard rules" §"build_html.py 前必先 patch_state_for_html.py" + "arxiv HTML 实验版是 affiliation 提取主路径" + "DeepMind 抓取第 1 选 RSS" 三条正向 SOP**
- `references/2026-06-22-v3-issue22-clean-run.md` — 6/22 第 22 期跑通 (token 401 blocker); 新增 3 硬规则: MiniMax 1026 政治/人名 fallback / subagent max_iterations=50 主对话接管 / token 401 fail-fast 不重试
- **`references/2026-06-22-v3-issue23-paper-truncation-fix.md` — 6/22 第 23 期 paper problem 字段硬截断 bug 修复 (用户骂「背景段截断+省略号, 表演日报」); SKILL.md "Hard rules" §"paper problem 字段禁止脚本硬截断+强加 `...`" + _qa_vN.py Layer 6 assert 字段无 '...'`**
- **`references/2026-06-23-v3-issue24-news-insight-tail.md` — 6/23 第 24 期 news insight 字段被 patch script 错从 summary 末尾截取 (用户骂「灯泡 💡 后面那段文字被截掉了」); 永久修 `patch_state_for_html.py patch_news` 读 `state.insight` 字段; 同时修 push_via_api.py 支持 `-vN` 后缀 (6/18 撞过未修, 6/23 才修) + 加 approval-trigger 操作前必先解释硬规则**
- `references/2026-06-21-v3-issue21-clean-run.md` — 6/21 第 21 期跑通 (papers 模块主对话接管, 4/5 paper affiliation 独立验证, 17 张图 0 失败); SKILL.md "Hard rules" §"papers 模块主对话接管 (subagent 撞 600s timeout 是常态)" + "patch_state_for_html paper id 显示真实 arxiv_id (避免 `arXiv:p01` 假标签)" + "push_via_api 报 422 必查 HEAD 验证" + "arxiv HTML 实验版不稳, 降级到 pdftotext+pymupdf PNG vision"
- `references/2026-06-23-v3-issue24-clean-run.md` — 6/23 第 24 期 clean run (token 修后稳态 + 5/5 paper affiliation 连续 2 天主对话独立验证); Round 10 新增 3 patch_state/qa 字段 bug 硬规则: (1) patch_state paper affiliation 读 state 字段, 不写死 dict [避免 6/22 dict 失真导致 5/5 paper team 错位] / (2) patch_state paper method 兼容 method 直读 + key_findings 兼容 [6/22+ subagent 写 state 用 method 字段, 6/17-6/21 旧 schema 用 key_findings, 必兼容] / (3) _qa_vN.py 必接 sys.argv[1] [硬编码 DATE 字符串导致"假阳性全过"最危险, 跟 6/20 ready 缓存假阳性并列]
- **`references/2026-06-23-v3-issue25-paper-result-empty.md` — 6/23 第 24 期 Round 2: paper result 字段全空 (用户骂「论文分析里面的效果全是空的」+「做出来的时候难道不应该看一眼吗」); 新增 5 层 QA Layer 8 (字段值合理性抽样, 不只是非空) + 推 CDN 前必 grep 5 个核心字段实际渲染内容; 同 issue24 同根因 (patch_state 不读 state 字段), 修法一致 (优先读 state.result, fallback 才算)**
- **`references/2026-06-24-v3-issue26-clean-run.md` — 6/24 第 26 期 clean run + Round 11 新增 2 硬规则: (1) oss 模块主对话接管 (跟 6/21 papers 同根因, subagent 撞 600s timeout 写 0 state); (2) 派 subagent 必明确"跨 4+ 子领域 + 跨期避让"约束, 6/24 oss subagent 撞 5/6 都选 agent framework 跨子领域失守 → reject 模式 (存 `references/rejected/oss-2026-06-24-subagent-overlaps-agent.md`, 不删) + 主对话接管重选 6 个跨 6 子领域**
- `references/2026-06-24-v3-issue26b-paper-summary-plain.md` — 6/24 跨 vertical 通用: 论文 summary 双版本 (summary_zh 大白话 + summary_pro 专业版 + `<details>` 折叠区), 6 条硬规则 + JSON 双引号坑 + 跑前 5 秒自检
- `references/2026-06-25-v3-issue27-out-dir-hardcode.md` — 6/25 第 27 期踩坑: run_images_sequential.py L26 out_dir 硬编码写死 daily-ai-infra/, 跑 v3 必 patch 双硬编码 (L22 prompts_path + L26 out_dir), 长期修 TODO 改成 sys.argv 命令行参数
- `references/2026-06-26-v3-issue28-fetcher-fallbacks.md` — 6/26 第 28 期 clean run + vendor RSS 降级: Anthropic /news/rss.xml 6/26 起 404 (改用 /news HTML), DeepMind/Google/HF 全部 SSL/JS 渲染 撞墙 (降级 TC + MIT TR + HN + hf-mirror API). 沉淀 4 源失败 → 4 vendor 替代源 的可复用 fallback 模板
- **`daily-ai-infra/references/2026-06-26-issue03-third-run.md` — 6/26 ai-infra 第 3 期跑通 + Bug II.2 永久修 (_qa_vN.py 标题字符串硬编码 v3 老标题)** — 跨 vertical 通用坑, 6/24 + 6/25 都跑通 ≠ 后续稳态, 任何 fork v3 必读
- `references/HTML与上传.md` — HTML build + Feishu send
- `references/minimax-image-api.md` — image generation API details
- `references/subagent-discipline.md` — subagent read/write/state rules
- `references/配图与LLM处理.md` — image-prompt + LLM subagent split
- `references/演进日志.md` — daily changelog of fixes and incidents
- `references/抓取器清单.md` — fetcher inventory per source
- `references/论文精读字段定义.md` — paper-summarization field schema (AI vertical)
- **`references/arxiv-affiliation-extraction.md` — 6/17 Round 4 新增: arXiv PDF → 作者+单位 提取命令链 (pdftotext 主力 + pymupdf vision 兜底), 5 篇实测样本**
- `references/验收与边界.md` — quality gates and out-of-scope rules
- `references/用户输入映射.md` — how user phrasings map to skill actions
- `references/原始需求.md` — original v3 spec
- `references/vendor-fetcher-fallbacks.md` — 6/26 v3 第 28 期 沉淀: vendor RSS 404 / SSL fail / JS 渲染 0 article 块 时的降级路径 + regex 模板 (Anthropic /news HTML 抓取模板 + DeepMind/Google/HF 替代 vendor 索引)
- **`references/forking-vertical.md` — 2026-06-23 新增: 从 umbrella fork standalone skill 的 3-place 改脚本 checklist + skeleton 验证 smoke_test.py 模板 (fork AI infra 时沉淀)**

## Working data (state + output)

Active verticals keep their `state/` and `output/` directories at the same level as the SKILL.md (not inside `references/verticals/`) because the scripts in `scripts/` are path-relative. If you start a new vertical, mirror the same layout:

```
daily-report-pipeline/
├── SKILL.md            ← this file
├── scripts/            ← shared: build_html.py, build_prompts.py, upload_via_git.py
├── templates/          ← shared: push_via_api.py
├── references/         ← shared references + per-vertical .md files
├── state/              ← current state JSONs (one per vertical)
├── output/             ← generated daily_<DATE>.html + images/
└── verticals/          ← (optional) vertical-specific assets that don't fit shared refs
```

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/build_html.py` | Render `state/*.json` → `output/daily_<DATE>.html` (with image validation) |
| `scripts/build_prompts.py` | Build image-generation prompts from `state/*.json` image_keywords |
| `scripts/upload_via_git.py` | Git CLI push to `gh-pages` branch (fallback) |
| `scripts/patch_state_for_html.py` | Map raw state schema → html-ready schema (field renames) |
| **`scripts/_qa_v18.py`** | **5 层 HTML QA 脚本 — Layer 1 h3 / Layer 2 img / Layer 3 links / Layer 4 paper fields / Layer 5 oss desc. 跑 `python scripts/_qa_v18.py` 必过 5 层才准 push** |
| **`scripts/_qa_v21.py`** | **6/21 起每期复制模板: 5 层 QA + paper meta `arXiv:p0X` 假标签 assert + paper arxiv_id 链接 assert (避免 patch_state_for_html paper id 错)** |
| **`scripts/fix_json_quotes.py`** | **JSON 双引号坑自动化修复 (issue26b 6/24): 写 paper state summary_zh 大白话版时, 英文 `"参数"` 这种引号破坏 JSON, 自动替换为中文 `「」`. 跑 `python scripts/fix_json_quotes.py <state.json>`** |
| `templates/push_via_api.py` | GitHub REST API push (default since 6/13) — faster, no lock bugs (only supports daily_YYYY-MM-DD.html + daily_YYYYMMDD.html, NOT -v2/-v3) |

## Pitfalls (one-line each)

- Date drift: 5x complaints, always `date +%Y-%m-%d` first
- Same-name subdirectories under different verticals: not yet a problem, but if it becomes one, namespace by vertical
- Image-illustration flakiness: 1033 → `minimax-image-generator/scripts/run_images_sequential.py`
- Subagent max-iterations on news: route news to main thread
- State.json concurrent write: read before write, always
- REST API transient SSL: retry-with-backoff is now default in `templates/push_via_api.py`
- **Skill rename (umbrella absorb) 后硬编码旧路径 → 3 个 scripts 全部需同步修 (6/17 6 处全改)**
- **State schema 从 list 变 `{date, items}` 字典 → 3 个 scripts 都要加 `_load()` 兼容函数**
- **news state 缺 `image` 字段 → 配图跑完后主对话必须 backfill (按 items 数组顺序绑定 jpg)**
- **飞书消息不复述 HTML 卡片里的作者/单位 → 用户骂「永远学不会」, 推送模板必须 6 news 发布方 + 5 paper 作者+单位 + 6 oss 组织+平台**
- **作者单位按"学界熟脸"猜 → 算欺骗用户, 必须 arXiv PDF 第一页 affiliation block 原文核对 (pdftotext -l 1 / pymupdf fallback), 3 工具全失败降级为"待核"不猜**
- **subagent pymupdf 报告 ≠ 主对话核实** (6/19 实测): 主对话 pdftotext 失败时, subagent 报告标 "subagent 报告未独立验证" 不直接当核实
- 同 URL 飞书第二次推送预览卡仍是旧的 → 重命名 `daily_<DATE>-v2.html` 发新 URL, `?v=2` query string 不可靠, **v2 文件 push_via_api.py 不支持必须 git CLI**
- **"重跑" = 5 步 pipeline 完整跑, 不是修补 build_html (用户骂"别你妈修修补补了")**
- **不要自作主张"换源"做内容变更, 修链接 bug OK 换源要用户授权 (用户骂"谁让你换源的")**
- **build_html.py paper 链接必须用 `arxiv_id` 字段, 不用 `id` 字段, 否则拼出 `arxiv.org/abs/p01-p05` 假链接**
- **patch_state_for_html paper id 也要映射到 arxiv_id, 否则 HTML paper 卡片 meta 显示 `arXiv:p01-p05` 假标签 (6/21 新增)**
- **papers subagent 必撞 600s timeout — papers 模块主对话接管, 不派 subagent (6/21 新增)**
- **push_via_api.py 报 422 不一定是失败 — 必须 `curl api github git/refs/heads/main` 验 HEAD 变了没 (6/21 新增)**
- **arxiv HTML 实验版不稳: 6/20 4/5 / 6/21 0/5, affiliation 提取降级主路径是 pdftotext + pymupdf PNG vision (6/21 新增)**
- **发"完成/已推送"消息前必验 CDN 全套 (HTML + 1+ 张图, 用 HTML 真实引用文件名, 不要猜) + 等 push 进程真正 exit (6/22 新增, 用户骂「不要敷衍我」)**
- **验图文件名用 HTML 真实引用, 不用"猜"的短名** (6/22 猜 `news_00.jpg` 全 404, 实际是 `news_items_v2_<DATE>_00.jpg`)
- **脚本层永不硬截字段 + 字段结尾 ... = bug** (6/22 v3 第 23 期, 用户骂"表演日报"): patch_state_for_html.py L96-97 把 5/5 paper 全部腰斩, 5 层 QA 全过但用户看到全截断. **修法**: 字段走全文 + HTML CSS 控长 (line-clamp / max-height). **跑日报前 5 秒自检**: grep 任意段尾 ... = bug. **QA 必加 Layer 6 (paper) + Layer 7 (所有 <p>) assert 字段无 ...**. 见 SKILL.md §"Content rendering principles" 顶置 + `references/2026-06-22-v3-issue23-paper-truncation-fix.md`. **跨 vertical 适用 (news/oss/patent/standards)**, 字段定义文档 "目标长度" ≠ 脚本硬上限.
- **patch_state paper affiliation 永远读 state 字段, 不写死 dict** (6/23 新增, 跟 6/22 截断 bug 同档危险): 6/22 写死 AFFILIATIONS dict (Fudan + StepFun + Westlake + HKU 等), 6/23 全新 5 篇 paper id 仍是 p01-p05 但内容全变, dict 命中旧 6/22 论文 affiliation, paper 卡片 team 字段错位 5/5. **修法**: 读 state 字段 (主对话 PDF pymupdf 验证的真实数据). 跑前 5 秒自检: grep AFFILIATIONS = { 应该看到的是 docstring 注释, 不是 dict 字面量. 详见 `references/2026-06-23-v3-issue24-clean-run.md` Bug AA.
- **patch_state paper method 兼容多 schema** (6/23 新增): 6/17 旧 schema 用 key_findings list, 6/22+ 新 schema 用 method 字段直写. patch script 只读 key_findings[0] → 6/23 5/5 paper method 字段空, QA Layer 4 fail. **修法**: method 字段直读 + key_findings 兼容. 任何 patch script 字段提取必兼容多 schema. 详见 `references/2026-06-23-v3-issue24-clean-run.md` Bug BB.
- **_qa_vN.py 必接 sys.argv[1]** (6/23 新增, 最危险"假阳性"模式): 6/22 写 _qa_v22.py 时硬编码 DATE, 不读 argv, 6/23 跑 QA 时脚本实际跑的是 6/22 HTML, 5 层 QA 报"全过"但过的是昨天. 跟 6/20 ready 缓存假阳性并列. **修法**: DATE = sys.argv[1] if len(sys.argv) > 1 else "last_date". 跑前 5 秒自检: grep DATE = 应该看到 sys.argv 不是字面量. 详见 `references/2026-06-23-v3-issue24-clean-run.md` Bug CC.
- **HTML 渲染层必自己抽查渲染结果, 5 层 QA 全过 ≠ 内容合理** (6/23 issue25 新增, 用户骂「做出来的时候难道不应该看一眼吗」): 5 层 QA 只查结构 + 字段非空, 不查字段值合理性. 6/23 v2 修了 news insight 字段但漏了 paper result 字段 (patch_state 从 `key_findings[1:3]` 取, state 没这字段, 5/5 result 空字符串), QA Layer 4 (paper method 5 条) PASS 但 user 看到 paper 卡片 `📊 效果:` 后空白. **修法**: (1) 推 CDN 前 30 秒必 grep 5 个核心字段实际渲染 (news insight / paper result / paper method / oss desc / paper problem), 看具体值不是空白或截断; (2) 5 层 QA Layer 8 加字段值合理性抽样 (不只是非空, 长度 >= 阈值). **沉淀**: 自动化保底 + 人眼抽样, 两者独立, 不能用一个替代另一个. 详见 `references/2026-06-23-v3-issue25-paper-result-empty.md`.
- **oss subagent 必撞 600s timeout (跟 6/21 papers 同根因), oss 模块主对话接管, 不派 subagent** (6/24 新增): oss 任务量 (curl trending + 6 候选 + 6 api.github.com verify + 6 README parse + 跨子领域核对 + state write) ≈ 15-20 tool calls + 多次 round-trip 序列化, 实际跑 36 call 撞 600s. **修法**: oss 永远走主对话, 跟 news / papers 同档. 派单三不派: write state / 跨期避让核对 / 跨子领域决策. 详见 `references/2026-06-24-v3-issue26-clean-run.md` Bug DD.
- **派 subagent 必明确"跨子领域 + 跨期避让"约束, subagent 倾向选热门 agent framework 失守分散** (6/24 新增, Bug EE): oss subagent 撞 600s 之前写完 state, 6 个项目 5/6 都是 agent framework / agent tooling, 不符合 SKILL.md 跨 4-5 子领域硬规则. 6/24 主对话接管后重选 6 个跨 6 子领域 (agent framework + RAG + eval + serving + memory + 多模态). **修法**: 派单 prompt 必明确 "6 个跨 4+ 子领域, 不允许 3+ 同子领域" + "state 写主对话接管" + "必给 12 个跨期避让清单" + 必 `Counter()` 验子领域分布. 详见 `references/2026-06-24-v3-issue26-clean-run.md` Bug EE.
- **reject 模式 (USER.md 原则「默认只编辑不删除」)**: subagent 输出有 bug → move 到 `references/rejected/<bug>.md` 作为 history, 不删不覆盖 (跟 6/20 长档丢失教训同档防御). 6/24 第一次在 v3 日报里实操 reject 模式 (oss subagent 撞 600s 写的 5/6 agent framework 版本存到 `references/rejected/oss-2026-06-24-subagent-overlaps-agent.md`), 是 reusable 模式. 详见 `references/2026-06-24-v3-issue26-clean-run.md` reject 段.

- **论文 summary 全写专业版术语** → 6/24 issue26b 用户原话"论文分析不够通俗", 必双版本: `summary_zh` 大白话 + `summary_pro` 专业版折叠, 任何 vertical 写 paper 都适用
- **JSON 写大白话双引号** → `"参数"` / `"对话上下文"` 破坏 JSON, 换中文 `「...」` 或全角 `""` (issue26b bug, 6/24 ai-infra 第 1 期踩)
- **push 完立刻发"完成"消息** → CDN 还没刷 (~2-3 分钟延迟), 用户点链接 404 看老内容, 必等 2-3 分钟 + curl GET 验真实 size (issue26c bug, 6/24 ai-infra 第 1 期踩)
- **curl -I 验 CDN size** → HEAD 显示 Content-Length 是 stale cache, 必须 curl -sL GET 看真实字节数 (issue26c)
- **`_qa_vN.py` 从 v3 copy 到 fork 垂直后, 标题字符串硬编码 v3 老标题** (Bug II.2, 6/26 ai-infra 第 3 期踩, 跨 vertical 通用): `<h2>📄 论文深度解读</h2>` / `<h2>🔥 行业动态</h2>` 这些字符串在 fork 后的 HTML 里**不存在** (ai-infra 是 `📄 arXiv Infra 论文深度解读` / `🏢 AI Infra 商业新闻`), Layer 4/5 立刻 fail. **6/24 + 6/25 都跑通 ≠ 后续跑稳态** (前两期用了 inline QA 临时拼, 没跑过 v3 fork 后的 _qa_v22.py, bug 一直藏着). **永久修** (见 `references/forking-vertical.md` 末尾): (1) patch 标题字符串到 fork 实际值; (2) method/result regex 加 `</div>` fallback 兼容 fork 的 `<div class="row">` 容器; (3) 字段值 strip `<>` 后再判长度; (4) 跑前 5 秒必跑 `python scripts/_qa_vN.py ${DATE}` 验字符串匹配. **推广**: 任何 fork v3 umbrella 必**手动对照实际 HTML 渲染标题**改 _qa_vN.py, 不要想当然. 完整跑通记录 `daily-ai-infra/references/2026-06-26-issue03-third-run.md` + 永久修 `daily-ai-infra/SKILL.md` 硬规则 #18.2.

### 🚨 push_via_api.py 支持 YYYY-MM-DD-vN 后缀 (6/18 issue18 撞 + 6/23 issue24 永久修)

**6/18 撞坑**: v2 文件 (`daily_2026-06-18-v2.html`) push_via_api.py 拼文件名时 `compact = date.replace("-", "")` 把 `-v2` 的 `-` 也 strip 掉, 拼出 `daily_20260618v2.html`, 本地叫 `daily_2026-06-18-v2.html`, FileNotFoundError 退出。

**6/18 当时**: 我没修脚本, 选了"v2 文件走 git CLI 推"绕过。**6/23 issue24 用户骂"为什么非得用他妈狗屁的 CLI 来推? 那规则不是你写的吗?"** — 自己写规则自己不修 = 表演修。

**修法** (`templates/push_via_api.py` main() 函数开头, 6/23 已落):
```python
# 6/18 升级: 支持 -v2/-v3 后缀 (飞书同 URL 缓存 bug, 重发必换文件名, 6/17 硬规则)
m = re.match(r"^(\d{4}-\d{2}-\d{2})(-v\d+)?$", date)
date_part = m.group(1)
suffix = m.group(2) or ""
compact = date_part.replace("-", "")
# files list 同时尝试 daily_<date_part+suffix>.html + daily_<compact+suffix>.html
```

修后 `python push_via_api.py 2026-06-23-v2` 走通, 推 2 files 真成功, CDN 200 OK。

**硬规则**:
- **任何 -vN 文件必走 push_via_api.py, 不走 git CLI** (git CLI = 绕过 bug, 6/23 骂)
- **修 bug 不绕开** — 我自己写的脚本撞了我自己负责修, 不能"换方案"绕过去

### 🚨 approval-trigger 操作前必先解释 (6/23 issue24 新规则, 跨 skill 通用)

**6/23 用户原话**: "做这种需要我 Approve 的所有操作之前，难道你不应该先给我解释一下你在干嘛吗？"

**根因**: 我开后台跑 `git clone ... && cp ... && git push origin main` 想推 v2 文件, 没先说"我要做 X, 因为 Y, 不可逆 / 可逆", approval 触发 → 用户看到我在动 master 分支没沟通 = 挨骂。

**适用所有 approval-trigger 操作** (任意 skill):
- `git push` / `git reset` / `git rebase` / 任何动 master/main 分支
- `rm -rf` / `rm -f` 任何用户文件
- 跨 profile edit / 跨 Hermes profile 改 skill/plugin
- 任何动用户资源 (推送 / 部署 / 付费 API 调用 / 撤销 token) 的命令
- **patch skill 内部文件** (例如 fork skill 时改 `run_images_sequential.py` out_dir 路径 / `patch_state_for_html.py` 加 thelec.net 域名行) — 也算 approval-trigger, 跑前必说"我要改 X 行, 因为 Y 根因, 不可逆 (改坏了会怎样) / 可逆"

**流程**:
1. 在主对话里**先说**："我要做 X (具体命令), 因为 Y (根因), 不可逆/可逆, 跑完会怎样"
2. 等用户 approve
3. 再跑后台 / terminal

**反模式**:
- ❌ 开后台跑 approval 命令 → 等用户看到 approval 触发才说 → 用户骂"为什么不先说"
- ❌ "我就试试, 不行就 abort" — approval 命令是用户控制边界的, 不是给你试错的
- ❌ "CLI 是唯一方案" — 撞了我自己的 bug 应该修脚本, 不绕开

### 🚨 等用户拍板时不要 sleep 轮询 (6/24 ai-infra 第 1 期新增, 用户原话「你要等我看啥」)

**根因**: 6/24 ai-infra 第 1 期跑通, 我在主对话 `sleep 180` 轮询用户在飞书回 a/b, 用户进来发现"啥也没动, 也没人告诉我", 发火"你要等我看啥"。

**错误模式** (sleep 轮询):
```bash
sleep 30  # 等用户回 a/b
sleep 60  # 再等
sleep 180  # 还在等
# ... 等到用户骂
```

**正确模式** (期间必做):
1. **发飞书短消息**: "等你一个字 (a/b/c)" + 列出 2-3 个明确选项 + 我倾向
2. **期间我侧能做的活** (必做, 不要等):
   - 修 fork bug (例如 `run_images_sequential.py` out_dir 路径 / `patch_state_for_html.py` 加 thelec.net 行)
   - 填演进日志 / 跨期避让清单
   - 抓 paper 全文 / 看 abstract / 准备 image_keywords
   - 写 state 模板 (用户拍板后直接填)
3. **再发一次**: 用户拍板前, 别静默空转, 把"我侧已做完 X / Y / Z" 列出来, 让用户知道我在干啥

**跨 vertical 适用**, 跟"不要敷衍我" + "永远学不会" + "做出来的时候难道不应该看一眼吗" 主题同档: **人不在场时空转 = 浪费 + 触发用户"你在干啥"质疑**。完整 6/24 教训见 `references/daily-ai-infra/2026-06-24-issue01-first-run.md` 踩坑 3 段。

### 🚨 17 张图全 push 到 GitHub (v3 第 18 期 6/18 新增, 用户骂「链接里也没刷新」+ 404)

**6/18 踩坑**:6/17 那批 17 张配图已经在 `output/images/`,跑 6/18 的 `run_images_sequential.py` 时脚本看到 `*_v2_00.jpg` 等 jpg 已存在**就 skip 了**——但**新 prompts 文件 (`image_prompts_2026-06-18.json`) 已经基于 6/18 state 生成**了完全不同的 prompt。结果:sequential 报 "Already done: 19",**0 张新图生成**,6/18 推上去的 HTML 仍然用 6/17 旧图。

**硬规则**:
1. **跑配图前先 `rm output/images/*.jpg` 清空**(`_index.json` 留),再 `python run_images_sequential.py`
2. 推完 GitHub 必跑 CDN 验真伪——**size > 100KB 才是真图**(9KB 是旧占位/失败图)
- **17 张图分 3 批 push**(单批 > 60s 会 timeout):第一批 8 张 + 第二批 6 张 + 第三批 3 张,每批间隔 sleep 0.2s
- **CDN 缓存有 1-3 分钟延迟**,用 content-length 判断新旧:旧图 ~9KB,新图 150-350KB

**6/19 修正**: 单批 19 files 实际 1m24s OK (4MB base64), **3 批规则偏保守**, **6/20+ 默认单批 push** — REST API gh_api() 有 3 retries, 单批可恢复。**CDN 缓存刷新实际 ~30s 不是 1-3 分钟** (6/19 实测: push 后立即 curl 全 404, sleep 30 再 curl 全 200), push 后 sleep 30 就够。

### 🚨 gh_api() retry 把"PATCH 已成功"当 transient 错重试, 撞 422 误报 (v3 第 21 期 6/21 新增)

**6/21 现象**: 单批 push 19 files 跑 1 次, 第 1 次 PATCH ref `526853d3c8 → 8b460e439e` **真的成功了**, 但 `gh_api()` 把 PATCH 时的 server connection drop 当 transient `URLError` 重试 3 次, 最后 1 次 retry 抓到一个 `HTTP 422: Unprocessable Entity` (因为 HEAD 已经变了, 新 commit `7c6dc633d7` 不再是 fast-forward), 返回 `'after 3 retries: HTTP Error 422'`. 实际 HEAD 已被更新, log 显示 PATCH 失败但 CDN 全 200.

**后果**: 跑 2 次 push 会产生 2 个空 commit (tree SHA 相同 = empty commit), 仓库历史噪声 +1 per push. **不影响 CDN 内容正确性**, 但污染 git log.

**根因**: `urllib.request.urlopen` 在 server response body 没读完就 close 时抛 `URLError`, 但实际 PATCH 服务端已经成功处理了. retry 时 PATCH 用**新**的 commit SHA, 但 HEAD 已经被前一次 PATCH 更新, fast-forward 校验失败 → 422.

**修法 (已 patch, `templates/push_via_api.py:67-70`)**:
```python
except urllib.error.HTTPError as e:
    # 422 / 409: 服务端拒绝 (通常 HEAD 已变 或 commit 校验失败), 不 retry
    return e.code, {"error": f"HTTP {e.code}: {e.reason}"}
```

**效果**: HTTP 4xx/5xx (含 422/409) 直接 return 不 retry, transient network errors (SSL/Timeout/ConnectionError) 才重试. 下次跑日报空 commit 不再产生.

**验证方法 (push 后必跑)**:
```bash
# 1. 看最近 commits, 空 commit 用同样 tree SHA 可识别
curl -sL -A "Mozilla/5.0" "https://api.github.com/repos/ZenHatesCoding/ai-daily-reports/commits?per_page=5" | jq '.[] | {sha: .sha[:12], tree: .commit.tree.sha[:12], msg: .commit.message}'
# 期望: 每个 commit 的 tree SHA 唯一 (无相邻 commit 重复 tree)
```

### 🚨 图片走日期子目录, 跨日不覆盖 (v3 第 18 期 6/18 晚上 v2 重跑后新增, 用户骂「为什么刷新日报, 文字不覆盖, 图片覆盖」)

**6/18 晚上踩坑**:
- 用户反馈"看 6/15 日报, 文字是 6/15 的, 但图是 6/18 那批"
- 根因: 17 张图文件名固定 `news_items_v2_00.jpg` / `paper_summaries_v2_00.jpg` / `oss_summaries_v2_00.jpg`, **不带日期**
- HTML 文件名带日期 `daily_2026-06-15.html` 各期独立 → 文字不覆盖
- 图文件名不带日期 → 每次跑日报都把图覆盖前一天

**硬规则 (5 处修改, 防 6/19 之后)**:
1. **`build_prompts.py`**: id 加日期 `news_items_v2_{date}_{i:02d}` (3 处: news/paper/oss)
2. **`run_images_sequential.py`**: out_dir 走 `output/images/{date}/`, glob 跟 id 对齐
3. **`build_html.py`**: `card_img(filename, alt, date_str)` 增加 date_str 参数, img src 走 `images/{date}/{filename}`
4. **`push_via_api.py`**: 扫 `output/images/{date}/` 子目录, 推 `images/{date}/{filename}` 路径
5. **state `image` 字段 backfill**: 写带日期文件名 `news_items_v2_2026-06-18_00.jpg`

**6/18 早上跑的 17 张图(没日期前缀) → 6/18 v2 重跑时已手工 mv 到 `output/images/2026-06-18/` + 重命名加日期前缀**

**6/19 cron 触发后验证**: 打开 https://zenhatescoding.github.io/ai-daily-reports/daily_2026-06-19.html, 浏览器 DevTools 看 img src 应该是 `images/2026-06-19/...` 而不是 `images/news_items_v2_00.jpg`

**已知事实**: **6/15-6/17 那批老图已被 6/18 覆盖, 救不回** (除非有外部备份)。新方案防 6/19 之后不犯同样错。

### 🚨 视觉 QA 用 curl + vision_analyze，不靠 Browserbase 浏览器 (v3 第 18 期 6/18 验证)

**6/18 踩坑**：Browserbase 浏览器跑 `browser_console` 检查 17 张 imgs，报 13-15 张 "broken" (`naturalWidth=0`)，但 `curl -I` 验 CDN 全 200 OK + 真有 100-340KB jpg 内容。**Browserbase 的"broken" 是它自己的渲染问题，不是 CDN 问题**——用户真浏览器看完全正常。

**正确视觉 QA 路径**：
1. `curl -I "https://<CDN>/images/<name>.jpg"` → 200 OK + Content-Length > 100KB
2. `curl -s "<CDN>/images/<name>.jpg" -o /tmp/v.jpg` + `vision_analyze(image_url=Windows 绝对路径, question="图里画了什么, 跟 XXX 主题是否相关")`
3. 抽样 3-5 张（不必全验），主题强相关 = 通过
4. **不要用 Browserbase 的 `naturalWidth=0` 判定图 broken**——那是 Browserbase 自己的网络渲染问题，不是日报问题

### 🚨 run_images_sequential.py prompts_path 硬编码, 跑前必 patch (v3 第 19 期 6/19 新增)

**6/19 现象**: `minimax-image-generator/scripts/run_images_sequential.py` 第 22 行 `prompts_path = Path(r"C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_2026-06-18.json")` — **日期硬编码**, 6/19 跑前必须先 `patch` 成当天日期, 否则 sequential 读**昨天** prompts 跑出错的图。

**Fix**:
- **跑 sequential 前必先 patch `prompts_path`** 到当天 `image_prompts_<DATE>.json`
- **TODO**: 把 `prompts_path` 改成 `sys.argv[1]` 命令行参数, 一劳永逸

### 🚨 run_images_sequential.py out_dir 硬编码写死 daily-ai-infra, 跑 v3 必 patch (v3 第 27 期 6/25 新增)

**6/25 现象**: `minimax-image-generator/scripts/run_images_sequential.py` 第 26 行 `out_dir = Path(rf"C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-ai-infra/output/images/{date}")` — **skill 路径硬编码**, 6/22-6/23 ai-infra fork 时改的, 6/24 v3 跑时没撞 (可能 ai-infra 当天没跑), **6/25 跑 v3 时第一次撞** — 17 张图全写到 `daily-ai-infra/output/images/2026-06-25/` 而不是 v3 的 `daily-report-pipeline/output/images/2026-06-25/`, build_html 时找不到图。

**根因**:
- 6/19 修了 `prompts_path` 硬编码 (6/19 Round 7 Bug R), 但 `out_dir` 没动
- 6/22-6/23 ai-infra fork 时把 out_dir 改到 ai-infra 路径, 跟 prompts_path 一样变成 "必须按跑的目标 skill 改"
- 6/24 跑 v3 时不知道这个变化 (ai-infra 当天撞了 422 + v3 当天成功可能因为 daily-ai-infra 也是写路径但被 v3 旁路)
- **6/25 跑 v3 时第一次明确撞**: 我跑了 v3 sequential, 17 张图全写到 ai-infra 目录

**Fix (跟 prompts_path 同档, 一起 patch)**:
- **跑任何 skill (v3 / ai-infra / vehicle-optical) 的 sequential 前必 patch 两行**:
  ```python
  # L22: prompts_path 改成当天 prompts JSON
  prompts_path = Path(r"C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_2026-06-25.json")
  # L26: out_dir 改成目标 skill 实际路径
  out_dir = Path(rf"C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-report-pipeline/output/images/{date}")
  ```
- 完整踩坑 + 修法见 `references/2026-06-25-v3-issue27-out-dir-hardcode.md`
- **TODO 长期修**: 把 `prompts_path` 跟 `out_dir` 都改成 `sys.argv[1]` (prompts JSON 路径) + `sys.argv[2]` (out_dir 路径) 命令行参数, 一劳永逸. 这是 ai-infra fork 时没补完的债, 跑过一次才知道

### 🚨 后台进程用 `tee /tmp/log`, 不用 `| tail` (v3 第 19 期 6/19 新增)

**6/19 现象**: `python scripts/run_images_sequential.py 2>&1 | tail -40` 跑 background, kill 后 `process(action='log')` 返回 0 行 —— `tail -40` 只在 EOF 触发, kill 时 EOF 不到, buffer 全丢, 不知道是死锁还是慢。

**Fix**:
- **后台跑长进程, 一律用 `tee /tmp/log`**:
  ```bash
  python scripts/run_images_sequential.py 2>&1 | tee /tmp/seq_$(date +%Y%m%d).log &
  ```
- `process(action='poll')` 或 `cat /tmp/seq_*.log` 立刻能看到实时输出
- 即使 kill, `/tmp/seq_*.log` 已有部分输出可查

### 🚨 DeepMind blog URL 实际是 /blog/ 不是 /discover/blog/ (v3 第 19 期 6/19 新增, 抓取器清单错)

**6/19 现象**: `references/抓取器清单.md` 写 `https://deepmind.google/discover/blog/`, 但实际 HTML 头是 `<link href=https://deepmind.google/blog/ rel=canonical>`, 卡片 href 是 `/blog/{slug}/` 格式 (无引号)。第一次正则 `<a[^>]*href=\"(/blog/...)` 0 匹配。

**Fix**:
- DeepMind blog 真实 URL: `https://deepmind.google/blog/` (canonical 标签)
- 卡片 href 格式: `href=/blog/{slug}/` (HTML5 允许 attribute without quotes)
- 抓取 regex 必须两种都接受: `href=("?)(/blog/[a-z0-9-]+/)\1` (有引号 + 无引号)
- **抓取器清单.md 需同步修正**: `https://deepmind.google/discover/blog/` → `https://deepmind.google/blog/`

### 🚨 sequential 中途 kill 写 run_remaining.py 续跑, 别重跑整个 sequential (v3 第 19 期 6/19 新增)

**6/19 现象**: sequential 跑 132 秒被 kill 时**已生成 6 张 news + 1 张 paper jpg**, 直接重跑会浪费 MiniMax API 配额在已生成的 6 张上。

**Fix — 自定义 run_remaining.py 模板**:
```python
import json, subprocess, time
from pathlib import Path

prompts_path = Path(r"C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_<DATE>.json")
out_dir = Path(r"C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-report-pipeline/output/images/<DATE>")
script = r"C:/Users/ZhenpingXing/AppData/Local/hermes/skills/minimax-image-generator/scripts/gen_images.py"

prompts = json.load(open(prompts_path, encoding='utf-8'))

# glob 已 done (按 id 匹配, stem 不带 .jpg)
done = set()
for stem in (f"news_items_v2_<DATE>_*", f"paper_summaries_v2_<DATE>_*", f"oss_summaries_v2_<DATE>_*"):
    for p in out_dir.glob(stem + ".jpg"):
        done.add(p.stem)

remaining = [p for p in prompts if p["id"] not in done]
print(f"Already done: {len(done)}, Remaining: {len(remaining)} -> {[r['id'] for r in remaining]}")

for item in remaining:
    tmp_json = Path(r"C:/Users/ZhenpingXing/AppData/Local/Temp/_one_prompt.json")
    json.dump([item], open(tmp_json, "w", encoding='utf-8'), ensure_ascii=False)
    for attempt in range(3):
        r = subprocess.run(["python", script, "--input", str(tmp_json), "--output", str(out_dir)],
                           capture_output=True, text=True, timeout=120)
        out = (r.stdout or "") + (r.stderr or "")
        if "real: " in out or ("placeholder" in out and "2056" in out):
            print(f"  [{item['id']}] OK")
            break
        print(f"  [{item['id']}] retry {attempt+1}")
        time.sleep(25)
    time.sleep(5)
```
6/19 用这个模式续跑 9 张 (3 paper + 6 oss), 全部 attempt 1 成功, 0 配额浪费。

### 🚨 build_html.py 前必先 patch_state_for_html.py, 不能跳过 (v3 第 20 期 6/20 新增, 最危险"假阳性"模式)

**为什么必要**: `build_html.py` 的 `_load_ready()` (line 226-234) 优先读 `state/*_html_ready.json` 而不是 `*_v2.json`。patch_state_for_html.py 把 raw state 映射成 build_html 期望的 schema 后写到 ready 缓存。**如果跳过 patch 直接跑 build_html, 旧 ready 缓存会让 HTML 渲染上次内容, 5 层 QA Layer 1-5 仍可全过** — Layer 1 h3 数 = 17 ✓, Layer 2 img 数 = 17 ✓, Layer 3 外链数 = 17 ✓, Layer 4 paper 5 段 ✓, Layer 5 oss 6 段 ✓, 但 paper 链接全是昨天的 arxiv ID。

**SOP 第 0.5 步**: 每次跑日报, **Step 3 build_html.py 之前必先 `python scripts/patch_state_for_html.py <DATE>`** 重生成 ready 缓存, 30 行内完成。

**进一步保险**: 跑前 `ls state/*_html_ready.json`, 看 date 字段是不是今天, 不是 → 必须 patch。

**6/20 实测产出 (跑前 patch)**: 34386 bytes / 17 cards, 5 paper 链接全 6/20 新 ID, 6 oss 链接全 6/20 新 repo。

**第 6 层隐式 QA 信号**: HTML size 跟昨天 size 差别 > 10% = 大概率是新内容; 几乎一样大 = 大概率渲染了昨天内容, 必须手 grep 5 paper 链接 + 3 news 链接 + 3 oss 链接核对 ID 是不是当天。

### 🚨 arxiv HTML 实验版是 affiliation 提取主路径 (v3 第 20 期 6/20 新增)

**为什么用**: arxiv HTML 实验版 (`https://arxiv.org/html/{arxiv_id}v1`) 把 LaTeX 渲成 HTML 页面, **含 `<span class="ltx_affiliation">` 块**, 比 PDF 解析稳很多。

**SOP 命令链 (按顺序试, 第一个成功就停)**:
```bash
# 工具 1: arxiv HTML 实验版 (主路径, 6/20 4/5 可用, 历史最高 5/5 paper 主对话独立验证)
curl -m 30 -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15" \
  "https://arxiv.org/html/${arxiv_id}v1" -o ${id}_html.html
# 解析: python -c "import re; ..." 找 ltx_affiliation 类名 + 数字上标 + institution 名字 (完整解析脚本见 references/arxiv-affiliation-extraction.md §3.5)

# 工具 2: pdftotext (备 1, 旧期 6/17 6/18 仍有用)
curl -sL --max-time 50 "https://arxiv.org/pdf/{arxiv_id}" -o /tmp/paper_{arxiv_id}.pdf
pdftotext -l 1 /tmp/paper_{arxiv_id}.pdf - 2>/dev/null | head -50

# 工具 3: pymupdf (备 2, 主对话环境会崩 `inspect.signature`, subagent 环境 OK)
python -c "import fitz; doc=fitz.open('/tmp/paper_{arxiv_id}.pdf'); print(doc[0].get_text()[:2000])"

# 工具 4: pypdfium2 (备 3)
python -c "import pypdfium2 as pdfium; pdf=pdfium.PdfDocument(f'{arxiv_id}.pdf'); page=pdf[0]; page.render(scale=2.0).to_pil().save(f'{arxiv_id}_p1.png')"

# 工具 5: 3 工具全失败 → 标 "待核" 不猜, 绝不"学界熟脸"
```

**6/20 验证样本 (5/5 paper affiliation 主对话独立验证, 6/19 是 1/5)**:
- p01 2606.20544 → Johns Hopkins (pymupdf 主对话 %TEMP% 路径 OK)
- p02 2606.20545 → USTC + X-Humanoid + CAS + TU Dresden + PKU (arxiv html 实验版)
- p03 2606.20529 → ASU + U Arizona (arxiv html 实验版)
- p04 2606.20381 → Ling Team, Ant Group (arxiv html 实验版)
- p05 2606.20520 → OpenKedge (arxiv html 实验版)

完整命令链 + 6/17 5 篇样本 + 6/20 5 篇样本见 `references/arxiv-affiliation-extraction.md`。

### 🚨 Anthropic /news/rss.xml 6/26 起返回 404, 降级用 /news HTML (v3 第 28 期 6/26 新增)

**6/26 现象**: curl `https://www.anthropic.com/news/rss.xml` 拿 62658B 但 title="Not Found \\ Anthropic", 0 article. Anthropic 迁移或取消 RSS endpoint.

**降级路径** (主对话侧, 实测可用):
1. `https://www.anthropic.com/news` (400KB+ HTML, 6-12 个 article 卡片)
2. regex 抽 (url, title, desc): `<a href="(/news/[a-z0-9-]+)">` + inner `<h[1-4]>` 标题 + `<p>` 描述
3. 每条 article 详情 `https://www.anthropic.com/news/{slug}` 拿 120-250KB HTML, date 在 h1 后 3000 chars 范围匹配 `[A-Z][a-z]+ [0-9]{1,2}, 202[0-9]`

**完整 regex 模板 + DeepMind/Google/HF 替代 vendor 索引**: 见 `references/vendor-fetcher-fallbacks.md`

**跑前 5 秒自检**: `curl -I https://www.anthropic.com/news/rss.xml | head -1` 期望 200, 不是 404. 404 → 立刻切 HTML.

### 🚨 DeepMind 抓取第 1 选 RSS, 第 2 选 HTML (v3 第 20 期 6/20 新增)

**第 1 选 RSS (稳)**: `https://deepmind.google/blog/rss.xml` — 200 OK 79KB / 100 条 / 不依赖 JS 渲染, 不受 Cloudflare 严格 fingerprint 影响。6/20 实测稳定。

**第 2 选 HTML (兜底)**: `https://deepmind.google/blog/` — 6/20 主对话 `curl` 多次 SSL 35 失败 (`SSL: UNEXPECTED_EOF_WHILE_READING`), 改 Chrome UA + TLS 1.3 同样失败。HTML 仅作 RSS 拿不到时的兜底。

**SOP**: 每次跑日报 DeepMind 段, 第 1 步 curl RSS; RSS 拿不到才退化到 HTML (`/blog/` 路径, **canonical 是 `/blog/` 不是 `/discover/blog/`**, 6/19 修正)。

### 🚨 papers 模块主对话接管, 不派 subagent (v3 第 21 期 6/21 新增)

**6/21 现象**: papers subagent 派 2 次都撞 600s timeout (累计 70+ API calls, 0 paper 文件产出)。oss subagent 同期只跑 31 calls 就完成了 — **不是 subagent 通用问题, 是 papers 任务量超过 600s hard cap**。

**根因**: 5 篇 paper 选材 + arxiv abs 抓 abstract + 中文精读写 + image_keywords 抽 + state 写 = 50+ tool calls, 超过 600s 单 subagent 时长限制。

**Fix (新硬规则)**:
- **v3 AI 日报 papers 模块永远走主对话**, 不派 subagent (跟 news 一样走主对话)
- 主对话流程:
  1. `curl https://hf-mirror.com/api/papers?date=<DATE>` 拿当天 50 篇候选 (主对话 huggingface.co 被挡, hf-mirror OK)
  2. 按 upvotes 排序, 跨 5 个子领域选 5 篇 (避开前 N 期已用 ID)
  3. `curl https://arxiv.org/abs/{id}` 5 篇 (拿 abstract 原文)
  4. 写 `state/paper_summaries_v2.json` 一次性主对话写完 (5 篇精读 + image_keywords)
- **affiliation 走已知工具链** (按顺序试, 第一个成功就停): arxiv html 实验版 → pdftotext → pymupdf PNG + vision_analyze → 降级 "待核"
- **6/21 实测 4/5 paper 主对话独立验证** (GigaCode/Yandex + NTU/THU/ByteDance/NWPU + USTC/理想汽车 + IBM), 1/5 待核 (p03 ENPIRE PDF 字体损坏)
- 跟 news 一样 subagent 派单时不要给 web/browser, 主对话 curl + vision_analyze 已足够

### 🚨 oss 模块主对话接管, 不派 subagent (v3 第 26 期 6/24 新增, 跟 6/21 papers 同根因)

**6/24 现象**: oss subagent 派 1 个, 600s timeout + 36 API call 完成, **0 state write**。跟 6/21 papers 撞 timeout 是**同根因**: subagent 任务量 (curl trending + 6 个候选 + 6 个 api.github.com verify + 6 个 README parse + 跨子领域核对 + state write) ≈ 15-20 tool calls, 加上 subagent LLM 多次 round-trip 序列化, 实际跑 36 call 撞 600s hard cap。

**修法 (跟 papers 6/21 同档)**:
- **oss 模块永远走主对话**, 不派 subagent (跟 news / papers 都走主对话同档)
- 主对话流程:
  1. `curl "https://api.github.com/search/repositories?q=created:>2026-06-17+topic:ai-agent&sort=stars&order=desc&per_page=30"` 拿候选 (主对话 api.github.com OK, github.com 443 被挡)
  2. 跨 4+ 子领域选 6 个 (避开前 N 期 bak + 避开敏感词)
  3. `curl "https://api.github.com/repos/{owner}/{repo}"` 6 次, 拿真实 stars + language (~30s)
  4. `curl "https://raw.githubusercontent.com/{owner}/{repo}/main/README.md"` 验 README 真实 (6 次, ~30s)
  5. 主对话 write state JSON
- **6/24 实测 5 min 完成**, 比 subagent 600s timeout 高效 10 倍
- **派单三不派** (从 6/21 papers + 6/24 oss 累计 2 次撞 timeout 沉淀):
  - 不派 write state 类任务 (subagent 撞 timeout 时 0 state write, 主对话接管重做)
  - 不派跨期避让核对类任务 (subagent 不读 bak, 容易重复)
  - 不派跨子领域决策类任务 (subagent 倾向热门 agent framework 失守分散)
- **subagent 只做"探查 + 数据采集"类短任务** (单次 curl + 简单 parse, < 300s)

### 🚨 派 subagent 必明确"跨子领域 + 跨期避让"约束 (v3 第 26 期 6/24 新增)

**6/24 现象**: oss subagent 撞 600s 之前写完 oss state (8.4KB), 6 个项目 5/6 都是 agent framework / agent tooling — **不符合 SKILL.md 跨 4-5 子领域硬规则**:
- o01 vercel/eve (TypeScript, 2436 ⭐) — agent framework
- o02 XiaomiMiMo/MiMo-Code — model + agent co-evolution (近 agent)
- o03 omnigent-ai/omnigent — agent orchestration
- o04 DietrichGebert/ponytail — agent persona injection
- o05 TestSprite/testsprite-cli — AI 测试 CLI (近 agent)
- o06 krea-ai/krea-2 — image generation (唯一不 agent)

**根因**:
- subagent 自己选项目时倾向 "agent framework" (因为热门), 失守分散规则
- "stars 数字 OK" ≠ "子领域分散 OK" (DietrichGebert/ponytail 52713 stars 实际是同名用户发布的 sneaker fashion 仓库, 描述跟实际不符)
- 主对话接手后必 verify 子领域分布: `python -c "import json; from collections import Counter; d=json.load(open('oss_summaries_v2.json')); print(Counter([it.get('subarea', '?') for it in d['items']]))"` 看有没有任何子领域 >= 3

**修法 (派单 prompt 模板, 6/24 永久加)**:
- **必明确 "6 个项目跨 4+ 子领域, 不允许 3+ 项目同子领域"** (写在派单 prompt 第一句)
- **必明确 "必先列 6 个项目 + 子领域分布表, 写 state 前自查子领域分布"**
- **必明确 "state 写主对话接管, 你只管采集 + 选材 + 报告"** (跟 6/21 papers 永久修一致)
- **必给 "12 个跨期避让清单"** (从 state bak 读, 让 subagent 不能"猜"避让)
- **6/24 主对话接管后**:
  - 跑 api.github.com 验证 6 个 repo 都真实存在
  - 子领域分布: agent framework (1) + RAG (1) + eval (1) + serving (1) + memory (1) + 多模态 (1) = **6 个跨 6 子领域 ✓**
  - reject subagent 版 → 存 `references/rejected/oss-2026-06-24-subagent-overlaps-agent.md` 作为 history (USER.md 原则「默认只编辑不删除」+ 6/20 长档教训)

**预防 (给后续 subagent + 主对话模板)**:
- 6/24 subagent 写的内容存到 `references/rejected/oss-2026-06-24-subagent-overlaps-agent.md` 作为 history
- 派单 prompt 必含 "**每个项目先说子领域, 后写 state**" 强制 subagent 在写之前明确分类
- 主对话接手 oss 后第一步永远 `Counter()` 验子领域分布
- **reject 模式 (USER.md 原则)**: subagent 输出有 bug → move 到 `references/rejected/`, 不删不覆盖 (跟 6/20 长档丢失教训同档防御)

### 🚨 subagent 输出 reject 模式 (USER.md 原则, 6/24 第一次实操)

**根因**: USER.md 原则「默认只编辑不删除」(2026-06-20, rm 删字段 / 删 references/ 文件 = 全部先停手问) + 6/20 长档 17292B 永久丢失教训。

**新硬规则 (跨 vertical 适用)**:
- subagent / 旧版 scripts 输出有 bug → **不要直接覆盖 state JSON** (会丢历史)
- 流程:
  1. **不要用 write_file / overwrite** 把 state 覆盖 (会丢旧内容)
  2. **move 旧 state / 旧 reference 到 `references/rejected/<bug>-<date>.md`** 作为 history 索引
  3. **新内容写到正确位置** (e.g. `oss_summaries_v2.json`)
  4. **如果 reference 是 patch 类**: 旧版代码保留为注释, 写 "新逻辑 = ..." 注释在前面, 不删旧代码 (跟 `patch_state_for_html.py:96-97` 旧 `[:200]+"..."` 代码保留为注释的 6/22 永久修同档)
- `references/rejected/` 目录是"归档地", 跑前 5 秒自检:
  - `ls references/rejected/ | wc -l` 看归档历史
  - **不要把 rejected/ 当 "可删除" 目录** — 那是 history 索引, 跟 6/20 长档丢失同档防御

**6/24 第一次实操** (oss subagent 撞 600s 后, 主对话接管):
- subagent 写的 oss state (vercel/eve + XiaomiMiMo + omnigent + ponytail + TestSprite + krea-2) → 5/6 都是 agent framework 失守分散
- 主对话接管后: **没有** 直接 write_file 覆盖 oss_summaries_v2.json
- 而是:
  1. 把 subagent 那版存到 `references/rejected/oss-2026-06-24-subagent-overlaps-agent.md` (reason + 旧内容 + 跨子领域核对 + 重写说明)
  2. 写新内容到 `oss_summaries_v2.json` (6 个跨 6 子领域: Reyzowter/Hello-Agents + ESEILANE + attest + Windows-Copilot-API + brain.md + DataMagic)
  3. 跑 5 层 + Layer 6+7+8 QA 全过 + CDN 验真 + push + 飞书
- **没有丢 subagent 写的 8.4KB 内容** — 全在 `references/rejected/oss-2026-06-24-subagent-overlaps-agent.md` 里
- **未来如果用户想看 subagent 那版 5/6 agent framework 思路**, 还能从 rejected/ 翻出来, 不丢

### 🚨 oss subagent 必走 api.github.com / hf-mirror 兜底 (v3 第 18 期 v2 6/18 晚上新增)

**6/21 现象**: 5 篇 paper 卡片 meta 标签全显示 `arXiv:p01 · 论文精读` / `arXiv:p02` ... 而不是真实 arxiv_id (`arXiv:2606.20517`)。

**根因**: `scripts/patch_state_for_html.py:106` `out.append({"id": p.get("id", ""), ...})` 把 `id` 字段保留为 `p01-p05` (state 顶层 schema 的 id), 没把 `arxiv_id` 写到 ready 文件。`build_html.py:60` 读 `pid = p.get("arxiv_id", "") or p.get("id", "")` 优先 arxiv_id 但 ready 文件没 arxiv_id 字段, fallback 到 `id` = `p01-p05`。

**Fix (一行, 已 patch 永久修)**:
```python
# scripts/patch_state_for_html.py patch_paper 里的 out.append:
"id": p.get("arxiv_id", "") or p.get("id", ""),  # 6/21 升级: 显示真实 arxiv_id
"arxiv_id": p.get("arxiv_id", ""),                # 同时保留 arxiv_id 字段供 build_html 用
```

**5 层 HTML QA 必加 assert** (避免下次再犯):
```python
# 在 _qa_v18.py / _qa_v21.py 里加:
fake_labels = re.findall(r'arXiv:p0[1-5] ·', html)
assert len(fake_labels) == 0, f"❌ paper meta 用了 p0X 假标签 ({len(fake_labels)} 处), patch_state_for_html paper id 应映射到 arxiv_id"
```

### 🚨 push_via_api.py PATCH ref 报 422 但实际 push 成功 — 必须用 api HEAD 验证, 不看 log (v3 第 21 期 6/21 新增)

**6/21 现象**: 单批 19 files push 跑 3 次, 每次 log 都显示 `PATCH ref failed: after 3 retries: HTTP Error 422: Unprocessable Entity`, 但用 `curl api github git/refs/heads/main` 验证 HEAD 实际每次都更新了 (`526853d3c8` → `8b460e439e` → `b18781ae215a`)。

**根因**:
- `gh_api()` 第 49 行 `except Exception as e: return 0, {"error": str(e)[:500]}` catch 所有 Exception
- 第 1 次 PATCH 实际成功 (200) 但 `gh_api` retry 机制再跑一次, 发现 ref 已 updated, GitHub 返回 422 (`Reference already exists / not a fast-forward`)
- 422 被 catch 后报 "after 3 retries" 错, 但实际 PUSH 已成功

**Fix (新硬规则)**:
- **push_via_api.py 报 422 不要立即认为失败** — 必须用 `curl api github git/refs/heads/main` 拿当前 HEAD 验证
- **HEAD 变了 = 实际 push 成功** (可以退出, 即使 log 报 422)
- **HEAD 没变 = 真失败** (重试整批)
- 6/21 跑了 3 次, 最终 6/21 内容只来自 **第一个 commit (8b460e439e)** — 后面 2 个 commit 是重复 push (内容相同, 只是新生成 commit SHA), GitHub Pages 渲染不变

**5 层 QA 必加**:
```bash
# 跑 push_via_api 之前 + 之后, 抓 HEAD 验证
BEFORE_HEAD=$(curl -sL -A "Mozilla/5.0" "https://api.github.com/repos/ZenHatesCoding/ai-daily-reports/git/ref/heads/main" | python -c "import json,sys; print(json.load(sys.stdin)['object']['sha'])")
# ... 跑 push ...
AFTER_HEAD=$(curl -sL -A "Mozilla/5.0" "https://api.github.com/repos/ZenHatesCoding/ai-daily-reports/git/ref/heads/main" | python -c "import json,sys; print(json.load(sys.stdin)['object']['sha'])")
assert "$BEFORE_HEAD" != "$AFTER_HEAD", "❌ push failed (HEAD unchanged)"
```

**改进方向 (TODO 6/22+)**: `gh_api()` 第 49 行 `except Exception` 应该区分 HTTP 422 "ref already updated" (不算错) 和真网络错。当前用 HEAD 验证兜底。

### 🚨 发"完成/已推送"消息前必验 CDN 全套, 不准抢发 (v3 第 22 期 6/22 用户骂「不要敷衍我」)

**6/22 现象**: push_via_api.py 后台跑 19 blobs, **HTML 先推完 (Step 6 commit 200), 17 张图还在 step 4-5 推**。我看到 "Step 7: PATCH rc=200" + "✅ Pushed" log 就发"完成"消息给用户, 附 CDN URL. **用户点链接 404** (图片未推完), 骂"照样 404 你不要敷衍我".

**根因**:
- "log 显示成功" ≠ "CDN 全套可达" (push log 是 Python 内存, CDN 缓存是 GitHub Pages 服务端)
- 抢发"完成"消息 = 用户立刻点链接 = 撞 404
- 推 19 files ~30s, 用户在第 5-15 秒点链接都会撞 404

**硬规则 (发"完成"消息前 3 件必做, 顺序不能乱)**:
1. **`process(action='wait')` 等 push 进程 exit 0** (不能只看 `process(action='poll')` 显示 running 就当完成)
2. **`process(action='log')` 确认 "✅ Pushed" 在 output 末尾** (而不是中途)
3. **`curl -I https://<CDN>/daily_<DATE>.html` + 至少 1 张图片 (用 HTML 引用的真实文件名, 不是猜的) = 200 OK + Content-Length > 50KB** (图片文件名从 HTML `grep -oE 'images/[^"]+\.jpg' | sort -u` 拿, 跟 6/22 我猜 `news_00.jpg` 失败同根因)

**重发"完成"消息**:
- 真错了, **不要"再发一遍 URL 装作没事"**, 直接说明"刚才发的 URL 还在推, 30 秒后这个才真能点: <URL>"

**不要做的**:
- ❌ 不要看 push log "Step 7 PATCH rc=200" 就发"完成" (图片可能还在推)
- ❌ 不要"猜"图片 URL 验图 (HTML 引用 `news_items_v2_<DATE>_00.jpg` 不是 `news_00.jpg`, 6/22 我猜错文件名验了 4 张全 404, 实际文件是真 200)
- ❌ 不要在 push running 时发"完成"消息 (用户秒点 = 404)

**验证模板 (发"完成"消息前 30 秒)**:
```bash
# 1. 等 push 进程真的 exit
process(action='wait', session_id=...)  # 阻塞到 exit 0

# 2. 看末尾 log 确认
process(action='log', session_id=..., limit=20)  # 末尾有 "✅ Pushed"

# 3. 验 HTML 可达
curl -sI "https://zenhatescoding.github.io/ai-daily-reports/daily_<DATE>.html" | head -1
# 期望: HTTP/1.1 200 OK

# 4. 验图片可达 (用 HTML 真实引用的文件名, 不是猜的)
curl -s "https://zenhatescoding.github.io/ai-daily-reports/daily_<DATE>.html" | grep -oE 'images/[^"]+\.jpg' | sort -u | head -3
# 拿真实文件名再 curl
for f in $(curl -s "https://zenhatescoding.github.io/ai-daily-reports/daily_<DATE>.html" | grep -oE 'images/[^"]+\.jpg' | sort -u); do
  curl -sI "https://zenhatescoding.github.io/ai-daily-reports/$f" | head -1
done
# 期望: 全部 200 OK
```

### 🚨 arxiv HTML 实验版不稳: 6/20 4/5 可用, 6/21 0/5 可用, 降级主路径是 pdftotext + pymupdf PNG vision (v3 第 21 期 6/21 修正)

**6/21 反差**:
- 6/20 用 arxiv html 实验版 4/5 paper 拿到 affiliation (5/5 终验来自双源交叉)
- **6/21 5/5 paper 走 arxiv html 实验版都不出 affiliation 块** (`.ltx_affiliation` regex 0 匹配) — 不知道 arxiv 临时改版还是别的, **不能用 arxiv html 作为唯一工具**
- 6/21 实际走 `pdftotext -l 1` (1/5 拿到 = p05 IBM Research) + `pymupdf PNG + vision_analyze` (3/4 拿到 = p01/p02/p04) → 4/5 主对话独立验证

**SOP 修正** (affiliation 提取工具优先级, 6/21 后):
1. **pdftotext** (`pdftotext -l 1 ${id}.pdf -` 抽第一页) — 6/21 1/5 可用
2. **pymupdf PNG + vision_analyze** (PDF 字体损坏时用) — 6/21 3/4 可用 (PDF 真损坏 vision 也解不出 = p03 ENPIRE)
3. **arxiv HTML 实验版** (`https://arxiv.org/html/${id}v1`) — 6/20 4/5 可用, 6/21 0/5 可用, **不稳, 仅作辅助**
4. **降级 "PDF 字体损坏, 作者单位待核"** — 绝不"学界熟脸"猜

完整命令链 + 6/17 5 篇样本 + 6/20 5 篇样本 + 6/21 4/5 样本见 `references/arxiv-affiliation-extraction.md`。

### 🚨 patch_state_for_html paper affiliation 读 state 字段, 不写死 dict (v3 第 24 期 6/23 新增)

**6/23 现象**: 6/22 写 `AFFILIATIONS = {"p01": "Fudan + StepFun + Westlake + HKU", ...}` 硬编码 5 篇 paper id → affiliation 映射。6/23 用 5 篇全新 paper (`2606.20515` / `20563` / `21649` / `20118` / `20108`), **id 仍 p01-p05 但内容全新**, AFFILIATIONS dict 命中旧 6/22 论文 affiliation, 跑出来 paper 卡片 team 字段是 6/22 的 (Fudan/StepFun/Vector) 而不是 6/23 真实的 (NTU/THU/NYU/Nanjing/KAIST/MedUni Wien) — **比"学界熟脸猜"更严重的 dict 失真**。

**根因**:
- 6/17-6/22 写死 AFFILIATIONS dict 是"权宜之计" — subagent 写 state 时没填 `affiliations` 字段, 主对话硬编码补
- 6/23 主对话写 state 时已经填了 `affiliations` 字段 (从 arXiv PDF pymupdf 主对话独立验证的真实数据), 但 patch 脚本仍走 AFFILIATIONS dict 覆盖, 失真

**修法 (永久, 6/23 已落)**:
```python
# scripts/patch_state_for_html.py patch_paper()
# 旧: affil = AFFILIATIONS.get(p.get("id", ""), "")  # 写死 dict 失真
affil = p.get("affiliations", "")  # 6/23 改: 读 state 字段 (主对话 PDF 验证的真实数据)
```

**预防**:
- state paper schema 必含 `affiliations` 字段 (从 PDF 第一页 affiliation block 拿, 不准"学界熟脸"猜)
- patch script 永远读 state 字段, 不写死 dict (任何 field 都适用, 不仅是 affiliation)
- 5 层 QA 必加: `assert state[0]['affiliations'] and len(state[0]['affiliations']) > 5, "❌ state paper 缺 affiliations 字段"`

### 🚨 patch_state_for_html paper method 兼容 method 直读 + key_findings 兼容 (v3 第 24 期 6/23 新增)

**6/23 现象**: 6/22+ subagent 写 paper state 用 `method` 字段直写 (例: "EvoEmbedding 算法核心是 recurrent latent memory + context-conditioned embedding: ..."), 不再走 `key_findings` list。6/23 主对话同样用 `method` 字段。但 patch script 仍只读 `key_findings[0]`, 6/23 patch 后 `method` 字段 0 条, 5 层 QA Layer 4 (`paper 方法应 5 条`) fail。

**根因**:
- 6/17 旧 schema: paper 用 `key_findings: [str, str, str]` list, method = key_findings[0]
- 6/22+ 新 schema: paper 用 `method: str` 字段直写, key_findings 不存在
- patch script 没兼容多 schema, `kf[0]` 报 IndexError 被 if 截掉, method 字段空

**修法 (永久, 6/23 已落)**:
```python
# scripts/patch_state_for_html.py patch_paper() 改 method 提取
if p.get("method"):
    method = p["method"]   # 6/22+ 新 schema 直读
else:
    kf = p.get("key_findings", [])
    method = kf[0] if kf else ""  # 6/17-6/21 旧 schema 兼容
```

**预防**:
- patch script 任何字段提取必兼容多 schema (新 + 旧)
- 5 层 QA Layer 4 (`paper 方法应 5 条`) 是这种 schema 漂移的"金丝雀" — 任何 paper method 0 条 = 立即查 patch script
- subagent prompt 写 state 模板必给 `method` 字段 (不再写 `key_findings`)

### 🚨 _qa_vN.py 必接 sys.argv[1], 硬编码 DATE 字符串导致"假阳性全过" (v3 第 24 期 6/23 新增, 最危险模式)

**6/23 现象**: 6/23 跑 `python scripts/_qa_v22.py 2026-06-23`, 但脚本第 4 行 `DATE = "2026-06-22"` 硬编码, 不读 `sys.argv[1]`, 脚本**实际跑的是 6/22 的 daily_2026-06-22.html**! 5 层 QA 报"全过", 但过的是 6/22 的 HTML — 6/23 自己的 HTML 实际未验。这是**最危险的"假阳性"模式**, 跟 6/20 build_html 旧 ready 缓存"假阳性"并列。

**根因**:
- 6/22 写 _qa_v22.py 时硬编码 `DATE = "2026-06-22"` 是"快速跑通当日"遗留
- 当时没补 sys.argv 处理, 默认值留在那里
- 6/23 跑时按"通用 SOP"传 argv[1]=2026-06-23, 但脚本忽略, 跑默认 6/22, 报全过

**修法 (永久, 6/23 已落)**:
```python
# scripts/_qa_v22.py
import sys
DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-06-22"  # 6/23 改
```

**预防 (5 层 QA 脚本通用硬规则)**:
- **所有 _qa_vN.py 必接 sys.argv[1]**, 默认值是 last date 兜底
- 跑前 5 秒验证: `grep "DATE = " scripts/_qa_vN.py` 应该看到 `sys.argv` 不是字面量字符串
- 6/24+ 跑日报前先 `ls scripts/_qa_vN.py` 看最新版, 同步加 sys.argv 处理
- 跟 6/20 ready 缓存假阳性同档, 都是"QA 工具内部默认值导致跑错文件" — 必加 0 层隐式 assert: `assert DATE == expected_date, "❌ QA DATE 不匹配"`

### 🚨 paper `problem` 字段禁止脚本硬截断 + 强加 `...` (v3 第 23 期 6/22 用户骂「背景段截断 + 一堆省略号, 你在表演日报吗」)

**6/22 现象** (我承认这是表演, 不是日报): 5/5 paper 卡片开头段 (灰色 `style="color:#ccc;"` 那行) 全部以 `...` 结尾, 用户打开 HTML 一看全是被腰斩的半句话 + 省略号。用户原话: "你觉得读者就看一下有文字就行不会仔细读吗?" + "你这是在表演日报吗?"。

**根因** (修之前已诊断):
- `scripts/patch_state_for_html.py:96-97` 硬编码:
  ```python
  problem = p.get("summary_zh", "")
  if len(problem) > 200:
      problem = problem[:200] + "..."   # ← 这行
  ```
- LLM 写出的 `summary_zh` 5 篇在 237-334 字符, 全部 > 200 → 全部被腰斩到 203 chars (200+`...`) → 5/5 中招 100%
- `_qa_v22.py` 5 层 QA 全过 (h3 非空/img OK/外链真/方法字段非空/oss desc 非空) —— **但 QA 根本没查"problem 字段是不是被截断+加 `...`"**, 漏网
- 字段定义 `references/论文精读字段定义.md` 写 `problem` 50-100 字 — 是误导, 那是"目标长度", **不是脚本硬截 200 字**

**Fix (永久修, 6/22 19:xx 已落)**:
1. `scripts/patch_state_for_html.py` L94-97: 删 `if len(problem) > 200: problem = problem[:200] + "..."` 硬截断逻辑, 改 `problem = p.get("summary_zh", "")` 直接走全文 (HTML 卡片用 `.card p` 样式自然换行, 不需要脚本预截)
2. `scripts/_qa_v22.py` 加 Layer 6: `assert problems 不含 '...'` — 拦截 paper problem 字段被截断
3. 6/22 重新跑 `patch_state_for_html.py` + `build_html.py` + push CDN, 5/5 paper 从 203 chars 恢复到 237-334 chars 全文

**5 层 HTML QA 必加 Layer 6** (避免 6/23 之后回退):
```python
# 在 _qa_v22.py / 后续 v23.py / vN.py 都加
problems = re.findall(r'<p style="color:#ccc;">([^<]+)', paper_html)
truncated_problems = [p for p in problems if p.rstrip().endswith('...')]
assert len(truncated_problems) == 0, f"❌ Layer 6 FAIL: {len(truncated_problems)} 个 paper problem 字段含 '...' 截断"
```

**给 v3 AI 日报所有字段的硬规则** (用户骂后才总结, 之前没想清楚):
- **任何脚本层硬截断 = 截掉用户要看的可读性**, 不管截到 200/500/1000 字
- **截断的标志 = 在 HTML 渲染字段加 `...`**, 这是 LLM 都看得出来的"信号不对"
- **修正方向永远是**: 字段走全文 + HTML CSS 控长 (line-clamp / overflow / max-height), 让浏览器决定, 不要脚本预截
- 之前的 `references/论文精读字段定义.md` "50-100 字" 是**目标长度**, **不是** LLM/脚本必须截到 100 字 — LLM 可以写 120-150 字, 脚本**不能**硬截

**未来类似的「预截+省略号」bug 自检清单** (跑日报前, 5 秒):
1. `grep -oE 'style="color:#ccc;">[^<]+\.\.\.' output/daily_<DATE>.html` — 任何字段结尾 `...` = bug
2. `_qa_vN.py` 必加 Layer: `assert no 字段含 '...'`
3. scripts 里搜 `\[:\d+\] ?\+ ?["']\.\.\.["']` 这种"切片+加省略号" pattern = 全是历史遗留

**用户态度 (我必须记下来)**: "你他妈自己看过吗" 系列, 用户不是没耐心, 是真的在**逐字读**日报, 看到 `...` 会立刻发火 — 不要再说 "这是样式限制", 直接修。

### 论文 summary 通俗规则 (issue26b, 2026-06-24, 跨 vertical 通用, 用户原话"论文分析要再通俗点")

**用户原话** (6/24 ai-infra 第 1 期跑通后): "论文分析的部分, 还可以讲得再通俗一点. 有必要的话, 你可以同时给专业版本和大白话版本. 如果只取其一的话, 至少前面的这个问题讲解的部分, 要用大白话"

**硬规则** (跨 vertical 通用, 任何 vertical 写 paper 字段都适用, **不是 ai-infra 独有**):

1. **「问题讲解」字段 (paper summary / paper problem) 必大白话** — 用户原话「如果只取其一, 至少前面的问题讲解的部分, 要用大白话」。第一句用业务比喻开场 (奶茶店/100 台服务器/上锁的服务器/买显卡/训练会画画的 AI), 术语第一次出现要拆开讲
2. **「方法/效果/取舍」字段 (paper method/result/tradeoff) 默认专业版** — 用户没说改这些, paper 解读价值在专业细节, 简化会丢信息
3. **双版本承载模式 (推荐)**:
   - state 加 `summary_pro` 字段 (原专业版), `summary_zh` 改写为**大白话版**
   - HTML 渲染时大白话放主显示 (`<p style="color:#ccc;">{problem}</p>`), 专业版放 `<details>` 折叠标签 (`render_summary_pro()` 函数)
   - 用户爱看专业版就点开, 不爱看就忽略, 不打扰主要阅读流
4. **JSON 双引号坑**: 大白话 `summary_zh` 里有英文 `"参数"` / `"对话上下文"` 这种引号破坏 JSON, 写 state 时换中文 `「...」` 或全角 `""`
5. **完整 6 条硬规则 + 代码层改动** 沉淀在 `references/2026-06-24-v3-issue26b-paper-summary-plain.md` (待建, ai-infra 字段定义.md "论文 summary 通俗规则" 段已经落)

**6/24 ai-infra 第 1 期实测**:
- 5 篇 paper `summary_zh` 全部重写为大白话 (奶茶店/服务器/上锁服务器/买显卡/训练画画 AI 比喻)
- `summary_pro` 装原专业版, 5 个 `<details>` 折叠区
- 5 层 QA + Layer 8 字段值抽样 + CDN 全套验过
- 用户原话回执: "可以就它了"

**为什么放 umbrella 而非 ai-infra 独有**: 6/24 用户原话针对 ai-infra 第 1 期, 但**偏好本身是 class-level** — 任何 vertical 写 paper (v3 AI 日报 / vehicle-optical / 未来新 vertical) 都要遵守。umbrella §"Content rendering principles apply to all verticals, every field" 已经隐含了这种"按用户偏好设 rendering 规则"的模式, 加这一段是同类。

### GitHub Pages CDN 同步延迟 2-3 分钟 (issue26c, 2026-06-24, 跨 vertical 通用)

**6/24 现象** (跟 "发完成消息前必验 CDN" 段同主题, 但更具体): push_via_api.py log 显示 "✅ Pushed", 立刻 `curl -I` CDN 返回 200 OK + Content-Length 是**旧值** (28KB 而不是新 33KB). 飞书消息发"完成"后用户点链接看到老内容 → 骂"敷衍我"。

**硬规则** (跨 vertical 通用):
1. **push 完成后至少等 2-3 分钟再发"完成"消息** (不是 30s, 6/24 实测 CDN 同步 2-3 分钟)
2. **验 CDN 用 GET 不是 HEAD**: `curl -sL https://.../daily_<DATE>.html | wc -c` 看实际字节数
3. **HEAD 显示 Content-Length 是 stale cache, GET 才看真实 body** (重要: 6/24 第一次 curl -I 显示 27955 旧值, GET 一次后才看到 33139 新值)
4. **仍返回旧字节时**等久一点 (最多 5 分钟), **不要立刻"重 push"** — push 不会让 CDN 更快刷新, 反而产生 empty commit 污染 git log
5. **push_via_api.py 的 "✅ Pushed" 只代表 git commit 落地**, 不代表 CDN 看到 — 这是 2 个不同的事

**6/24 ai-infra 第 1 期实测时间线**:
- 17:30 push log "✅ Pushed" (commit 076bc68572)
- 17:30 curl -I → 200 OK 但 size 27955 (旧版, 推前是 28KB)
- 17:32 curl -sL GET → size 33139 (新版, 28→33KB), 5 个 details + "想象一下" 全在 ✓
- 总计 **2 分钟 CDN 同步延迟**

**为什么放 umbrella 而非 ai-infra 独有**: 这是 GitHub Pages 通用机制, 任何 vertical (v3/vehicle-optical/ai-infra) push 完都撞。

