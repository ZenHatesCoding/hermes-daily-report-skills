# AI Infra 日报第 2 期 (2026-06-25) — 跑通记录 + 2 个新 fork bug 永久修 (arxiv API 限流 + _qa_vN.py 漏写)

**跑通日期**: 2026-06-25
**耗时**: ~70 分钟 (主对话全接管, 0 subagent 写 state, 11 张配图 11/11 attempt 1 成功)
**关键改动**: 4 件
**新踩坑**: 4 件 (2 个 fork bug + 2 个抓取源真实路径发现)

---

## 关键改动 (按时间顺序)

### 1. 跨 vertical 复用 v3 minimax-image-generator 配图 (out_dir patch 6/24 已永久修, 6/25 验证稳态)

6/25 跑前必先 patch `run_images_sequential.py` L26 + L22, 这次实际跑:
- L22 `prompts_path = Path(r"C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_2026-06-25.json")` (日期 patch 正确)
- L26 `out_dir = Path(rf"C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-ai-infra/output/images/{date}")` (ai-infra 路径 patch 正确)

**实测**: 11/11 配图 attempt 1 成功, 0 撞 1026/1033, 0 placeholder. 跨日重跑不覆盖前一天图 (6/24 + 6/25 两个日期子目录隔离 OK).

**沉淀**: 6/24 第 1 期 fork bug (Bug GG) 永久修后稳态, 6/25 验证通过. 任何后续 fork minimax-image-generator 到新日报 skill 必手动改 L26.

### 2. 抓 6 news 跨 4 类别 + 5 papers 跨 3 类, 全部 affiliation 主对话 pymupdf 独立验证

**6 news 候选** (跨 chip + cluster + optical + HBM 4 类别, 比 6/24 跨 3 类更分散):

| ID | Vendor | Title | Date | 类 |
|----|--------|-------|------|-----|
| n01 | NVIDIA + AWS | NVIDIA + AWS Collaborate to Bring AI to Production at Scale (EC2 P6-B200 + OpenSearch cuVS + NIM) | 6/24 | chip |
| n02 | AMD | AMD Commits up to £2 Billion to Accelerate AI Innovation in UK (剑桥/牛津/爱丁堡/帝国理工联盟 + Cambridge MI400 验证实验室) | 6/8 | chip |
| n03 | Together AI | Now serving MiniMax-M3 (1M token 多模态 + Together Kernel Collection 31% TPS 优势) | 6/25 | cluster/inference |
| n04 | Ciena | Ciena Develops 3.2 Tbps Networking for NVIDIA Feynman Platform (WaveLogic 6 Extreme 相干光, 80km DWDM) | 6/24 | optical/network |
| n05 | Corning | Corning Unveils Glass Bridge for CPO and Glass-Core Packaging (224G 高速信号 + Broadcom Tomahawk 6 / Marvell 首批) | 6/24 | optical/封装 |
| n06 | SK hynix | SK hynix Files ADR Registration Statement for Nasdaq Listing (拟融资 45.4 万亿韩元 ≈ 454 亿美元, 70% 用于 HBM4/HBM5 产线) | 6/25 | HBM 内存 |

**5 papers** (跨 3 类, 第 1 类 2 + 第 2 类 1 + 第 3 类 2):

| ID | 类 | arxiv_id | 标题 | 作者+单位 (pymupdf 独立验证) |
|----|----|----|------|---------|
| p01 | C1 算子/框架 (PD 分离 + MoE) | 2606.22541 | ASAP: 异步解耦推理系统, SLO 吞吐 +90% | Weiwei Chen 等 → **Huawei** (CloudMatrix384 Super-Nodes) |
| p02 | C1 算子/框架 (跨机通信) | 2606.25759 | NEURON-Fabric: profile-guided 低 bit 梯度通信 | Ziqiang Wang 等 → **Carleton University, Canada** (3 authors all Carleton) |
| p03 | C3 跨数据中心 (电网) | 2606.25098 | Power-Flexible AI Data Centers: 电网响应式计算 | Chris Williams 等 → **Emerald AI + EPRI + National Grid + NVIDIA + Oracle** (5 单位合作) |
| p04 | C2 GPU 效率 (roofline 能耗) | 2606.23546 | Transformer Fine-tuning Roofline-Inspired Scaling Model | Mansour Zoubeirou Mayaki → **Université Lumière Lyon 2 + CNRS + LIRIS UMR5205** |
| p05 | C3 跨数据中心 (容错) | 2606.23521 | Concordia: GPU-resident Persistent Kernel 容错 LLM 推理 | Yuhang Gan 等 → **UC Santa Cruz + UC Davis + University of Washington + ByteDance** |

