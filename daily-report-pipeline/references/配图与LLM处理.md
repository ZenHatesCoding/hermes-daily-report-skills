# Step 2: LLM 处理 + 配图

## 派 2 个 subagent 并发（**稳态，不要合并**）

| Subagent | 任务 | 输出文件 |
|---|---|---|
| news+standards | 给 6 news + 4 standards 各写中文 summary + insight + image_keywords | `state/news_items_v2.json` + `state/standards_items.json` |
| patents | 给 3 patents 各写 problem/method/tradeoff/application 4 字段 + image_keywords | `state/patent_items.json` |

**Subagent 派单规则**：通用纪律见 MEMORY `references/subagent-discipline.md`（绝对路径 + schema + 自验）。

**2 并行原则**（**比 v3 更稳**）：
- 不用合并回 1 个大 subagent
- 不用拆 3 个——news+standards schema 一致可以合并
- patents 单独——专利 4 字段（problem/method/tradeoff/application）比 news/standards 复杂

**通用 subagent 派单模板**（派单 prompt 末尾必加）：
```
# image_keywords 写入规则
- 可以是 string (逗号分隔) 也可以是 list of strings——build_prompts.py 都兼容
- **不要写** "xxx logo" / "xxx portrait" / "xxx seal"——会让 MiniMax image-01 出假 logo / 画错的脸
- 用实物隐喻替换（参考 content-keyword-extraction.md "关键词→实物隐喻"表 + 本垂类 references/配图实物隐喻表.md）
- 黑名单：视觉修饰 / 通用科技 / 图表触发 / 代码触发 / **logo/portrait/seal**
```

## 配图：调 `minimax-image-generator` skill（沿用 v3）

**v3 不再内置配图脚本**，本 skill **也不内置**，调独立 `minimax-image-generator` skill。

**配图核心规则**（沿用 v3）：
- prompt 骨架**必须从 content 抽实体词 / 动作词**——通用模板（"abstract / dark / neural network / cyberpunk"）是雷同根因
- **paper/oss/patent 类**：方法术语 / 项目技术栈**转实物隐喻**——详见本 skill `references/配图实物隐喻表.md`
- **多行 no-X 约束**（`build_prompts.py` 内置 `NO_X_SUFFIX` 常量）

### 流程

#### 1. LLM 抽关键词（**嵌进 2 个 LLM 处理 subagent**）

**不要单独派 subagent 写 prompt**——把"抽 3-7 个 image_keywords"加到现有 2 个 subagent 任务的尾部：

| Subagent | 附加任务 | 写入字段 |
|---|---|---|
| news+standards | summary/insight 之外，**多写 `image_keywords`**：从 title + summary + insight + vendor 抽 3-7 个**专有名词 / 实体词 / 动作词** | `state/news_items_v2.json` / `state/standards_items.json` 的 `image_keywords` |
| patents | 4 字段之外，**多写 `image_keywords`**：从 title + method + tradeoff 抽**方法术语 / 应用场景**（用实物隐喻替换） | `state/patent_items.json` 的 `image_keywords` |

**专利 image_keywords 必抽的实体词**（不抽修饰词）：
- 技术方案：SerDes / PON / fiber / LiDAR / PoF / HCF（空芯光纤）/ CPO（共封装光学）/ VCSEL / DML / EML / FBG（光纤光栅）
- 应用场景：automotive / vehicle / humanoid / legged robot / industrial
- 解决问题：high-speed / low-latency / EMI / weight reduction / bandwidth

#### 2. 主对话构造 prompt JSON（**直接跑，不派 subagent**）

**主对话跑**——不派 subagent 干这事。`scripts/build_prompts.py`（**已改造，加 patents + standards 函数 + 实物隐喻表**）：

```bash
python scripts/build_prompts.py [DATE]
# DATE 默认今天 (YYYY-MM-DD)
```

**脚本容错**（沿用 v3）：
- `image_keywords` 可以是 string (逗号分隔) 或 list of strings——`_kw_to_str()` 兼容
- 缺失/空 → 报警 + 列出条目，**不硬编码通用模板**

