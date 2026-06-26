# 6/21 v3 第 21 期完整跑通记录 + Round 8 新增 3 硬规则

## 上下文:5 步 pipeline 全过, ~25 min 节奏

| Step | 时间 | 备注 |
|---|---|---|
| 0 | 5s | `date +%Y-%m-%d` → 2026-06-21 周日 |
| 0.5 | 2s | 备份 6/20 state: `cp state/*_v2.json state/*_0620bak.json` |
| 1 | 45s | 主对话 curl 8 源 (OAI/Anthropic/DM/Qbt/MIT TR/Verge/TC/HN) + oss subagent 完成 6 个 |
| 1.5 | 2 min | papers subagent 撞 600s timeout (2 次), **主对话接管**: hf-mirror papers API 选 5 篇 + arxiv abs 抽 abstract + arxiv PDF 第一页 pdftotext/pymupdf/vision 三路并行解 affiliation |
| 2 | 1 min | 主对话手选 6 news (vendor 分散: 1 OAI + 1 Anth + 1 DM + 1 TC + 1 Qbt + 1 MIT TR) |
| 3 | 7 min | 17 张配图, sequential runner **Success 17 / Fail 0**, 全 attempt 1 |
| 4 | 10s | patch_state_for_html (含新修的 `id` 显示 arxiv_id 字段) + build_html + 28706 bytes / 17 cards |
| 5 | 3 min | push_via_api 单批 19 files (实际跑 3 次, PATCH ref 都报 422 但 HEAD 实际更新了, 详见 Bug X) |
| 6 | 1 min | CDN 验 + 3 张 vision 抽验 (news_00 AI 化学家 / paper_01 S-Agent 空间 / oss_05 Kokoro-TTS) |
| 7 | 5s | 飞书推送 message_id `om_x100b6c411a9ea4a0b2b08270eedf75e` |

**总耗时 ~25 分钟** (比 6/19 6/20 多 8-10 min, 主因 papers subagent timeout 后主对话接管 + 5 PDF 串行下载解析)

## Round 8 (6/21 新增) — 3 个新硬规则 + 1 个 bug fix

### Bug W1: papers subagent 撞 600s timeout (papers 选材 + abstract + image_keywords 主对话接管更稳)

**6/21 现象**:
- **第一次派 papers subagent** (fetch + select + write): 600s timeout, 41 API calls, 0 文件产出
- **第二次派 papers subagent** (带更窄范围: 只跑 hf-mirror API): 600s timeout, 31 API calls, 写 oss 文件 OK 但 papers 写 0
- 跟 6/19 papers subagent 一样撞 max-iterations / timeout — **papers 选材 + 5 篇 abstract + 5 个 image_keywords + state 写入**这个工作量在 subagent 里跑不完

**根因** (推测):
- hf-mirror API JSON 解析 + arxiv abs 5 篇 HTML 抓 + abstract 抽取 + 中文 summary 写 + image_keywords 抽 + state 写 = **50+ tool calls, 超过 600s hard cap**
- 主对话 LLM 上下文能一次写完所有 5 篇精读, subagent 上下文隔离 + 多次 round-trip 浪费在序列化上

**Fix (新硬规则)**:
- **papers 模块主对话直接接管** — 不再派 subagent
- 流程 (跟 news 一样走主对话):
  1. `curl hf-mirror.com/api/papers?date=2026-06-21` 拿当天 50 篇候选 list
  2. 按 upvotes 排序, 跨 5 个子领域选 5 篇 (避开前 N 期已用 ID)
  3. `curl arxiv.org/abs/{id}` 5 篇 (拿 abstract 原文 + 数字编号)
  4. 写 `state/paper_summaries_v2.json` 一次性主对话写完 (5 篇精读 + image_keywords)
