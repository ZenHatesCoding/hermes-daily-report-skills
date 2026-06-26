#!/usr/bin/env python
"""
patch_state_for_html.py —— 把 v3 写盘用的 state schema 映射到 build_html.py 期望的 schema

build_html.py 渲染卡片时用的字段名:
  - news:  link / summary / insight / tier / source / lang / image / is_anchor
  - paper: id / title / image / problem / method / tradeoff / cost / result / team
  - oss:   name / url / platform / image / desc_zh / language / stars / likes

v3 subagent 实际写的字段名:
  - news:  url / source / summary_zh / image
  - paper: key_findings(列表) / tradeoff / image_keywords
  - oss:   repo / url / stars / language / summary_zh / why_it_matters

本脚本把后者映射到前者，不改 build_html.py (因为 v3 13-16 期都依赖新 schema 跑通)。
"""
import json
from pathlib import Path

SKILL_DIR = Path(__file__).parent.parent
STATE_DIR = SKILL_DIR / "state"


def patch_news(items: list) -> list:
    out = []
    for n in items:
        if n.get("verdict") != "pass":
            continue
        # source 中文名映射
        src_map = {
            "openai.com": "OpenAI 官方",
            "anthropic.com": "Anthropic 官方",
            "deepmind.google": "DeepMind 官方",
            "google.com": "Google 官方",
            "technologyreview.com": "MIT Tech Review",
            "huggingface.co": "HuggingFace",
            "verge.com": "The Verge",
            "news.ycombinator.com": "Hacker News",
        }
        source_en = n.get("source", "")
        source_zh = src_map.get(source_en, source_en)
        # tier: deepmind/anthropic/openai 官方=1, MIT TR=2, 其他=3
        if "openai" in source_en or "anthropic" in source_en or "deepmind" in source_en or "google" in source_en:
            tier = 1
        elif "technologyreview" in source_en or "mit" in source_en:
            tier = 2
        else:
            tier = 3
        # insight: 6/23 改: 直接读 state.insight 字段 (LLM 写的判断分析)
        # 历史 (6/22 前) 写法是从 summary 末尾取 150 字按 "。" split 取第 1 句, 但这只是 summary 的尾巴, 不是真正的 insight
        # 6/23 用户骂"灯泡后面的那段文字, 感觉开头的部分都被截掉了"——"开头"指 insight 本该有的开头被截掉, 实际是 summary 尾巴
        insight = n.get("insight", "")
        out.append({
            "id": n.get("id", ""),
            "title": n.get("title", ""),
            "link": n.get("url", "#"),
            "summary": n.get("summary_zh", ""),
            "insight": insight,
            "tier": tier,
            "source": source_zh,
            "lang": "cn",
            "image": n.get("image", ""),  # 已经是 "images/news_items_v2_00.jpg" 形式
            "is_anchor": False,
        })
    return out