**输出**写到：
```
C:\Users\ZhenpingXing\AppData\Local\Temp\image_prompts_<DATE>.json
```

格式：
```json
[{
  "id": "news_items_v2_00",
  "title": "华为发布车规级 25G 光以太网 PHY",
  "prompt": "Editorial illustration: Huawei, automotive optical Ethernet, 25G PHY, SerDes, automotive-grade, vehicle. Abstract photorealistic scene, soft cinematic lighting, painterly style, no text whatsoever, no logos, no letters, no characters, no symbols, no watermark, no captions, no labels, no annotations, no diagrams, no charts, no graphs, no flowcharts, no equations, no formulas, no pseudocode, no data visualization. 16:9"
}, ...]
```

#### 3. 调 minimax-image-generator skill

```bash
python "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/minimax-image-generator/scripts/gen_images.py" \
  --input "C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_<DATE>.json" \
  --output "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/images/"
```

**期望输出**：
- `<output>/<id>.jpg`（真图）或 `<id>.svg`（placeholder）
- `<output>/_index.json`

**本 skill 配图量 = 13 张**（6 news + 4 standards + 3 patents）——远低于 v3 17 张，撞 50/天额度上限概率低。撞了 2056 走 placeholder 兜底（v3 已验证机制）。

#### 4. 回填 state 的 `image` 字段

**关键陷阱（沿用 v3）**：`gen_images.py` 每次运行**覆盖** `<output>/_index.json`。如果分多轮跑，**不要**用最后一轮的 `_index.json` 回填——会丢图。

**正确做法**（沿用 v3）：

```python
import json
from pathlib import Path

img_dir = Path("C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/images")
# 重建 _index.json：直接从文件系统扫所有 jpg（jpg stem = id）
jpgs = sorted(img_dir.glob("*.jpg"))
items = [{"id": p.stem, "file": p.name, "status": "real", "prompt": "(rebuilt)"} for p in jpgs]
json.dump({"items": items}, open(img_dir / "_index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 回填
by_id = {it["id"]: it["file"] for it in items}
for state_path in [
    "state/news_items_v2.json",
    "state/standards_items.json",
    "state/patent_items.json",
]:
    items_s = json.load(open(state_path, encoding="utf-8"))
    stem = Path(state_path).stem
    for i, it in enumerate(items_s):
        full_id = f"{stem}_{i:02d}"
        if full_id in by_id:
            items_s[i]["image"] = by_id[full_id]
    json.dump(items_s, open(state_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
```

**为什么**：以 jpg 文件系统为唯一事实源（"what's on disk"），不依赖 `_index.json` 的"what gen_images.py last wrote"。

#### 5. 验收

```bash
# 13 张图全在 (6 news + 4 standards + 3 patents)
ls "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/images/"*.jpg | wc -l
# 期望: 13

# 任何 image="" 不允许（**只校验 pass 的**）
python -c "
import json
for f in ['news_items_v2', 'standards_items', 'patent_items']:
    p = f'C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/state/{f}.json'
    d = json.load(open(p))
    empty = [x.get('title', x.get('name', '?'))[:40] for x in d if x.get('verdict') == 'pass' and not x.get('image')]
    if empty: print(f'{f}: {len(empty)} pass empty: {empty}')
"
# 期望: 无输出

# image_keywords 黑名单清零
python -c "
import json, re
bad = re.compile(r'\b(logo|portrait|seal|neon|cyberpunk|dark|modern|chart|diagram|graph|flowchart|equation|formula|terminal|code|cli)\b', re.I)
for f in ['news_items_v2', 'standards_items', 'patent_items']:
    p = f'C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/state/{f}.json'
    d = json.load(open(p))
    hits = []
    for x in d:
        if x.get('verdict') == 'discard': continue
        kw = x.get('image_keywords', '')
        if isinstance(kw, list): kw = ', '.join(kw)
        m = bad.search(kw)
        if m: hits.append((x.get('title', x.get('name','?'))[:30], m.group()))
    if hits: print(f'{f}: black-list hits: {hits}')
"
# 期望: 无输出
```

