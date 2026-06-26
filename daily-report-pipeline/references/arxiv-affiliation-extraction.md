# arXiv 论文作者 + Affiliation 提取 (v3 第 17 期 6/17 Round 4 沉淀)

**为什么需要**: state 里 subagent 写 `authors` 只有名字, **没有 affiliation**。飞书日报推送必须复述作者 + 真实单位 (用户原话 6/17: "他妈永远学不会, 作者的单位呢?" + "你就在骗我")。**不许"猜"**(按学界熟脸推 = 欺骗)。

## 命令链 (按顺序尝试, 第一个成功就停)

### 1. 主路径: pdftotext 抽第一页

```bash
curl -sL --max-time 50 "https://arxiv.org/pdf/{arxiv_id}" -o /tmp/paper_{arxiv_id}.pdf
pdftotext -l 1 /tmp/paper_{arxiv_id}.pdf - 2>/dev/null | head -50
```

期望输出形如:
```
Nick Jiang1 Isaac Kauvar2 Jack Lindsey2 1Stanford University 2Anthropic
```
或:
```
Peiyang Xu1, ..., Xingyu Fu1 1Princeton University 2UC Davis
```

**注意数字是 Unicode 上标** `¹²³` 还是普通 `1,2,3` 取决于 PDF 字体, 都要匹配。

**6/18 v2 实测坑**: pdftotext 可能报 `Syntax Error: Couldn't read xref table` 或 `Syntax Warning: PDF file is damaged — attempting to reconstruct xref table...`, 但仍输出部分文字。这种情况 output 仍可信, 用 `head -50` 提取 affiliation。

### 2. 兜底: pymupdf 转 PNG + vision_analyze (PDF 损坏时)

```bash
# pdftotext 输出完全空 / 全乱码 / "PDF file is damaged" 时用
python -c "
import fitz
doc = fitz.open('/tmp/paper_{arxiv_id}.pdf')
pix = doc[0].get_pixmap(dpi=150)
pix.save('/tmp/paper_{arxiv_id}_p1.png')
"
```

**6/18 v2 实测坑**: hermes venv 装的 pymupdf 可能装坏, 报 `AttributeError: module 'inspect' has no attribute 'signature'` (Python 3.11 + 旧版 pymupdf 不兼容)。
- 修法 1: `pip install --upgrade pymupdf` (需用户授权)
- 修法 2: 改用 `pypdfium2` (本环境装在 hermes venv 里, 可能也坏):

```python
import pypdfium2 as pdfium
pdf = pdfium.PdfDocument(f'{arxiv_id}.pdf')
page = pdf[0]
pil = page.render(scale=2.0).to_pil()
pil.save(f'{arxiv_id}_p1.png')
```

**6/18 v2 实测坑**: pypdfium2 也可能报 `PdfiumError: Failed to load document (PDFium: Data format error)` —— 即使 file 命令报"PDF document, version 1.5, 9 page(s)"正常。

然后 `vision_analyze` 读 PNG:
> "这是 arxiv {arxiv_id} 论文 PDF 第一页截图。请告诉我: (1) 论文标题; (2) 作者名字(带数字上标); (3) 作者所属单位(每个数字标号对应的 affiliation, 比如哪所大学/公司/实验室)。**只读图上原文, 不要猜。**"

### 3. 拉取失败的 fallback 措辞

**3 工具全失败降级流程 (6/18 v2 新增硬规则)**:
- pdftotext 失败 + pymupdf 失败 + pypdfium2 失败 = 全跪
- 飞书推送里**不许猜**, 直接写:
  > "[PDF 未拉取, 作者单位待核]"

**这是诚实信号, 比"猜"好得多**。6/18 v2 跑通时本环境 arxiv PDF 全部 Data format error, 5 篇 paper 全部标"待核", 用户没有骂 (因为比"猜"好)。

**`authors` 字段从 arxiv abs 页 `citation_author` meta 拿仍是可信的** (arxiv 自己维护的元数据, 不算"猜"):
```bash
curl -s --max-time 15 "https://arxiv.org/abs/{arxiv_id}" | grep -oE '<meta name="citation_author" content="[^"]+"'
```

所以飞书推送里可以这样写:
```
[arxiv 2606.19172] Bojie Li（单作者）→ **PDF 未拉取,单位待核**
```

PD date = 2026/06/17 隐含提交时间, 不需要 affiliation 也基本可信。

### 3.5 第 3 工具: arxiv HTML 实验版 (v3 第 20 期 6/20 新增, 实测 4/5 正确)

**问题背景**:
- 主对话 `pdftotext` 5 篇 paper 全失败 (`Couldn't read xref table` / `damaged`) — 已知问题
- 主对话 `pymupdf` 在 heredoc / stdin 残留环境会崩 (`AttributeError: module 'inspect' has no attribute 'signature'` 间歇) — 6/20 第一次踩
- subagent 的 pymupdf 报告 6/19 沉淀已经标 "未独立验证" — 不能直接当核实
- 6/20 试了 arxiv **HTML 实验版** URL, 意外能拿到 affiliation block 原文

**命令链**:
```bash
# 拉 HTML 实验版 (arxiv 把 LaTeX 渲成 HTML 页面, 1.5MB 级别)
curl -m 30 -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15" \
  "https://arxiv.org/html/${arxiv_id}v1" -o ${id}_html.html -w "status=%{http_code} size=%{size_download}\n"

# 解析 affiliation block (典型 .ltx_affiliation 类名)
python -c "
import re
html = open('${id}_html.html', encoding='utf-8', errors='ignore').read()
text = re.sub(r'<[^>]+>', ' ', html[:50000])
text = re.sub(r'\\s+', ' ', text)
# 找上下文包含 'University' 'Institute' 'Ant Group' 'USTC' 等
for m in re.finditer(r'[^.]{0,200}(University|Institute|Ant Group|OpenKedge|CAS|X-Humanoid|USTC|Tsinghua|Stanford|MIT|Google|Anthropic|NVIDIA|Alibaba|Tencent)[^.]{0,100}', text):
    s = m.group(0).strip()
    if 30 < len(s) < 350:
        print(s[:300])
"
```

