# HTML 渲染（build_html.py）

## 命令

```bash
cd ~/AppData/Local/hermes/skills/vehicle-optical-daily/scripts
python build_html.py
```

## 输入

| 文件 | 类型 | 必填字段 |
|---|---|---|
| `state/news_items_v2.json` | list[dict] | `verdict="pass"` 才渲染；`image` 字段可选 |
| `state/standards_items.json` | list[dict] | `verdict="pass"` 才渲染；`std_no`/`org`/`status` 字段；`image` 字段可选 |
| `state/patent_items.json` | list[dict] | `verdict="pass"` 才渲染；`pub_no`/`assignee`/`inventors`/`problem`/`method`/`tradeoff`/`application` 字段；`image` 字段可选 |

## 输出

- `output/daily_YYYY-MM-DD.html`（主）
- `output/daily_YYYYMMDD.html`（紧凑备份）

## 渲染行为

- 卡片数 = 顶部 NEWS + STD + PATENT 数字（脚本自动算）
- 顶部新闻按 `tier` 升序，`is_anchor: true` 排第一
- 3 个 section 独立排序
- `image=""` 跳过 `<img>` 标签，**不渲染**空图标签
- 配图 CDN：`https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/images/`

## 配图规则（必出项）

每张卡片（news/standards/patent）都**必须**配 AI 生成的图。

- **模型**：`image-01`（小写连字符）
- **端点**：`https://api.minimaxi.com/v1/image_generation`
- **超时**：≥ 90 秒
- **Key**：`~/AppData/Local/hermes/.env` 的 `MINIMAX_CN_API_KEY`
- **额度**：Token Plan Plus 每天 50 张
- **生成流程**：跑 `scripts/gen_images.py` 扫 state 空 image 字段 → 调 API → 存 `output/images/<state_file_stem>_<idx:02d>.jpg` → 回填 state 的 image 字段
- **额度耗尽**：API 返回 `status_code: 2056` → 脚本生成 `<state_file_stem>_<idx:02d>.svg` placeholder，**不终止流程**

完整接口（payload / 错误码 / prompt / 兜底）见 `references/minimax-image-api.md`。

## 验收命令

```bash
# 顶部数字合计 = 实际渲染卡片数（13 = 6+4+3）
grep -c 'class="card"' "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/daily_<DATE>.html"

# img src 走 GitHub Pages
grep -oE 'img src="[^"]+"' "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/daily_<DATE>.html" | head -1
# 期望: 以 https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/ 开头
```

## 文件命名

- HTML：`daily_YYYY-MM-DD.html`（主），`daily_YYYYMMDD.html`（备份）
- 图片：`<state_file_stem>_<idx:02d>.jpg`（如 `news_items_v2_00.jpg` / `standards_items_02.jpg` / `patent_items_01.jpg`）
- 状态文件：`news_items_v2.json` / `standards_items.json` / `patent_items.json`
- 临时数据：`C:\Users\ZhenpingXing\AppData\Local\Temp\*_2026-MM-DD.json`（subagent 写入，主对话不直接读）