## 配图 subagent 必走后台 + 1026 敏感词绕开

**配图任务必走后台**（不要前台等）：`gen_images.py` 13 张串行 3-4 分钟，subagent 5 分钟 hard cap 不够。本 skill 配图量小但仍建议主对话直跑 + 后台模式：

```bash
# 主对话直接 terminal 跑 gen_images.py（timeout=300s 足够）
python "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/minimax-image-generator/scripts/gen_images.py" \
  --input "C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_2026-MM-DD.json" \
  --output "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/images/"
```

**1026 敏感词绕开**：本垂类不触发（车载光通信不涉及政治/法律/暴力），但保留绕开机制。`build_prompts.py` 已有 NO_X_SUFFIX 多行约束。

## 数据 Schema

### news_items_v2.json（沿用 v3）
```json
[{
  "title": "...", "link": "https://...", "source": "华为官方",
  "vendor": "Huawei", "lang": "cn", "pub_time": "2026-06-09",
  "tier": 1, "summary": "...", "insight": "...",
  "relevance": 10, "verdict": "pass",
  "is_anchor": true, "image": "",
  "image_keywords": "Huawei, automotive optical Ethernet, 25G PHY, SerDes"
}]
```

### standards_items.json（**新增**）
```json
[{
  "title": "IEEE 802.3cz 发布 2.0 版草案",
  "link": "https://www.ieee802.org/3/cz/index.html",
  "source": "IEEE 802.3 WG",
  "org": "IEEE",
  "std_no": "IEEE 802.3cz",
  "status": "草案",
  "pub_time": "2026-06-08",
  "tier": 1,
  "summary": "...",
  "insight": "...",
  "relevance": 10,
  "verdict": "pass",
  "is_anchor": false,
  "image": "",
  "image_keywords": "IEEE 802.3, automotive optical Ethernet, Multi-Gig, fiber optic"
}]
```

**字段说明**：
- `std_no`：标准号（如 "IEEE 802.3cz" / "SAE J3110/2" / "ITU-T G.9804.3"）
- `status`：草案 / 通过 / 修订 / 投票 / 公示 / 征求意见
- `org`：IEEE / SAE / ISO / ITU-T / ETSI / CCSA / OPEN Alliance / AECC

### patent_items.json（**新增**）
```json
[{
  "pub_no": "US12345678B2",
  "title": "Method and apparatus for automotive optical SerDes communication",
  "link": "https://patents.google.com/patent/US12345678B2",
  "source": "Google Patents",
  "assignee": "Huawei Technologies Co., Ltd.",
  "inventors": "Zhang San, Li Si",
  "pub_time": "2026-06-05",
  "tier": 1,
  "problem": "车载 SerDes 链路在高温/振动环境下信号完整性退化...",
  "method": "采用共封装光学 CPO + 温度自适应均衡器...",
  "tradeoff": "CPO 封装工艺难度高 + 良率低 + 维修不可逆...",
  "application": "智能驾驶域控 + 高速摄像头回传 + 激光雷达数据链路",
  "verdict": "pass",
  "is_anchor": false,
  "image": "",
  "image_keywords": "SerDes, CPO, optical fiber bundle, vehicle, LiDAR"
}]
```

**字段说明**（**专利 4 字段**写法详见 `references/专利字段定义.md`）：
- `problem`：行业里什么真问题（不写技术细节）
- `method`：用了什么技术 + 关键创新点 + 翘起那头的优势
- `tradeoff`：为这个 method 压死了什么——**温度范围 / 良率 / 线束长度 / 兼容性 / 成本曲线**，**不写**专利申请费/律师费
- `application`：典型应用场景——智能驾驶 / 高清摄像头回传 / 激光雷达 / 车载 PON / 具身机器人 / 工业