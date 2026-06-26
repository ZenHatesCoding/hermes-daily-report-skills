# Subagent 派单纪律（v3 历次跑通沉淀）

按主题分组，每条都是「坑 → 修法 → 验证」三段式。**v3 AI 日报 5/30-6/19 共 19 期 跑通沉淀 + 车载光通信 6/9-6/10 共 2 期 跑通沉淀**。

---

## 1. **三约束**（v3 派单硬规则，6/12 沉淀）

派 subagent 前**必查**：

1. **`tasks ≤ max_concurrent_children`**（默认 3）
   - 4+ 个并行 task **必合并**: 拆 news+vendor+media 容易超限, **vendor+media 合 1 个 task = 总 3 个**（news-LLM / papers / oss）
   - 超额会报 `Too many tasks` 中断整批

2. **>5 分钟任务**必走 `background=true + notify_on_complete=true`
   - news / papers / oss 每个限时 200-300s, 5 分钟内必完成
   - **不要同步等**: subagent 撞 max_iterations 或 SPA 卡住, 同步等 600s 烧光时间

3. **工具集最小化**
   - 配图 / 数据准备只给 `terminal + file`, **不要给 web/browser**
   - 给 web 容易撞 SPA 卡死, 改 subagent 主线为纯抓 + 解析

---

## 2. **read-before-write 原则**（6/12 沉淀，5x 复现）

**任何 `write_file` 之前必先 `read_file`**, 哪怕这个文件"是 subagent 自己刚写的"。

- subagent 边界不继承, **sibling subagent 修改了文件, 父对话 read 之前看不见**
- 警告 `"sibling subagent modified files the parent never read"` 会触发, **write_file 直接覆盖**
- 修法: read → 校验 → 改 → write

---

## 3. **image_keywords 必须是 str 不是 list**（6/8 修过兼容，6/16 复现提示）

历史上有过 subagent 写 `image_keywords: [...]` (list) 跟 `image_keywords: "a, b, c"` (str) 两种格式。`build_prompts.py` 现在兼容两种 (`_kw_to_str` 函数), 但**subagent prompt 应该显式说**用 str + 用 `,` 分隔, 避免下游歧义。

**严格规则**: `image_keywords` 字段:
- ✅ `"OpenAI deployment simulation, model behavior prediction, ..."` (str, comma-separated)
- ❌ `["OpenAI deployment simulation", "model behavior prediction", ...]` (list, build_prompts.py 兼容但浪费 token)

**6/19 新增**: image_keywords 必须显式写 `no human face, no portrait, no person` — 即使没要求 portrait, MiniMax image-01 也可能自作主张画人脸 (o01 vercel/eve 实测)。**黑名单必加**, 不要等出图再 vision QA 才发现。

---

## 4. **vendor+media 合并 1 个 subagent**（6/12 沉淀）

5 vendor (OpenAI RSS / Anthropic HTML / DeepMind HTML / DeepSeek release + 1-2 SPA) + 2 media (MIT TR / HN) 合 1 个 news-LLM subagent, **不拆**:

- 拆开 = 2 个 task 占满 3 个并发, 加上 papers / oss = 5 个 = 超额
- 合并后 = news-LLM / papers / oss = 3 个 = 满并发但合规
- 限 200s, 1 个 subagent 处理 27 条候选 + 6 pass + 6 discard 完全够

**6/19 修正**: 实际跑通时 news 是主对话侧抓 + 主对话选 6 news (subagent 只跑 paper + oss), news 没派 subagent (避开 max_iterations: 50 复现)。SOP 是 paper + oss 2 subagent 并行, news 走主对话。

---

## 5. **subagent 不填 image 字段**（6/17 新增）

**问题**: subagent 写 state 时**只填 `image_keywords` 不填 `image`** (image 是配图跑完后才有的 jpg path)。

**新流程**:
1. **subagent 任务里**显式说 "`image` 字段留空, 不要预填占位字符串"
2. **主对话跑完 gen_images.py 后**, **backfill** state: 按 `items` 数组顺序绑定 `f'{prefix}_{i:02d}.jpg'`
3. 绑定按 `items` 数组**顺序** (不是 id 也不是 title) —— gen_images.py 输出按 prompt 顺序写

详见 `references/2026-06-17-v3-issue17-bugfixes.md` §"News state image 必填 backfill"。

---

## 6. **不要 cp 完整版脚本做"复制"**（6/17 新增, PPT 工作流教训）

**问题**: 跟 A-PHY PPT 一起, 我用 `cp /c/c/Users/.../build_v2.py /c/c/c/.../build_v2.py` 想"复制完整版"到实际位置, **结果把 1KB header 覆盖了 72KB 完整版**, 丢失整个 build script。

