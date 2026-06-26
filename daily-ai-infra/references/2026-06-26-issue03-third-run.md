# AI Infra 日报第 3 期 (2026-06-26) — 跑通记录 + Bug II.2 永久修 (_qa_v22.py 标题字符串硬编码 v3)

**跑通日期**: 2026-06-26
**耗时**: ~50 分钟 (抓 12 源 + 113 候选论文选 5 + 主对话 pymupdf 5/5 affiliation 真实提取 + 11/11 配图 attempt 1 成功 + 渲染 + 5 层 QA + Layer 6/7/8 全过 + push + CDN 等 3 min + 飞书推送 message_id)
**关键改动**: 5 件
**新踩坑**: 1 件 (Bug II.2 fork 老 _qa_v22.py 字符串硬编码 v3 老标题)

---

## 关键改动 (按时间顺序)

### 1. 6 news 全新组合 (无 6/24 + 6/25 任何重复), 跨 7 vendor 5 类细分

| ID | Vendor | Title | Date | 类 |
|----|--------|-------|------|-----|
| n01 | Broadcom + OpenAI | Broadcom + OpenAI Jalapeño Custom AI Inference Chip (thelec idxno 11692) | 6/26 | chip 推理 ASIC |
| n02 | Qualcomm | Qualcomm Unveils Dragonfly Data Center AI Platform, Wins Meta Deal (thelec idxno 11687) | 6/25 | chip 数据中心 NPU |
| n03 | NVIDIA | TOP500/Green500 ISC 2026: NVIDIA 81% TOP500 + 90% 新上榜系统 | 6/25 | chip HPC |
| n04 | NVIDIA | NVIDIA Launches BioNeMo Agent Toolkit for Life Sciences | 6/26 | chip 框架 |
| n05 | Together AI | Coding Agent Benchmarks: 31% TPS + 2× TTFT 优势 | 6/25 | cluster 推理引擎 |
| n06 | Oracle + AWS | Oracle AI Database@AWS Now Available in Spain Region | 6/22 | cluster 跨云 |

**跨 7 vendor (Broadcom + OpenAI + Qualcomm + NVIDIA×2 + Together AI + Oracle + AWS)** + 跨 **5 类细分 (推理 ASIC + 数据中心 NPU + HPC + 框架 + 推理引擎 + 跨云)**。n01 (Jalapeño 推理 ASIC) + n02 (Qualcomm 拿下 Meta 大单) 是 6/26 当日最大新闻。

### 2. arxiv API 这次 200 OK, 直接走 + 3 个 listing 兜底 113 候选

跑前 curl 一次 `https://export.arxiv.org/api/query?search_query=cat:cs.DC&max_results=3` → 200 OK 7520 字节, 这次不限流. 同时抓 `cs.{DC,PF,AR}/recent` 3 个 listing (110-200KB) 兜底 → 113 候选跨 3 类选 5.

### 3. 5/5 paper affiliation 主对话 pymupdf 独立验证 (0 "学界熟脸"猜)

| ID | 类 | arxiv_id | 标题 | 作者 | 单位 (pymupdf 真实) |
|----|----|----|------|----|----|
| p01 | C3 集群 | 2606.26997 | RolloutPipe: Overlapping Pipelined Rollout and Training in Disaggregated RL | Rongjian Chen, Jianmin Hu, Kejiang Ye, Minxian Xu | **中科院深圳先进技术研究院 (SIAT) + 中国科学院大学 + 南方科技大学** |
| p02 | C1 算子 | 2606.26607 | Moebius: Serving MoE Models with Seamless Runtime Parallelism Switch | Shaoyu Wang, Yizhuo Liang, Jaeyong Song, Chong Li, Seo Jin Park | **USC + Seoul National University + Point72** |
| p03 | C2 GPU 效率 | 2606.27153 | DMuon: Efficient Distributed Muon Training with Near-Adam Overhead | X SQUARE ROBOT TEAM | **X Square Robot (上海智元机器人关联团队)** |
| p04 | C2 roofline | 2606.26383 | SOLAR: AI-Powered Speed-of-Light Performance Analysis | Qijing Huang, Sana Damani 等 13 人 | **NVIDIA (Stanford 背景合作)** |
| p05 | C1 Sparse GEMM | 2606.26701 | SegFold: Accelerating Sparse GEMM with Fine-Grained Dynamic Dataflow | Xinrui Wu, Hanyu Wang, Jason Cong, Tony Nowatzki | **UCLA** |