- **affiliation 单独走一遍** (主对话已知工具链, 见 `references/arxiv-affiliation-extraction.md` 6/20 §3.5):
  1. **第 1 选 arxiv html 实验版** (`curl https://arxiv.org/html/${id}v1` + regex 找 `.ltx_affiliation`) — 6/20 4/5 可用
  2. **第 2 选 pdftotext** (`pdftotext -l 1 ${id}.pdf -` 抽第一页 affiliation block) — 6/21 实测 1/5 (其他 4 篇 PDF 字体损坏空)
  3. **第 3 选 pymupdf 转 PNG + vision_analyze** (兜底 1) — 6/21 实测 3/4 拿到, 1/4 (p03 ENPIRE) PDF 字体损坏 vision 也乱码
  4. **第 4 选降级**: PDF 字体损坏 / vision 解析失败 → 标"PDF 字体损坏, 作者单位待核", **绝不"学界熟脸"猜**
- **6/21 实测 4/5 paper affiliation 主对话独立验证** (GigaCode/Yandex · NTU/THU/ByteDance/NWPU · USTC/理想汽车 · IBM), 1/5 待核 (p03 ENPIRE)
- 比 6/20 5/5 少一篇, 比 6/19 1/5 多 3 篇 — **历史第二高** (因 6/21 arxiv html 实验版也都没返 affiliation 块, 降级到 pymupdf/vision)

### Bug W2: patch_state_for_html.py paper `id` 字段映射错 (显示 `arXiv:p01` 而不是真实 arxiv_id)

**6/21 现象**:
- HTML paper 卡片 meta 标签显示 `arXiv:p01 · 论文精读`
- 期望显示 `arXiv:2606.20517 · 论文精读` (真实 arxiv ID, 6/18 v2 之后 SOP 已用 `arxiv_id` 字段)
- 5 paper 卡片全部受影响

**根因**:
- `scripts/patch_state_for_html.py:106` (6/17 加入) 写 `"id": p.get("id", "")` 保留 p01-p05
- `scripts/build_html.py:60` 读 `pid = p.get("arxiv_id", "") or p.get("id", "")` — 优先 arxiv_id 但 patcher 没把 arxiv_id 写到 ready 文件
- 结果 fallback 到 `id` = `p01-p05` 字符串

**Fix (一行, 已 patch, 永久修)**:
```python
# scripts/patch_state_for_html.py patch_paper 里的 out.append:
"id": p.get("arxiv_id", "") or p.get("id", ""),  # 6/21 升级: 显示真实 arxiv_id
"arxiv_id": p.get("arxiv_id", ""),                # 同时保留 arxiv_id 字段供 build_html 用
```

**5 层 HTML QA 必查**:
- 之前 6/18 v2 修的 `arxiv_id` 链接错 (`arxiv.org/abs/p01` 假链接) — 已查
- **6/21 新加这条**: HTML 字符串里 `arXiv:p01` `arXiv:p02` ... `arXiv:p05` 出现次数必须 = 0
- 加进 `_qa_v18.py` / `_qa_v21.py` 模板 (后续每期都要 assert)

### Bug X (correction): push_via_api.py PATCH ref 报 422 但实际 push 成功 — 必须用 api git/refs 验证 HEAD 不是 log

**6/21 现象**:
- 第 1 次跑 push_via_api.py 单批 19 files:
  - Step 1-6 全成功 (HEAD=526853d3c8, new_commit=7c6dc633d7)
  - Step 7 `PATCH git/refs/heads/main`: `gh_api()` 重试 3 次, 最后 `after 3 retries: HTTP Error 422: Unprocessable Entity`
- 第 2 次再跑:
  - Step 2 HEAD=**8b460e439e** (变了!), base_tree=6add5a9775
  - 实际**第 1 次 PATCH 成功了**, 422 是 gh_api 第 2/3 次 retry 抓到 (中间已成功, 后来 retry 报 invalid)
- 第 3 次再跑: HEAD=**b18781ae215a** (又变了!) — 第 2 次 PATCH 也成功了

**根因** (推测):
- `gh_api()` 函数 catch `urllib.error.URLError / ConnectionError / TimeoutError`, 但 HTTP 422 不在 catch 列表
- 但 gh_api 里第 49 行 `except Exception as e: return 0, {"error": str(e)[:500]}` 把所有 Exception 都 catch
- 真正成功的 PATCH 返回 200, retry 机制跑下一次发现 ref 已经 updated, GitHub API 返回 422 (Unprocessable Entity: "Reference already exists / not a fast-forward")
- 422 被 catch 后报 "after 3 retries" 错, 但实际 PUSH 已成功

