# AI Infra 日报 SOP (5 步 Pipeline)

fork 自 `daily-report-pipeline/SKILL.md` "5-Step Pipeline" 段, AI infra vertical 专用 SOP。

## 流程总览

```
Step 1 数据采集 (date-first + 主对话 bare curl news + 主对话接管 papers)
  ↓
Step 2 LLM 处理 + 写 state (主对话直接写, news+paper 都主对话)
  ↓
Step 3 配图 (build_prompts + run_images_sequential + backfill image)
  ↓
Step 4 渲染 (patch_state_for_html.py → build_html.py → _qa)
  ↓
Step 5 push + 飞书 (push_via_api.py → 验 CDN → send_message)
```

## Step 1: 数据采集

### 1.1 Date-first (硬规则, v3 5+ 次踩坑)

```bash
DATE=$(date +%Y-%m-%d)  # 必跑, session 时间 ≠ 真实日期
```

### 1.2 News 抓取 (6 条)

**主对话直接抓** (跟 v3 第 12 期 + 第 21 期起的 news 模式一致):

```bash
# Tier 1 - 算力芯片厂 (选 2-3 条)
curl -m 30 -A "Safari/605.1.15" "https://nvidianews.nvidia.com/" -o /tmp/nv.html
curl -m 30 -A "Safari/605.1.15" "https://www.broadcom.com/company/newsroom" -o /tmp/avgo.html
curl -m 30 -A "Safari/605.1.15" "https://blogs.nvidia.com/" -o /tmp/nv_blog.html

# Tier 1 - 中国算力芯片 (选 1-2 条)
curl -m 30 -A "Safari/605.1.15" "https://www.huawei.com/cn/news" -o /tmp/hw.html
curl -m 30 -A "Safari/605.1.15" "https://www.cambricon.com/news" -o /tmp/cambricon.html
curl -m 30 -A "Safari/605.1.15" "https://www.metax-tech.com/news" -o /tmp/metax.html

# Tier 1 - 光模块 (选 1 条)
curl -m 30 -A "Safari/605.1.15" "https://www.innolight.com/news" -o /tmp/innolight.html
curl -m 30 -A "Safari/605.1.15" "https://www.eoptolink.com/news" -o /tmp/eoptolink.html
curl -m 30 -A "Safari/605.1.15" "https://www.coherent.com/news" -o /tmp/coherent.html

# Tier 1 - 集群/数据中心 (选 1 条)
curl -m 30 -A "Safari/605.1.15" "https://www.coreweave.com/blog" -o /tmp/cw.html
curl -m 30 -A "Safari/605.1.15" "https://www.together.ai/blog" -o /tmp/together.html

# Tier 2 - 行业媒体 (选 0-1 条作为深度分析补充)
curl -m 30 -A "Safari/605.1.15" "https://semianalysis.com/" -o /tmp/sa.html
curl -m 30 -A "Safari/605.1.15" "https://www.qbitai.com/" -o /tmp/qbitai.html
```

**撞 SSL/timeout 兜底**: 2 次失败换源, 3 次失败降级该 vendor, 用 sibling 源补 6 条。

**News vendor 分散硬规则**: 6 条 news 不要全选 NVIDIA 或全选芯片厂, 至少要有:
- ≥1 算力芯片 (NVIDIA/Broadcom/AMD/华为昇腾/寒武纪/沐曦)
- ≥1 光模块 (中际旭创/新易盛/Coherent/Lumentum)
- ≥1 集群/数据中心 (CoreWeave/Together/Lambda/Oracle)
- 剩余 3 条可灵活, 但要分散

### 1.3 Papers 抓取 (5 条)

**主对话直接做** (跟 v3 第 21 期 6/21+ papers 模式一致, 派 subagent 撞 600s timeout 是常态):

```bash
# Step A: hf-mirror 拿当天候选
curl -m 30 -A "Safari/605.1.15" "https://hf-mirror.com/api/papers?date=${DATE}" -o /tmp/hf_papers.json
# 按 upvotes 排序, 跨 5 个子领域各选 1 篇 (避开前 N 期已用 arxiv_id)

# Step B: 5 篇 arxiv abstract
for arxiv_id in 2606.20544 2606.20545 2606.20529 2606.20381 2606.20520; do
  curl -m 30 -A "Safari/605.1.15" "https://arxiv.org/abs/${arxiv_id}" -o /tmp/abs_${arxiv_id}.html
done

# Step C: 5 篇 arxiv PDF (用于 affiliation 提取)
for arxiv_id in 2606.20544 2606.20545 2606.20529 2606.20381 2606.20520; do
  curl -sL --max-time 50 "https://arxiv.org/pdf/${arxiv_id}" -o /tmp/paper_${arxiv_id}.pdf
done
```

**5 篇子领域分散硬规则** (5 篇 ≥ 3 个类别, 用户原话 2026-06-23 补充):
- ≥1 第 1 类 (算子 / 框架 / 编译) — kernel fusion / FlashAttention / MoE / vLLM / Triton / DeepSpeed / 量化
- ≥1 第 2 类 (GPU 效率优化) — activation checkpointing / pipeline bubble / comm-compute overlap
- ≥1 第 3 类 (跨数据中心 / 系统层) — geo-distributed / elastic training / decoupled storage-compute / **PD 分离** / ZeRO / FSDP / RDMA