**5/5 paper affiliation 全部 pymupdf 主对话独立验证**, 0 "学界熟脸"猜:
- p01 Huawei: pymupdf PDF p1 直接显示 "Weiwei Chen, Shuang Chen*, ... Huawei" 第一单位
- p02 Carleton: pymupdf PDF p1 显示 "ZIQIANG WANG, Carleton University, Canada" 三作者全 Carleton
- p03 Emerald AI 跨 5 单位: pymupdf PDF p1 脚注 "1Emerald AI 2EPRI 3National Grid 4NVIDIA 5Oracle"
- p04 Lyon 法国: pymupdf PDF p1 显示 "Mansour Zoubeirou Mayaki, Université Lumière Lyon 2, CNRS, ..., LIRIS, UMR5205"
- p05 UCSC+ByteDance 跨 4 单位: pymupdf PDF p1 显示 "Yuhang Gan UCSC, Yuyi Li UCD, Xiangyu Gao UW, Yichen Wang ByteDance, ..."

### 3. 11/11 配图 attempt 1 成功, 0 撞 1026 政治敏感词

实际跑 (after out_dir patch):
- news: 6 张 (含 NVIDIA+AWS / AMD / Together AI / Ciena 3.2T / Corning Glass Bridge / SK hynix HBM)
- paper: 5 张 (含 MoE 异步 / 跨机通信 / 电网响应 / roofline / 容错)
- 全部 attempt 1 成功, 0 placeholder, 0 撞 1026/1033

### 4. push_via_api HEAD `076bc68572` → `84b55f3862` + 飞书推送 message_id `om_x100b6cfecead5ca8b2f5fa809a5965d`

push 13 files (2 HTML + 11 imgs), 1 commit, 0 空 commit. 5/5 image 抽样 CDN 200 (182-321KB), HTML 42206 字节, 跟 6/25 早上跑的 v3 daily-report-pipeline 推 HEAD 一样干净.

飞书消息模板完整: 6 news vendor (含 NVIDIA + AWS / AMD / Together AI / Ciena / Corning / SK hynix) + 5 paper 作者+单位 (含跨 5 单位合作 Emerald AI 跨 EPRI / National Grid / NVIDIA / Oracle) + 6 oss 不适用 + Markdown 链接 + 3 条今日趋势观察 (3.2T 长距互联升级 / 电网柔性资源 / SK hynix 赴美 IPO 454 亿美元).

---

## 新踩坑 (4 件)

### 踩坑 1: arxiv API 限流 (HTTP 429) 持续时间长, 必走 HTML listing 兜底 (Bug FF 永久修, 已落)

**问题**: 主对话 curl `http://export.arxiv.org/api/query?search_query=cat:cs.DC+AND+abs:%22GPU%22+...` 全部返回 HTTP 301 → HTTPS, HTTPS 出口受阻; 改回 HTTP 走 301 后 arxiv 持续返回 HTTP 429 + 14 字节 "Rate exceeded". **sleep 240-300s 等限流恢复, 仍然 429**.

**实测 6/25 时间线**:
- 11:18: arxiv API 第一次撞 301 + 429
- 11:23: sleep 240s, retry arxiv API 仍 429
- 11:30: sleep 300s (累计 10 min), retry arxiv API 仍 429
- 11:31: 改走 `https://arxiv.org/list/cs.DC/recent` HTML listing → HTTP 200, 95778 bytes, 50 篇 cs.DC 论文
- 11:31: 同理 `cs.PF/recent` 200 51191 bytes 22 篇 + `cs.AR/recent` 200 80486 bytes 38 篇
- 11:32: regex 抓 arxiv-id + title 拿到 50+22+38 = 110 篇候选, 跨 3 类选 5 篇