**5/5 paper 跨期避让 15 个 arxiv_id 后全新 5 篇**, 跨 **2×C1 + 2×C2 + 1×C3** = ≥3 类 ✅

### 4. 11/11 配图 attempt 1 成功, 0 撞 1026/1033

实际跑: 6 news + 5 paper = 11 张 sequential, 全部 attempt 1 成功, 0 placeholder. 跨日重跑不覆盖 (6/24 + 6/25 + 6/26 三个日期子目录隔离 OK).

### 5. push_via_api HEAD `84b55f3862 → e0f5a41b83` + 飞书推送 message_id `om_x100b6cd478aaa0a0b1b04cfc7fe0844`

push 13 files (2 HTML + 11 imgs), 1 commit, 0 空 commit. CDN 等 3 min (issue26 HH) 后 GET 验 HTML 31237 字节 + 5 张图抽样 200 (208-307KB). 飞书消息模板完整: 6 news vendor (含 Broadcom×OpenAI / Qualcomm / NVIDIA×2 / Together AI / Oracle+AWS) + 5 paper 作者+单位 (含 SIAT+UCAS+SUSTech 中国 / USC+SNU+Point72 韩美 / X Square Robot 上海 / NVIDIA+Stanford / UCLA) + 3 大趋势观察 (AI 推理 ASIC + 数据中心 NPU 同时爆发 / ISC 2026 NVIDIA 81% HPC / 算子+集群层创新持续).

---

## 新踩坑 (1 件)

### Bug II.2: _qa_v22.py 字符串硬编码 v3 老标题 (永久修, 已落)

**问题**: `_qa_v22.py` Layer 4/5 用 v3 老标题字符串 (`<h2>📄 论文深度解读</h2>` / `<h2>🔥 行业动态</h2>`), 但 ai-infra fork 实际渲染标题是 (`<h2>📄 arXiv Infra 论文深度解读</h2>` / `<h2>🏢 AI Infra 商业新闻</h2>`), **不匹配导致 Layer 4/5 立刻 fail**. 6/24 + 6/25 都跑通 ≠ 后续跑稳态 (实际 6/26 才暴露问题).

**实测 6/26 时间线**:
- 12:35: 跑完 build_html.py → output/daily_2026-06-26.html 31237 字节
- 12:36: 跑 `_qa_v22.py 2026-06-26` → Layer 1-3 过, Layer 4 `assert papers_section, "❌ paper section 缺失"` 立刻 fail
- 12:37: grep 实际 HTML 标题 → 跟 _qa_v22.py 字符串不匹配, 确认 Bug II.2
- 12:38: patch _qa_v22.py 标题字符串到 ai-infra 实际值 + method/result regex 加 `</div>` fallback + 字段值 strip `<>` 后再判长度
- 12:39: 重跑 _qa_v22.py → Layer 1-8 全过 ✅

