# vehicle-optical-daily SOP（首期实跑沉淀）

本文件记录本垂类日报从创建到稳定跑通的完整 SOP。v3 的 SOP 沉淀在 `ai-tech-daily-v3/references/2026-06-04-rerun-sop.md`——本 skill 的 SOP 是 v3 的精简垂类版本（13 张图 vs 17 张图；2 subagent vs 3 subagent；手动触发 vs cron）。

## 1. 跑前必做

```bash
terminal date +%Y-%m-%d  # session 时间戳 ≠ 真实日期（v3 6/8 踩坑）
```

## 2. 仓库首次初始化（首期必做，二期不重复）

**别用 gh CLI**（本环境没装），用 GitHub REST API 直接建（Python subprocess + 读 `~/Desktop/git.txt` token）：

```python
# 一次性脚本：setup_vo_repo.py
import subprocess, os
token = open(os.path.expanduser("~/Desktop/git.txt")).read().strip()
headers = ["-H", f"Authorization: token {token}", "-H", "Accept: application/vnd.github+json"]
subprocess.run(["curl", "-sL", "-X", "POST", *headers,
    "https://api.github.com/user/repos",
    "-d", json.dumps({"name": "vehicle-optical-comm-reports", "private": False, "auto_init": True})])
# 开 Pages
subprocess.run(["curl", "-sL", "-X", "POST", *headers,
    "https://api.github.com/repos/ZenHatesCoding/vehicle-optical-comm-reports/pages",
    "-d", json.dumps({"source": {"branch": "main", "path": "/"}})])
```

**本地 clone**：

```bash
git clone https://github.com/ZenHatesCoding/vehicle-optical-comm-reports.git /tmp/vehicle-optical-comm-reports
cd /tmp/vehicle-optical-comm-reports
git config user.name "HermesAgent"
git config user.email "agent@local"
```

## 3. 5 步 pipeline

### Step 1：数据采集（**主对话裸 curl 优先，subagent 兜底 SPA**）

**首期验证（2026-06-09）的硬结论**：**主对话裸 curl 比 subagent 派单快 10 倍**——news+standards subagent 撞 600s timeout，45 次 API call 用完没产出；主对话 5 分钟裸 curl 5 个 SSR 信源全过。

**Step 1 执行顺序**（**不要一上来就派 subagent**）：

1. **主对话裸 curl 所有 SSR 友好信源**（用 Safari UA）——预期 5-10 分钟跑完 6-10 家
   - IEEE 802.3 ch/cy/cz/dm task force 主页（curl 友好）
   - 雷峰网 / 车东西 / 讯石光通讯网（curl 友好）
   - Marvell Investor News Release（SEC 公开，curl 友好）
   - Coherent / Lumentum / II-VI news（多数 curl 友好）
2. **派 1 个 subagent**（**news+standards 合 1**，**不给 browser**——只补 curl 抓不到的 SPA 站）：
   - 任务只给"剩余 SPA 信源"（智谱 / MiniMax / RoboSense / 华为 / Marvell 公司主页 Cloudflare 拦截等）
   - 限时 200s（**不是 600s**）
   - 工具集只给 `terminal + file`（不要给 browser——SPA 让主对话自己用 browser 抓）
3. **专利单独 1 个 subagent**（必须给 browser）—— 详见 §5.1

| Subagent | 工具集 | 任务 | 写入 |
|---|---|---|---|
| news+standards 补 SPA | terminal + file | SPA 站补充（智谱 / MiniMax / RoboSense / 华为）| `state/news_items_v2.json` + `state/standards_items.json` |
| patents | terminal + file + **browser（必给）** | 3 patents | `state/patent_items.json` |

**派单 prompt 末尾必含**：
- image_keywords 写入规则（沿用 v3 黑名单）
- 专利 4 字段写法（详见 `references/专利字段定义.md`）
- Google Patents SPA 抓法（详见 `references/专利subagent抓取指引.md`）

### Step 2：LLM 处理（2 subagent 并行）

| Subagent | 任务 | 输出 |
|---|---|---|
| news+standards | 写 summary/insight + image_keywords | 改 2 个 state |
| patents | 写 problem/method/tradeoff/application + image_keywords | 改 patent state |

### Step 3：构造配图 prompt

```bash
python scripts/build_prompts.py  # 输出到 Temp/image_prompts_<DATE>.json
```

### Step 4：配图（主对话直跑，不派 subagent）

```bash
python "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/minimax-image-generator/scripts/gen_images.py" \
  --input "C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_<DATE>.json" \
  --output "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/images/"
```

13 张串行 3-4 分钟。

### Step 5：回填 + 渲染 + 上传 + 飞书

```bash
# 1. 回填 image 字段（以 jpg 文件系统为唯一事实源，详见 references/配图与LLM处理.md §回填）
python -c "..."  # 自定义回填脚本

# 2. 渲染
python scripts/build_html.py

# 3. 上传
python "C:/Users/ZhenpingXing/AppData/Local/Temp/push_<DATE>.py"  # v3 同款 pattern（用 Python subprocess + 读 git.txt）

# 4. 飞书
send_message(target="feishu", message=...)
```

## 4. 验收清单（每期必查）

```bash
# 1. 顶部数字 = 实际渲染卡片数
grep -c 'class="card"' "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/daily_<DATE>.html"
# 期望: 13 (6+4+3) 或本期可能 10 (patents 跳过)

# 2. HTML 里 img src 走 GitHub Pages
grep -oE 'img src="[^"]+"' "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/daily_<DATE>.html" | head -1
# 期望: https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/

# 3. CDN HTML 200
curl -s -o /dev/null -w "%{http_code}\n" \
  "https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/daily_<DATE>.html"

# 4. push 真的成功
git -C /tmp/vehicle-optical-comm-reports ls-remote origin main | tail -1

# 5. 3 个 state 文件 pass 条目都有 image（除非 _quota_exhausted 或 _skipped）
```

