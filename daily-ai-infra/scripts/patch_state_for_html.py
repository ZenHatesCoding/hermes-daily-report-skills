#!/usr/bin/env python
"""
patch_state_for_html.py —— 把 ai-infra 写盘用的 state schema 映射到 build_html.py 期望的 schema

Fork 自 daily-report-pipeline/scripts/patch_state_for_html.py, 改动:
  1. src_map 扩 AI infra 公司域名 (nvidia.com / broadcom.com / huawei.com / cambricon.com 等)
  2. tier 1 域名扩 AI infra 厂商 (算力公司 + 光模块公司)
  3. patch_oss() 删除 (ai-infra 没有 OSS 模块)

build_html.py 渲染卡片时用的字段名:
  - news:  link / summary / insight / tier / source / lang / image / is_anchor
  - paper: id / title / image / problem / method / tradeoff / cost / result / team

ai-infra subagent 实际写的字段名:
  - news:  url / source / summary_zh / insight / image
  - paper: arxiv_id / method / result / affiliations / image
"""
import json
from pathlib import Path

SKILL_DIR = Path(__file__).parent.parent
STATE_DIR = SKILL_DIR / "state"


# AI infra 公司域名 → 中文名映射 (tier 1)
# 涵盖: 芯片厂 + 集群/数据中心 + 光模块厂 + 网络/互联厂
AI_INFRA_TIER1 = {
    # 算力芯片厂商
    "nvidia.com": "NVIDIA 官方",
    "nvidianews.nvidia.com": "NVIDIA 官方",
    "blogs.nvidia.com": "NVIDIA 官方",
    "investor.nvidia.com": "NVIDIA IR",
    "broadcom.com": "Broadcom 官方",
    "amd.com": "AMD 官方",
    "amd-investor.com": "AMD IR",
    "intel.com": "Intel 官方",
    "qualcomm.com": "Qualcomm 官方",
    # 中国算力芯片
    "huawei.com": "华为官方",
    "consumer.huawei.com": "华为官方",
    "support.huawei.com": "华为官方",
    "hisilicon.com": "海思官方",
    "cambricon.com": "寒武纪官方",
    "metax-tech.com": "沐曦官方",
    "mthreads.com": "摩尔线程官方",
    "iluvatar.com": "天数智芯官方",
    "enflame-tech.com": "燧原官方",
    "birentech.com": "壁仞科技官方",
    "corigine.com": "芯启源官方",
    # 光模块 / 光器件
    "innolight.com": "中际旭创官方",
    "eoptolink.com": "新易盛官方",
    "tianfu-tech.com": "天孚通信官方",
    "hgtech.com.cn": "华工科技官方",
    "hisense-broadband.com": "海信宽带官方",
    "coherent.com": "Coherent 官方",
    "lumentum.com": "Lumentum 官方",
    "broadcominc.com": "Broadcom 官方",
    # 集群 / 数据中心 / 云算力
    "coreweave.com": "CoreWeave 官方",
    "lambdalabs.com": "Lambda Labs 官方",
    "together.ai": "Together AI 官方",
    "crusoe.ai": "Crusoe 官方",
    "oracle.com": "Oracle 官方",
    "switch.com": "Switch 官方",
    "equinix.com": "Equinix 官方",
    # 网络 / 互联
    "arista.com": "Arista 官方",
    "marvell.com": "Marvell 官方",
    "cisco.com": "Cisco 官方",
}

# AI infra 公司域名 → 中文名映射 (tier 2, 行业媒体/分析)
AI_INFRA_TIER2 = {
    "reuters.com": "Reuters",
    "bloomberg.com": "Bloomberg",
    "ft.com": "Financial Times",
    "wsj.com": "WSJ",
    "technologyreview.com": "MIT Tech Review",
    "semianalysis.com": "SemiAnalysis",
    "tomshardware.com": "Tom's Hardware",
    "anandtech.com": "AnandTech",
    "theinformation.com": "The Information",
    "thelec.com": "The Elec",
    "thelec.net": "The Elec",
    "digitimes.com": "DigiTimes",
    "qbitai.com": "量子位",
    "36kr.com": "36 氪",
    "jiqizhixin.com": "机器之心",
    "leiphone.com": "雷锋网",
}


