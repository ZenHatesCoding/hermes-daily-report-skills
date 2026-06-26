# v3 issue26b (2026-06-24) —— 论文 summary 双版本 + 折叠区 (跨 vertical 通用)

**用户原话** (6/24, AI Infra skill 跑完第 1 期后, 推广到 umbrella):
> "论文分析的部分, 还可以讲得再通俗一点。有必要的话, 你可以同时给专业版本和大白话版本。如果只取其一的话, 至少前面的这个问题讲解的部分, 要用大白话"

**适用范围**: 跨 vertical 通用 — AI tech daily / vehicle-optical daily / AI Infra daily / 未来新 vertical 全部适用。

## 关键改动

### 1. state schema 加 `summary_pro` 字段

```json
{
  "id": "p01",
  "title": "CrossPool: ...",
  "summary_zh": "想象一下:你开了个奶茶店, 店里有 100 种奶茶配方 (大模型的「参数」)...",
  "summary_pro": "LLM 服务场景中, 大量稀疏激活的 MoE 模型长期处于 cold 状态...",
  "method": "CrossPool 把 MoE 模型的 FFN weights 和 KV-cache 分离到两个 GPU 显存池...",
  "tradeoff": "...",
  "result": "...",
  "team": "..."
}
```

- `summary_zh` = **大白话版** (业务比喻开场, 术语拆开讲)
- `summary_pro` = **专业版** (arxiv abstract 翻译, 学术语言)
- 跟原 `summary_zh` 字段**同名复用**: 老 `summary_zh` 内容改名为 `summary_pro`, 留作专业版; `summary_zh` 重写为新大白话版

### 2. patch_state 透传 `summary_pro`

`scripts/patch_state_for_html.py` paper 部分 (L96-99 + L122):

```python
problem = p.get("summary_zh", "")        # 大白话版
summary_pro = p.get("summary_pro", "")   # 专业版, 6/24 issue26b 加
# ...
out.append({
    # ...
    "problem": problem,
    "summary_pro": summary_pro,            # 透传到 paper_html_ready
})
```

### 3. build_html 渲染 `<details>` 折叠区

`scripts/build_html.py` 加 `render_summary_pro()` 函数 (L57-77), `render_paper_card()` 在 `<p style="color:#ccc;">{problem}</p>` 后面插:

```html
<details style="margin-top:6px;margin-bottom:10px;font-size:13px;color:#8b949e;">
  <summary style="cursor:pointer;user-select:none;">📖 专业版问题讲解 (展开)</summary>
  <div style="margin-top:8px;padding:10px 12px;background:#0d1117;border-left:3px solid #58a6ff;border-radius:4px;line-height:1.6;">{summary_pro}</div>
</details>
```

### 4. HTML 渲染结构 (跨 vertical 通用)

```
[论文卡片]
├── 标题 (英文原文)
├── 摘要 (大白话 version, problem 字段) ← 始终可见
├── 📖 专业版问题讲解 (展开)            ← details 折叠, 装 summary_pro
├── ⚙️ 方法 (专业, method)
├── ⚖️ 取舍 (专业, tradeoff)
├── 📊 效果 (专业, result)
└── 🏢 团队 (中英文, team)
```

## 硬规则 (跨 vertical 跑每期 paper 必遵守)

1. **`summary_zh` = 大白话版** (用户原话「问题讲解部分用大白话」)
   - 第一句话用业务比喻开场: "想象一下..." / "你公司买了 100 台服务器..." / "你想训练一个会画画的 AI..."
   - GPU / HBM / KV-cache / MoE / 算子 / 集群 / 推理 / 训练 等术语第一次出现时**拆开讲明白**, 不要"裸用"
   - 让"不懂 GPU 也能读懂这段在干啥"
   - 长度 50-150 字 (umbrella 默认) 或 200-400 字 (AI infra fork, 信息密度更高)
   - 不靠堆术语撑字数

2. **`summary_pro` = 专业版** (用户原话「有必要的话同时给专业版」)
   - 原 paper abstract 翻译, 用 arxiv 学术语言
   - 技术细节 / 数字 / 公式 / 系统名称保留
   - HTML 渲染时放在 `<details>` 折叠标签里, 默认折叠
   - 给"爱读专业版的读者"留门, 不取代 problem

3. **`method` / `result` / `tradeoff` / `team`** 默认保留**专业版**
   - 用户没说改这些字段, 不要硬改
   - 跑读 paper 的 LLM 直写, 不"从 method 拆大白话"
   - "5 字段一览" 的写法规则照常生效 (跷跷板 / 不写训练卡数等)

