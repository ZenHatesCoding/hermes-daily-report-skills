# v3 第 12 期(2026-06-12)新增:subagent 撞墙主对话接力 SOP

**适用场景**:paper/oss subagent 撞 `max_iterations 50` 或 600s timeout, **没产出 state** 但中间产物完整保存在 `C:/Users/ZhenpingXing/AppData/Local/Temp/`。

## 触发条件

- paper subagent exit_reason = `max_iterations` 或 `timeout`
- oss subagent 同上
- `C:\Users\ZhenpingXing\AppData\Local\Temp\abs_*.html` 存在且 ≥5 个(paper) **或** 子 agent 留了 oss 元数据
- 主对话已加载 `references/论文精读字段定义.md` (paper) / 知道 oss schema

**反例**:news subagent 撞墙仍走 §2.5 主对话裸 curl(因为 news 需要主题分散 + vendor 权重判断,subagent 接力反而更慢)。

## 接力 5 步(主对话,~5 分钟)

### 1. 读 subagent 留下的中间产物

```bash
cd /c/Users/ZhenpingXing/AppData/Local/Temp
# 列出中间文件
ls abs_*.html _deep_dive.py _pick_arxiv.py arxiv_all_dedup.json 2>/dev/null
```

### 2. 抽 5 篇 abstract + 作者(已写脚本示例)

```bash
python << 'PY' 2>&1
import re
# 把 subagent 留的 5 篇 ID 替换成实际候选
for aid in ['2606.xxxxx', '2606.xxxxx', '2606.xxxxx', '2606.xxxxx', '2606.xxxxx']:
    html = open(f'abs_{aid}.html', encoding='utf-8').read()
    title = re.search(r'<h1[^>]*class="title[^"]*"[^>]*>(.*?)</h1>', html, re.S)
    if title:
        t = re.sub(r'<[^>]+>', ' ', title.group(1))
        t = re.sub(r'\s+', ' ', t).replace('Title:', '').strip()
        print(f'=== {aid}: {t[:100]}')
    abs = re.search(r'<blockquote[^>]*class="abstract[^"]*"[^>]*>(.*?)</blockquote>', html, re.S)
    if abs:
        a = re.sub(r'<[^>]+>', ' ', abs.group(1))
        a = re.sub(r'\s+', ' ', a).replace('Abstract:', '').strip()
        print(f'  {a[:500]}')
    authors = re.findall(r'<meta name="citation_author" content="([^"]+)"', html)
    if authors: print(f'  AUTHORS: {", ".join(authors[:6])}')
    print()
PY
```

### 3. write_file 直接覆盖 state 文件

**5 篇 / 6 个 schema + image_keywords + 中文 problem/method/tradeoff/result/team**

- 字段定义 + 写法见 `references/论文精读字段定义.md`
- image_keywords 实物隐喻 + 黑名单见 `minimax-image-generator/references/content-keyword-extraction.md`
- tradeoff 是跷跷板镜像(不是训练成本),参考 §论文精读字段定义.md

### 4. 验合法 + 字段齐全 + 黑名单 0 命中

```bash
python << 'PY' 2>&1
import json, re
d = json.load(open(r'C:\Users\ZhenpingXing\AppData\Local\hermes\skills\ai-tech-daily-v3\state\paper_summaries_v2.json'))
bad = re.compile(r'\b(logo|portrait|seal|neon|cyberpunk|chart|diagram|graph|flowchart|equation|formula|terminal|code|cli|matrix|heatmap)\b', re.I)
for p in d:
    kw = p.get('image_keywords','')
    if isinstance(kw, list): kw = ', '.join(kw)
    miss = [k for k in ['problem','method','tradeoff','result','team','image_keywords'] if not p.get(k)]
    if miss: print(f'  {p["id"]} MISSING: {miss}')
    m = bad.search(kw)
    if m: print(f'  {p["id"]} BLACKLIST: {m.group()}')
print(f'  papers: {len(d)} items')
PY
```

### 5. 继续 build_prompts.py → gen_images.py → build_html.py → push

完全沿用主流程,5 篇 / 6 个自动 join。

## 为什么这是新稳态(对比 6/10 升级版)

| 路径 | 适用 | 耗时 | 稳定性 |
|---|---|---|---|
| **重试 subagent** | exit_reason = transient 网络错误 | 8-10 min | **低**(同一处反复卡) |
| **news 改主对话裸 curl** (§2.5) | news 必须主题分散 | 2-3 min | 高(已稳态 6/10-) |
| **paper/oss 改主对话接力** (本文件 §1) | paper/oss schema 简单 + 确定性 | 5 min | **高**(本次 6/12 验证 1/1) |
| **paper/oss 主对话从 0 跑 arXiv** | subagent 中间产物丢失 | 8-10 min | 中 |

**关键差异**:
- news 没法走"接力"因为主题分散是 LLM 主观判断(LLM 重新跑还是可能选同一个方向)
- paper/oss schema 简单(arXiv 公开数据 + 固定字段),接力几乎不丢信息
- oss 走同一路径(本次 6/12 oss 一次过,不需要接力——但如果撞墙,同样用本文件)

## 配合 SOP 章节

- 主流程详见 `references/2026-06-04-rerun-sop.md` §2.5(主对话裸 curl)+ 配图/渲染/上传章节
- 本文件只是新增"subagent 撞墙后的恢复路径",不替代主流程
