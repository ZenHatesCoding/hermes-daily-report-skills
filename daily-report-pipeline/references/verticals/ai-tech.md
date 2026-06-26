# AI Tech Daily (v3) — Vertical

The original v3 vertical. Cron-triggered (07:00 Feishu alarm) + manual. This is the **canonical** vertical — its operational SOP is the basis for the umbrella and for any new vertical.

## Module structure (3 modules = 23 items)

- **News (6)** — 6 vendor/company news items (OpenAI, Anthropic, Google DeepMind, DeepSeek, + 1-2 SPA via browser)
- **Media (6)** — 6 media headline items (The Information, The Verge, TechCrunch, MIT Tech Review, Wired, Hacker News)
- **Papers (5)** — 5 arXiv papers (selected from arxiv-sanity + Twitter AI)
- **OSS (6)** — 6 open-source projects (GitHub Trending + curated AI repos)

**Total: 23 items per day** (vehicle-optical is 13 items, this is denser).
**6/19 修正**: v3 SOP 跑 17 cards = 6 news + 5 papers + 6 oss, **没有单独的 6 media 模块** — 6 news 已涵盖 vendor + media 分散, 不再单独跑 6 media。这是 6/18 v2 跑通时的实操 SOP。

## Vertical-specific state schema

State files in `state/`:

- `news_items_v2.json` — list of news items, each with: `id`, `title`, `url`, `source`, `date`, `verdict` (pass/fail), `summary_zh`, `insight`, `image_keywords`
- `paper_summaries_v2.json` — list of papers, each with: `id`, `title`, `authors`, `arxiv_id`, `url`, `summary_zh`, `key_findings`, `tradeoff`, `image_keywords`
- `oss_summaries_v2.json` — list of OSS projects, each with: `id`, `repo`, `url`, `stars`, `likes`, `platform`, `language`, `summary_zh`, `why_it_matters`, `image_keywords`

The shared `scripts/build_prompts.py` and `scripts/build_html.py` know this schema.

## Cron schedule

- 07:00 daily Feishu alarm → user confirms by replying "跑日报" / "跑 v3 日报" / "做 V3 AI 洞察日报"
- The cron job itself doesn't run the pipeline; it just sends a reminder. The user has to opt in each day.

## Vertical-specific references

- `references/2026-06-04-rerun-sop.md` — 12-run operational SOP (the backbone of this skill)
- `references/2026-06-12-subagent-recovery.md` — subagent max-iterations 50 recovery
- `references/2026-06-16-1033-fix.md` — MiniMax 1033 sequential-runner fix
- `references/论文精读字段定义.md` — paper精读 field schema (specifically paper module)
- `references/用户输入映射.md` — how user phrasings map to skill actions
- `references/原始需求.md` — original v3 spec from 2026-05
- `references/演进日志.md` — daily changelog (most fixes are vertical-agnostic but log lives here)
- `references/arxiv-affiliation-extraction.md` — 6/17 Round 4: arXiv PDF → 作者+单位 提取命令链
- `references/2026-06-19-v3-issue19-clean-run.md` — 6/19 第 19 期跑通 + Round 7 硬规则

## Data sources (vertical-specific)

| Module | Source | URL pattern | Notes |
|--------|--------|-------------|-------|
| News (vendors) | OpenAI RSS | `https://openai.com/news/rss.xml` | Safari UA required, GET 200 / HEAD 403 |
| News (vendors) | Anthropic HTML | `https://www.anthropic.com/news` | BeautifulSoup parse, GET 200 |
| News (vendors) | Google DeepMind RSS | `https://deepmind.google/blog/rss.xml` | **第 1 选 RSS** — RSS 稳定 200 OK, 100 条/页, 不依赖 JS 渲染; HTML 主域可能 SSL 35 失败 |
| News (vendors) | Google DeepMind HTML | `https://deepmind.google/blog/` | **第 2 选 HTML** — 兜底用; canonical URL 是 `/blog/` 不是 `/discover/blog/` (6/19 修正), 卡片 href 格式 `href=/blog/{slug}/` (HTML5 允许无引号) |
| News (vendors) | DeepSeek GitHub | `https://github.com/deepseek-ai/DeepSeek-V3/releases` | **6/19 实测**: 主对话 github.com 443 被挡, 改用 api.github.com/repos/{owner}/{repo}/releases 兜底, 但近期 release 拿不到 (最近一条 v1.0.0 是 2025-06-27) — DeepSeek 本期降级 0 news |
| News (others) | Browser SPA | various | Playwright via browser tool |
| Media (中文) | 量子位 | `https://www.qbitai.com/` | 6/19 实测 65KB, 6/19 有"北京 AI 工厂 10万P" 等独家 |
| Media (英文) | MIT Tech Review | `https://www.technologyreview.com/feed/` (RSS) | 6/19 实测 160KB, 主页是导航页无文章 — **必须走 RSS** `/feed/` |
| Media | The Verge | `https://www.theverge.com/ai-artificial-intelligence` | HTML scrape |
| Media | TechCrunch | `https://techcrunch.com/category/artificial-intelligence/` | HTML scrape |
| Media | Wired | `https://www.wired.com/tag/artificial-intelligence/` | HTML scrape |
| Media | Hacker News | `https://news.ycombinator.com/` | Algolia API |
| Papers | arxiv-sanity | `http://www.arxiv-sanity.com/` | 5000 most recent |
| Papers | HuggingFace Papers | `https://huggingface.co/papers?date=<DATE>` | 6/19 实测可用 |
| Papers | Twitter AI | manual | researcher accounts |
| OSS | GitHub Trending | `https://github.com/trending?since=daily` | 主对话被挡, subagent 用 api.github.com + hf-mirror 兜底 |
| OSS | curated | manual | pre-vetted AI repos |

