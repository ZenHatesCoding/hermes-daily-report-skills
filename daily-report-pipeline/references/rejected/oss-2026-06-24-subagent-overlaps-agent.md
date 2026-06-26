# Rejected: 2026-06-24 oss subagent 选材 — 5/6 都是 agent framework 不够分散

**subagent 写的内容** (被主对话拒绝):
- o01 vercel/eve (TypeScript, 2436 ⭐) — agent framework
- o02 XiaomiMiMo/MiMo-Code (TypeScript, 10502 ⭐) — model + agent co-evolution (近 agent)
- o03 omnigent-ai/omnigent (Python, 4595 ⭐) — agent orchestration meta-harness
- o04 DietrichGebert/ponytail (JavaScript, 52713 ⭐) — agent persona injection
- o05 TestSprite/testsprite-cli (TypeScript, 879 ⭐) — AI 测试 CLI (agent)
- o06 krea-ai/krea-2 (Python, 42 ⭐) — image generation

**问题**:
- 5/6 都是 agent framework / agent tooling, 不符合 SKILL.md 跨 4-5 子领域硬规则
- 子领域分布: agent framework x5 + image gen x1, 太集中
- stars 数字看起来"造" (DietrichGebert/ponytail 52713 stars = 同名用户发布的 sneaker fashion 仓库, 不是 AI agent skill, subagent 报告的描述跟实际不符)

**重写理由**:
- 主对话拿 api.github.com 真实 stars + cross-checked 6 个 README 都是真实 repo, 但分布不分散
- 重选 6 个跨 6 子领域: agent framework (1) + RAG (1) + 评测 (1) + serving (1) + memory (1) + 多模态 (1)

**重写后的 6/24 oss state 见**: oss_summaries_v2.json 6/24 版本

**沉淀硬规则**:
- subagent 跑 oss 仍需主对话事后 verify 子领域分布 — "stars 数字 OK" ≠ "子领域分散 OK"
- 派单 prompt 必明确写 "跨 4+ 子领域, 不允许 3+ 项目同子领域"
- subagent 自己选项目时倾向"agent framework" (因为热门), 主对话需限制