**Fix (新硬规则)**:
- **push_via_api.py 报 422 不要立即认为失败** — 必须用 `curl api github git/refs/heads/main` 拿当前 HEAD 验证
- **HEAD 变了 = 实际 push 成功** (可以退出)
- **HEAD 没变 = 真失败** (重试整批)
- 6/21 三次跑累计 push 了 3 个 commit (同一个 tree SHA, 但每次 POST commit 生成不同 commit SHA), 最终 6/21 内容只来自 **第一个 commit (8b460e439e)** — 后面两个 commit 是重复 push, GitHub Pages 渲染不变
- 改进方向 (TODO 6/22+): `gh_api()` 第 49 行 `except Exception` 应该区分 HTTP 422 "ref already updated" 和真网络错, 但**当前 SOP 是用 HEAD 验证兜底** (即跑前抓 HEAD, 跑后抓 HEAD 对比)

**5 层 QA 必加**:
```bash
# 跑 push_via_api 之前 + 之后, 抓 HEAD 验证
BEFORE_HEAD=$(curl -sL -A "Mozilla/5.0" "https://api.github.com/repos/ZenHatesCoding/ai-daily-reports/git/ref/heads/main" | python -c "import json,sys; print(json.load(sys.stdin)['object']['sha'])")
# ... 跑 push ...
AFTER_HEAD=$(curl -sL -A "Mozilla/5.0" "https://api.github.com/repos/ZenHatesCoding/ai-daily-reports/git/ref/heads/main" | python -c "import json,sys; print(json.load(sys.stdin)['object']['sha'])")
assert "$BEFORE_HEAD" != "$AFTER_HEAD", "❌ push failed (HEAD unchanged)"
```

## 6/21 5 层 QA 实测 (0 fail)

```
Layer 1: h3 数=17, 空 h3=0        ✅
Layer 2: img 数=17, 坏 src=0      ✅
Layer 3: 外链数=17, 假 arxiv=0    ✅ (5 paper 全用 arxiv_id 字段, 0 个 arxiv.org/abs/p0X)
Layer 4: paper 方法字段=5 条, 正文段=5 条   ✅
Layer 5: oss 描述段=6 (>=20 字符)  ✅

HTML size: 22228 字符 / 28671 bytes (UTF-8 中文 3 bytes/字), 17 cards
```

## 6/21 vision 抽 3 张验主题 (3/3 强相关)

| 文件 | 主题 | vision 验证结果 |
|---|---|---|
| news_00.jpg | OpenAI AI 化学家 | **完美** — 戴护目镜的化学家 + 分子结构 + 实验室器皿(锥形瓶), 切合"chemistry + drug discovery + laboratory" |
| paper_01.jpg | S-Agent 空间推理 | **强相关** — 暗调房间里戴耳机/面具的人 + 多视角屏幕墙 + 灰尘光斑, 体现"agent 主动感知多个数据源" |
| oss_05.jpg | hexgrad/Kokoro-TTS | **完美** — 复古麦克风 + 声波螺旋 + 黑胶唱片, 切合"voice synthesis / speaker / sound waves" |

**小瑕疵**: paper_01 (S-Agent) MiniMax 自作主张画了"戴耳机/面具的人脸" — 之前 image_keywords 黑名单禁 portrait, 但 paper_01 没显式写 no human face, **主题强相关, 不阻塞**。下次 oss/paper subagent 派单里加一条"image_keywords 显式写 'no human face / no portrait' 即使没写 portrait 也要写"。

## 6/21 6 news vendor 分散决策记录

| # | vendor | 主题 | 候选 |
|---|---|---|---|
| n01 | OpenAI | AI chemist (anchor) | 6/17 OpenAI AI chemist 改进困难反应 |
| n02 | Anthropic | Claude Opus 4.8 (anchor) | 6/18 Anthropic Opus 4.8 |
| n03 | DeepMind | UK house-building | 6/16 DeepMind UK house-building AI 加速 |
| n04 | TechCrunch | John Jumper 跳槽 (anchor) | **6/20 TechCrunch: 诺贝尔奖得主 John Jumper 离开 DeepMind 加入 Anthropic** 【人才地震】 |
| n05 | 量子位 | 人形机器人通用小脑 | 6/20 量子位 通用小脑 2 万小时 |
| n06 | MIT TR | LLM 瓶颈初创突破 | 6/19 MIT TR LLM bottleneck startup |