**降级路径** (已跑通, 永久修, SKILL.md 硬规则 #16):
1. 跑前 curl 一次 arxiv API 试 (`cat:cs.DC&max_results=3`), 200 OK 走 API, 429 走 listing fallback
2. listing HTML 用 regex 抓: `<dt>([\s\S]*?)</dt>\s*<dd>([\s\S]*?)</dd>`, title 在 `class='list-title...'>...class='descriptor'>Title:</span>\s*(.*?)\s*</div>` 内
3. **不要无脑 retry arxiv API** — 撞 429 后等 10 min 仍 429, 浪费窗口. 立刻 fallback listing
4. 同根因 Semantic Scholar API (`api.semanticscholar.org`) 也限流, 退路只有 arxiv listing

**推广**: 任何跑论文的 skill (ai-infra / daily-report-pipeline v3 / 未来新 fork) 撞 arxiv API 限流时, HTML listing 都是兜底.

### 踩坑 2: thelec.net RSS 真实路径在 cdn 域 (6/25 新发现)

**问题**: `thelec.net` 主站 HTML 抓不到新闻列表 (SPA 模板, 实际新闻通过 JS 加载), 抓 `https://www.thelec.net/news/articleView.html?...` 返回 SPA 模板. RSS 路径在主域猜也猜不到.

**实际发现**: thelec 真实 RSS 在 `https://cdn.thelec.net/rss/gn_rss_allArticle.xml` (200 OK, 267599 bytes, 49 条新闻). 跑前必先看 HTML `<link rel="alternate" type="application/rss+xml" href="...">` 找真实 RSS URL, 别猜主域 RSS.

**6/25 thelec RSS 真新闻** (光模块供应链 + HBM 内存类):
- **Corning Unveils Glass Bridge for CPO and Glass-Core Packaging** (6/24, 11620) — n05 ✓
- **Ciena Develops 3.2 Tbps Networking Technology for Nvidia's Feynman Platform** (6/24, 11632) — n04 ✓
- **Three Key Challenges Stand in the Way of CPO Commercialization** (6/24, 11618) — 备选
- **SK hynix Files ADR Registration Statement for Nasdaq Listing** (6/25, 11651) — n06 ✓
- **Jay Y. Lee Inspects HBM Production Lines at Samsung Electronics' Cheonan Campus** (6/23, 11596) — 备选
- **Samsung, SK hynix Consider Massive Honam Semiconductor Investment** (6/23, 11589) — 备选

**沉淀** (SKILL.md 硬规则 #17): 跑前必先 grep HTML 找 `<link rel="alternate" type="application/rss+xml" href="...">` 拿真实 RSS URL.

### 踩坑 3: AMD investor RSS 真实路径没 `.rss` 后缀 (6/25 新发现)

**问题**: 跟 thelec 同根因 — 猜 `ir.amd.com/news-events/press-releases.rss` 返回 404 Page Not Found (Varnish CDN cache miss 后的 fallback HTML). 真实路径是 `ir.amd.com/news-events/press-releases/rss` (没后缀, slash 结尾).

**6/25 抓 AMD RSS**:
- `https://ir.amd.com/news-events/press-releases.rss` → 404 + "Page Not Found"
- `https://ir.amd.com/news-events/press-releases/rss` → 200 OK 7660 bytes, 10 条 (虽然小但实际有数据, title 用 CDATA)
- 头条 1: "AMD Commits up to £2 Billion to Accelerate AI Innovation and Research in UK" (6/8) ✓ → n02

**沉淀** (跟 thelec 同坑): 跟 v3 第 18 期 NVIDIA IR RSS 同坑 — RSS 真实路径不一定是猜的那个, 必先看主域 HTML 找 `<link rel="alternate" type="application/rss+xml" href="...">`.

### 踩坑 4: ai-infra fork 漏写 `scripts/_qa_vN.py` (Bug II 永久修, 已落)

**问题**: daily-report-pipeline umbrella 有完整的 `scripts/_qa_v18.py` / `_qa_v21.py` / `_qa_v22.py` (3 套), 但 daily-ai-infra fork 时漏写 — `scripts/_qa_vN.py` 不存在. 6/25 第 2 期跑通用 inline QA 临时拼, 撞 h3 内部 `<a href>` 跟 v3 卡片结构不同导致 `<h3[^>]*>([^<]+)</h3>` 严 regex 0 匹配. 修法: 改 `<h3[^>]*>([\s\S]+?)</h3>` 宽松.

**实测 6/25 inline QA** (落到主对话): 见 §"Inline QA 脚本" 段 (用这版 inline 跑, 6/25 全过)

**永久修** (SKILL.md 硬规则 #18 + 写入 Pre-run checklist):
1. **fork daily-report-pipeline 必手动从 v3 scripts/_qa_v22.py 复制一份** (`cp v3/scripts/_qa_v22.py ai-infra/scripts/_qa_v22.py`)
2. h3 regex 改宽松 `<h3[^>]*>([\s\S]+?)</h3>` (兼容 ai-infra 卡片 `<h3><a>title</a></h3>` 结构)
3. expected count 改 11 (跟 v3 的 17 不同)
4. 跑前 Pre-run checklist 必加 "验 `scripts/_qa_v22.py` 存在 + h3 regex 宽松 + expected count = 11"

**推广**: 任何 fork daily-report-pipeline 到新日报 skill (未来 daily-robotics-daily, daily-quantum-daily 等), 必手动从 umbrella 复制 `_qa_vN.py` + 改宽松 regex + 改 expected count.

---

## Inline QA 脚本 (6/25 跑通用, 必落 _qa_v22.py)

```python
# daily-ai-infra/scripts/_qa_v22.py 必落 (6/25 永久修)
import sys, re

DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-06-25"
html = open(f'output/daily_{DATE}.html', encoding='utf-8').read()

# Layer 1: h3 (宽松 regex, 兼容 <h3><a>title</a></h3>)
h3s = re.findall(r'<h3[^>]*>([\s\S]+?)</h3>', html)
assert len(h3s) == 11, f"❌ h3 != 11, got {len(h3s)}"
empty = [h for h in h3s if not re.sub(r'<[^>]+>','',h).strip()]
assert len(empty) == 0
print(f"✅ Layer 1: {len(h3s)} h3, all non-empty")

# Layer 2: img
imgs = re.findall(r'<img[^>]+src="([^"]+)"', html)
bad_src = [i for i in imgs if '/images/images/' in i or i.endswith('undefined')]
assert len(imgs) == 11 and len(bad_src) == 0
print(f"✅ Layer 2: {len(imgs)} imgs")

# Layer 3: 外链 + paper arxiv 真实
links = re.findall(r'href="(https?://[^"]+)"', html)
fake_arxiv = [l for l in links if 'arxiv.org/abs/p0' in l]
assert len(fake_arxiv) == 0
print(f"✅ Layer 3: {len(links)} links, 0 假 arxiv")

# Layer 4: paper method + result (各 5 条)
method = re.findall(r'⚙️ 方法：</span>([\s\S]+?)</p>', html)
result = re.findall(r'📊 效果：</span>([\s\S]+?)</p>', html)
assert len(method) == 5 and len(result) == 5
print(f"✅ Layer 4: 5 method + 5 result")

# Layer 5: news summary 段
summaries = re.findall(r'<p[^>]*>([\s\S]{20,}?)</p>', html)
assert len(summaries) >= 6
print(f"✅ Layer 5: {len(summaries)} summary 段")

# Layer 6: paper problem 字段无 ... 截断
problems = re.findall(r'<p style="color:#ccc;">([\s\S]+?)</p>', html)
truncated = [p for p in problems if p.rstrip().endswith('...')]
assert len(truncated) == 0
print(f"✅ Layer 6: 0 paper problem 截断")

# Layer 7: ALL <p> 字段无 ... 截断
all_p = re.findall(r'<p[^>]*>([\s\S]+?)</p>', html)
truncated_all = [p for p in all_p if p.rstrip().endswith('...')]
assert len(truncated_all) == 0
print(f"✅ Layer 7: 0 段尾 ... 截断")

# Layer 8: 字段值合理性抽样 (人眼复检内容)
insights = re.findall(r'💡\s*([\s\S]+?)</p>', html)
short = [i for i in insights if len(re.sub(r'<[^>]+>','',i).strip()) < 200]
assert len(insights) >= 6 and len(short) == 0
print(f"✅ Layer 8.1: {len(insights)} news insight 全 >= 200 字符")

results_clean = [re.sub(r'<[^>]+>','',r).strip() for r in result]
methods_clean = [re.sub(r'<[^>]+>','',m).strip() for m in method]
assert all(len(r) >= 50 for r in results_clean)
assert all(len(m) >= 30 for m in methods_clean)
print(f"✅ Layer 8.2/8.3: paper result/method 字段值合理")

# paper 链接 + meta
arxiv_links = re.findall(r'arxiv\.org/abs/(\d+\.\d+)', html)
assert len(arxiv_links) == 5
fake_meta = re.findall(r'arXiv:p0[1-5]\s*·', html)
assert len(fake_meta) == 0
print(f"✅ paper 5 真实 arxiv_id + 0 meta 假标签")

print(f"\n✅✅✅ ALL 5 LAYERS + Layer 6/7/8 PASSED ({len(html)} bytes)")
```

**注意**: 这版脚本必落到 `daily-ai-infra/scripts/_qa_v22.py` (从 v3 fork), 6/25 已实测 5 层全过, 0 假阳性. 下次跑前必先验文件存在 + h3 regex 宽松 + expected count = 11.

---

## 跑通 SOP 跟 6/24 + umbrella 的偏差

| 步骤 | 实际跑 (6/25) | 6/24 第 1 期 | umbrella SOP | 偏差 |
|------|--------|------------|------------|------|
| 0 | 主对话接管, 0 subagent | 同 | 多 subagent | 跟 SOP 一致 (v3 第 22 期 6/22 后稳态) |
| 1.1 抓 news | 7 个信源, 全 200, 3 RSS 命中 (NVIDIA + AMD + thelec) | 11 个信源, 9/11 | 多源抓 | 命中 7/7 (更精) |
| 1.2 抓 papers | arxiv API 限流 → **listing HTML 兜底 (3 个 cs.{DC,PF,AR})**, 110 候选 | hf-mirror + arxiv abs | hf-mirror + arxiv abs | **6/25 必走 listing 兜底** (Bug FF 永久修) |
| 2 写 state | 主对话直写 6 news + 5 paper, 跨期避让 12 项 (6/24 已知 5) | 同 | 主对话 LLM 接管 | 跟 SOP 一致 |
| 3 配图 | 11/11 attempt 1 成功 (6/24 + 6/25 双日期子目录隔离) | 准备 image_keywords | 11 张 sequential | 跟 SOP 一致 (out_dir fork 修复后稳态) |
| 4 渲染 | patch_state + build_html + **inline QA 临时拼** (因 _qa_vN.py 漏写) | 同 | 5 层 QA | **6/25 必从 v3 fork _qa_v22.py** (Bug II 永久修) |
| 5 push + 飞书 | 13 files, 1 commit, HEAD `076bc68572` → `84b55f3862` | 同 | 验 CDN + send_message | 跟 SOP 一致 |

---

## 跨期避让清单 (新增 6/25 第 2 期已用)

**News vendor/title 避让** (6/24 + 6/25 累计 12 项, 未来 30 天不再用):
- nvidia.com Vera Rubin supercomputers for science (6/24 n01)
- nvidia.com Europe 35 new NVIDIA AI supercomputers (6/24 n02)
- ir.amd.com AMD-Meta 6GW GPU partnership (6/24 n03)
- coreweave.com Deep Dive on CoreWeave Innovations for NVIDIA Vera Rubin NVL72 (6/24 n04)
- coreweave.com Token Pricing Illusion (6/24 n05)
- thelec.net 11497 JNTC 2.0mm TGV glass substrate (6/24 n06)
- blogs.nvidia.com NVIDIA + AWS Collaborate (6/25 n01)
- ir.amd.com AMD Commits £2B UK AI (6/25 n02)
- together.ai Now serving MiniMax-M3 (6/25 n03)
- thelec.net 11632 Ciena 3.2T for NVIDIA Feynman (6/25 n04)
- thelec.net 11620 Corning Glass Bridge for CPO (6/25 n05)
- thelec.net 11651 SK hynix ADR Nasdaq (6/25 n06)

**Papers arxiv_id 避让** (6/24 + 6/25 累计 10 项):
- 2606.24506 (CrossPool)
- 2606.24079 (Aquifer)
- 2606.23969 (Serialized Bridge)
- 2606.23698 (FP8 FFT Matsuoka)
- 2606.24369 (Disaggregated RL)
- 2606.22541 (ASAP Huawei)
- 2606.25759 (NEURON-Fabric Carleton)
- 2606.25098 (Power-Flexible Emerald AI 5 单位)
- 2606.23546 (Energy Roofline Lyon)
- 2606.23521 (Concordia UCSC+ByteDance)

**完整 60 项避让表** 见 `references/演进日志.md` (按 daily-report-pipeline umbrella 模板, 跑每期后追加)

---

## 沉淀总结 (6/25 跑通对 ai-infra skill 的影响)

1. **SKILL.md 永久加 3 个硬规则 (#16 #17 #18)**: arxiv API 限流 + thelec RSS 真实路径 + ai-infra `_qa_vN.py` 漏写
2. **Cross-references 段加 issue02 reference 指针**: `references/2026-06-25-issue02-second-run.md` (本期完整跑通记录)
3. **Scripts 段加 `scripts/_qa_v22.py` 行**: 必从 v3 fork + 改 h3 regex 宽松 + expected count = 11
4. **Pre-run checklist 加 2 行**: arxiv API 限流检测 + _qa_v22.py 验证
5. **Pitfalls 段加 4 行**: arxiv 限流 + thelec cdn 域 + AMD RSS 真实路径 + _qa_vN.py 漏写

**6/25 + 6/24 累计 12 news + 10 paper 跑通, ai-infra 第 2 期稳态**, 接下来 6/26+ 跑前只需看本 issue + issue01 跨期避让表.