def _resolve_source(source_en: str) -> tuple[str, int]:
    """根据 source 域名/字符串返回 (中文名, tier)"""
    s = source_en.lower()
    # tier 1: 公司官方
    for dom, zh in AI_INFRA_TIER1.items():
        if dom in s:
            return zh, 1
    # tier 2: 行业媒体/分析
    for dom, zh in AI_INFRA_TIER2.items():
        if dom in s:
            return zh, 2
    # 兜底: 原文 + tier 3
    return source_en or "新闻", 3


def patch_news(items: list) -> list:
    """news: 字段映射
    v3 字段 → build_html 字段
    url → link
    summary_zh → summary
    insight (LLM 写的判断分析) → insight (不截断, 不算)
    """
    out = []
    for n in items:
        if n.get("verdict") != "pass":
            continue
        source_en = n.get("source", "")
        source_zh, tier = _resolve_source(source_en)
        out.append({
            "id": n.get("id", ""),
            "title": n.get("title", ""),
            "link": n.get("url", "#"),
            "summary": n.get("summary_zh", ""),
            "insight": n.get("insight", ""),  # 6/23+ 直接读 state.insight 字段
            "tier": tier,
            "source": source_zh,
            "lang": "cn",
            "image": n.get("image", ""),
            "is_anchor": n.get("is_anchor", False),
        })
    return out


def patch_paper(items: list) -> list:
    """paper: 字段映射
    v3 字段 → build_html 字段
    arxiv_id → id (显示真实 arxiv_id, 不是 p01-p05)
    summary_zh → problem (全文, 不脚本预截)
    method → method (LLM 直写)
    result → result (LLM 直写)
    authors + affiliations → team
    """
    out = []
    for p in items:
        # method 字段 (6/22+ LLM 直写) + 兼容 6/17-6/21 key_findings[0]
        if p.get("method"):
            method = p["method"]
        else:
            kf = p.get("key_findings", [])
            method = kf[0] if kf else ""
        # result 字段 (6/22+ LLM 直写) + 兼容 key_findings[1:3]
        if p.get("result"):
            result = p["result"]
        else:
            kf = p.get("key_findings", [])
            if len(kf) >= 2:
                result = " · ".join(kf[1:3])
            else:
                result = ""
        # problem = summary_zh 全文 (不脚本预截, 6/22 永久修)
        problem = p.get("summary_zh", "")
        # summary_pro = 6/24 issue26 用户原话"论文分析部分可以再通俗"
        # problem 是大白话版, summary_pro 是专业版 (HTML 折叠显示)
        summary_pro = p.get("summary_pro", "")
        # team = authors + affiliations (6/23 读 state 字段, 不写死 dict)
        authors = p.get("authors", "")
        affil = p.get("affiliations", "")
        team = f"{authors} → {affil}" if affil else authors
        out.append({
            "id": p.get("arxiv_id", "") or p.get("id", ""),
            "arxiv_id": p.get("arxiv_id", ""),
            "title": p.get("title", ""),
            "image": p.get("image", ""),
            "problem": problem,
            "method": method,
            "tradeoff": p.get("tradeoff", ""),
            "result": result,
            "team": team,
            "url": p.get("url", ""),
            "summary_pro": summary_pro,
        })
    return out


def main():
    # 加载原始 (新 schema)
    news_raw = json.loads((STATE_DIR / "news_items_v2.json").read_text(encoding="utf-8"))
    paper_raw = json.loads((STATE_DIR / "paper_summaries_v2.json").read_text(encoding="utf-8"))

    items_news = news_raw.get("items", news_raw) if isinstance(news_raw, dict) else news_raw
    items_paper = paper_raw.get("items", paper_raw) if isinstance(paper_raw, dict) else paper_raw

    # 转换 (无 OSS 模块)
    news_html = patch_news(items_news)
    paper_html = patch_paper(items_paper)

    # 写中间文件 (build_html 直接读这些)
    (STATE_DIR / "news_html_ready.json").write_text(
        json.dumps(news_html, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (STATE_DIR / "paper_html_ready.json").write_text(
        json.dumps(paper_html, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"✅ news_html_ready.json: {len(news_html)} cards (pass only)")
    print(f"✅ paper_html_ready.json: {len(paper_html)} cards")
    print()
    print("--- news 抽样 (top 1) ---")
    if news_html:
        print(json.dumps(news_html[0], ensure_ascii=False, indent=2)[:500])
    print("--- paper 抽样 (top 1) ---")
    if paper_html:
        print(json.dumps(paper_html[0], ensure_ascii=False, indent=2)[:500])


if __name__ == "__main__":
    main()