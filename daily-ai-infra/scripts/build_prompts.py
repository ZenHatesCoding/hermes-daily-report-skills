"""AI Infra 日报配图 prompt 构造（从 state 读 image_keywords）。

Fork 自 daily-report-pipeline/scripts/build_prompts.py, 改动:
  1. STATE_DIR 指向 daily-ai-infra/state
  2. 删 OSS 模块 (build_oss_prompts)
  3. 加 AI infra 关键词 → 实物隐喻 (cluster / optical / GPU / interconnect)

用法:
    python scripts/build_prompts.py [DATE]
    DATE 默认今天 (YYYY-MM-DD)

输入:
    state/news_items_v2.json   (verdict='pass' 才参与)
    state/paper_summaries_v2.json

输出:
    C:/Users/ZhenpingXing/AppData/Local/Temp/image_prompts_<DATE>.json

核心规则:
1. prompt 骨架必须从 content 抽实体词,不用通用修饰词
2. 关键词 → 实物隐喻（避免假流程图/曲线图）
3. 多行强势 "no text" 约束（避免 MiniMax image-01 出乱码文字）
4. 末尾加"no diagrams / no charts / no graphs"（避免假专业图）
"""
import json
import sys
from pathlib import Path
from datetime import datetime

STATE_DIR = Path("C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-ai-infra/state")
TEMP_DIR = Path("C:/Users/ZhenpingXing/AppData/Local/Temp")

# 通用尾部"no X"约束（写一遍不够,多行强势措辞）
NO_X_SUFFIX = (
    "Abstract photorealistic scene, soft cinematic lighting, painterly style, "
    "no text whatsoever, no logos, no letters, no characters, no symbols, "
    "no watermark, no captions, no labels, no annotations, "
    "no diagrams, no charts, no graphs, no flowcharts, "
    "no equations, no formulas, no pseudocode, no data visualization. 16:9"
)

