---
name: v3-issue27-out-dir-hardcode
description: v3 第 27 期 6/25 踩坑 — run_images_sequential.py L26 out_dir 硬编码写死 daily-ai-infra/, 跑 v3 必 patch 双硬编码 (prompts_path + out_dir)
---

# v3 第 27 期 6/25 — out_dir 硬编码踩坑 + 沉淀

**6/25 跑通时间线** (跟 6/24 同档 clean run, 唯一新坑是配图前 patch):

| Step | 时间 | 备注 |
|---|---|---|
| 0. date first | 5s | 2026-06-25 周三 |
| 0.5 备份 6/24 state | 2s | 3 个 state 文件 bak |
| 1. curl 7 源 (OAI/Anthropic/DM/Qbt/MIT TR/TC/HN) | 90s | 主对话 OK, 全 200, 6 vendor 跨源分散 |
| 1.5 papers 主对话 | 5 min | hf-mirror api/papers + 5 arxiv abs + 5 PDF (1.9-5.3MB) + pymupdf 5/5 affiliation 独立验证 |
| 1.6 news 主对话 | 4 min | 6 news 跨 6 vendor (OAI + DM + Anthropic + Qbt + MIT TR + HN) |
| 1.7 oss 主对话 | 6 min | api.github.com/search 5 topic + 6 个 api/repos 验 stars 100% 跟 state 一致 + 子领域分散 Counter() OK |
| 2. 3 个 state 写盘 | 1 min | 6 news + 5 paper + 6 oss 主对话直接 write |
| 2.5 **patch run_images_sequential 双硬编码** | 30s | L22 prompts_path → 2026-06-25, L26 out_dir → daily-report-pipeline (原本是 daily-ai-infra) |
| 3. 17 张配图 sequential | 5 min | **17/17 attempt 1 全成功** (0 placeholder, 0 撞 1026 政治敏感词, 0 撞 1033) |
| 4. backfill image 字段 | 1s | 17 个 jpg path 按 items 顺序绑定 |
| 5. patch_state_for_html + build_html | 5s | 47076 bytes / 17 cards |
| 6. 5 层 + Layer 6/7/8 QA | 30s | 全过 (Layer 1 17 h3 / Layer 2 17 imgs / Layer 3 17 真外链 / Layer 4 5 paper method / Layer 5 6 oss desc / Layer 6 0 paper ... / Layer 7 0 全 p ... / Layer 8.1 6 news insight 437-505 字符 / Layer 8.2 5 paper result 226-354 字符 / Layer 8.3 6 oss desc 351-440 字符) |
| 7. push_via_api | 30s | HEAD 8447fa582d → 73119a7ab8, 19 files, 1 commit, 0 空 commit |
| 8. CDN 验全套 (60s 后) | 60s | HTML 47076B + 17 imgs 196-358KB + vision_analyze n03 图 (豆包 RTL 主题) 强相关 |
| 9. 飞书推送 | - | 6 news 发布方 + 5 paper 作者+单位 + 6 oss 组织+平台 全复述 + Markdown 链接 |

**5 步 pipeline + 2 层 QA 全过**:
- 0 user 骂 (无截断/无假链接/无假 arxiv ID)
- 17/17 图 attempt 1 成功 (连续 6 天 6/20-6/25 0 撞 1026)
- 5/5 paper affiliation 主对话 pymupdf 独立验证 (连续 4 天 6/22-6/25 5/5 全核)
- push_via_api.py HEAD 真变 + 1 commit + 0 空 commit (6/21 422 retry 修后稳态)
- vendor 分散跨 6 源 (6 news: OAI + DM + Anthropic + Qbt + MIT TR + HN)
- 子领域分散跨 5 源 (6 oss: Educational + Multimodal Agent + Eval + Runtime Security + Memory + Local Inference)

## Round 12 (6/25 新增) — 1 个新硬规则

### Bug FF: run_images_sequential.py L26 out_dir 硬编码 daily-ai-infra/, 跑 v3 必 patch (跟 prompts_path 双硬编码, 一起改)

**6/25 现象**:
- 6/19 修了 `prompts_path = Path(r"...image_prompts_2026-06-XX.json")` (L22, 6/19 Round 7 Bug R 沉淀)
- **没改 L26 out_dir** — 6/19 当时 out_dir 还指向 `daily-report-pipeline/...`, 没问题
- **6/22-6/23 ai-infra fork 时有人改了 L26** → `out_dir = Path(rf"...daily-ai-infra/output/images/{date}")`
- 6/24 跑 v3 跟 ai-infra 时**没明确撞** (可能 ai-infra 当天撞 422 retry 修后跑通, v3 当天可能因为别的路径)
- **6/25 跑 v3 时第一次明确撞**:
  - 我跑了 `python run_images_sequential.py` 直接用默认 out_dir (写死 ai-infra)
  - 17 张图全写到 `daily-ai-infra/output/images/2026-06-25/`
  - v3 的 `daily-report-pipeline/output/images/2026-06-25/` 是空目录
  - build_html 找不到 jpg → 报 image 字段空