4. **JSON 双引号坑** (6/24 v2 跑通踩坑):
   - 大白话 `summary_zh` 里有英文 `"参数"` 这种引号会破坏 JSON
   - 写 state 时所有英文 `"..."` 换成中文 `「...」` (或全角 `""`)
   - patch_state / build_html 都能正常读中文引号
   - **跑前必跑** `python scripts/fix_json_quotes.py state/paper_summaries_v2.json` 自动化修复

5. **完全向后兼容**: 老 state 没 `summary_pro` 字段 → patch_state 取空字符串 → render_summary_pro 返回空字符串 → HTML 不渲染折叠区, 老 paper 卡片照常显示

## 6/24 ai-infra 第 1 期实测 (issue26b 首次落地)

**5 篇 paper 大白话比喻** (奶茶店/100 台服务器/上锁的服务器/买显卡/训练画画 AI):

- **p01 CrossPool** (MoE Serving) → 奶茶店配方 + 调饮台
- **p02 Aquifer** (CXL+RDMA MicroVM) → 100 台服务器 + 挂着的肉
- **p03 Serialized Bridge** (GPU-CC on Blackwell) → 上锁的服务器 + 机密计算
- **p04 FP8 FFT on B300** (Satoshi Matsuoka) → 买显卡跑科学计算 (富岳之父)
- **p05 Disaggregated RL for Diffusion LLMs** → 训练会画画的 AI

5 层 QA + Layer 8 字段值抽样 + CDN 全套验过. commit `076bc68572` 推到 ZenHatesCoding/ai-infra-reports.

## 6/24 沉淀到 umbrella 推广

6/24 用户在 ai-infra 第 1 期跑通后, 进一步要求"AI 日报 (umbrella) 论文部分也可以这么改" — 把双版本风格从 fork skill 升级到 umbrella class-level 规则:

- `daily-report-pipeline/scripts/build_html.py` 加 `render_summary_pro()`
- `daily-report-pipeline/scripts/patch_state_for_html.py` 透传 `summary_pro`
- `daily-report-pipeline/references/论文精读字段定义.md` 加 `summary_pro` 字段 + 改写 problem 写法段
- `daily-report-pipeline/references/演进日志.md` 顶部加 issue26 段 (含 issue26b 双版本)
- `daily-report-pipeline/SKILL.md` "Content rendering principles" + "Pitfalls" 段加双版本提示

下次跑 v3 AI tech daily / vehicle-optical daily 时, patch_state_for_html 自动识别 summary_pro 字段 (空字符串 fallback), 老 paper 卡片照常显示, 不破坏。

## 跑前 5 秒自检

```bash
# 1. JSON 有效性 (必跑, 大白话双引号坑)
python -c "import json; json.load(open('state/paper_summaries_v2.json'))"

# 2. summary_pro 字段是否透传到 ready
python -c "import json; d=json.load(open('state/paper_html_ready.json')); assert all('summary_pro' in it for it in d), '❌ summary_pro 字段缺失'; print('OK')"

# 3. HTML 5 个 paper 卡片 5 个 details 折叠区
grep -oE '<details' output/daily_<DATE>.html | wc -l   # 期望: 5
```

## 未来要避免

- **跑前没跑 fix_json_quotes.py** → write_file 之后报 JSON SyntaxError, 浪费时间
- **写 summary_zh 时仍用"技术拆解"语气** → LLM 默认写专业版, 跟 issue26b 偏好冲突
- **改 method 字段做大白话版** → 用户没说改 method, paper 解读价值在专业细节, 简化会丢信息
- **不写 summary_pro 字段就 build_html** → 完全向后兼容, 老 paper 卡片照常显示, 但用户看不到"双版本"折叠区

## 相关沉淀

- `daily-report-pipeline/SKILL.md` "Content rendering principles" 第 7 条 (6/24 加)
- `daily-report-pipeline/SKILL.md` "Pitfalls" 段 论文 summary 双版本条目
- `daily-report-pipeline/references/论文精读字段定义.md` "论文 summary 双版本规则 (6/24 issue26 用户原话)" 段 + `problem` 写法段改写
- `daily-report-pipeline/references/演进日志.md` 顶部 issue26 段 (含 4 改动 + 4 踩坑)
- `daily-ai-infra/SKILL.md` 硬规则 #14 (论文 summary 双版本, issue26b)
- `daily-ai-infra/references/字段定义.md` "论文 summary 通俗规则" 段
- `daily-ai-infra/references/演进日志.md` Bug GG (issue26b)
- `daily-report-pipeline/scripts/fix_json_quotes.py` (6/24 加, JSON 双引号坑自动化修复)