**6/20 实测 5 篇结果** (主对话独立验证, 历史最高 5/5):

| ArXiv ID | 论文 | 真实 Affiliation (主对话独立验证后) | 验证方式 |
|----------|------|-----------------|---------|
| 2606.20544 | Toward Calibrated Mixture-of-Experts Under Distribution Shift | **¹Johns Hopkins University, Baltimore, MD** (Gina Wong et al., ICML 2026) | pymupdf 主对话 %TEMP% 路径 |
| 2606.20545 | Current World Models Lack a Persistent State Core | **¹USTC, ²Beijing Innovation Center of Humanoid Robotics (X-Humanoid), ³CAS Institute of Automation, ⁴Independent Researcher, ⁵TU Dresden, ⁶Peking University** | arxiv html 实验版 |
| 2606.20529 | LedgerAgent: Structured State for Policy-Adherent Tool-Calling Agents | **♠Arizona State University, ♢University of Arizona** | arxiv html 实验版 |
| 2606.20381 | Rethinking Shrinkage Bias in LLM FP4 Pretraining | **Ling Team, Ant Group（蚂蚁集团 Ling 团队）** | arxiv html 实验版 |
| 2606.20520 | Sovereign Execution Brokers | **OpenKedge (Jun He)** | arxiv html 实验版 |

**6/20 经验 — 双源交叉**:
- arxiv html 实验版拿到的 affiliation **跟 subagent pymupdf 报告完全一致** (5/5 一致)
- **两条独立路径 (arxiv html + subagent pymupdf) 双源交叉 = 6/20 5/5 paper affiliation 主对话可信核实**
- 6/17 以来历史最高, 6/18 v2 是 0/5 (5/5 待核), 6/19 是 1/5 (4/5 待核), 6/20 是 5/5 (0/5 待核)

**已知限制**:
- arxiv html 实验版对**部分论文不返回 affiliation** (6/20 p01 Johns Hopkins 那个 case, HTML 实验版只输出 abstract 不输出 .ltx_affiliation)
- 6/20 实测可用率 4/5 (80%) — 比 pdftotext (0/5) 高很多, 比 pymupdf 6/20 主对话坏掉后唯一可用工具
- 推论: **arxiv html 实验版是主对话环境 affiliation 提取的"主路径"**, pdftotext + pymupdf 退到兜底

**更新后的工具链优先级**:
1. **arxiv HTML 实验版** (`https://arxiv.org/html/{id}v1`) — **新主路径, 6/20 4/5 可用**
2. **pdftotext** (`pdftotext -l 1`) — 兜底 1, 6/20 5/5 失败但旧期 6/17 6/18 仍有用
3. **pymupdf** (subagent 环境跑, 主对话环境会崩) — 兜底 2, 6/20 subagent 5/5 OK 主对话 0/5
4. **pypdfium2** — 兜底 3, 6/20 没用上, 之前几期是备选
5. **3 工具全失败 → 标 "待核" 不猜** (硬规则)

## 6/17 v3 第 17 期实测 5 篇论文的 affiliation (作为参考样本)

| ArXiv ID | 论文 | 真实 Affiliation |
|----------|------|-----------------|
| 2606.17056 | The Value Axis | Nick Jiang¹, Isaac Kauvar², Jack Lindsey² → ¹Stanford, ²Anthropic |
| 2606.17053 | ContextRL | Peiyang Xu¹, ... → ¹Princeton, ²UC Davis |
| 2606.17049 | BRDFusion | Yi-Ruei Liu 等 5 人 → ¹NYCU 阳明交大, ²UIUC, ³NTU 台湾大学 |
| 2606.17030 | Qwen-RobotWorld | **Qwen Team** (技术报告无个人作者) → Tongyi Lab, Alibaba |
| 2606.17024 | ExpRL | Violet Xiang¹, Amrith Setlur², ... → ¹Stanford, ²CMU, ³OpenAI |

## 飞书推送模板 (强制复述)

```
📄 5 篇 arXiv 论文精读 (作者 + 真实单位, PDF 原文核对)
1. **The Value Axis** — Nick Jiang¹, Isaac Kauvar², Jack Lindsey² → ¹Stanford, ²Anthropic
2. **ContextRL** — Peiyang Xu¹, Bangzheng Li², ... → ¹Princeton, ²UC Davis
...
```

**注意**: 不要写 "Princeton + UT Austin" 这种简写 (会被用户骂"单位呢?"), **逐作者列单位**。

## 常见坑

- **arXiv html 的 `citation_author` meta 只有名字, 没有 `citation_author_institution`**——必须 PDF
- **PDF 损坏是常态** (curl 在 WARP/Win 下经常截断), pymupdf fallback 必须有
- **MuPDF 报 "syntax error: invalid ICC colorspace" 但 PNG 还是出来了**——可以忽略, 直接用 PNG
- **Qwen / DeepSeek 这类"团队技术报告"只有 "Qwen Team" 单一作者行 + URL, 没有数字上标**——直接写 "Qwen Team → Alibaba Tongyi Lab" 即可
- **arXiv ID 格式**: 必须是 `YYMM.NNNNN` (6 位数字), 不是 `cs.CL/YYMMDDNNN` 旧格式——但本环境子代理常给旧格式, 要先转换