**永久修** (SKILL.md 硬规则 #18.2 + Pre-run checklist 加 1 行 + 演进日志 Bug II.2 段):
1. patch 标题字符串到 ai-infra 实际渲染值 (`<h2>📄 arXiv Infra 论文深度解读</h2>` / `<h2>🏢 AI Infra 商业新闻</h2>`)
2. method/result regex 加 `</div>` fallback 兼容 ai-infra 用的 `<div class="row">` 格式 (ai-infra 用 row + span highlight, v3 用 p + span)
3. 字段值 strip `<[^>]+>` 后再判长度, 避免 HTML tag 干扰
4. **跑每期前 5 秒必跑一次 `python scripts/_qa_v22.py ${DATE}`**, Layer 1-8 全过才准 push
5. 任何 fork v3 umbrella 的新 vertical 必**手动对照实际 HTML 渲染标题**改字符串, 不要想当然 patch

**推广**: 这是 ai-infra fork 第二次踩 _qa_vN.py 的坑 (Bug II 是漏写, Bug II.2 是字符串硬编码), 后续 fork 任何 vertical 必手动从 v3 复制 + **手动对照实际 HTML 渲染标题** 改字符串. 跨 vertical 适用.

---

## 跑通 SOP 跟 6/24 + 6/25 的偏差

| 步骤 | 6/26 实际跑 | 6/25 第 2 期 | 6/24 第 1 期 | umbrella SOP | 偏差 |
|------|---------|------------|------------|------------|------|
| 0 | 主对话接管 | 同 | 同 | 多 subagent | 跟 SOP 一致 (v3 第 22 期 6/22 后稳态) |
| 1.1 抓 news | 12 个信源, 全 200, 3 RSS 命中 (NVIDIA + thelec + AMD), 7 个 SPA/模板空 (broadcom/coherent/lumentum/intc/lambda/crusoe/lambdalabs) | 7 信源, 全 200 | 11 信源, 命中 9/11 | 多源抓 | 命中 5/12 (3 RSS + 2 抓 content), 比 6/24 更精 |
| 1.2 抓 papers | arxiv API **200 OK** → 直接走 + 3 listing (cs.{DC,PF,AR}) 兜底 113 候选 | arxiv API 限流 → listing HTML 兜底 110 候选 | hf-mirror + arxiv abs | hf-mirror + arxiv abs | 6/26 API 通了, 不需 listing 兜底 |
| 2 写 state | 主对话直写 6 news + 5 paper, 跨期避让 18 news + 15 paper (6/24+6/25 累计) | 同 | 同 | 主对话 LLM 接管 | 跟 SOP 一致 |
| 3 配图 | 11/11 attempt 1 成功 (6/24+6/25+6/26 三日期子目录隔离) | 同 | 同 | 11 张 sequential | 跟 SOP 一致 (out_dir fork 修复后稳态) |
| 4 渲染 | patch_state + build_html + **`_qa_v22.py` 标题字符串永久修 (Bug II.2)** + 5 层 + Layer 6/7/8 全过 | inline QA 临时拼 | patch_state + build_html + Layer 1-8 | 5 层 QA | **6/26 永久修 Bug II.2** |
| 5 push + 飞书 | 13 files, 1 commit, HEAD `84b55f3862 → e0f5a41b83` + 飞书 message_id `om_x100b6cd478aaa0a0b1b04cfc7fe0844` | 同 | 同 | 验 CDN + send_message | 跟 SOP 一致 (issue26 HH 等 3 min 后 GET 验 CDN 真实字节数) |

---

## 跨期避让清单 (新增 6/26 第 3 期已用)

**News vendor/title 避让** (6/24 + 6/25 + 6/26 累计 18 项, 未来 30 天不再用):
- (6/24 6 项已在演进日志, 不重复列)
- (6/25 6 项已在演进日志, 不重复列)
- 2026-06-26 thelec.net 11692 Broadcom + OpenAI Jalapeño
- 2026-06-26 thelec.net 11687 Qualcomm Dragonfly + Meta
- 2026-06-26 blogs.nvidia.com TOP500 ISC 2026 81%
- 2026-06-26 nvidianews.nvidia.com BioNeMo Agent Toolkit
- 2026-06-26 together.ai Coding Agent Benchmarks 31% TPS
- 2026-06-26 oracle.com Oracle AI Database@AWS Spain

**Papers arxiv_id 避让** (6/24 + 6/25 + 6/26 累计 15 项):
- (6/24 5 项已在演进日志, 不重复列)
- (6/25 5 项已在演进日志, 不重复列)
- 2606.26997 (RolloutPipe SIAT+UCAS+SUSTech)
- 2606.26607 (Moebius USC+SNU+Point72)
- 2606.27153 (DMuon X Square Robot)
- 2606.26383 (SOLAR NVIDIA)
- 2606.26701 (SegFold UCLA)

**完整 30 项避让表** 见 `references/演进日志.md`

---

## 沉淀总结 (6/26 跑通对 ai-infra skill 的影响)

1. **SKILL.md 永久加 1 个硬规则 (#18.2)**: _qa_v22.py 标题字符串硬编码 v3 老标题
2. **Pre-run checklist 加 1 行**: 6/26 新增 _qa_v22.py 标题字符串验证
3. **Pitfalls 段加 1 行**: Bug II.2 永久修推广到任何 fork 新 vertical
4. **演进日志 Bug II.2 段加 1 个**: 永久修 + 5 步执行
5. **Cross-references 段加 issue03 reference 指针**: `references/2026-06-26-issue03-third-run.md` (本期完整跑通记录)

**6/26 + 6/25 + 6/24 累计 18 news + 15 paper 跑通, ai-infra 第 3 期稳态** (Bug II.2 永久修后稳态, 6/27+ 跑前只需看本 issue + issue01 + issue02 跨期避让表 + Bug II/II.2 修法).