# AI Infra 关键词 → 实物隐喻（避免假流程图/曲线图）
# 涵盖: 算子 / 框架 / 编译 / GPU 效率 / 推理引擎 / 集群 / 跨数据中心 / 存算分离 / PD 分离
KEYWORD_TO_OBJECT = {
    # 第 1 类: 算子 / 框架 / 编译
    "GPU": "geometric silicon wafer",
    "kernel": "interlocking gear assembly",
    "kernel fusion": "fused blade assembly",
    "FlashAttention": "blazing blade assembly",
    "GEMM": "matrix multiplication lattice",
    "GEMM optimization": "matrix multiplication lattice",
    "tensor parallelism": "split-blade assembly",
    "pipeline parallelism": "conveyor belt",
    "expert parallelism": "branching expert network",
    "MoE": "branching expert network",
    "MoE routing": "branching expert network",
    "all-to-all": "interconnected web of nodes",
    "speculative decoding": "speculative mirror pair",
    "speculative": "speculative mirror pair",
    "EAGLE": "speculative mirror pair",
    "Medusa": "speculative mirror pair",
    "inference engine": "engine block",
    "vLLM": "engine block",
    "SGLang": "engine block",
    "TensorRT-LLM": "engine block",
    "TGI": "engine block",
    "LMDeploy": "engine block",
    "quantization": "compacted crystal",
    "FP8": "compacted crystal",
    "INT8": "compacted crystal",
    "INT4": "compacted crystal",
    "KV cache": "memory stack",
    "paged attention": "memory stack",
    "Triton": "compiler workbench",
    "TVM": "compiler workbench",
    "MLIR": "compiler workbench",
    "XLA": "compiler workbench",
    "compiler": "compiler workbench",
    "graph optimization": "streamlined flow diagram",
    "framework": "framework scaffolding",
    "DeepSpeed": "framework scaffolding",
    "Megatron-LM": "framework scaffolding",
    "PyTorch": "framework scaffolding",
    "roofline model": "performance ceiling",
    "profiling": "measuring instrument",
    "nsys": "measuring instrument",
    "bottleneck analysis": "narrow bottleneck",
    # 第 2 类: GPU 效率优化
    "HBM": "stacked translucent slabs",
    "HBM3e": "stacked translucent slabs",
    "HBM4": "stacked translucent slabs",
    "memory bandwidth": "parallel pipelines",
    "compute": "glowing crystal block",
    "tensor core": "intersecting beams",
    "Blackwell": "obsidian monolith",
    "Hopper": "glowing crystal block",
    "Ascend": "crimson monolith",
    "TPU": "glowing crystal block",
    "chiplet": "interlocking puzzle pieces",
    "activation checkpointing": "memory checkpoint vault",
    "gradient checkpointing": "memory checkpoint vault",
    "recomputation": "rewound tape",
    "memory pool": "shared resource pool",
    "pipeline bubble": "conveyor belt with gap",
    "1F1B": "conveyor belt with gap",
    "ZB-H1": "conveyor belt with gap",
    "interleaved": "woven belt pattern",
    "comm-compute overlap": "interleaved machinery",
    "comm-computation overlap": "interleaved machinery",
    "fused all-reduce": "merged blade assembly",
    "training stability": "stable platform",
    "mixed precision": "dual-scale crystal",
    "sparsity": "perforated metal sheet",
    "structured sparsity": "perforated metal sheet",
    "2:4 sparsity": "perforated metal sheet",
    "GEMM autotuning": "tuned machinery",
    "memory hierarchy": "layered translucent slabs",
    "register": "small fast drawer",
    "SRAM": "translucent slab layer",
    # 第 3 类: 跨数据中心 / 系统层
    "optical": "luminous fiber strands",
    "optical interconnect": "luminous fiber strands",
    "optical transceiver": "luminous fiber strands",
    "800G": "luminous fiber strands",
    "1.6T": "luminous fiber strands",
    "CPO": "luminous embedded chips",
    "silicon photonics": "luminous embedded chips",
    "pluggable optics": "modular fiber ports",
    "DSP": "signal processing tower",
    "co-packaged optics": "embedded chip cluster",
    "linear pluggable optics": "modular fiber ports",
    "LPO": "modular fiber ports",
    "NVLink": "bridging arches",
    "NVSwitch": "junction hub",
    "PCIe": "bridging arches",
    "RoCE": "threading fabric",
    "RDMA": "low-latency fiber thread",
    "InfiniBand": "interconnected fiber web",
    "Ethernet": "interconnected fiber web",
    "fabric": "interlocking fabric panels",
    "topology": "network of glowing nodes",
    "rail-optimized": "linear fiber array",
    "fat-tree": "branching tree of nodes",
    "Dragonfly+": "interconnected satellite web",
    "cluster": "constellation of glowing nodes",
    "data center": "vast server hall",
    "rack-scale": "stacked tower racks",
    "Scale-up": "cluster of glowing nodes",
    "Scale-out": "constellation of glowing nodes",
    "Scale-across": "interconnected city of nodes",
    "training cluster": "constellation of glowing nodes",
    "inference cluster": "constellation of glowing nodes",
    "GPU cluster": "constellation of glowing nodes",
    "tier-4 data center": "vast server hall",
    "liquid cooling": "flowing coolant channels",
    "power density": "concentrated energy beams",
    "transformer": "metallic tower",
    "geo-distributed": "interconnected city of nodes",
    "cross-data-center": "interconnected city of nodes",
    "wide-area network": "interconnected city of nodes",
    "WAN": "interconnected city of nodes",
    "gradient compression": "compacted signal stream",
    "straggler tolerance": "fault-tolerant fabric",
    "elastic training": "expandable fabric panels",
    "job scheduling": "traffic control tower",
    "job scheduler": "traffic control tower",
    "gang scheduling": "synchronized fleet",
    "fair scheduling": "balanced scales",
    "preemption": "interruptible lane",
    "K8s": "container orchestration hub",
    "Kubernetes": "container orchestration hub",
    "decoupled storage-compute": "separated compute and storage",
    "disaggregated storage": "separated compute and storage",
    "object storage": "vast data warehouse",
    "S3": "vast data warehouse",
    "prefill-decode disaggregation": "two separated engine halls",
    "PD disaggregation": "two separated engine halls",
    "prefill": "input processing engine",
    "decode": "output generation engine",
    "data parallelism": "parallel pipeline",
    "DDP": "parallel pipeline",
    "ZeRO": "sharded memory pool",
    "FSDP": "sharded memory pool",
    "sharded data parallel": "sharded memory pool",
    "checkpoint": "snapshot vault",
    "checkpointing": "snapshot vault",
    "fault tolerance": "redundant safety nets",
    "fault recovery": "redundant safety nets",
    "multi-tenant": "shared resource pool",
    "MIG": "partitioned GPU",
    "MPS": "shared GPU slices",
    "GPU sharing": "shared GPU slices",
    "time-slicing": "time-shared lane",
    "serving system": "service station",
    "request routing": "service routing network",
    "dynamic batching": "dynamic batch processor",
    "SLO-aware": "precision timing tower",
    "dataloader": "data feeding system",
    "prefetch": "preloaded cache",
    "shuffle": "shuffled deck of cards",
    "distributed sampler": "distributed card shuffler",
    "scheduler": "traffic control tower",
    "resource allocation": "resource pool",
}


def to_objects(kw: str) -> str:
    """把抽象关键词替换成实物隐喻。保留未匹配的原始词。"""
    parts = [p.strip() for p in kw.split(",") if p.strip()]
    out = []
    for p in parts:
        replaced = KEYWORD_TO_OBJECT.get(p.lower(), None)
        if replaced is None:
            # 子串匹配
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
        prompt = f"Editorial illustration: {kw}, {vendor}. {NO_X_SUFFIX}"
        out.append({
            "id": f"news_items_v2_{date}_{i:02d}",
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
        # paper 类: 关键词 → 实物隐喻
        kw_obj = to_objects(kw)
        prompt = f"Abstract photorealistic scene inspired by {kw_obj}. {NO_X_SUFFIX}"
        out.append({
            "id": f"paper_summaries_v2_{date}_{i:02d}",
            "title": p.get("title", ""),
            "prompt": prompt,
        })
    if missing:
        print(f"⚠️  {len(missing)} paper items missing image_keywords:")
        for i, t in missing:
            print(f"    [{i:02d}] {t}")
    return out


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else datetime.now().strftime("%Y-%m-%d")
    prompts = build_news_prompts(date) + build_paper_prompts(date)

    if not prompts:
        print("❌ 0 prompts — 全 state 都没 image_keywords,需要派 1 个 LLM 补抽 subagent")
        sys.exit(1)

    out = TEMP_DIR / f"image_prompts_{date}.json"
    out.write_text(json.dumps(prompts, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✅ Wrote {len(prompts)} prompts to {out}")
    print(f"   News: {len(build_news_prompts(date))}, Paper: {len(build_paper_prompts(date))}")


if __name__ == "__main__":
    main()