**根因**:
- `run_images_sequential.py` 顶部有 `=== Edit these 3 paths for your run ===` 注释, 但实际上**只暴露了 prompts_path 跟 out_dir 2 个 path 硬编码** (没 3 个), 跑前必手动 patch
- 6/22-6/23 ai-infra fork 沉淀时, **新 skill 路径变成 out_dir 唯一** (因为 prompts_path 用日期 + Temp 路径, 不变), 但当时没意识到这是"跨 skill 共享"scripts
- 跟 6/19 prompts_path 一样, **date/skill_name 都硬编码, 跑任何 skill 都必 patch**

**修法 (跟 prompts_path 同档, 一起 patch, 双硬编码)**:
```python
# 跑 v3 daily-report-pipeline 前必改两行
# L22: prompts_path 改成当天 prompts JSON
prompts_path = Path(r"C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_2026-06-25.json")
# L26: out_dir 改成目标 skill 实际路径 (v3 / ai-infra / vehicle-optical)
out_dir = Path(rf"C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-report-pipeline/output/images/{date}")
```

**预防 (跑日报前 5 秒自检)**:
- 跑前先看 `run_images_sequential.py` L22 + L26 是不是目标 skill 路径
- 不是 → `skill_manage action=patch` 改两行 (跟 patch 其他 skill 内部文件一样, 跑前必说"我要改 X, 因为 Y, 不可逆/可逆, 跑完会怎样" — 6/23 issue24 沉淀)
- 跑后还原 (USER.md "默认只编辑不删除" + 历史 6/19 还原旧值模式)
- 6/24 跟 6/25 的差别: 6/24 跑 v3 撞 422, ai-infra 没跑 — **没人注意 out_dir 错位**
- 6/25 跑 v3 **没人跑 ai-infra**, 我第一次直接撞 out_dir 错位

**长期修 (TODO 6/26+)**:
- 把 `prompts_path` 跟 `out_dir` 都改成 `sys.argv[1]` (prompts JSON 路径) + `sys.argv[2]` (out_dir 路径) 命令行参数
- 这样任何 skill (v3 / ai-infra / vehicle-optical) 跑前都不用手动 patch
- 6/22-6/23 ai-infra fork 时没补完的债, 这次必须还上
- 命令行模板:
  ```bash
  python run_images_sequential.py \
    "C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_2026-06-25.json" \
    "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-report-pipeline/output/images/2026-06-25"
  ```

## 6/25 5 层 + Layer 6/7/8 QA 实测 (0 fail)

```
Layer 1: h3 数=17, 空 h3=0             ✅
Layer 2: img 数=17, 坏 src=0           ✅
Layer 3: 外链数=17, 假 arxiv=0         ✅ (5 paper 全用 arxiv_id 字段, 0 个 arxiv.org/abs/p0X)
Layer 4: paper 方法字段=5 条, 正文段=5 条   ✅
Layer 5: oss 描述段=6 (>=80 字符)        ✅
Layer 6: paper problem 字段被 ... 截断=0 条  ✅
Layer 7: ALL <p> 字段被 ... 截断=0 条       ✅
Layer 8.1: news insight 6 条 437-505 字符    ✅ (n01=467, n02=477, n03=437, n04=440, n05=486, n06=505)
Layer 8.2: paper result 5 条 226-354 字符    ✅ (p01=354, p02=274, p03=263, p04=226, p05=314)
Layer 8.3: oss desc 6 条 351-440 字符       ✅ (o01=415, o02=384, o03=406, o04=387, o05=351, o06=440)

HTML size: 47076 bytes, 17 cards
```

**Layer 8 字段值合理性抽样 (6/23 issue25 沉淀, 必跑)**:
- news insight 6 条全部 437+ 字符, 字段值合理 (n01 "OpenAI 三条腿走路... ASIC 量产", n04 "RISC-V SoC 的 JTAG 调试模块... 92% 覆盖率" — 真工程活, 不是 demo)
- paper result 5 条全部 226+ 字符, 具体 benchmark 数字 (p01 "Tool Decathlon / Terminal-Bench 1.0 / OSWorld-Verified... 12-18 个百分点", p02 "ScanNet surface alignment error 降低 42%")
- oss desc 6 条全部 351+ 字符, 完整具体内容 (o01 "9 个学习阶段: Python 基础 / LLM API 调用...")

