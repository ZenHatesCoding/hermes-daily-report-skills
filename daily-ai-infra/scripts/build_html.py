"""
build_html.py — 编译 AI Infra 日报 HTML

从 daily-report-pipeline/scripts/build_html.py fork, 剥离 OSS 模块:
- News (6) + Papers (5) = 11 cards, 不渲染 OSS 段
- REPO_OWNER/REPO_NAME 指向 ai-infra-reports
- HTML 标题/页脚文案换成 AI Infra 日报

字段映射 (跟 v3 一致, patch_state_for_html.py 输出对应):
  - news:  link / summary / insight / tier / source / lang / image / is_anchor
  - paper: id (=arxiv_id) / title / image / problem / method / tradeoff / result / team
"""
from __future__ import annotations
import json
import os
import sys
from datetime import datetime
from pathlib import Path

SKILL_DIR = Path(__file__).parent.parent
STATE_DIR = SKILL_DIR / "state"
OUTPUT_DIR = SKILL_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
(OUTPUT_DIR / "images").mkdir(exist_ok=True)

# AI infra 专用 repo
REPO_OWNER = "ZenHatesCoding"
REPO_NAME = "ai-infra-reports"
HTML_CDN = f"https://{REPO_OWNER}.github.io/{REPO_NAME}"
# 图片走日期子目录 images/YYYY-MM-DD/ (跟 v3 一致, 跨日不覆盖)
IMG_CDN  = f"{HTML_CDN}/images"
_BUILD_DATE_STR = ""


def card_img(filename: str, alt: str = "", date_str: str = "") -> str:
    """根据文件名生成图片标签；filename 为空时返回空串由调用方决定
    兼容两种 image 字段写法: "news_00.jpg" 或 "images/news_00.jpg"
    走日期子目录 images/YYYY-MM-DD/news_00.jpg (跨日不覆盖)
    """
    if not filename:
        return ""
    fname = filename
    if fname.startswith("images/"):
        pass  # 已经是完整路径, 不动
    elif date_str:
        fname = f"images/{date_str}/{fname}"
    else:
        fname = f"images/{fname}"
    return (
        f'<img src="{HTML_CDN}/{fname}" alt="{alt}" '
        f'style="width:100%;aspect-ratio:16/9;object-fit:cover;'
        f'border-radius:8px;margin-bottom:12px;display:block;" '
        f'loading="lazy" onerror="this.style.display=\'none\'" />'
    )


def render_summary_pro(summary_pro: str) -> str:
    """论文卡片"专业版 problem"折叠区 (6/24 issue26 用户原话"论文分析部分可以再通俗")
    - 默认大白话 summary_zh 渲染在 problem 字段 (始终可见)
    - 专业版 summary_pro 用 <details> 折叠, 给爱读专业版的读者留门
    - 空字符串 = 没存专业版, 不渲染折叠区
    """
    if not summary_pro:
        return ""
    # HTML escape 防注入
    import html as htmllib
    safe = htmllib.escape(summary_pro)
    return (
        f'<details style="margin-top:6px;margin-bottom:10px;font-size:13px;color:#8b949e;">'
        f'<summary style="cursor:pointer;user-select:none;">📖 专业版问题讲解 (展开)</summary>'
        f'<div style="margin-top:8px;padding:10px 12px;background:#0d1117;border-left:3px solid #58a6ff;border-radius:4px;line-height:1.6;">{safe}</div>'
        f'</details>'
    )


def render_paper_card(p: dict) -> str:
    """paper 卡片 (跟 v3 一致)"""
    pid = p.get("arxiv_id", "") or p.get("id", "")
    title = p.get("title", "未命名论文")
    image = p.get("image", "")
    url = p.get("url", "") or (f"https://arxiv.org/abs/{pid}" if pid else "#")
    return f"""
<div class="card">
  {card_img(image, title, _BUILD_DATE_STR)}
  <div class="card-body">
    <div class="card-meta">arXiv:{pid} · 论文精读</div>
    <h3><a href="{url}" target="_blank">{title}</a></h3>
    <p style="color:#ccc;">{p.get('problem', '')}</p>
    {render_summary_pro(p.get('summary_pro', ''))}
    <div class="tech-block">
      <div class="row"><span class="tech">⚙️ 方法：</span>{p.get('method', '')}</div>
      <div class="row"><span class="tradeoff">⚖️ 取舍：</span>{p.get('tradeoff', '') or p.get('cost', '')}</div>
      <div class="row"><span class="highlight">📊 效果：</span>{p.get('result', '')}</div>
      <div class="row"><span class="author">🏢 团队：</span>{p.get('team', '')}</div>
    </div>
  </div>
</div>"""


