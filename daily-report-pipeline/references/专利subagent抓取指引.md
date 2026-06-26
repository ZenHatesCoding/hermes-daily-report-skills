# 专利 subagent 抓取指引（Google Patents SPA 抓法）

**根因**（2026-06-09 验证）：Google Patents / Lens.org / USPTO PPUBS 现代专利搜索引擎**全是 SPA**，curl 只能拿到空壳 HTML。

**正确做法**：**subagent 必须用 `browser_navigate` 工具** + 等 SPA 渲染完成 + 解析 DOM。

**禁止**：
- ❌ curl 抓 Google Patents（拿到 4KB 空壳）
- ❌ 用正则 regex 解析搜索结果页 HTML（SPA 模式下结果不在初始 HTML）
- ❌ 试图用 browser_console 调内部 GraphQL（API 限流 + schema 不公开）

## 标准抓取流程（每个 query）

```python
# Step 1: 构造 URL（用本 skill 的 priority 日期筛选）
url = "https://patents.google.com/?q=" + urllib.parse.quote(query) + \
      "&oq=" + urllib.parse.quote(query) + \
      "&after=priority:" + after_date.replace("-", "") + \
      "&before=priority:" + before_date.replace("-", "")

# Step 2: browser_navigate（subagent 必带 browser 工具集）
# Step 3: 等 8-12 秒（SPA 渲染 + Polymer JS bundle 加载）
# Step 4: browser_snapshot 拿 DOM
# Step 5: 从 snapshot 提取每条专利的 pub_no / title / assignee / inventors / pub_date
```

## DOM 解析关键点

Google Patents 搜索结果用 `<article class="result">`（2024+） 或 `<div class="result-item">`（老版） 包每条专利。每条里有：

- **pub_no**：`<span class="pub-no">US12345678B2</span>` 或 textContent 里
- **title**：`<h3 class="result-title"><a>专利标题</a></h3>` 或 `<a class="patent-title">`
- **assignee**：`<dd class="assignee">华为技术</dd>` 或 `[data-label="Assignee"]`
- **inventors**：`<dd class="inventor">张三, 李四</dd>` 或 `[data-label="Inventor"]`
- **pub_date**：`<dd class="pub-date">2026-06-05</dd>` 或 `[data-label="Publication date"]`

**子 agent 派单 prompt 里给规则**：

```
Google Patents SPA 抓取规范：
1. browser_navigate 后必须 sleep 8-12 秒
2. browser_snapshot 拿 DOM（compact 模式即可，ref 只用来看结构）
3. 解析 DOM 时从 textContent 提取，不要靠 HTML attribute（Google Patents 经常改）
4. 如果 snapshot 没看到任何 <article> 或 result 节点，**重试 1 次**（首次常常 SPA 没加载完）
5. 提取不到字段 → 写 "(待补全)"，**不要**编造数据
```

## 推荐 query 列表（首期专利 subagent 用）

```python
queries = [
    # 中文
    "车载光通信",
    "车载以太网光纤",
    "车载PON",
    "车载SerDes",
    "智能驾驶光通信",
    "激光雷达光链路",
    "具身机器人光通信",
    "人形机器人光纤",
    "光纤供电 车载",
    # 英文
    "automotive optical communication",
    "automotive ethernet fiber optic",
    "automotive PON",
    "in-vehicle SerDes optical",
    "vehicle fiber optic",
    "LiDAR optical data link",
    "humanoid robot optical communication",
    "legged robot internal bus optical",
    "Power over Fiber vehicle",
    "802.3cz automotive optical multi-gig",
]
```

**去重**：按 `pub_no` 去重——同一个专利可能命中多个 query。

## 单 query 拿不到结果的兜底

如果所有 query 拿到的结果都 < 5 条（说明本周专利少 / SPA 全失败）：

1. **改用 Lens.org**：browser_navigate `https://www.lens.org/lens/search/scholar/list?q=<query>`，等 10-15 秒，DOM 用 `class="div-table-results-row"` 解析
2. **降级**：用上周窗口拉（before 改 7 天前）
3. **停刊**：本周无新专利时**不凑数**——本期专利模块跳过，飞书消息说明

## 已知边界

| 边界 | 现象 | 处理 |
|---|---|---|
| SPA 加载慢 | browser_snapshot 拿到空结果 | sleep 8-12 秒重试 |
| Google Patents 反爬 | 频繁请求被限流 | subagent 之间 sleep 5 秒 |
| 字段缺失 | 部分老专利没填 assignee | 写 "(待补全)"，不编造 |
| 中英混合 query | 某些 query 拿中文专利，title 编码 | UTF-8 直接写 state |
| URL 太长 | query 含特殊字符 | urllib.parse.quote() |

## 不验证视觉雷同（沿用 v3）

专利模块不需要配图视觉验证——用户原话"配图做完了我看你不要用 vision 验图，浪费"。

## Subagent 派单 prompt 末尾必须包含

```
# 字段填写规则（专利 4 字段——problem/method/tradeoff/application）
1. **problem** 写行业里什么真问题（不写技术细节）—— 50-100 字
2. **method** 写什么技术 + 主要优势（带对比基线）—— 30-80 字
3. **tradeoff** 写技术副作用（温度/良率/线束/兼容性/工艺难度），**绝不写**专利申请费/律师费/翻译费/维持年费—— 30-80 字
4. **application** 写典型应用场景（≥2 个，用"+"分隔）—— 30-60 字
5. **tradeoff 反例**：不要写"专利申请成本高"、"律师费用高"——这些是钱不是技术代价

# image_keywords 写入规则
- 必抽 3-7 个专有名词 / 实体词 / 动作词（SerDes / PON / fiber / LiDAR / PoF / HCF / CPO / VCSEL / DML / EML / FBG）
- 不要写 "xxx logo" / "xxx portrait" / "xxx seal"
- 可以是 string (逗号分隔) 或 list of strings——build_prompts.py 都兼容
- 实物隐喻会自动替换（参考 references/配图实物隐喻表.md）

# 抓取规则
- Google Patents 必须用 browser_navigate + sleep 8-12 秒 + browser_snapshot
- 解析 DOM 时从 textContent 提取，不要靠 HTML attribute
- 提取不到字段 → 写 "(待补全)"，**绝不**编造数据
```