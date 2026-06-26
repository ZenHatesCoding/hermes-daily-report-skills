---
name: v3-issue23-paper-truncation-fix
description: v3 第 23 期 6/22 paper problem 字段硬截断 bug 修复 (用户骂「背景段截断+省略号, 在表演日报」)
---

# v3 第 23 期 6/22 — paper problem 字段硬截断 bug 修复

**用户原话**: "最近的这些日报，论文分析前面讲背景的那一段都截断了，后面给我一堆省略号，怎么，写日报不用看可读性的吗，你这是在表演日报吗？你觉得读者就看一下有文字就行不会仔细读吗？"

**我承认这是表演，不是日报**。修之前是表演，修完才叫日报。

## 现象 (修前)

5/5 paper 卡片开头段（灰色 `style="color:#ccc;"` 那行）全部以 `...` 结尾。

实测 5 篇 paper `summary_zh` 长度 (state 文件)：

| Paper | summary_zh 长度 | 修后 problem 长度 |
|-------|----------------|------------------|
| p1 FreeStyle (2606.20506) | 333 chars | 333 ✓ |
| p2 FlowBender (2606.20404) | 252 chars | 252 ✓ |
| p3 FAPO (2606.19605) | 237 chars | 237 ✓ |
| p4 HumanScale (2606.20521) | 326 chars | 326 ✓ |
| p5 FID Lottery (2606.20536) | 334 chars | 334 ✓ |

修前全部被腰斩到 **203 chars** (200+`...`)，5/5 中招 100%。

## 根因 (修前诊断后)

`scripts/patch_state_for_html.py:96-97` (修前)：

```python
problem = p.get("summary_zh", "")
# 缩到 200 字内
if len(problem) > 200:
    problem = problem[:200] + "..."   # ← 这行就是元凶
```

5 篇 `summary_zh` 全部 > 200 → 全部被腰斩 → 5/5 中招。

**为什么之前没发现**：
- `_qa_v22.py` 5 层 QA 检查了 h3 非空 / img OK / 外链真 / 方法字段非空 / oss desc 非空
- **5 层 QA 根本没查 "字段是不是被脚本硬截断 + 加 `...`"** — 漏网
- 字段定义 `references/论文精读字段定义.md` 写 `problem 50-100 字`，是误导 — 那只是"目标长度"，**不是脚本硬截 200 字的理由**

## Fix (永久修，6/22 已落)

1. **`scripts/patch_state_for_html.py` L94-97**：
   - 删 `if len(problem) > 200: problem = problem[:200] + "..."` 硬截断逻辑
   - 改 `problem = p.get("summary_zh", "")` 直接走全文
   - HTML 卡片用 `.card p` 样式自然换行，**不需要脚本预截**
   - 旧代码保留为注释 (history 索引)，不删 (USER.md 原则「默认只编辑不删除」)

2. **`scripts/_qa_v22.py` 加 Layer 6**：
   ```python
   truncated_problems = [p for p in problems if p.rstrip().endswith('...')]
   assert len(truncated_problems) == 0, f"❌ Layer 6 FAIL: {len(truncated_problems)} 个 paper problem 字段含 '...' 截断"
   ```
   拦截 paper problem 字段被截断。后续 v23/vN QA 脚本必加。

3. **6/22 重新跑** `patch_state_for_html.py` + `build_html.py` + push CDN，5/5 paper 从 203 chars 恢复到 237-334 chars 全文。

## CDN 验证 (发"完成"消息前)

按 6/22 第 22 期硬规则 ("发完成消息前 3 件必做") 验证：

```
HEAD a1a0b0d853 -> cf03d1a56a (REST API PATCH rc=200)
sleep 35  # CDN 刷新 30s+
curl -sI daily_2026-06-22.html  # 200 OK Content-Length: 25945
curl 抓 paper 段                 # 5/5 ✓ 全文 237-334 chars
curl 抽样 3 张图                  # 200 OK (用户已看过 6/22 那批图, 引用同 URL)
```

5/5 paper 段验过无 `...` 后才发"完成"消息给用户。

## 给 v3 AI 日报所有字段的硬规则 (用户骂后才总结)

- **任何脚本层硬截断 = 截掉用户要看的可读性**，不管截到 200/500/1000 字
- **截断的标志 = 在 HTML 渲染字段加 `...`**，这是 LLM/人都看得出来的"信号不对"
- **修正方向永远是**: 字段走全文 + HTML CSS 控长 (line-clamp / overflow / max-height)，让浏览器决定，**不要脚本预截**
- `references/论文精读字段定义.md` "50-100 字" 是**目标长度**，**不是** LLM/脚本必须截到 100 字 — LLM 可以写 120-150 字，脚本**不能**硬截

## 未来类似「预截+省略号」bug 自检清单 (跑日报前 5 秒)

1. `grep -oE 'style="color:#ccc;">[^<]+\.\.\.' output/daily_<DATE>.html` — 任何字段结尾 `...` = bug
2. `_qa_vN.py` 必加 Layer: `assert no 字段含 '...'`
3. scripts 里搜 `\[:\d+\] ?\+ ?["']\.\.\.["']` 这种"切片+加省略号" pattern = 全是历史遗留

## 用户态度 (我必须记下来)

"你他妈自己看过吗" 系列，用户不是没耐心，是真的在**逐字读**日报，看到 `...` 会立刻发火 —— 不要再说 "这是样式限制"，直接修。