def render_news_card(n: dict) -> str:
    """news 卡片 (跟 v3 一致, tier/source/insight 字段由 patch_state 映射)"""
    title = n.get("title", "")
    link = n.get("link", "#")
    summary = n.get("summary") or n.get("title", "")
    insight = n.get("insight", "")
    tier = n.get("tier", 2)
    source = n.get("source", "新闻")
    lang = n.get("lang", "cn")
    image = n.get("image", "")
    is_anchor = n.get("is_anchor", False)
    anchor_badge = " 🔥" if is_anchor else ""
    body = f'<p style="color:#ccc;">{summary}</p>'
    if insight:
        body += f'<p style="color:#8b949e;font-size:13px;">💡 {insight}</p>'
    return f"""
<div class="card">
  {card_img(image, title, _BUILD_DATE_STR)}
  <div class="card-body">
    <div class="card-meta">[{source}] {tier}级信源 · {lang}{anchor_badge}</div>
    <h3><a href="{link}" target="_blank">{title}</a></h3>
    {body}
    <div class="source">来源：{source}</div>
  </div>
</div>"""


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI Infra 洞察日报 · {date_str}</title>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: -apple-system, 'PingFang SC', 'Microsoft YaHei', sans-serif; background: #0d1117; color: #e6edf3; padding: 20px; }}
.container {{ max-width: 900px; margin: 0 auto; }}
header {{ padding: 24px 0; border-bottom: 1px solid #21262d; margin-bottom: 24px; }}
header h1 {{ font-size: 24px; font-weight: 700; margin-bottom: 8px; }}
header .sub {{ color: #8b949e; font-size: 14px; }}
.stats {{ display: flex; gap: 24px; font-size: 14px; color: #8b949e; margin-top: 16px; }}
.stat {{ background: #161b22; border: 1px solid #30363d; border-radius: 10px; padding: 12px 18px; }}
.stat span {{ color: #58a6ff; font-weight: 700; font-size: 20px; margin-right: 4px; }}
.stat.biz span {{ color: #ffd43b; }}
.stat.paper span {{ color: #79c0ff; }}
h2 {{ font-size: 16px; color: #e6edf3; margin: 32px 0 16px; padding-bottom: 8px; border-bottom: 1px solid #21262d; }}
.card {{ background: #161b22; border: 1px solid #30363d; border-radius: 12px; padding: 0; margin-bottom: 20px; overflow: hidden; }}
.card img {{ width: 100%; aspect-ratio: 16/9; object-fit: cover; display: block; background: #21262d; }}
.card-body {{ padding: 16px 20px 18px; }}
.card-meta {{ font-size: 12px; color: #8b949e; margin-bottom: 8px; }}
.card h3 {{ font-size: 16px; font-weight: 600; margin-bottom: 8px; line-height: 1.4; }}
.card h3 a {{ color: #58a6ff; text-decoration: none; }}
.card h3 a:hover {{ text-decoration: underline; }}
.card p {{ font-size: 14px; color: #c9d1d9; line-height: 1.6; margin-bottom: 8px; }}
.card .source {{ color: #6e7681; font-size: 12px; margin-top: 4px; }}
.tech-block {{ background: #0d1117; border-radius: 8px; padding: 12px 14px; margin-top: 10px; font-size: 13px; line-height: 1.7; }}
.tech-block .row {{ margin-bottom: 4px; }}
.tech-block .row:last-child {{ margin-bottom: 0; }}
.tech {{ color: #79c0ff; }}
.tradeoff {{ color: #d2a8ff; }}
.highlight {{ color: #7ee787; }}
.author {{ color: #ffa657; }}
footer {{ text-align: center; padding: 32px 0; color: #6e7681; font-size: 12px; }}
</style>
</head>
<body>
<div class="container">
<header>
  <h1>🏗️ AI Infra 洞察日报</h1>
  <div class="sub">{date_str} · 覆盖芯片 + 集群 + 光模块 + arXiv Infra 论文</div>
  <div class="stats">
    <div class="stat biz">🏢 <span>{news_count}</span> 条 AI Infra 公司动态</div>
    <div class="stat paper">📄 <span>{paper_count}</span> 篇 arXiv Infra 论文精读</div>
  </div>
</header>

<section>
<h2>🏢 AI Infra 商业新闻</h2>
{news_items}
</section>

<section>
<h2>📄 arXiv Infra 论文深度解读</h2>
{paper_items}
</section>

<footer>
  <p>Generated by Hermes Agent · AI Infra Daily Report</p>
  <p>https://github.com/{repo_owner}/{repo_name}</p>
  <p>{generated_at}</p>
</footer>
</div>
</body>
</html>"""


def main():
    today = datetime.now()
    weekday_cn = "一二三四五六日"[today.weekday()]
    date_str = f"{today.year}年{today.month}月{today.day}日 · 周{weekday_cn}"
    global _BUILD_DATE_STR
    _BUILD_DATE_STR = today.strftime("%Y-%m-%d")

    # 1. 加载数据 (兼容 {date, items: [...]} 和直接 list 两种 schema)
    def _load(name):
        d = json.loads((STATE_DIR / name).read_text(encoding="utf-8"))
        return d.get("items", d) if isinstance(d, dict) else d
    # 优先读 *_html_ready.json (字段已映射到 build_html 期望)
    def _load_ready(name_html, name_raw):
        p = STATE_DIR / name_html
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        return _load(name_raw)
    news = _load_ready("news_html_ready.json", "news_items_v2.json")
    papers = _load_ready("paper_html_ready.json", "paper_summaries_v2.json")

    # 1.5. 配图必出项校验 (只校验 pass 的——discard 不渲染不需图)
    quota_exhausted = False
    is_ready_schema = isinstance(news, list) and len(news) > 0 and "verdict" not in news[0]
    news_pred = (lambda x: True) if is_ready_schema else (lambda x: x.get("verdict") == "pass")
    for name, items, predicate in [
        ("news", news, news_pred),
        ("papers", papers, lambda x: True),
    ]:
        if isinstance(items, dict) and items.get("_quota_exhausted"):
            quota_exhausted = True
            continue
        miss = [i for i, x in enumerate(items) if predicate(x) and not x.get("image")]
        if miss and not quota_exhausted:
            print(f"❌ {name}: {len(miss)} 条 pass 缺 image（idx={miss}）")
            print("   配图是必出项，请先跑 scripts/gen_images.py")
            print("   除非额度耗尽，可在 state 文件加 '_quota_exhausted': true 字段绕过")
            return 1
    if quota_exhausted:
        print("⚠️  配图额度耗尽，0 图出报（飞书消息需说明）")

    # 2. 过滤有效条目 (兼容新旧 schema)
    valid_papers = [p for p in papers if p.get("id") and p.get("title")]
    if is_ready_schema:
        valid_news = [n for n in news if n.get("title")]
    else:
        valid_news = [n for n in news if n.get("verdict") == "pass" and n.get("title")]

    # 3. 排序：新闻按 tier 升序、is_anchor 优先
    valid_news.sort(key=lambda n: (n.get("tier", 2), not n.get("is_anchor", False)))

    # 4. 渲染卡片 (无 OSS 段)
    paper_html = "\n".join(render_paper_card(p) for p in valid_papers)
    news_html = "\n".join(render_news_card(n) for n in valid_news)

    # 5. 填模板
    html = HTML_TEMPLATE.format(
        date_str=date_str,
        news_count=len(valid_news),
        paper_count=len(valid_papers),
        news_items=news_html,
        paper_items=paper_html,
        repo_owner=REPO_OWNER,
        repo_name=REPO_NAME,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )

    # 6. 写文件
    date_hyphen = today.strftime("%Y-%m-%d")
    date_compact = today.strftime("%Y%m%d")
    out_files = [
        OUTPUT_DIR / f"daily_{date_hyphen}.html",
        OUTPUT_DIR / f"daily_{date_compact}.html",
    ]
    for out in out_files:
        out.write_text(html, encoding="utf-8")
        print(f"✅ Wrote {out} ({out.stat().st_size} bytes)")

    # 7. 验收
    actual_cards = html.count('class="card"')
    print(f"\n📊 验收:")
    print(f"   顶部 NEWS={len(valid_news)} PAPER={len(valid_papers)}")
    print(f"   实际渲染 card={actual_cards}")
    print(f"   {'=' if (len(valid_news)+len(valid_papers)) == actual_cards else '!='} 顶部数字 vs 实际渲染")
    return 0


if __name__ == "__main__":
    sys.exit(main())