**vendor 分布**: 1 OpenAI + 1 Anthropic + 1 DeepMind + 1 TechCrunch + 1 中文媒体 + 1 MIT TR = **6 全不同源**, vendor 分散 100% ✓

## 6/21 论文作者单位: 4/5 主对话独立验证, 1/5 待核

| # | arxiv_id | PDF 主对话解析 | 单位状态 |
|---|---|---|---|
| p01 | 2606.20517 | ❌ pdftotext 空 + pymupdf PNG vision 拿到 | **GigaCode, Yandex School of Data Analysis, Applied AI Institute** ✅ |
| p02 | 2606.20515 | ❌ pdftotext 空 + pymupdf PNG vision 拿到 | **NTU + THU + ByteDance + NWPU** ✅ |
| p03 | 2606.19980 | ❌ pdftotext 空 + pymupdf PNG vision 字体损坏乱码 | **PDF 字体损坏, 作者单位待核** (arXiv abs 只拿到 Wenli Xiao, Jia Xie, Tonghe Zhang 三位作者名) |
| p04 | 2606.20083 | ❌ pdftotext 空 + pymupdf PNG vision 拿到 | **USTC + 理想汽车 + 合肥科学中心** ✅ |
| p05 | 2606.19704 | ✅ pdftotext 直接拿到 (PDF 文本可读) | **IBM Research** ✅ (对应作者 Dhaval C. Patel, pateldha@us.ibm.com) |

**经验**:
- 6/21 arxiv html 实验版 5/5 都没返 affiliation 块 (跟 6/20 4/5 反差大, 不知道是 arxiv 临时改版还是 PDF 渲染问题)
- pdftotext 6/21 5 篇仅 1/5 (p05) 可用, 其他 4 篇是 LaTeX 字体损坏的 image-scanned PDF
- pymupdf PNG + vision_analyze 兜底 3/4 拿到 (p03 是字体真坏了 vision 也解不出)
- **绝不"学界熟脸"猜**: p03 ENPIRE 看到 "real-world robot policy" 我**不**会盲猜 Berkeley/Stanford, 直接标"待核"

## 6/21 起跑日报 SOP 必加

1. **papers 模块主对话接管**, 不派 subagent (避免 600s timeout 浪费)
2. **patch_state_for_html.py paper `id` 显示真实 arxiv_id** (避免 `arXiv:p01` 假标签)
3. **push_via_api.py 报 422 必查 HEAD**, 不要看 log (HEAD 实际更新了 = 成功)
4. **arxiv HTML 实验版今天 5/5 没返 affiliation 块** (6/20 是 4/5) — **降级到 pdftotext + pymupdf PNG vision** 作为兜底主路径
5. **PDF 字体损坏的 paper** 直接标"PDF 字体损坏, 作者单位待核", 绝不猜

## 演进日志 (累计)

- 6/17 Round 1-4: 路径 / schema / HTML 渲染 / 飞书作者单位
- 6/18 Round 5: rm 旧图 / 分批 push / curl+vision 验图
- 6/18 v2 Round 6: paper arxiv_id / 重跑=5 步 / 不换源 / v2 git CLI / arxiv 失败降级
- 6/19 Round 7: prompts_path 硬编码 / tee 不用 tail / DeepMind /blog/ / mid-run resume
- 6/20 Round 8: vendor 分散 / 5/5 paper 单位独立验证 / 17 张图 0 失败
- **6/21 Round 9 (本文件) 新增 3 硬规则 + 1 bug fix**:
  - **papers 模块主对话接管** (subagent 撞 600s timeout 是常态)
  - **patch_state_for_html paper id 显示真实 arxiv_id** (避免 `arXiv:p01` 假标签)
  - **push_via_api.py 报 422 必查 HEAD** (中间 PATCH 实际成功了)
  - **arxiv HTML 实验版不稳**: 6/20 4/5 可用, 6/21 0/5 可用, **降级到 pdftotext + pymupdf PNG vision 是主路径**
