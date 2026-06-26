# 演进日志 — v3 日报

## 6/26 v3 第 28 期 (6/26 clean run + vendor RSS 降级)

**Clean run 状态**: 0 user 骂, 0 撞 600s, 0 撞 401, 0 空 commit, 5/5 paper affiliation 主对话 pymupdf 独立验证, 17/17 图 attempt 1 成功.

**新增 vendor fetcher fallback 沉淀** (`references/vendor-fetcher-fallbacks.md`):
- Anthropic `/news/rss.xml` 6/26 起 404 → 改用 `/news` HTML 列表页 (400KB+), regex 抽 article 卡片
- DeepMind `/blog/rss.xml` + `/blog/` 6/26 主对话侧 SSL 35 fail → 降级 TC + MIT TR + HN
- Google blog 6/26 `/technology/ai/google-ai/` 404 + JS 渲染 → 降级 TC + MIT TR
- HF blog 6/26 SSL 35 → 改用 hf-mirror api/papers JSON (142KB, 50 候选)

**6/26 6 news 跨 4 源分散**: OpenAI x2 + Anthropic + TC x2 + MIT TR (DeepMind 缺位, 5 个 vendor 分散用替代源补).

**affiliation 1 次修正**: p01 2606.24775 实际是 SJTU + Tsinghua + MemTensor (我初写 Tsinghua+MSRA, pymupdf 主对话验证后修正); p05 2606.25763 实际是 Fudan + StepFun (我初写 SJTU+MSRA, pymupdf 验证后修正). **再次验证 SKILL.md「patch_state 读 state 字段不写死 dict」原则** — 我在 paper state 直接写 affiliation 时, 不能凭 abstract 猜单位, 必须 pymupdf 验证后写.

**5/5 paper affiliation 验证 (连续 5 天 6/22-6/26)**:
- p01 2606.24775 → 上海交通大学 + 清华大学 + MemTensor (上海)
- p02 2606.25041 → Wan Team, Alibaba Group (阿里通义实验室)
- p03 2606.25331 → 中国人民大学 + ByteDance Seed
- p04 2606.25621 → NVIDIA + Academia Sinica (台北)
- p05 2606.25763 → 复旦大学 + StepFun (阶跃星辰)

**稳定状态**: 17/17 图 attempt 1 成功连续 6 天 (6/20-6/26 跨日), push_via_api HEAD 真变 0 空 commit 连续 6 天, 5 层 + Layer 6/7/8 QA 全过连续 6 天.

## 历史

参见其他 reference 文件 (2026-06-04-rerun-sop / 2026-06-12-subagent-recovery / 2026-06-17-v3-issue17-bugfixes / 2026-06-18-v3-issue18 / 2026-06-19-v3-issue19 / 2026-06-20-v3-issue20 / 2026-06-21-v3-issue21 / 2026-06-22-v3-issue22 / 2026-06-22-v3-issue23 / 2026-06-23-v3-issue24 / 2026-06-23-v3-issue25 / 2026-06-24-v3-issue26 / 2026-06-24-v3-issue26b / 2026-06-25-v3-issue27).
