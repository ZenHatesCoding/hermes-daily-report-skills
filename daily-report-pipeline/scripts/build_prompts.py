"""v3 配图 prompt 构造（从 state 读 image_keywords,套 content-keyword-extraction 模板）。

用法：
    python scripts/build_prompts.py [DATE]
    DATE 默认今天 (YYYY-MM-DD)

输入：
    state/news_items_v2.json   (verdict='pass' 才参与)
    state/paper_summaries_v2.json
    state/oss_summaries_v2.json

输出：
    C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_<DATE>.json

降级：
    - image_keywords 缺失/空 → 主对话 LLM 补抽(脚本只报警,不硬编码通用模板)
    - 全 state 没 keywords → 报警退出,提示派 1 个 LLM 补抽 subagent

核心规则（v3 第 6 期 2026-06-05 沉淀）：
1. prompt 骨架必须从 content 抽实体词,不用通用修饰词
2. 关键词 → 实物隐喻（避免假流程图/曲线图）
3. 多行强势 "no text" 约束（避免 MiniMax image-01 出乱码文字）
4. 末尾加"no diagrams / no charts / no graphs"（避免假专业图）
"""
import json
import sys
from pathlib import Path
from datetime import datetime

STATE_DIR = Path("C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-report-pipeline/state")
TEMP_DIR = Path("C:/Users/ZhenpingXing/AppData/Local/Temp")

# 通用尾部"no X"约束（写一遍不够,多行强势措辞）
NO_X_SUFFIX = (
    "Abstract photorealistic scene, soft cinematic lighting, painterly style, "
    "no text whatsoever, no logos, no letters, no characters, no symbols, "
    "no watermark, no captions, no labels, no annotations, "
    "no diagrams, no charts, no graphs, no flowcharts, "
    "no equations, no formulas, no pseudocode, no data visualization. 16:9"
)

# 关键词 → 实物隐喻（避免假流程图/曲线图）
KEYWORD_TO_OBJECT = {
    # Paper
    "streaming": "flowing river",
    "pipeline": "conveyor belt",
    "sparse recovery": "scattered points",
    "sparse": "scattered points",
    "subset": "scattered points",
    "counterfactual": "mirror pair",
    "multi-agent": "group of figures",
    "feedback": "returning arrow",
    "loop": "circular path",
    "attribution": "spotlight",
    "graph": "network of dots",
    "tree": "branching tree silhouette",
    "signal": "fluid stream",
    "waveform": "sound wave",
    "reasoning": "winding path",
    "training data": "stack of books",
    "benchmark": "scoreboard",
    "evaluation": "measuring tape",
    "audio-language": "speaker with waveform",
    "multimodal": "split-screen scene",
    "tool use": "hand picking tool",
    "imitation learning": "two figures in tandem",
    "reverse reward": "flipped scale",
    "intervention": "key turning lock",
    "test-time": "compass dial",
    # OSS
    "OCR": "open book",
    "RAG": "filing cabinet",
    "MCP server": "lock with key",
    "VTuber": "anime avatar with mic",
    "Live2D": "anime avatar with mic",
    "TTS": "speaker with sound waves",
    "OCR": "open book",
    "document": "open book",
    "table extraction": "grid of papers",
    "SDK": "toolbox",
    "agent": "figure at desk",
    "physical AI": "factory robot",
    "robotics": "factory robot",
    "autonomous driving": "car on open road",
    "simulation": "dome over cityscape",
    "podcast": "microphone with sound waves",
    "voice assistant": "microphone with sound waves",
    "avatar": "anime portrait",
    "NotebookLM alternative": "open book with headset",
    "code understanding": "magnifying glass on book",
    "token compression": "compacted book",
    "middleware": "pipeline junction",
    "MCP": "lock with key",
    "PDF": "document stack",
    "LLM context compression": "compacted book",
}


def to_objects(kw: str) -> str:
    """把抽象关键词替换成实物隐喻。保留未匹配的原始词。"""
    parts = [p.strip() for p in kw.split(",") if p.strip()]
    out = []
    for p in parts:
        replaced = KEYWORD_TO_OBJECT.get(p.lower(), None)
        if replaced is None:
            # 尝试子串匹配
            replaced = next((v for k, v in KEYWORD_TO_OBJECT.items() if k in p.lower()), p)
        out.append(replaced)
    return ", ".join(out)