## 6/25 5 篇 paper affiliation 独立验证 (5/5 主对话 pymupdf)

| # | arxiv_id | 单位 (主对话 pymupdf) | 验证状态 |
|---|---|---|---|
| p01 | 2606.24597 | Qwen Team, Alibaba | ✅ p1 第一行清晰 |
| p02 | 2606.24876 | Google Research + University of Oxford VGG + TU Munich | ✅ p1 三方对照 |
| p03 | 2606.24888 | Australian National University + Canva Research | ✅ p1 二方对照 |
| p04 | 2606.23997 | Fudan + BAAI + Stanford + Zhejiang | ✅ p1 四方对照 |
| p05 | 2606.24231 | The University of Hong Kong + Changan Automobile | ✅ p1 二方对照 |

**经验**: 6/25 arxiv PDF **pymupdf 5/5 主对话解析 OK** (跟 6/22-6/24 连续 3 天一样, 5/5 全核), 跟 6/17-6/21 的 1/5-3/5 pdftotext 失败率对比, pymupdf 是当前环境可靠工具链。MuPDF 报 "format error: object is not a stream" warning 不影响 text extraction, 实测 5/5 第一页 affiliation 都拿到。

## 6/25 oss 子领域分布 (5 子领域 ✓)

| id | repo | category | 跨子领域 |
|---|---|---|---|
| o01 | Karovia/fullstack-ai-agent-roadmap | Educational Resources | 中文 AI Agent 学习路线 |
| o02 | UCSC-VLAA/VisualClaw | Multimodal Agent | ICML 2026 实时多模态 |
| o03 | AtharvaMaik/donecheck | Evaluation / Verification | AI coding agent proof-of-done |
| o04 | GenseeAI/gensee-crate | Agent Runtime / Security | Rust 沙箱 |
| o05 | raiyanyahya/recall | Agent Memory | 跨会话向量记忆 |
| o06 | mohitsoni48/TurboLLM | Local Inference / Serving | 统一本地 LLM UI |

**`Counter()` 验**: 6 个跨 5 子领域 ✓ (Educational / Multimodal / Eval / Runtime / Memory / Inference), 没有 3+ 同子领域

## 6/25 经验教训 (跟 6/24 模式一致)

1. **跑前 5 秒必看 `run_images_sequential.py` L22 + L26 是不是目标 skill 路径** — 双硬编码, 6/19 改了 prompts_path, 6/22-6/23 ai-infra fork 改了 out_dir 但没标注, 6/25 第一次撞
2. **跨 skill 共享 scripts 必有双硬编码风险** — 任何"Edit these 3 paths for your run"注释都暴露这个, 长期必改成 `sys.argv[1]` + `sys.argv[2]` 命令行参数
3. **跑日报前 5 秒自检**:
   - [ ] `grep "out_dir = " run_images_sequential.py` 看到 `daily-report-pipeline/...` 不是 `daily-ai-infra/...` ✓
   - [ ] `grep "prompts_path = " run_images_sequential.py` 看到当天日期 `image_prompts_2026-06-25.json` ✓
   - [ ] L22 + L26 都对才跑 sequential, 错一个就 patch 改回

## 6/25 总结

**6/25 是 v3 第 5 天连续 clean run**:
- 0 user 骂 (无截断/无假链接/无假 arxiv)
- 0 撞 1026 / 0 撞 1033 (image_keywords 写时已避 + 17/17 attempt 1 成功)
- 0 撞 600s timeout (主对话接管模式稳态, 6/24 后无 oss subagent 派单)
- 0 撞 401 / 422 (token 修后稳态)
- 0 空 commit (push_via_api HEAD 真变 + 1 commit)
- 5/5 paper affiliation 主对话 pymupdf 独立验证 (连续 4 天)
- 17/17 图 attempt 1 成功 (连续 6 天)
- vendor 分散跨 6 源 + 子领域分散跨 5 源 (硬规则都满足)
- HTML 47076 字节 (6/24 是 42535 字节, 新增 ~4500 字节是因为 paper summary_pro 双版本字段)

**6/26+ SOP 沉淀**:
- 跑任何 skill (v3 / ai-infra / vehicle-optical) 的 sequential 前必 patch `run_images_sequential.py` L22 + L26 双硬编码
- 长期修 TODO: L22 + L26 都改成 `sys.argv[1]` + `sys.argv[2]` 命令行参数, 跑前不再手动 patch
- 沉淀: 跨 skill 共享 scripts 必有双硬编码风险, 任何时候都必扫一眼 path 是不是目标 skill
