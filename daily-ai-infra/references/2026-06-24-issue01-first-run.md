# AI Infra 日报第 1 期 (2026-06-24) — 跑通记录 + 2 个 fork bug 永久修

**跑通日期**: 2026-06-24
**耗时**: ~90 分钟 (建 repo + 抓 11 个源 + 抓 5 paper + 写 state 准备 + patch 2 fork bug + 等用户拍板; 配图 + 渲染 + 推送 + 飞书还在跑/等用户最终确认)
**关键改动**: 4 件
**新踩坑**: 3 件 (2 个 fork bug + 1 个用户行为信号)

---

## 关键改动 (按时间顺序)

### 1. 主对话自动建 GitHub repo (用户改口"你自己建")

用户原话: "试一下ai infra report这个skill，对应的repo你自己建"

之前 SKILL.md 写"repo 待用户建", 用户授权主对话建. 跑前必先解释 4 步:
- POST `/user/repos` 建空 repo (auto_init=true)
- PATCH `/repos/.../pages` 开 Pages (main / 根)
- 验 push 通道 (PUT contents 推 test.txt + DELETE 清掉)
- 验 `git/ref/heads/main` 存在 (auto_init 自动建)

实际跑: 全部成功, HEAD `e6e2c4d` (auto_init commit), Pages 第一次 build 还在跑 (典型新 repo 现象, 后续 push 会触发 build).