**OSS 候选要避开前 N 期累计清单**（"v3 深度洞察日报"质量要求高，重复项目是浪费"）。6/18 v2 已用 6 个 oss 必避, 6/19 v2 已用 6 个 oss 必避 — 完整避让表见 `references/演进日志.md`。

## Hard rules (vertical-specific, beyond umbrella)

1. **v3 第 5-19 期已经跑通 SOP** — don't reinvent, follow the 12-run baseline
2. **News goes in main thread** — subagents hit `max_iterations: 50` 2x in a row on news scraping
3. **OSS 跨期避让 12 个清单 (6/18 v2 6 个 + 6/19 6 个)** — track prior runs, don't repeat
4. **`build_prompts.py` accepts list[str] or str** for `image_keywords` — both formats (since 6/8 fix)
5. **`build_html.py` only checks `verdict: 'pass'`** — discarded items don't render, don't count
6. **vendor 分散硬规则 (6/19)** — 6 news 不要全选 OpenAI/Anthropic (6/18 v2 这么干过), 至少要有 DeepMind + 中文媒体 + 英文媒体的混合
7. **DeepMind blog URL 是 `/blog/` 不是 `/discover/blog/`** (6/19 修正)
8. **MIT TR 主页是导航页, 必须走 RSS** `/feed/` (6/19 修正)
9. **DeepSeek 近期 release 拿不到, 本期降级 0 news** (6/19 实测) — 跳过 DeepSeek, 用其他 vendor 补 6 news
10. **build_html.py 跑前必先 `python scripts/patch_state_for_html.py <DATE>`** (6/20) — `build_html.py` 优先读 `*_html_ready.json` (6/17 Round 1 引入的中间层), 旧 ready 文件残留会让 HTML 渲染昨日内容而 5 层 QA 仍全过 (Layer 1 h3 数 = 17, Layer 2 img 数 = 17, Layer 3 外链数 = 17, 全部 ✓ 但内容是昨天的). patch_state_for_html.py 30 行内, 跑完即可

## What to look at if X breaks

| Symptom | Reference |
|---------|-----------|
| Date drift | umbrella SKILL.md "Hard rules → Date-first" |
| 1033 errors | `references/2026-06-16-1033-fix.md` |
| Subagent max-iter | `references/2026-06-12-subagent-recovery.md` |
| REST API SSL | `references/upload-pipeline.md` §1.4 |
| Stale jpg in `output/images/` | umbrella SKILL.md "Hard rules → Stale jpg" |
| State.json concurrent write | umbrella SKILL.md "Hard rules → State.json" |
| News too sparse | `references/抓取器清单.md` — add a new source |
| DeepMind href regex 0 match | URL 是 `/blog/`, 不是 `/discover/blog/` — 见 ai-tech.md Data sources 表 |
| DeepMind HTML SSL 35 失败 | 走 RSS: `https://deepmind.google/blog/rss.xml` (第 1 选, 6/20 实测 100 条/页 79KB, 不依赖 JS 渲染) — HTML 是第 2 选 |
| arxiv PDF 解析失败 | `references/arxiv-affiliation-extraction.md` — pdftotext → pymupdf → arxiv html 实验版 (`arxiv.org/html/{id}v1`) → "待核" 降级 (6/20 实测 arxiv html 实验版 4/5 主对话独立验证, 历史上首次 5/5 全核) |
| run_images_sequential 跑昨天的图 | umbrella SKILL.md "Pitfalls → prompts_path 硬编码" (6/19 新增) |
| sequential 中途 kill | umbrella SKILL.md "Pitfalls → run_remaining.py 续跑" (6/19 新增) |
| 后台进程 log 全空 | umbrella SKILL.md "Pitfalls → tee 不用 tail" (6/19 新增) |
| CDN 缓存 404 | push 后 sleep 30s 再 curl 验 (6/19 实测修正: 不是 1-3 分钟) |

## Vertical config (current values)

- GitHub Pages repo: `ZenHatesCoding/ai-daily-reports`
- CDN: `https://zenhatescoding.github.io/ai-daily-reports`
- Branch: `main` (used to be `gh-pages`)
- Output filename: `daily_YYYY-MM-DD.html` (also legacy `daily_YYYYMMDD.html`)
- Image path: `images/YYYY-MM-DD/<id>.jpg` (6/18 v2 升级, 跨日不覆盖)
- Feishu chat: `oc_8c97a0a72128b17c3f71bf476475ef38` (user's home channel)