完整 3 大类 + 关键词表见 `references/抓取器清单.md` §2.2。

### 1.4 主对话 LLM 写 state (5 paper 主对话接管, 跟 v3 一致)

**直接写 `state/paper_summaries_v2.json` + `state/news_items_v2.json`**, **不派 subagent**:
- news 6 条: 标题/URL/source/date/verdict=pass/summary_zh/insight/vendor/image_keywords
- papers 5 条: arxiv_id/title/authors/affiliations/summary_zh/method/tradeoff/result/image_keywords

**affiliation 提取硬规则** (不"学界熟脸"猜):
```bash
# 工具 1: arxiv html 实验版
curl -m 30 -A "Safari/605.1.15" "https://arxiv.org/html/${id}v1" -o /tmp/${id}_html.html

# 工具 2: pdftotext (备用)
pdftotext -l 1 /tmp/paper_${id}.pdf -

# 工具 3: pymupdf PNG + vision_analyze (PDF 字体损坏时)
python -c "import fitz; doc=fitz.open('/tmp/paper_${id}.pdf'); print(doc[0].get_text()[:2000])"
# 或: pypdfium2 render + vision_analyze
# 3 工具全失败 → 标 "待核", 不"学界熟脸"猜
```

## Step 2: LLM 处理 + 写 state

主对话直接写完 state 两个文件 (跟 v3 第 21 期 6/21 papers 主对话接管模式一致)。

**state 模板**:
```bash
cat > state/news_items_v2.json <<EOF
{
  "date": "${DATE}",
  "items": [
    {"id": "n01", "title": "...", "url": "...", "source": "nvidianews.nvidia.com", "date": "${DATE}", "verdict": "pass", "summary_zh": "...", "insight": "...", "vendor": "NVIDIA", "image_keywords": ["...", "..."]},
    ...6 条...
  ]
}
EOF

cat > state/paper_summaries_v2.json <<EOF
{
  "date": "${DATE}",
  "items": [
    {"id": "p01", "title": "...", "authors": "...", "affiliations": "...", "arxiv_id": "...", "url": "...", "summary_zh": "...", "method": "...", "tradeoff": "...", "result": "...", "image_keywords": ["...", "..."]},
    ...5 条...
  ]
}
EOF
```

**image_keywords 必填** (v3 第 9 期 6/08 修复, list[str] 或 str 都接受) — 从标题+摘要抽专有名词 (产品名/技术名/动作词)。

## Step 3: 配图

### 3.1 跑 build_prompts

```bash
python scripts/build_prompts.py ${DATE}
# 输出: C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_${DATE}.json
```

### 3.2 清空旧图 (6/18 v3 撞坑: 旧 jpg 残留会让 sequential skip 新 prompt)

```bash
rm -f output/images/${DATE}/*.jpg  # 删日期子目录
mkdir -p output/images/${DATE}     # 重建
# _index.json 保留
```

### 3.3 跑 sequential

```bash
# 跑前必 patch run_images_sequential.py 第 22 行的 prompts_path 到当天
# (v3 第 19 期 6/19 bug: 硬编码日期, fork 没修但用 patch)
sed -i "s|image_prompts_[0-9-]\+\\.json|image_prompts_${DATE}.json|" \
  /c/Users/ZhenpingXing/AppData/Local/hermes/skills/minimax-image-generator/scripts/run_images_sequential.py

# 后台跑, 必 tee /tmp/log 不用 | tail (v3 第 19 期 6/19 bug)
python /c/Users/ZhenpingXing/AppData/Local/hermes/skills/minimax-image-generator/scripts/run_images_sequential.py 2>&1 | tee /tmp/seq_$(date +%Y%m%d).log
```

### 3.4 Backfill image 字段 (v3 第 17 期 6/17 bug: build_html 校验 image 非空)

**gen_images 输出按 prompt 顺序写 `news_items_v2_${DATE}_00.jpg`, `paper_summaries_v2_${DATE}_00.jpg` 等**。绑回 state:

```python
import json
from pathlib import Path
STATE = Path("C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-ai-infra/state")
DATE = "${DATE}"

for state_name, prefix, count in [
    ('news_items_v2', 'news_items_v2', 6),
    ('paper_summaries_v2', 'paper_summaries_v2', 5),
]:
    d = json.load(open(STATE / f'{state_name}.json', encoding='utf-8'))
    for i, it in enumerate(d['items']):
        it['image'] = f'{prefix}_{DATE}_{i:02d}.jpg'
    json.dump(d, open(STATE / f'{state_name}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
```

## Step 4: 渲染

### 4.1 patch_state (SOP 第 0.5 步, v3 第 20 期 6/20 bug)

```bash
python scripts/patch_state_for_html.py ${DATE}
# 输出: state/news_html_ready.json + state/paper_html_ready.json (无 oss_ready)
```