def load_state(name: str):
    """读取 state 文件,兼容 {date, items: [...]} 和直接 list 两种 schema。"""
    p = STATE_DIR / f"{name}.json"
    if not p.exists():
        return []
    data = json.load(open(p, encoding="utf-8"))
    if isinstance(data, dict):
        return data.get("items", [])
    return data


def _kw_to_str(kw) -> str:
    """兼容 list / str 两种 image_keywords 格式。"""
    if isinstance(kw, list):
        return ", ".join(str(x).strip() for x in kw if str(x).strip())
    return (kw or "").strip()


def build_news_prompts(date: str) -> list:
    items = load_state("news_items_v2")
    out = []
    missing = []
    for i, n in enumerate(items):
        if n.get("verdict") != "pass":
            continue
        kw = _kw_to_str(n.get("image_keywords"))
        if not kw:
            missing.append((i, n.get("title", "")[:50]))
            continue
        vendor = n.get("vendor", "").strip()
        # news 类: 用原 keywords (专有名词/动作词已经是实体,不需要再转实物)
        # 但末尾必须加多行 no X
        prompt = f"Editorial illustration: {kw}, {vendor}. {NO_X_SUFFIX}"
        out.append({
            "id": f"news_items_v2_{date}_{i:02d}",  # 加日期(避免跨日重跑覆盖)
            "title": n.get("title", ""),
            "prompt": prompt,
        })
    if missing:
        print(f"⚠️  {len(missing)} news items missing image_keywords:")
        for i, t in missing:
            print(f"    [{i:02d}] {t}")
    return out


def build_paper_prompts(date: str) -> list:
    items = load_state("paper_summaries_v2")
    out = []
    missing = []
    for i, p in enumerate(items):
        kw = _kw_to_str(p.get("image_keywords"))
        if not kw:
            missing.append((i, p.get("title", "")[:50]))
            continue
        # paper 类: 关键词 → 实物隐喻 (避免假流程图/曲线图)
        kw_obj = to_objects(kw)
        prompt = f"Abstract photorealistic scene inspired by {kw_obj}. {NO_X_SUFFIX}"
        out.append({
            "id": f"paper_summaries_v2_{date}_{i:02d}",  # 加日期
            "title": p.get("title", ""),
            "prompt": prompt,
        })
    if missing:
        print(f"⚠️  {len(missing)} paper items missing image_keywords:")
        for i, t in missing:
            print(f"    [{i:02d}] {t}")
    return out


def build_oss_prompts(date: str) -> list:
    items = load_state("oss_summaries_v2")
    out = []
    missing = []
    for i, o in enumerate(items):
        kw = _kw_to_str(o.get("image_keywords"))
        name = o.get("name", "").strip()
        if not kw:
            missing.append((i, name))
            continue
        # oss 类: 关键词 → 实物隐喻
        kw_obj = to_objects(kw)
        prompt = f"Abstract photorealistic scene inspired by {name}, {kw_obj}. {NO_X_SUFFIX}"
        out.append({
            "id": f"oss_summaries_v2_{date}_{i:02d}",  # 加日期
            "title": name,
            "prompt": prompt,
        })
    if missing:
        print(f"⚠️  {len(missing)} oss items missing image_keywords:")
        for i, t in missing:
            print(f"    [{i:02d}] {t}")
    return out


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else datetime.now().strftime("%Y-%m-%d")
    prompts = build_news_prompts(date) + build_paper_prompts(date) + build_oss_prompts(date)

    if not prompts:
        print("❌ 0 prompts — 全 state 都没 image_keywords,需要派 1 个 LLM 补抽 subagent")
        sys.exit(1)

    out = TEMP_DIR / f"image_prompts_{date}.json"
    out.write_text(json.dumps(prompts, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✅ Wrote {len(prompts)} prompts to {out}")
    print(f"   News: {len(build_news_prompts(date))}, Paper: {len(build_paper_prompts(date))}, OSS: {len(build_oss_prompts(date))}")


if __name__ == "__main__":
    main()