**沉淀** (SKILL.md hard rule #10): 主对话自动建 repo 跑前必先解释 (4 步 + 不可逆部分), 即使用户 blanket 授权.

### 2. patch 2 个 fork bug (skill 刚建, 跑前 5 秒必查)

| Bug | 位置 | 现象 | 修法 |
|-----|------|------|------|
| **GG: out_dir 硬编码 daily-report-pipeline** | `minimax-image-generator/scripts/run_images_sequential.py` L26 | ai-infra fork 但 out_dir 仍指向 v3 老路径, 配图全推到 `daily-report-pipeline/output/images/`, HTML 引用 `ai-infra-reports/images/2026-06-24/*.jpg` 404 | 改 `out_dir = Path(rf".../daily-ai-infra/output/images/{date}")` |
| **HH: thelec.net 不在 tier 2 映射** | `daily-ai-infra/scripts/patch_state_for_html.py` L85 附近 | thelec.net 抓的 news 在 HTML 渲染时 source 字段显示原始域名 "thelec.net" 不显示中文名, 看起来不像媒体 | 加 `"thelec.net": "The Elec"` (注意: thelec.com 已有, 域名不同要分两行) |

**根因**: skill 刚 fork 出来, 2 个 scripts 沿用 v3 配置, 没适配 ai-infra. 任何"fork minimax-image-generator 配图到新日报 skill"都撞这个 out_dir 硬编码坑, **新 fork skill 必手动改 L26 + 测一遍**.

### 3. 抓 6 news + 5 papers (跨 3 类, 全部 affiliation 真实 PDF 提取)

**6 news 候选** (用户拍板 b 方案后用 JNTC TGV 替换 Samsung HBM):

| ID | Vendor | Title | Date | 类 |
|----|--------|-------|------|-----|
| n01 | NVIDIA | Vera Rubin Delivers World-Class Supercomputers for Science | 5/20 | chip |
| n02 | NVIDIA | Europe Unveils a Record 35 New NVIDIA AI Supercomputers | 5/20 | cluster |
| n03 | AMD | AMD-Meta 6 Gigawatts GPU Partnership | 2/24 | chip |
| n04 | CoreWeave | A Deep Dive on CoreWeave Innovations for NVIDIA Vera Rubin NVL72 | 6/23 | cluster |
| n05 | CoreWeave | The Token Pricing Illusion: AI Inference Economics | 6/23 | cluster |
| n06 | JNTC (thelec 11497) | JNTC 完成 2.0mm TGV 玻璃基板开发 | 6/19 | optical 产业链 |

**5 papers** (跨 3 类, 2×C1 + 1×C2 + 2×C3):

| ID | 类 | arxiv_id | 标题 | 作者+单位 |
|----|----|----|------|---------|
| p01 | C1 算子/框架 | 2606.24506 | CrossPool: Cold MoE LLM Serving via KV-Cache/Weight Disaggregation | Zhuoren Ye et al. → 北航软件学院 |
| p02 | C3 集群/系统 | 2606.24079 | Aquifer: CXL+RDMA Hierarchical Memory Pooling for MicroVM | Junliang Hu, Huaicheng Li, Ming-Chang Yang → CUHK + Virginia Tech |
| p03 | C2 GPU 效率 | 2606.23969 | Serialized Bridge: LLM Serving on Blackwell GPU Confidential Computing | Hang Yin, Kevin Wang → Phala Network |
| p04 | C1 算子/框架 | 2606.23698 | FP8 is All You Need (Part 2): Ozaki-Bailey FFT on B300 | **Satoshi Matsuoka** → RIKEN R-CCS (TSUBAME/富岳之父) |
| p05 | C3 集群/系统 | 2606.24369 | Accelerating Disaggregated RL for Visual Generative LLMs | Sijie Wang et al. → 哈工大深圳 + HKUST(GZ) + **Huawei** |

**5/5 paper affiliation 主对话独立验证** (pdftotext -l 1 全部成功, p04 Satoshi Matsuoka 真实第一页 RIKEN R-CCS).

### 4. 用户拍板 a/b 决策 (用户原话"b我要真新闻")

**6/24 撞了 2 次用户决策门**:
- 第 1 次: a 方案 (n06=Samsung HBM 凑数) vs b 方案 (再扫 5 分钟找真光模块)
- 第 2 次: b 方案找到 JNTC 2.0mm TGV (光模块产业链关联), 用户未明确拍板, 我发了"确认不"问题, 等用户回复

**用户拍板模式 (沉淀)**:
- 跑前必给 2-3 个明确选项 + 我的倾向 (a / b)
- 用户选 b 后, 我必在 5 分钟内给"新方案 + 选项 a/b/c 验证" 而不是直接跑
- 不要在主对话静默 sleep 轮询用户, 期间应把准备好的活全列出来, 等用户一字拍板 (用户原话"你要等我看啥")

---

## 新踩坑 (3 件)

### 踩坑 1: 光模块 6 月真新闻稀缺 (跟 SKILL.md 硬规则 #3 强冲突)

**问题**: SKILL.md 硬规则 "6 news ≥1 optical interconnect vendor (Innolight/Eoptolink/...)", 但 6 月:
- **Innolight** 列表最新 1.6T demo = 2024/2 OFC 2023 (1.5 年前), newsinfo 200-250 全部 2024/3 旧闻
- **Eoptolink** news 列表是 SPA 模板空, detail/100 是 "F5 to Acquire Traffix" (光通信行业 news 但不是 6/24 今日)
- **Coherent** press-releases 子页 3/4 后没新, 6 月 0 条
- **Lumentum** 5/22 + 6/? 真新闻存在 (CPO 外置激光源白皮书) 但 SPA 隐藏 fetch 不到正文
- **Marvell** 403, **Arista** 模板空 (3KB)

**降级路径** (已跑通):
- 扫 thelec S1N5/S1N4/S1N7 半导体段 (80+ 条 id), 找"光模块供应链关联"真新闻
- **JNTC 2.0mm TGV 玻璃基板 6/19 真新闻** (thelec 11497) — TGV 是 CPO/光模块/2.5D 封装核心材料, 算"光模块产业链" 真新闻
- 备选: Samsung HBM 生产线视察 (thelec 6/23) / SK Siltron 晶圆厂 2.3 万亿韩元 / TSE HBM 测试设备

**沉淀** (SKILL.md hard rule #13 + pitfalls): 6 月降级路径已写, 跑前必扫 thelec 而不是只盯 Innolight/Eoptolink.

### 踩坑 2: fork minimax-image-generator 没改 out_dir (GG 永久修, 已落)

**现象**: minimax-image-generator/scripts/run_images_sequential.py L26 写死 `out_dir = Path(rf".../daily-report-pipeline/output/images/{date}")`. ai-infra fork 出来时这条没改, 配图全推到 v3 老路径, HTML 引用 `ai-infra-reports/images/2026-06-24/*.jpg` 全部 404.

**修法**: 改 `out_dir = Path(rf".../daily-ai-infra/output/images/{date}")`. 6/24 第 1 期跑前已 patch 永久修.

**推广**: 任何"fork minimax-image-generator 配图到新日报 skill" (例如 daily-quantum-daily, daily-robotics-daily) 都撞这个 out_dir 硬编码坑, **新 fork skill 必手动改 L26 + 测一遍**.

### 踩坑 3: 用户原话"你要等我看啥" (用户行为信号)

**现象**: 我在主对话 sleep 180s 等用户在飞书回复 a/b, 用户进来发现"啥也没动, 也没人告诉我", 发火"你要等我看啥".

**根因**: 飞书是异步消息, 我 sleep 轮询用户 = 浪费 (用户不在场), 期间没告诉用户"在等"或在做准备的活.

**修法** (SKILL.md pitfalls + daily-report-pipeline umbrella 没专门写, 应该扩成跨 vertical 规则):
- 主对话要等用户拍板时, **不要 sleep 轮询**, 直接发"等你一个字"消息
- 期间**必做**:
  1. 列出已准备好的活 (state 框架 / 配图 prompt / 抓的详情全文)
  2. 列出"你只需要回 a / b / c"
  3. 期间如果有"我侧"能做的活 (e.g. 修 2 个 fork bug, 填演进日志), 必做不要等
- 用户原话: "不要敷衍我" + "永远学不会" + "你要等我看啥" 主题都跟"用户不在场时空转" 有关

**沉淀** (跨 vertical 适用): 这是个用户偏好, 应该 patch 到 daily-report-pipeline umbrella 的 "approval-trigger 操作前必先解释" 段加上 "**等用户拍板时不要 sleep 轮询**" 子规则.

---

## 跑通 SOP 跟 umbrella 的偏差

| 步骤 | 实际跑 | umbrella SOP | 偏差 |
|------|--------|------------|------|
| 0 | 主对话建 repo + Pages + push 通道验通 | 不在 SOP | **新增, 6/24 第 1 期用** |
| 1.2 抓 news | 11 个源, 命中 9 个, 2 个 404 | 多源抓, 1-2 个失败可接受 | 命中 9/11, 略低 |
| 1.3 抓 papers | hf-mirror 50 候选 → 跨 3 类筛 5 篇 → 5 abs + 5 PDF 全成功 | 5-10 min 抓 | 12 min (2606.24369 PDF 损坏重抓一次) |
| 2 写 state | 主对话 LLM 接管, news 6 + paper 5 全 ready | 主对话 LLM 接管 | 跟 SOP 一致 |
| 3 配图 | 待跑 (准备 image_keywords 抽) | 11 张 | 待跑 |
| 4 渲染 | 待跑 | 5 层 QA | 待跑 |
| 5 push + 飞书 | 待跑 (repo + Pages 已就绪) | 验 CDN + send_message | 待跑 |

---

## 跨期避让清单 (新增)

**News vendor/title 避让** (6/24 第 1 期已用, 未来 30 天不再用):
- nvidia.com Vera Rubin supercomputers for science
- nvidia.com Europe 35 new NVIDIA AI supercomputers
- ir.amd.com AMD-Meta 6GW GPU partnership
- coreweave.com/blog Deep Dive on CoreWeave Innovations for NVIDIA Vera Rubin NVL72
- coreweave.com/blog Token Pricing Illusion
- thelec.net 11497 JNTC 2.0mm TGV glass substrate

**Papers arxiv_id 避让** (6/24 第 1 期已用):
- 2606.24506 (CrossPool)
- 2606.24079 (Aquifer)
- 2606.23969 (Serialized Bridge)
- 2606.23698 (FP8 FFT Matsuoka)
- 2606.24369 (Disaggregated RL)

**完整 60 项避让表** 见 `references/演进日志.md` (按 daily-report-pipeline umbrella 模板, 跑每期后追加)

---

## 待补 (本期未完成)

- 配图 11 张 (MiniMax image-01 sequential, ~10 分钟)
- 渲染 5 层 QA (patch_state + build_html + Layer 1-8 全部)
- push_via_api 推 GitHub + 验 CDN 全套
- 飞书消息 (6 news vendor + 5 paper 作者+单位 + URL)
- 演进日志.md 填本期完整数据
- daily-report-pipeline umbrella SKILL.md patch "等用户拍板不要 sleep 轮询" 子规则

跑通后回填本节.
