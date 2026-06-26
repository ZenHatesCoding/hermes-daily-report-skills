# 6/20 v3 第 20 期完整跑通记录

**本期主题**：5 步 pipeline 全过，12 分钟节奏，vendor 分散 + 作者单位全核（历史最高）

## 节奏

| Step | 时间 | 备注 |
|---|---|---|
| 0 | 5s | `date +%Y-%m-%d` → 2026-06-20 周六 |
| 0.5 | 2s | 备份 6/19 state: `cp state/*_v2.json state/*_0619bak.json` |
| 1 | 45s | 主对话 curl 8 源（OpenAI/Anthropic/Qbt/MIT TR/Verge/TC/HN/Wired + DeepMind RSS 兜底 SSL） |
| 2 | 8 min | 2 subagent 并发：paper (5 篇 arxiv API 选 + arxiv html 实验版核单位) + oss (6 个 api.github.com 验证 + 避让 12 个 6/18+6/19 已用) |
| 2.5 | 1 min | 主对话手选 6 news，vendor 分散（1 OpenAI + 1 Anth + 1 DM + 1 Qbt + 1 TC + 1 MIT TR） |
| 3 | 5.5 min | 17 张配图，sequential runner **Success 17 / Fail 0**，全 attempt 1 |
| 4 | 10s | patch_state_for_html → build_html → 34386 bytes / 17 cards |
| 5 | 1m20s | push_via_api 单批 19 files (commit `1eefb5760e → 526853d3c8`) |
| 6 | 1 min | CDN 验 + 2 张 vision 抽验 |
| 7 | 5s | 飞书推送 message_id `om_x100b6c5603d55b84b3616c846bfcc37` |

**总耗时 12 分钟**，与 6/18 v2 / 6/19 v2 同档。

## 选材亮点

**vendor 分散（6 news 全不同源）**：
- n01 OpenAI Partner Network（6/14，Anthropic/BCG/McKinsey + NVIDIA/AMD 联盟级生态）
- n02 Anthropic Fable 5 + Mythos 5（6/9，模型家族代际切换）
- n03 DeepMind DiffusionGemma（6/10，4x 加速开源扩散 LLM）
- n04 MIT TR BCI 临床试验（6/19，四家 BCI 公司同期 FDA IDE）
- n05 量子位人形机器人通用小脑（6/20，2 万小时人类动作数据零样本）
- n06 TechCrunch OpenAI IPO big guns（6/18，估值 $500B-$700B）

**OSS 跨期避让成功**：6 个全不在 6/18+6/19 已用 12 个清单（subagent 读 `references/演进日志.md` 表），总 stars 3136。

**作者单位历史最高 5/5**：6/17 是 0/5（5/5 待核），6/18 v2 是 0/5，6/19 是 1/5，6/20 是 **5/5**。arxiv html 实验版（`https://arxiv.org/html/{id}v1`）+ pymupdf 双源交叉全过。

## 细节索引（按主题跳到对应 reference）

- **arxiv HTML 实验版做 affiliation 第 3 工具**（命令链 + 5/5 实测样本）→ `references/arxiv-affiliation-extraction.md` §3.5
- **DeepMind 抓取 RSS 优先于 HTML** → `references/verticals/ai-tech.md` Data sources 表 DeepMind 行
- **build_html.py 跑前必先 patch_state_for_html** → `SKILL.md` §"Hard rules → 交付前必做成品层 QA" 第 0 步补一条