def patch_paper(items: list) -> list:
    """paper: build_html 读 problem/method/result/team/state 的 key_findings + tradeoff
    affiliation: 6/17 新增, 从 arXiv PDF 第一页 affiliation block 抓的真实数据
    """
    # 6/23 升级: 读 state 自身的 affiliations 字段 (从 arXiv PDF 主对话独立验证)
    # 历史 (6/17-6/22) 写法是写死 AFFILIATIONS dict, 但 dict 跟 state 不同步会失真
    # 改为读 state 里的 affiliations 字段, 6/22 用户骂「学界熟脸猜作者单位是欺骗」后永久修
    out = []
    for p in items:
        # 6/23 升级: method 直接读 state.method 字段 (6/22 subagent 用 method 字段写 state)
        # 兼容旧 state: 仍支持 key_findings[0] 作为 method 来源
        if p.get("method"):
            method = p["method"]
        else:
            kf = p.get("key_findings", [])
            method = kf[0] if kf else ""
        # result: 6/23 改: 直接读 state.result 字段 (LLM 写的效果数据)
        # 兼容旧 state: 仍支持 key_findings[1:3] join 作为 result 来源
        # 6/23 用户骂"论文分析里面的效果全是空的"——patch 之前走 key_findings 但 state 没这字段, 5/5 全空
        if p.get("result"):
            result = p["result"]
        else:
            kf = p.get("key_findings", [])
            if len(kf) >= 2:
                result = " · ".join(kf[1:3])
            else:
                result = ""
        # problem = 整个 summary_zh 的核心
        problem = p.get("summary_zh", "")
        # summary_pro = 6/24 issue26 用户原话"论文分析部分可以再通俗"
        # problem 是大白话版, summary_pro 是专业版 (HTML 折叠显示)
        summary_pro = p.get("summary_pro", "")
        # 6/22 用户骂「背景那一段都截断了, 后面给我一堆省略号, 你是在表演日报吗」后
        # 永久修：去掉 200 字硬截断, problem 字段直接走 summary_zh 全文 (HTML 卡片用 .card p 样式自然换行, 不需要脚本预截)
        # 历史 (6/22 前) 写法, 保留作为 history 索引 (不删):
        #   if len(problem) > 200:
        #       problem = problem[:200] + "..."   # ← 这行把 5/5 paper 全部截断 + 加 ..., 用户 6/22 骂
        #
        # 5 层 HTML QA 必加: assert '...' not in problem, "❌ problem 字段被截断 (旧 [:200]+'...' bug, 6/22 修)"
        # team = authors + affiliation (6/23 改: 读 state.affiliations 而非硬编码 dict)
        authors = p.get("authors", "")
        affil = p.get("affiliations", "")  # 6/23 改: 从 state 读
        if affil:
            team = f"{authors} → {affil}"
        else:
            team = authors
        out.append({
            "id": p.get("arxiv_id", "") or p.get("id", ""),  # 6/21 升级: 显示真实 arxiv_id (e.g. 2606.20517), 不是 p01
            "arxiv_id": p.get("arxiv_id", ""),
            "title": p.get("title", ""),
            "image": p.get("image", ""),
            "problem": problem,
                        "method": method,
                        "tradeoff": p.get("tradeoff", "") or p.get("cost", ""),
                        "result": result,
                        "team": team,
                        "url": p.get("url", ""),
                        "summary_pro": summary_pro,
        })
    return out


def patch_oss(items: list) -> list:
    out = []
    for o in items:
        url = o.get("url", "")
        is_hf = "huggingface" in url
        platform = "HuggingFace" if is_hf else "GitHub"
        stars = o.get("stars", 0)
        # HF 项目的 stars 字段实际是 likes 数, build_html 走 platform 分支
        out.append({
            "name": o.get("repo", ""),  # state 写 repo, build_html 读 name
            "url": url,
            "platform": platform,
            "image": o.get("image", ""),
            "desc_zh": o.get("summary_zh", ""),  # state 写 summary_zh
            "language": o.get("language", ""),
            "stars": stars if not is_hf else 0,  # GitHub 用 stars
            "likes": stars if is_hf else 0,  # HF 用 likes
        })
    return out


def main():
    # 加载原始 (新 schema)
    news_raw = json.loads((STATE_DIR / "news_items_v2.json").read_text(encoding="utf-8"))
    paper_raw = json.loads((STATE_DIR / "paper_summaries_v2.json").read_text(encoding="utf-8"))
    oss_raw = json.loads((STATE_DIR / "oss_summaries_v2.json").read_text(encoding="utf-8"))

    items_news = news_raw.get("items", news_raw) if isinstance(news_raw, dict) else news_raw
    items_paper = paper_raw.get("items", paper_raw) if isinstance(paper_raw, dict) else paper_raw
    items_oss = oss_raw.get("items", oss_raw) if isinstance(oss_raw, dict) else oss_raw

    # 转换
    news_html = patch_news(items_news)
    paper_html = patch_paper(items_paper)
    oss_html = patch_oss(items_oss)

    # 写中间文件 (build_html 直接读这些)
    (STATE_DIR / "news_html_ready.json").write_text(
        json.dumps(news_html, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (STATE_DIR / "paper_html_ready.json").write_text(
        json.dumps(paper_html, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (STATE_DIR / "oss_html_ready.json").write_text(
        json.dumps(oss_html, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"✅ news_html_ready.json: {len(news_html)} cards (pass only)")
    print(f"✅ paper_html_ready.json: {len(paper_html)} cards")
    print(f"✅ oss_html_ready.json: {len(oss_html)} cards")
    print()
    # 抽样验证
    print("--- news 抽样 ---")
    print(json.dumps(news_html[0], ensure_ascii=False, indent=2)[:500])
    print("--- paper 抽样 ---")
    print(json.dumps(paper_html[0], ensure_ascii=False, indent=2)[:500])
    print("--- oss 抽样 ---")
    print(json.dumps(oss_html[0], ensure_ascii=False, indent=2)[:500])


if __name__ == "__main__":
    main()