## 5. 已知坑（首期沉淀）

### 5.1 Google Patents 是 SPA，curl 拿不到数据（**2026-06-09 验证**）

**症状**：用 `curl -A Safari` 抓 `https://patents.google.com/?q=...` 只拿到 4KB 空壳 HTML（Polymer SPA 框架占位符）。**而且** `browser_navigate` 工具在主对话也复现 UTF-8 decode 错误（服务端 byte 0xb2 字符问题）——专利源**当前环境完全不可用**。

**已验证不可用清单**：
- ❌ Google Patents（SPA + byte 0xb2 错误）
- ❌ USPTO PPUBS API（429 限流）
- ❌ Lens.org（SPA 占位模式）
- ❌ WIPO PATENTSCOPE（SSL handshake 失败）
- ❌ Espacenet（Cloudflare 403）

**修法**：本期**直接 `_skipped` 跳过专利模块**（见 §5.5）。**未来方案**（待排查）：找带公开 REST API 的学术专利检索（如 Lens.org 后端 GraphQL）；或退回学术 arXiv 机器人方向；或永久砍掉专利模块。

完整 SPA 检测 + 决策树见 `references/spa-search-engine-detection.md`。

### 5.2 KEYWORD_TO_OBJECT 大小写不匹配（**2026-06-09 验证**）

**症状**：`to_objects("SerDes, CPO, LiDAR")` 返回 `"SerDes, CPO, LiDAR"`（原词未替换），因为字典 key 写的是 `"SerDes"` 但查询时 `p.lower()` 后是 `"serdes"`。

**修法**（build_prompts.py 脚本顶部）：
```python
KEYWORD_TO_OBJECT = {k.lower(): v for k, v in KEYWORD_TO_OBJECT.items()}
```

**类比规则（**任何垂类 build_prompts.py 都要做**）**：任何"关键词→实物隐喻/分类"字典，**key 必须 lower() 化**——查询时 `lower()` 一致才能命中。

### 5.3 专利 4 字段 tradeoff 写法（**首期硬约束**）

**必须写**技术副作用：温度范围 / 良率 / 线束长度 / 兼容性 / 工艺难度 / 维修性 / BOM 成本曲线。
**绝不写**：专利申请费 / 律师费 / 翻译费 / 维持年费（这些是钱不是技术代价）。

完整正反例见 `references/专利字段定义.md`。

### 5.4 13 张图配图量（**v3 17 → 本 skill 13**）

降低配图额度撞 50/天上限风险。撞了 2056 走 placeholder 兜底（v3 已验证机制）。

### 5.5 任意模块跳过的 `_skipped` 模式（**2026-06-09 首期专利跳过沉淀**）

**适用场景**：某模块数据源全失败（如 Google Patents / USPTO / Lens.org 三源都不可用），本期 0 条。

**做法**（**绝不**用空 list —— 会让 build_prompts / build_html 误报"全 state 都没 image_keywords"）：

```python
import json
# state/patent_items.json
json.dump({
    "_skipped": True,
    "_skip_reason": "Google Patents byte 0xb2 UTF-8 decode 错误 + USPTO 429 限流 + Lens.org SPA 占位"
}, open('state/patent_items.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
```

**`build_html.py` / `build_prompts.py` 已内置 `_skipped` 兼容**——加载时检测 `isinstance(items, dict) and items.get("_skipped")` 直接 return 空 list，跳过校验和渲染。

**飞书消息必含**："🔬 0 条专利（本期跳过 — 见说明）"+ 跳过的具体原因。否则用户会以为 skill 漏跑了。

### 5.6 subagent 派单 vs 主对话裸 curl 的速度差异（**2026-06-09 验证**）

**现象**：news+standards subagent 给 full tools（terminal + file + browser）撞 600s timeout，45 次 API call 用完没产出。**改主对话裸 curl 5 家 SSR 信源，5 分钟跑完**。

**根因**：subagent 把时间花在：
- browser_navigate + sleep 8-12 秒 × N 家 SPA（实际数据靠 JS 渲染）
- 失败重试 + 换 query + 跨周窗口拉
- 任务边界模糊导致子 agent 自主扩展到没必要的信源

**修法（已沉淀到 Step 1）**：
- 主对话**先**裸 curl 所有 SSR 友好信源
- 派给 subagent 的任务**只补 SPA 站**，且**不给 browser**（避免 SPA 卡住）
- subagent 限时 200s（不是默认 600s）

## 6. 与 v3 SOP 的差异

| 维度 | v3 | 本 skill |
|---|---|---|
| fetchers subagent | 3（厂商+媒体/论文/开源） | **1**（news+standards 补 SPA） + **主对话裸 curl** |
| LLM subagent | 3（news/paper/oss） | **2**（news+standards/patents） |
| 配图量 | 17 | **13** |
| trigger | cron + 手动 | **手动 only** |
| 论文 tradeoff 写法 | 学术副作用 | 不适用（本 skill 无论文） |
| 专利 tradeoff 写法 | 不适用 | **技术副作用**（工业落地指标） |
| Google Patents 抓法 | 不适用 | **当前不可用**（5 个备选专利源全挂，跳过） |
| Step 1 策略 | 派 3 subagent 跑 | **主对话裸 curl 优先**（首期验证快 10×） |

## 7. 演进日志格式

每期跑通后填 `references/演进日志.md`：

```
## v1 第 N 期（YYYY-MM-DD 周X）
- **跑通耗时**：~XX min
- **关键改动**：...
- **踩坑**：...
```