**修法**:
- **永远不要用 `cp` 在 hermes 沙箱里"复制代码文件"** —— `read_file` + `write_file` 才是安全路径
- 即使看似"两个不同目录" (`/c/c/...` 跟 `/c/c/c/...` 三层 c 嵌套), **read+write 才能保证内容完整**
- 教训: hermes 沙箱对路径前缀有特殊归一化, **POSIX 路径 `/c/...` 会再加一层 c, Windows 路径 `C:\...` 会去掉 c 前缀**, 不要凭直觉 cp

---

## 7. **避免 subagent 边界文件冲突**（6/12 沉淀）

3 subagent 并行时, **绝对不能让 2 个 subagent 写同一个文件**:

- ❌ news + papers + oss 都写 `state/items_v2.json` (拼一起) — 后写的覆盖前写的
- ✅ 3 个 subagent 各写 `news_items_v2.json` / `paper_summaries_v2.json` / `oss_summaries_v2.json` (分开, 互不干扰)

**派生**: 不要让 subagent 写脚本 (gen_images.py / build_html.py), subagent 只写 state, 脚本由主对话跑。

---

## 8. **decision-making 在 prompt 里做完**（6/03 沉淀，用户骂出来）

**派单时遇到字段命名 / 默认值 / 细节选择题, 直接选最合理选项写进 prompt, 不要回头问用户**。

- ❌ "你想让 summary_zh 用什么格式? 150-250 字还是 100-300 字?"
- ✅ "summary_zh 必须 150-250 字, 用中文, 写 1) 这是什么 2) 为什么今天重要 3) 跟行业趋势的关联"

**只有需要用户商业判断 / 破坏性操作授权时才问** (push 到 main 分支 / 删除文件 / 改 cron 频率)。

---

## 9. **SPA 信源 减半 / 拆单**（6/12 沉淀）

SOP 提到 DeepSeek GitHub release + 1-2 SPA。SPA (browser_navigate) 容易撞 UTF-8 decode 错误 (Google Patents) 或超时 (The Verge 6/17)。

- **不要让 1 个 subagent 同时抓 4-5 个 SPA** —— 单 SPA 卡 60s × 5 = 5 分钟烧光 subagent
- **拆 2 个 subagent**: 一个抓 RSS, 一个抓 SPA
- 或: **先 main thread 裸 curl 拿 HTML 试, 失败再 browser_navigate**

**6/19 实测**: 主对话侧裸 curl 直接抓 OpenAI RSS + Anthropic HTML + DeepMind HTML + Qbitai HTML + MIT TR RSS 都 200 OK, **不需要 browser_navigate**, 完全不需要 SPA 路径。

---

## 10. **Anthropic HTML 解析 pattern**（6/17 沉淀）

Anthropic `/news` 页 HTML 包含 11+ news links, 但 article 块结构跟 OpenAI / DeepMind 不同:

- OpenAI: 标准 RSS 2.0, `<item>` 节点
- DeepMind: `<a href=/blog/{slug}/>` (HTML5 允许无引号, **6/19 修正**) + `<time datetime="...">`
- Anthropic: `<a href="/news/{slug}">` 链接 + 紧接着的 `<div class="...meta">` (含 date) + `<h4 class="headline-6...">` (含 title) 三段

**Anthropic 解析 regex**:
```python
pattern = re.compile(
    r'<a[^>]+href=\"(/news/([a-z0-9-]+))\"[^>]*>.*?<time[^>]*>([A-Z][a-z]+ \d{1,2}, \d{4})</time>.*?<h\d[^>]*>(.*?)</h\d>',
    re.DOTALL
)
```

**注意**: 简单 `<a><h2>...</h2></a>` 抓不全, 因为主头条 (如 Fable 5/Mythos 出口管制) 在 `FeaturedGrid` 类, 不在 `PublicationList`, 两种 class 都要匹配。

---

## 11. **DeepMind blog HTML 解析 pattern**（6/19 新增, 修正 6/17 错版）

**真实 URL**: `https://deepmind.google/blog/` (canonical tag 验证)

**卡片结构**:
```html
<a href=/blog/securing-the-future-of-ai-agents/ tabindex=-1></a>
<div class=card__content>
  <h3 class="heading-6 card__title">Securing the future of AI agents</h3>
  <div class=meta>
    <span class=text-caption><time datetime="June 2026">June 2026</time></span>
  </div>
</div>
```

**解析 regex** (兼容无引号 href):
```python
cards = re.findall(
    r'href=("?)(/blog/[a-z0-9-]+/)\1[^>]*tabindex=-1></a>'
    r'.*?<h3[^>]*>(.*?)</h3>'
    r'.*?<time datetime="([^"]+)"',
    html, re.S
)
```

**6/17 错版** (`references/抓取器清单.md` 写 `/discover/blog/`) → **6/19 修正为 `/blog/`**。

---

## 12. **MIT TR 主页是导航页, 必须走 RSS**（6/19 新增）

**6/19 实测**: `curl https://www.technologyreview.com/topic/artificial-intelligence/` 拿到的是导航链接 (READ ABOUT OUR HISTORY / International Editions 等), **0 篇文章**。

