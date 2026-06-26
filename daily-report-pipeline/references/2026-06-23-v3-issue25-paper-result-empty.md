---
name: v3-issue25-paper-result-empty
description: v3 第 24 期 6/23 paper result 字段全空 bug (用户骂「论文分析里面的效果全是空的」+「做出来的时候难道不应该看一眼吗」)
---

# v3 第 24 期 6/23 — paper result 字段全空 + 「5 层 QA 全过 ≠ 内容合理」沉淀

**用户原话**: "做出来的时候难道不应该看一眼吗？"

**承认**: 我跑完 `_qa_v22.py` 5 层全过 → push → 飞书说"完成", **全程没 grep 一行 HTML 看渲染**。用户点开链接, **5/5 paper 卡片 `📊 效果:` 后面全空**。

## 现象

- 6/23 issue24 v2 (修了 news insight 字段截断) 推完, 用户打开 HTML 看 paper 卡片, 发现 `📊 效果:` 后是空白
- `_qa_v22.py` 5 层 QA 全过 (Layer 1 h3 非空 / Layer 2 img OK / Layer 3 外链真 / Layer 4 paper method 5 条 / Layer 5 oss desc 6 条)
- **QA 查的是结构 + method 字段非空, 不查 result 字段值**
- 我跑 QA 后看"全过"就 push 了, **没自己 grep 看 `📊 效果:` 实际渲染了什么**

## 根因

`scripts/patch_state_for_html.py` `patch_paper` 函数原本逻辑:

```python
# result = 第 2-3 条 (effect/results) from key_findings
kf = p.get("key_findings", [])
result = ""
if len(kf) >= 2:
    result = " · ".join(kf[1:3])
```

**问题**: 6/22+ subagent / 主对话写 paper state 用 `method / result / tradeoff / team` 字段直写, 不再用 `key_findings` list。**patch script 没更新, 仍走 `key_findings[1:3]` → `kf = []` → `result = ""`**。

5/5 paper `result` 字段全空字符串。build_html 渲染:
```html
<div class="row"><span class="highlight">📊 效果：</span></div>
```

技术上"字段非空" (空字符串也是非 None), 5 层 QA Layer 4 (paper method 字段非空) PASS — **但实际值是空字符串, 跟 method 字段同根因但不同表现**。

## 修复 (永久, 6/23 已落)

```python
# scripts/patch_state_for_html.py patch_paper() 改 result 提取
if p.get("result"):
    result = p["result"]   # 6/22+ 新 schema 直读
else:
    kf = p.get("key_findings", [])
    if len(kf) >= 2:
        result = " · ".join(kf[1:3])  # 6/17-6/21 旧 schema 兼容
    else:
        result = ""
```

跟 6/23 issue24 同根因 (patch_state 字段映射不读 state 实际写的字段), 修法一致。

## 用户骂的核心: 自动化 QA ≠ 人眼抽样

**这是 issue24 的 Round 2 沉淀** —— issue24 修了 insight 字段, 但漏了 result 字段, 因为 `_qa_v22.py` 5 层 QA 只查 "paper method 字段 5 条", 不查 "paper result 字段 5 条"。

**用户原话分类**:
- 6/17 "你他妈自己看过吗" — state 层没自审
- 6/22 "不要敷衍我" — push log ≠ CDN 真实可达
- 6/23 "做出来的时候难道不应该看一眼吗" — HTML 渲染层没自审

**3 次同主题**: 用户要的是**人眼抽样的不可替代性**, 不是自动化 QA 的覆盖率。

## 沉淀硬规则 (新, 6/23 issue25)

1. **5 层 QA Layer 8 (新增, 强制)**: 字段值合理性抽样 (不只是非空, 还要长度 >= 阈值)
2. **推 CDN 前 30 秒必做 grep 5 个核心字段实际渲染** (news insight / paper result / paper method / oss desc / paper problem), 看具体值不是空白或截断
3. **QA 全过 ≠ 内容合理** — 自动化保底 + 人眼抽样, 两者独立, 不能用一个替代另一个
4. **patch_state 任何字段提取 = 读 state 字段优先, fallback 才算** (跟 issue24 paper method/insight 同铁律)

## 5 层 QA Layer 8 模板 (新加)

```python
# _qa_vN.py 加 Layer 8
import re
sample_checks = {
    'news insight': (r'💡 ([^<]+)', 6, 100),
    'paper result': (r'📊 效果：</span>([^<]+)', 5, 50),
    'paper method': (r'⚙️ 方法：</span>([^<]+)', 5, 30),
    'oss desc': (r'class="desc"[^>]*>([^<]+)', 6, 80),
}
for field, (pat, expected_count, min_len) in sample_checks.items():
    matches = re.findall(pat, html)
    short = [m for m in matches if len(m) < min_len]
    assert len(matches) >= expected_count, f"❌ Layer 8 FAIL: {field} 期望 {expected_count} 条实际 {len(matches)}"
    assert len(short) == 0, f"❌ Layer 8 FAIL: {field} 有 {len(short)} 条 < {min_len} 字符 (内容可疑, 回去查 patch_state 字段映射)"
```

## 6/23 实测产出 (Round 2 修后)

- v3 HTML 44150 bytes / 17 cards / 5+1 层 QA 全过 / Layer 8 全过
- 5/5 paper result 全 205-333 字符 (从具体 benchmark 名 + 数字开头: MMSI-Bench / FID-3D / LongBench / RoboSet / Eye-Q)
- 6 news insight 全 369-576 字符 (从完整开头: "OpenAI 从..." / "Codex 从..." / "Anthropic 走的是..." / "Groq 这次..." / "DeepMind 选..." / "Ed Zitron 的...")
- CDN 200 OK / HEAD 真变 (`c235e74073 → 5270788250`)

## 用户态度 (必须记下来)

- 用户**逐字读**日报, 任何字段空白/截断/异常都会立即发火
- "5 层 QA 全过" 是**自动化保底**, **人眼抽样看渲染结果** 是**必要人工环节**, 两者独立
- 跑完 patch + build + QA, 在 push 之前**必**要 grep 看 5 个核心字段渲染结果, 不能跳到"全过就 push"
- 沉淀到 SKILL.md "Hard rules" §"HTML 渲染层必自己抽查渲染结果"段 (跟 6/17 state 层 QA 段并列, 同档重要)