### 4.2 build_html

```bash
python scripts/build_html.py ${DATE}
# 输出: output/daily_${DATE}.html + output/daily_$(date +%Y%m%d).html
```

### 4.3 5 层 QA + 字段值抽样 (v3 第 18-24 期积累, 6/23 issue25 永久加 Layer 8)

跑前 5 秒自检 (任何 1 命中 = bug):
```bash
HTML=output/daily_${DATE}.html

# Layer 1: h3 标题非空
grep -oE '<h3>[^<]*</h3>' $HTML | wc -l  # 期望 11 (6 news + 5 paper)

# Layer 2: img src 不重复 (/images/images/ = bug)
grep -oE 'src="[^"]*images/[^"]*"' $HTML | sort -u | head

# Layer 3: paper 链接必查 (避免 arxiv.org/abs/p0X 假链接)
grep -oE 'arxiv\.org/abs/p0[0-9]' $HTML  # 期望 0 匹配

# Layer 4: paper meta 假标签 (arXiv:p01)
grep -oE 'arXiv:p0[1-5] ·' $HTML  # 期望 0 匹配

# Layer 5: 字段结尾无 '...' 截断 (v3 第 23 期 6/22 bug)
grep -oE 'style="color:#ccc;">[^<]+\.\.\.' $HTML  # 期望 0 匹配

# Layer 6: oss 字段无 (AI infra 不渲染 OSS 段)
grep -oE 'class="card">' $HTML | wc -l  # 期望 11
grep -oE '开源热点' $HTML  # 期望 0 匹配 (无 OSS 段)

# Layer 7 (issue25 永久加): 字段值合理性抽样
grep -oE '💡 ([^<]{30,})' $HTML | head -3  # 期望 6 条 insight, 每条 >= 30 字符
grep -oE '📊 效果：</span>([^<]{30,})' $HTML | head -3  # 期望 5 条 result, 每条 >= 30 字符
grep -oE '⚙️ 方法：</span>([^<]{30,})' $HTML | head -3  # 期望 5 条 method, 每条 >= 30 字符
```

**任何 1 个断言 fail = 不准 push**。

## Step 5: push + 飞书

### 5.1 push_via_api (REST API, default since v3 第 14 期)

**前提**: GitHub Pages repo `ZenHatesCoding/ai-infra-reports` 已建 (首次跑前必须建, 见 SKILL.md "前置条件" 段)。

```bash
python "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-ai-infra/templates/push_via_api.py" ${DATE}
# 后台跑: 用 tee /tmp/push_${DATE}.log (跟 sequential 同样规则)
```

### 5.2 验 CDN 全套 (v3 第 22 期 6/22 issue22 永久修, 用户骂「不要敷衍我」)

**发"完成"消息前 3 件必做**:

```bash
# 1. 等 push 进程 exit 0
# 2. 看末尾 log 确认 "✅ Pushed"
# 3. 验 HTML + 1+ 张图 200 OK + Content-Length > 50KB
curl -sI "https://zenhatescoding.github.io/ai-infra-reports/daily_${DATE}.html" | head -1
# 期望: HTTP/1.1 200 OK

# 验图 (用 HTML 真实引用的文件名, 不"猜"短名)
grep -oE 'images/[^"]+\.jpg' $HTML | sort -u | head -3
for f in $(grep -oE 'images/[^"]+\.jpg' $HTML | sort -u); do
  curl -sI "https://zenhatescoding.github.io/ai-infra-reports/$f" | head -1
done
# 期望: 全部 200 OK
```

### 5.3 飞书 send_message (v3 第 17 期 6/17 Round 4: 必带作者/单位)

```python
send_message(target="feishu", message=f"""
🏗️ AI Infra 洞察日报 · {DATE}

[6 news 发布方] (复述 HTML 卡片内容, 不只是 URL)
1. NVIDIA - [标题 + 1 句]
2. 华为 - [标题 + 1 句]
...

[5 paper 作者+单位] (从 arXiv PDF affiliation block 原文拿)
1. {arxiv_id} - {作者} → {单位}
...

[CDN URL]
https://zenhatescoding.github.io/ai-infra-reports/daily_{DATE}.html
""")
```

**禁止**: 只发 URL 不复述卡片内容 (用户骂「永远学不会」+「你就在骗我」)。

## 重跑/重发 SOP

| 用户说 | 动作 |
|--------|------|
| "重跑"/"重做" | 5 步 pipeline 完整跑一次 (不修补) |
| "修一下"/"改 X" | 单步修复 |
| "再发一次" | 只重 push + 飞书, 必换文件名 `-v2`/`-v3` |

**重发换文件名硬规则** (v3 第 17 期 6/17, 飞书同 URL 缓存预览卡):
```bash
# v2 文件
cp output/daily_${DATE}.html output/daily_${DATE}-v2.html
python "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-ai-infra/templates/push_via_api.py" ${DATE}-v2
# URL: https://zenhatescoding.github.io/ai-infra-reports/daily_${DATE}-v2.html
```