**修法**: 走 RSS `https://www.technologyreview.com/feed/` (160KB RSS 2.0 feed, 含 10 条最近文章 + AI/非 AI 混合)。**主页跟 RSS URL 不同**, 别混用。

---

## 13. **DeepSeek 近期 release 拿不到, 跳过**（6/19 新增）

**6/19 实测**:
- `https://github.com/deepseek-ai/DeepSeek-V3/releases` 主对话侧 443 被挡
- 兜底 `api.github.com/repos/deepseek-ai/DeepSeek-V3/releases` 只能拿到 `v1.0.0 | 2025-06-27`, **10 个月前**
- 其他 repo (DeepSeek-R1 / Coder / Janus) 同样 0 近期 release
- api.github.com/repos/.../commits 最近也是 2025-08-27

**结论**: DeepSeek 10 个月没动过 releases, 本期降级 0 news, **用其他 vendor (OpenAI/Anthropic/DeepMind/Qbitai/MIT TR) 补 6 news**。

---

## 14. **subagent pymupdf 报告 ≠ 主对话核实**（6/19 新增, 重要）

**问题**: 6/18 v2 + 6/19 都遇到 arxiv PDF 解析:
- **主对话侧 pdftotext 失败** (`Syntax Error: Couldn't read xref table` 或 PDF 损坏)
- **subagent 用 pymupdf 能解析** PDF 第一页 affiliation block
- subagent 报告 "CUHK + Shanghai Jiao Tong + Qwen + NTU" 等 affiliation
- 主对话没独立验证过

**硬规则**:
- **subagent pymupdf 报告标 "subagent 报告未独立验证", 不直接当核实**
- **飞书推送里写**: "PDF 主对话解析失败, 单位待核; subagent pymupdf 报告: X (未独立验证)"
- **绝不** 在飞书里只写 subagent 报告的 affiliation, 让用户以为主对话核实过 — 这等于欺骗
- 详见 `references/arxiv-affiliation-extraction.md` 第 3 节 "拉取失败的 fallback 措辞"

**6/19 实测**: 5 篇 paper 4 篇 pdftotext 失败, subagent 报 "CUHK / Yale / NUS / MIT+Stanford+IBM" — 主对话**全部标"待核"**, 飞书推送里如实写"PDF 主对话解析失败, subagent 报告 X 未独立验证"。

---

## 15. **vendor 分散硬规则**（6/19 新增）

**6/18 v2 问题**: 6 news 全选 OpenAI(3) + Anthropic(3), 0 DeepMind + 0 中文媒体 + 0 英文媒体 — 太集中。

**6/19 修复**: 6 news 选 3 OpenAI + 1 Anthropic + 1 DeepMind + 1 量子位 + 0 MIT TR, vendor 分散 + 主题分散 (enterprise / health / geo / agent safety / China infra / military)。

**硬规则**:
- 6 news 中**至少 1 条 DeepMind / HuggingFace / Mistral 等非 OpenAI/Anthropic vendor**
- 6 news 中**至少 1 条中文媒体** (量子位 / 机器之心 / 36氪)
- 6 news 中**至少 1 条英文媒体** (MIT TR / Wired / Verge)
- **不能 6 条全 OpenAI/Anthropic** (用户 6/18 没明说, 但 vendor 集中会让日报变成 "OpenAI+Anthropic PR 转录")

---

## 总结检查表（v3 派单前 30 秒必过）

- [ ] `tasks ≤ 3`? 4+ 合 vendor+media
- [ ] 限时 200-300s, `background=true` if >5min
- [ ] 工具集最小: `terminal + file`, 不给 web/browser (除非 SPA)
- [ ] 3 个 subagent 各写不同文件, 不冲突
- [ ] `read_file` 在 `write_file` 之前
- [ ] prompt 决策做完, 不让 subagent 问
- [ ] subagent prompt 显式说 `image` 留空, `image_keywords` 是 str
- [ ] subagent prompt 显式加 `no human face, no portrait, no person` 进 image_keywords (6/19 新增)
- [ ] 跑前: `grep -r "ai-tech-daily-v3" scripts/ templates/` → 0 匹配
- [ ] 跑前: state JSON 顶层是 `{date, items}` 还是 list? → 跑 `_load()` 兼容
- [ ] 6 news vendor 分散: 至少 1 DeepMind + 1 中文媒体 + 1 英文媒体 (6/19 新增)
- [ ] DeepMind URL 走 `/blog/` 不是 `/discover/blog/` (6/19 修正)
- [ ] MIT TR 走 `/feed/` RSS 不是主页 (6/19 修正)
- [ ] DeepSeek 本期 release 跳过, 用其他 vendor 补 (6/19 实测)
- [ ] arxiv PDF 主对话解析失败时, subagent pymupdf 报告**不直接当核实** (6/19 新增)