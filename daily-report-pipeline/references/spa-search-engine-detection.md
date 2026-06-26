# SPA 搜索引擎检测 + Fallback 决策树

**根因**（2026-06-09 vehicle-optical-daily 验证）：现代专利 / 学术 / 新闻搜索引擎**几乎全是 SPA**（Single Page Application），curl 只能拿到空壳 HTML（4KB ~ 50KB），所有真实数据靠 JS 渲染。

**本文件是通用 SPA 检测手册**——任何新搜索源（不只是专利），先过一遍这个清单再决定抓法。

## 已验证是 SPA 的服务（2026-06-09 实测）

| 服务 | curl 拿到的体积 | 是否真有数据 | 备注 |
|---|---|---|---|
| Google Patents | ~4KB | ❌ | Polymer SPA，所有搜索结果靠 JS |
| Lens.org | ~560KB | ❌（拿到 loading 占位符） | Polymer 风格，DOM 是 `result-loading` |
| USPTO PPUBS | 200/200（HTML） | ⚠️ 公开 REST API 但 429 限流 | 走 `https://ppubs.uspto.gov/api/searches/search` 容易触发限流 |
| Anthropic News | ~30KB | ⚠️ 部分 | 早期 SSR，现在偏 SPA，**Safari UA 必填**（v3 6/5 验证）|
| 智谱 / GLM | ~20KB | ❌ | Next.js SPA |
| MiniMax news | ~15KB | ❌ | Next.js SPA |
| 量子位 | ~200KB | ✅ | 静态 SSR，可 curl |
| 机器之心 | 阿里 WAF 拦截 | ❌ | 跨服务网关拦截 |
| TechCrunch | WARP 拦截 | ❌ | 跨服务网关拦截 |
| Reuters | DataDome CAPTCHA | ❌ | 反爬 |
| The Information | 付费墙 | ⚠️ 只拿标题+摘要前 200 字 | 限制 |
| 讯石光通讯网 | ~150KB | ✅ | 静态 SSR，可 curl |

## 5 秒 SPA 检测法（必跑）

```bash
# 步骤 1：Safari UA curl 一次看体积
curl -sL -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15" \
  "<URL>" -o /tmp/test.html
wc -c /tmp/test.html
# 期望 SSR：100KB ~ 1MB；SPA：< 50KB

# 步骤 2：看 HTML 头部
head -c 2000 /tmp/test.html
# SPA 标志：<search-app> / <next-route-announcer> / <div id="app"> / <script src="...polymer...">

# 步骤 3：grep 关键数据关键词
grep -oE '(US[0-9]{8,}[A-Z]?[0-9]?|CN[0-9]{9,}[A-Z]?)' /tmp/test.html | head -5
# SPA：0 个匹配（数据在 JS bundle / 动态加载）
# SSR：≥1 个匹配
```

## 抓法决策树

```
新搜索源 → curl 看体积
   ↓
体积 < 50KB → 大概率 SPA
   ↓
看 HTML 头部找 SPA 标志（<search-app> / <next-route-announcer> / <div id="app">）
   ↓
SPA 确认
   ├─→ 方案 A：subagent 派单时给 `browser` 工具集 + sleep 8-12 秒 + browser_snapshot
   ├─→ 方案 B：找公开 REST API 兜底（GraphQL / OpenAPI / Elasticsearch endpoint）
   │      ├─ 限流严（429）→ 放弃 API 走方案 A
   │      └─ 不限流 → 用 API
   └─→ 方案 C：找镜像（Google Scholar / Semantic Scholar / 第三方聚合）

体积 100KB ~ 1MB + grep 命中 → SSR 站
   ↓
curl + grep + Python regex 解析
```

## 已知 SPA 抓法清单

### Google Patents（**必走 browser**）

```python
# subagent 任务
# 1. browser_navigate("https://patents.google.com/?q=<URL-encoded query>&after=priority:YYYYMMDD&before=priority:YYYYMMDD")
# 2. sleep 8-12 秒（Polymer JS bundle 渲染）
# 3. browser_snapshot（compact 模式）
# 4. 从 DOM textContent 提取 pub_no / title / assignee / inventors / pub_date
# 5. 如果 snapshot 看不到 <article> 或 result 节点 → sleep 5 秒重试 1 次
```

### 智谱 / MiniMax（**必走 browser**）

```python
# subagent 任务
# 1. browser_navigate("https://www.zhipuai.cn/news")
# 2. sleep 5-8 秒
# 3. browser_snapshot
# 4. 从 DOM 解析 <a> 标签拿 title + href
```

### Anthropic News（**Safari UA + browser 二选一**）

```bash
# v3 验证 Safari UA 偶尔能拿到部分数据
curl -sL -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15" \
  "https://www.anthropic.com/news" -o /tmp/anthropic.html
# 拿到 30-50KB 部分 HTML → fallback 到 browser
```

## 抓不到数据时的兜底（专利 subagent 必读）

| 情况 | 兜底策略 |
|---|---|
| Google Patents 全 0 results | 改用 Lens.org（同样 SPA 但 DOM 结构不同）|
| 仍 0 results | 拉窗口扩大到 14 天 |
| 仍 0 results | 换 query（中文 / 英文 / 中英混合）|
| 仍 0 results | **停刊**——本期专利模块跳过，飞书消息说明 |

**绝不**用：
- ❌ 编造数据填字段（用户原话"宁可去查图也不去看自己生图的逻辑对不对"）
- ❌ 用上周数据凑数（违反"数据必须当天新采集"硬约束）
- ❌ 跳过问题不报告（飞书消息必须说清楚"专利 0 条原因"）

## 不踩坑的派单规则（沿用 v3 subagent 三约束）

1. **fetchers subagent 必给对应工具集**：
   - SSR / curl 友好站：给 `terminal + file`（不要给 browser，浪费 token）
   - SPA 站：给 `terminal + file + browser`（browser 必给）
2. **不要让 subagent 自己摸索 URL 模式**——helper / 派单 prompt 必给具体 query 列表 + 日期格式
3. **撞 max_iterations 50 时**——主对话手填 state（v3 6/8 6/9 验证，比派重试快 5 分钟）

## 验证脚本（任何新搜索源首期必跑）

```bash
# 1. SPA 检测
curl -sL -A "<SAFARI UA>" "<URL>" -o /tmp/check.html
SIZE=$(wc -c < /tmp/check.html)
echo "Size: $SIZE bytes"
if [ $SIZE -lt 50000 ]; then
  echo "⚠️  体积 < 50KB → 大概率 SPA，subagent 必给 browser"
fi

# 2. SPA 标志
grep -E '<search-app>|<next-route-announcer>|<div id="app">|<div id="root">|<script src="[^"]*polymer' /tmp/check.html
# 命中 → SPA 确认

# 3. 找公开 API（备选）
# 浏览器 DevTools Network 标签抓 XHR/Fetch 请求 → 找 GraphQL / REST endpoint
```

## 类比规则（任何爬虫任务通用）

| 现象 | 修法 |
|---|---|
| 拿到 4-50KB HTML | SPA → subagent 用 browser |
| 拿到 100KB+ HTML 但 grep 命中 0 | SSR 站但需要更精准 regex / XHR 加载更多数据 |
| 拿到 100KB+ HTML 且 grep 命中多 | 标准 SSR，curl + grep 直接干 |
| 拿到 0 字节 / connection reset | 反爬 / 限流 / WARP 拦截 → 换 UA / 重试 / 换信源 |
| 拿到 redirect 页面 | 需要 follow redirect 或带 cookie |