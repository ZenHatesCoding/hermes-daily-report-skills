---
name: daily-report-pipeline-vendor-fetcher-fallbacks
description: Vendor news fetcher fallback paths for daily-report-pipeline — when RSS endpoint 404 / SSL fail / JS-rendered 0 article 块, 按本表降级。6/26 v3 第 28 期 撞 4 源失败后沉淀。
---

# Vendor News Fetcher Fallbacks (6/26 实测沉淀)

主对话侧 5 个 vendor 源在 6/26 v3 第 28 期 跑通的真实 fallback 路径 + regex 模板. **SKILL.md 第 1 步「主对话 curl」撞墙时, 按本表降级**.

## Anthropic (6/26 永久修)

**根因**: `https://www.anthropic.com/news/rss.xml` 自某时点起返回 404 (Anthropic 迁移 RSS endpoint 或取消 RSS feed). 6/26 curl 拿到的 62658B 是 404 页面 (title="Not Found \\ Anthropic"), 0 真实 article.

**第 1 选 (新)** — `/news` HTML 列表页: `https://www.anthropic.com/news` (400KB+ HTML, 含 6-12 个 article 卡片). 6/26 拿 397639B OK.

**Regex 模板** (主对话侧, 6/26 实测可用):
```python
import re
with open('anthropic_news.html', encoding='utf-8') as f:
    html = f.read()
# 抽 (url, title, desc) tuple
articles = re.findall(r'<a[^>]*href="(/news/[a-z0-9-]+)"[^>]*>(.*?)</a>', html, re.DOTALL)
seen = set()
for url, inner in articles:
    if url in seen: continue
    tm = re.search(r'<h[1-4][^>]*>(.*?)</h[1-4]>', inner, re.DOTALL)
    if not tm: continue
    title = re.sub(r'<[^>]+>', '', tm.group(1)).strip()
    if len(title) < 8: continue
    desm = re.search(r'<p[^>]*>(.*?)</p>', inner, re.DOTALL)
    desc = re.sub(r'<[^>]+>', '', desm.group(1) if desm else '').strip()
    seen.add(url)
    print(f'{url}  |  {title[:60]}  |  {desc[:100]}')
```

**每条 article 详情页**: `https://www.anthropic.com/news/{slug}` (120-250KB HTML). Date 在 h1 之后 3000 chars 范围匹配 `[A-Z][a-z]+ [0-9]{1,2}, 202[0-9]`.

## DeepMind (6/26 撞墙, 未解决)

**根因**: `https://deepmind.google/blog/rss.xml` + `https://deepmind.google/blog/` 都在主对话侧 Windows bash 撞 SSL fail (exit 35, `SSL: UNEXPECTED_EOF_WHILE_READING`). Chrome UA + TLS 1.3 同样 fail.

**已验证可用替代源** (跨 vendor 分散, 6/26 用 TC + MIT TR + HN 补位):
- TechCrunch AI 分类 RSS: `https://techcrunch.com/category/artificial-intelligence/feed/`
- MIT Technology Review AI RSS: `https://www.technologyreview.com/topic/artificial-intelligence/feed`
- Hacker News frontpage: `https://hnrss.org/frontpage` (AI 关键词过滤)

**未验证** (下次跑可试): `https://huggingface.co/blog/feed.xml` 6/26 fail, 但路径正确, 可能 24h 临时挂.

## Google AI Blog (6/26 撞墙)

**根因**: `https://blog.google/technology/ai/google-ai/` 返回 404 (路径已迁移). `https://blog.google/innovation-and-ai/technology/research/` 是新路径但列表页用 JS 渲染, HTML 0 article 块.

**已验证 fallback**: `https://blog.google/innovation-and-ai/models-and-research/google-deepmind/` 拿 394KB HTML, 但 list 是 JS 渲染, 只能拿到 1 个 article 直接链接.

**已用替代**: DeepMind 内容用 TC + MIT TR 补位 (上面).

## HuggingFace Blog (6/26 fail)

`https://huggingface.co/blog` + `https://huggingface.co/blog/feed.xml` 都在主对话侧 fail (curl exit 35 SSL).

**subagent 侧可能 OK** (api.github.com 跟 hf-mirror 跨网络段, 不撞 SSL 35), 但 subagent 派单已被 SKILL.md 永久禁 (6/21 papers + 6/24 oss 撞 600s timeout 教训).

**替代**: 改用 hf-mirror API 拿 papers list (6/26 实测 OK): `https://hf-mirror.com/api/papers?date=2026-06-26` (142KB JSON, 50 候选). 主对话侧不读 blog, 只读 papers JSON.

## Meta AI Blog (6/26 部分可用)

`https://about.fb.com/category/ai/` 拿 722KB HTML 但 6 月 5 月文章为主, 6/26 当天无新文.

**替代**: AI 政策类新闻用 TC 补位.

## 失败模式快速索引 (按优先级降级)

| 源 | 6/26 状态 | 第 1 选 | 第 2 选 (HTML 列表页) | 第 3 选 (替代 vendor) |
|---|---|---|---|---|
| OpenAI /news/rss.xml | OK 619KB | RSS | /news HTML | - |
| Anthropic /news/rss.xml | 404 | /news HTML (400KB) | - | TC + MIT TR |
| DeepMind /blog/rss.xml | SSL 35 | /blog HTML (失败) | - | TC + MIT TR + HN |
| Google blog.google/... | 404 + JS 渲染 | innovation-and-ai/... | - | TC + MIT TR |
| HF blog | SSL 35 | hf-mirror api/papers | - | TC |
| Meta about.fb.com/... | 6 月空 | news/{year}/{month} | - | TC |
| TC / MIT TR / HN | OK | RSS | - | - |

## 跑前 5 秒自检

- [ ] `curl -I https://www.anthropic.com/news/rss.xml | head -1` (期望 200, 不是 404)
- [ ] `curl -I https://deepmind.google/blog/rss.xml | head -1` (期望 200, 不是 SSL fail)
- [ ] `curl -I https://blog.google/ | head -1` (期望 200)
- [ ] 任何 404 / SSL fail → 立刻降级到本表「第 2 选 / 第 3 选」, 不重试同 URL

## 沉淀理由

6/26 v3 第 28 期 主对话侧 curl 撞 4 源 (Anthropic RSS 404 + DeepMind SSL + Google 404 + HF SSL), 全部按本表降级到 5/6 6 news 跨 4 源分散 (OAI + Anthropic + TC x2 + MIT TR), 跑通 0 阻塞. **下次跑 v3 撞同样坑时, 不用现场重新摸索 regex 模板, 直接按本表 5 分钟降级跑通**.
