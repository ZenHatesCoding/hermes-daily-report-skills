# 6/18 v3 第 18 期完整跑通记录 + 3 个新硬规则

## Round 1-4 (6/17 教训) 已在 SKILL.md 收录

参见 `references/2026-06-17-v3-issue17-bugfixes.md`。

## Round 5 (6/18 新增) — 3 个新硬规则

### 6/18 跑通的 5 步 pipeline (12 分钟, 0 关键报错)

| Step | 工具 | 时间 | 备注 |
|------|------|------|------|
| 0. date first | `terminal date +%Y-%m-%d` | 5s | 2026-06-18 周四 |
| 1. 4 vendor + 2 media 抓取 | `curl` (Safari UA) | 30s | 50 候选汇总到 `/tmp/daily-0618/candidates.json` |
| 2. 3 subagent 并行 | `delegate_task` | 6 min (max 6 min 并行) | news 12 / paper 5 / oss 6 |
| 3. backfill image 字段 | `python` inline | 5s | 按 items 数组顺序绑 jpg |
| 4. **rm 旧图 + 跑配图** | `run_images_sequential.py` | 4 min | 17/17 success, 0 fail |
| 5. patch + build_html | `python scripts/build_html.py` | 5s | 29976 bytes, 17 cards |
| 6. **5 层 HTML QA** | `python` inline | 10s | h3×17 / img×17 / paper×5 / source×12 / oss desc×9 |
| 7. **分 3 批 push 17 张图** | `python` + GitHub REST API | 3 min | 8 + 6 + 3 张, 全 200 OK |
| 8. push 2 HTML | `python` + GitHub REST API | 30s | daily_2026-06-18.html + daily_20260618.html |
| 9. **CDN 验真伪 (size > 100KB)** | `curl -I` | 1 min | 17 张全 155-336KB |
| 10. **vision_analyze 抽 3 张验主题** | `vision_analyze` | 30s | 3/3 主题强相关 |
| 11. 飞书推送 (复述作者/单位) | `send_message` | 5s | message_id `om_x100b6c072d9b54b0b298fb87188da07` |

**总耗时 ~12 分钟** (从 7:40 cron 触发到 7:52 飞书发出)。

### Bug I: 配图 sequential runner 看到旧 jpg 就 skip，新 prompts 永远不跑

**6/18 现象**:
- 6/17 那批 17 张 `news_items_v2_00.jpg` 等还在 `output/images/`
- 6/18 跑 `python scripts/build_prompts.py` 生成新 `image_prompts_2026-06-18.json` (17 个新 prompt)
- 跑 `python run_images_sequential.py` → 报 "Already done: 19, Remaining: 0"
- **0 张新图生成**——6/18 推上去的 HTML 仍然用 6/17 旧图

**根因**:
- `run_images_sequential.py` 第 60 行有 skip 逻辑: `if (out_dir / f'{id}.jpg').exists(): continue`
- 6/17 旧图文件名 `*_v2_00.jpg` 跟 6/18 预期的同名 → 误判 "已 done"

**Fix (新硬规则)**:
- **跑配图前必先 `rm output/images/*.jpg` 清空** (保留 `_index.json`)
- 然后跑 `python run_images_sequential.py` → 17 张真图生成
- 不要再依赖 skip 逻辑 (跨日期时 skip 必误判)

### Bug J: 17 张图单次 push 超 60s timeout，CDN 残留 6/17 旧图

**6/18 现象**:
- 跑完配图后, 17 张新图在本地 `output/images/` (155-340KB)
- 调 GitHub REST API 单次 push 17 张 → 60s timeout (单图 PUT ~3-5s × 17 ≈ 60-85s)
- 超时后 **6/17 那批 9KB 占位图仍留在 CDN** (`paper_summaries_v2_00.jpg` 9.2KB vs 6/18 真图 273KB)
- 浏览器视觉验 5 张 paper 全 broken (Browserbase 自己网络问题, 不是 CDN)

**Fix (新硬规则)**:
1. **17 张图分 3 批 push**, 每批 8 + 6 + 3 张:
   ```python
   # 第一批 8 张
   for f in ['paper_00-04.jpg', 'news_00-02.jpg']: PUT
   # 第二批 6 张
   for f in ['news_03-05.jpg', 'oss_00-05.jpg']: PUT  # 实际 8 + 6 + 3
   # 第三批 3 张
   ```
2. **每批 sleep 0.2s** 避免 rate limit
3. **push 完必验 CDN**:
   - `curl -I <CDN>/images/<name>.jpg` → 200 OK
   - **Content-Length > 100KB** 才是真图 (9KB 是旧占位/失败图)
   - 9KB 出现 = 6/17 旧图残留, 需要重传

### Bug K: Browserbase 视觉 QA 不可靠, 用 curl + vision_analyze 验真图

**6/18 现象**:
- 浏览器跑 `browser_console` 查 17 imgs, 报 13-15 张 `naturalWidth=0` (broken)
- 实际 `curl -I` CDN 全 200 OK + 真有 155-340KB 内容
- Browserbase 的"broken"是它自己的渲染问题 (跟 GitHub Pages CDN 网络握手慢), **不是日报问题**
- 用户真浏览器看完全 OK

**Fix (新硬规则)**:
1. **不要用 Browserbase 视觉 QA** (不可靠, 浪费 30s)
2. 改用 **curl + vision_analyze**:
   - `curl -s <CDN>/images/<name>.jpg -o /tmp/v.jpg`
   - `vision_analyze(image_url="C:\\Users\\ZHENPI~1\\AppData\\Local\\Temp\\v.jpg", question="图里画了什么, 跟 XXX 主题是否相关")`
   - vision_analyze 路径要 Windows 绝对路径, 不是 `/tmp/...`
3. 抽样 3-5 张 (不必 17 张全验), 主题强相关 = 通过
4. SKILL.md `Image-illustration is delegated` 段已删 "No vision spot-check after generation" — 6/18 验过 vision 是可靠 QA 路径

## 6/18 教训链 (合并到 6/17 主线)

**v3 第 18 期教训链条**:
1. ✅ 6/17 Round 1-4 全修完 (路径 / schema / HTML 渲染 / 飞书推送作者单位)
2. ✅ 6/18 跑通 5 步 pipeline (12 min, 0 报错)
3. ✅ 6/18 新增 3 硬规则 (rm 旧图 / 分批 push / curl+vision 验图)
4. ✅ 6/18 飞书推送复述 6 news 发布方 + 5 paper 作者+真实单位 (arXiv PDF 核) + 6 oss 组织+平台

**6/19 起跑日报 SOP 必加** (已写进 SKILL.md 硬规则 + Pitfalls 段):
- rm 旧图 → 跑配图
- 分 3 批 push 17 张图
- curl content-length > 100KB 验 CDN 真伪
- vision_analyze 抽 3 张验主题相关
- 飞书推送复述作者/单位 (6 news / 5 paper / 6 oss)

## 5 步 pipeline 当前总耗时 (12 min, 优化空间)

| Step | 耗时 | 优化方向 |
|------|------|----------|
| 1. curl 抓取 | 30s | 并行 4 vendor (4 个 background=true), 可压到 10s |
| 2. 3 subagent | 6 min | 已最优 (3 并行) |
| 3. 跑配图 | 4 min | MiniMax API 慢, 不可压缩 |
| 4. 推 GitHub | 3 min | REST API 3 批, 可压到 2 min (每批 sleep 0.1) |
| 5. 飞书 | 5s | 已最优 |
| **总** | **~12 min** | **理论 ~10 min** |
