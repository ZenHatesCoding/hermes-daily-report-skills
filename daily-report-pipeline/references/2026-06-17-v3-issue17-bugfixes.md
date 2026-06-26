# 6/17 v3 第 17 期 bugfixes 完整记录

## Round 1 (上午跑日报期间发现) — 已吸收进 SKILL.md

### Bug A: Skill rename 后 scripts 硬编码旧路径
- `STATE_DIR = Path(".../ai-tech-daily-v3/state")` 在 3 个 scripts 里没同步
- fix: 全部改 `daily-report-pipeline/state`
- `build_prompts.py` `load_state` + `build_html.py` `_load()` 加 schema 兼容（`{date, items: [...]}` 字典 vs 直接 list）
- oss 字段从 `name` 改 `repo`

### Bug B: news state 缺 `image` 字段
- subagent 只填 `image_keywords`，不填 `image`（image 是配图跑完才有 jpg path）
- fix: 配图跑完后主对话 backfill state，按 `items` 数组顺序绑 jpg
- 不 backfill 跑 build_html.py = "6 news 缺 image" 报红中断

## Round 2 (用户骂「你他妈自己看过吗」后补做) — 6/17 下午

### Bug C: state schema 跟 build_html.py 字段名不匹配（**根因**）
subagent 写盘的字段名（v3 新 schema）跟 build_html.py 渲染时读的字段名不一致：

| 卡片类型 | subagent 写 | build_html 读 | 后果 |
|----------|-------------|---------------|------|
| News | `url` | `link` | 链接默认 "#" |
| News | `summary_zh` | `summary` | **正文空** |
| News | `source` | `source` | OK（但要中文化） |
| Paper | `summary_zh` | `problem` | **方法/效果/团队全空** |
| Paper | `key_findings` (list) | `method`/`result` (str) | **取舍得，内容失** |
| OSS | `repo` | `name` | **标题空** |
| OSS | `summary_zh` | `desc_zh` | **描述空** |

**验收清单第一层全过、HTML 字节数正常、CDN 200**，**但浏览器里 17 个 h3 全空、6 个 paper 字段空、6 个 OSS 标题空**。原因：build_html.py 的 schema 跟 subagent 写的 schema 是两套，**没有映射层**。

Fix: 写 `scripts/patch_state_for_html.py` 做映射中间层，输出 `*_html_ready.json`，build_html.py 优先读这些。**这是 umbrella skill 改名 + 字段重命名遗留的兼容性债务，v3 第 12-16 期都没发现，因为验收只看 state 层**。

### Bug D: img src 路径重复
- subagent 配图时 image 字段填 `images/news_items_v2_00.jpg`（带 `images/` 前缀）
- build_html 渲染时 `IMG_CDN = f"{HTML_CDN}/images"` 又加一次
- 最终 src = `https://...images/images/news_items_v2_00.jpg` → 404

Fix: build_html.py `card_img()` 加前缀去重——`if not filename.startswith("images/"): filename = f"images/{filename}"`。

### Bug E: HF Spaces OSS 项目没区分 stars/likes 分支
- 6 个 OSS 里 2 个是 HF Spaces，state 写 `stars: 5117`（其实是 likes 数）
- build_html 走 HF 分支读 `o.get("likes", 0)`，patcher 没分平台，HF 项目的 stars 丢到 stars 字段、likes 字段是 0
- 结果 HF 卡片显示 ` · Gradio`（缺 ⭐/❤️ 前缀）

Fix: `patch_state_for_html.py` oss 分支加平台判断——HF 项目 `stars=0, likes=<原 stars>`, GitHub 项目 `stars=<原 stars>, likes=0`。

## Round 3 总结

**v3 第 17 期教训链条**：
1. 上午跑日报发现 3 个脚本路径/schema bug（Round 1），修了
2. 飞书推送完用户骂「你他妈自己看过吗」，打开页面发现 17 卡片全坏（Round 2）
3. 修了 3 个 HTML 渲染 bug + 加了 patcher 桥接层

**最深的教训**：**「state 字段填了」≠「HTML 渲染对」**。验收清单第一层（json 层）只查原料，**不查成品**。v3 12-16 期都漏过这层，6/17 第一次被用户骂出来才补上。

**6/18 起跑日报 SOP 必加**（已写进 `references/验收与边界.md` 第二层 + 第三层）：
- HTML 渲染后必跑 5 个 assert（h3/路径/img/paper fields/oss desc）
- 推 CDN 后必跑 curl Content-Length > 30KB
- 浏览器视觉抽样 broken img = 0

**已写进 SKILL.md Hard rules**，跟 Date-first 齐平显眼位置。下次跑日报前会强制看到这条。

## Round 4 总结（6/17 下午，用户骂「永远学不会」+「链接没刷新」+「你在骗我」后补做）

### Bug F: 飞书日报推送每条不带作者 / 单位
- 用户原话：「他妈永远学不会，作者的单位呢？」
- 飞书消息只发标题 + 一行简介，**没复述 HTML 卡片里的作者/单位字段**
- fix: 飞书推送模板**强制 6 news 写发布方 / 5 paper 写作者+单位 / 6 oss 写组织+平台**

### Bug G: 作者单位靠我「猜」了，没去 arXiv 拉原文
- 用户原话：「作者的单位呢？……你就在骗我」
- state 里 `paper_summaries_v2.json` 只有 `authors`（名字）**没有 affiliation 字段**——subagent 没抓
- 我之前发的「Princeton + UT Austin / NYCU」是我根据**学界熟脸推的**，**没去 arXiv 拉 PDF 第一页 affiliation block 核对**——这是欺骗
- fix: 见下方「作者单位硬规则」

### Bug H: 飞书链接同 URL 飞书缓存预览卡片
- 用户原话：「那你的链接里面也没刷新啊」
- 同一个 `daily_2026-06-17.html` URL 飞书第二次推送时仍显示第一次的预览卡片
- `?v=2` 这种 query string 飞书不一定生效
- fix: 重命名文件 → `daily_2026-06-17-v2.html` / `-v3.html`，发全新 URL（每个新 URL 飞书强制重新抓）

### 6/18 起跑的「作者单位硬规则」

**论文作者 + 单位必须从 arXiv 拿原文，不许猜**：
1. 拉 `https://arxiv.org/pdf/{arxiv_id}` PDF
2. `pdftotext -l 1` 抽第一页（如果损坏用 `pymupdf` 转 PNG + vision_analyze）
3. 找 `¹ / ² / ³` 数字上标对应的 affiliation 行（通常是「1University X, 2Company Y」一行）
4. 飞书推送里**逐条列**：「Nick Jiang¹, Isaac Kauvar² → ¹Stanford, ²Anthropic」
5. **没拉到原文的 paper** 标「PDF 未拉取，作者单位待核」——不要自己猜

**飞书日报推送模板**（强制复述）：
- 6 news：发布方
- 5 paper：**作者 + 真实单位**（从 arXiv PDF 原文核对）
- 6 oss：组织 + 平台

**重发链接换文件名**：
- 同 URL 飞书缓存预览 → 重命名 `daily_2026-06-17-v2.html` 上传，发新 URL
