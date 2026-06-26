#!/usr/bin/env python
# fix_json_quotes.py - 6/24 issue26b 沉淀, JSON 大白话双引号坑自动化修复
#
# 现象: 写 paper state summary_zh 大白话版时, 用了英文 "参数" / "对话上下文" 这种
#       引号会破坏 JSON 字符串边界 (write_file 后报 "Expecting ',' delimiter")
# 修法: 自动把所有英文 ASCII 双引号 (除 JSON 语法边界) 换成中文 「」 或 全角 ""。
#       由于 "参数" 通常成对出现, 默认规则: 在 summary_zh 字段内, 出现成对的英文双引号
#       时, 第 1 个换「, 第 2 个换」, 第 3 个换「, 第 4 个换」 ... (交替)
#
# 用法:
#   python scripts/fix_json_quotes.py state/paper_summaries_v2.json
#   python scripts/fix_json_quotes.py state/paper_summaries_v2.json --dry-run
#   python scripts/fix_json_quotes.py state/news_items_v2.json
#
# 安全: --dry-run 只打印不写; 没传文件报红; 修复后必跑 json.load() 验有效性
#
# 跟 daily-ai-infra/references/字段定义.md "论文 summary 通俗规则" JSON 双引号坑 段同档

import json
import re
import sys
from pathlib import Path


def fix_quotes_in_value(value: str) -> str:
    """把 value (已经是 Python str) 里的英文 ASCII 双引号换成中文「」交替

    规则: 第一个 " 换 「, 第二个 " 换 」, 第三个 " 换 「, ... (交替)
    """
    if not value or '"' not in value:
        return value
    result = []
    in_pair = 0  # 0 = 期望「, 1 = 期望」
    for ch in value:
        if ch == '"':
            if in_pair == 0:
                result.append('「')
                in_pair = 1
            else:
                result.append('」')
                in_pair = 0
        else:
            result.append(ch)
    return ''.join(result)


def fix_state_file(path: Path, dry_run: bool = False) -> int:
    """修复 state JSON 里的英文双引号, 返回修改字段数"""
    try:
        raw = path.read_text(encoding='utf-8')
    except FileNotFoundError:
        print(f"❌ 文件不存在: {path}")
        return 0

    # 先尝试 parse, 如果 OK 就不需要修
    try:
        json.loads(raw)
        print(f"✅ {path.name} 已经是 valid JSON, 不需要修复")
        return 0
    except json.JSONDecodeError as e:
        print(f"⚠️  {path.name} JSON 解析失败 (line {e.lineno} col {e.colno}): {e.msg}")
        print(f"   尝试自动修复...")

    # 用 regex 逐字段修复: 匹配 "summary_zh": "...." 这种 key: value pair
    # strategy: 找到所有 "summary_zh" 字段, 把内层 value 的英文双引号替换
    fixed_count = 0

    # 简单方案: 找到 "<field>": "<value>" 模式, 用 stack 配对引号边界
    # 复杂方案: 完整 Python JSON repair 库; 简单方案覆盖 issue26b 80% 场景 (key=summary_zh)

    TARGET_FIELDS = ['summary_zh', 'summary', 'problem', 'insight', 'desc', 'desc_zh']
    new_raw = raw

    for field in TARGET_FIELDS:
        # 匹配 "field": "..."  模式 (假设内层不含未转义 "  )
        # 使用非贪婪 + 容忍复杂引号: 用 "field": "(.*?)(?<!\\)\"(?=\s*[,}\]])" 难写
        # 实用: 找出 "field": 之后到下一个 , 或 } 或 ] 之间 (允许内层有未转义 ")
        # 简化: 用 literal "field": 然后算括号

        pattern = re.compile(rf'"{field}":\s*"', re.MULTILINE)
        for m in pattern.finditer(new_raw):
            value_start = m.end()  # 第 1 个 " 之后的位置
            # 从 value_start 扫描, 找真正 JSON 边界 (下一个 " 后跟空白 + , } ] 或 EOF)
            i = value_start
            # 用简单状态机: 找下一个 " 后 0+ 空白 + [,}\]] 或 EOF
            while i < len(new_raw):
                ch = new_raw[i]
                if ch == '\\' and i + 1 < len(new_raw):
                    i += 2  # 跳过转义
                    continue
                if ch == '"':
                    # 看后面是不是 JSON 边界
                    j = i + 1
                    while j < len(new_raw) and new_raw[j] in ' \t\n\r':
                        j += 1
                    if j >= len(new_raw) or new_raw[j] in ',}]':
                        # 这是 JSON value 边界
                        # 但中间有英文 " 是 bug - 替换
                        inner_value = new_raw[value_start:i]
                        if '"' in inner_value:
                            fixed_inner = fix_quotes_in_value(inner_value)
                            new_raw = new_raw[:value_start] + fixed_inner + new_raw[i:]
                            fixed_count += 1
                            print(f"   修复 {field} 字段: ...{inner_value[:50]!r}...")
                        break
                i += 1

    # 验证修复后 JSON
    try:
        json.loads(new_raw)
        print(f"✅ 修复后 JSON 有效, 共修复 {fixed_count} 个字段")
    except json.JSONDecodeError as e:
        print(f"❌ 修复后仍无效: line {e.lineno} col {e.colno}: {e.msg}")
        print(f"   建议手动检查或换 json-repair 库")
        return fixed_count

    if not dry_run and fixed_count > 0:
        path.write_text(new_raw, encoding='utf-8')
        print(f"✅ 已写回 {path}")
    elif dry_run:
        print(f"[dry-run] 不写回, 仅显示修复计划")
    return fixed_count


def main():
    if len(sys.argv) < 2:
        print("用法: python fix_json_quotes.py <state.json> [--dry-run]")
        print()
        print("示例:")
        print("  python fix_json_quotes.py state/paper_summaries_v2.json")
        print("  python fix_json_quotes.py state/news_items_v2.json --dry-run")
        print()
        print("背景: 6/24 issue26b, 大白话 summary_zh 字段里英文双引号")
        print("      '参数' / '对话上下文' 破坏 JSON, 自动化替换为「」")
        return 1

    path = Path(sys.argv[1])
    dry_run = '--dry-run' in sys.argv

    if not path.exists():
        print(f"❌ 文件不存在: {path}")
        return 1

    fixed = fix_state_file(path, dry_run=dry_run)
    return 0 if fixed >= 0 else 1


if __name__ == '__main__':
    sys.exit(main())
