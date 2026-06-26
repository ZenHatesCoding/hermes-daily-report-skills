"""HTML 5 层 + Layer 6/7/8 QA - ai-infra v3 第 2/3 期 6/25/6/26
Fork 自 daily-report-pipeline/scripts/_qa_v22.py, 改 4 处:
  1. h3 regex 改宽松 <h3[^>]*>([\s\S]+?)</h3> (兼容 ai-infra 卡片 <h3><a>title</a></h3> 结构)
  2. expected count 改 11 (6 news + 5 paper, 无 oss)
  3. 删 oss section assert (ai-infra 无 oss)
  4. 加 paper result 字段 assert (Layer 4) + news insight 字段值长度 assert (Layer 8)
"""
import re
import sys

DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-06-26"
html = open(f'output/daily_{DATE}.html', encoding='utf-8').read()

# Layer 1: h3 标题非空 (宽松 regex, 兼容 <h3><a>title</a></h3>)
h3s = re.findall(r'<h3[^>]*>([\s\S]+?)</h3>', html)
empty_h3 = [h for h in h3s if not re.sub(r'<[^>]+>', '', h).strip()]
print(f'Layer 1: h3 数={len(h3s)}, 空 h3={len(empty_h3)}')
assert len(h3s) == 11, f"❌ Layer 1 FAIL: ai-infra 应 11 cards (6 news + 5 paper), got {len(h3s)}"
assert len(empty_h3) == 0, f"❌ Layer 1 FAIL: {len(empty_h3)} 个空 h3"

# Layer 2: img src 路径正确
imgs = re.findall(r'<img src="([^"]+)"', html)
bad_imgs = [i for i in imgs if 'images/images' in i or 'undefined' in i or i.count('/') < 3]
print(f'Layer 2: img 数={len(imgs)}, 坏 src={len(bad_imgs)}')
assert len(imgs) == 11, f"❌ Layer 2 FAIL: ai-infra 应 11 imgs, got {len(imgs)}"
assert len(bad_imgs) == 0, f"❌ Layer 2 FAIL: 坏 src={bad_imgs[:3]}"

# Layer 3: 外链 + paper arxiv 真实
links = re.findall(r'href="(https?://[^"]+)"', html)
fake_arxiv = [l for l in links if re.search(r'arxiv\.org/abs/p0[1-5]$', l)]
print(f'Layer 3: 外链数={len(links)}, 假 arxiv(arxiv.org/abs/p0X)={len(fake_arxiv)}')
assert len(fake_arxiv) == 0, f"❌ Layer 3 FAIL: {len(fake_arxiv)} 个假 arxiv"

# Layer 4: paper 字段 (method + result) 都非空
papers_section = re.search(r'<h2>📄 arXiv Infra 论文深度解读</h2>(.*?)$', html, re.S)
assert papers_section, "❌ paper section 缺失"
paper_html = papers_section.group(1)
# 兼容老格式 (⚙️ 方法：</p>) 和新格式 (row + highlight)
methods = re.findall(r'⚙️ 方法：</span>([\s\S]+?)</p>', paper_html)
if not methods:
    methods = re.findall(r'⚙️ 方法：</span>([\s\S]+?)</div>', paper_html)
results = re.findall(r'📊 效果：</span>([\s\S]+?)</p>', paper_html)
if not results:
    results = re.findall(r'📊 效果：</span>([\s\S]+?)</div>', paper_html)
problems = re.findall(r'<p style="color:#ccc;">([\s\S]+?)</p>', paper_html)
print(f'Layer 4: paper 方法={len(methods)} 条, 效果={len(results)} 条, 正文段={len(problems)} 条')
assert len(methods) == 5, f"❌ paper 方法应 5 条 实际 {len(methods)}"
assert len(results) == 5, f"❌ paper 效果应 5 条 实际 {len(results)} (6/23 issue25 永久修: result 字段不能空)"
for i, (m, r) in enumerate(zip(methods, results)):
    m_clean = re.sub(r'<[^>]+>', '', m).strip()
    r_clean = re.sub(r'<[^>]+>', '', r).strip()
    assert len(m_clean) >= 20, f"❌ paper[{i}] 方法字段过短: {m_clean[:50]}"
    assert len(r_clean) >= 30, f"❌ paper[{i}] 效果字段过短: {r_clean[:50]}"

# Layer 5: news summary 段 (6 news 每条都有 summary 段)
news_section = re.search(r'<h2>🏢 AI Infra 商业新闻</h2>(.*?)<h2>📄 arXiv', html, re.S)
assert news_section, "❌ news section 缺失"
news_html = news_section.group(1)
news_p = re.findall(r'<p[^>]*>([\s\S]{20,}?)</p>', news_html, re.S)
print(f'Layer 5: news 描述段={len(news_p)} (>=20 字符)')
assert len(news_p) >= 6, f"❌ news 描述应 >= 6 段 实际 {len(news_p)}"

# Layer 6: paper problem 字段无 ... 截断
truncated_problems = [p for p in problems if p.rstrip().endswith('...')]
print(f'Layer 6: paper problem 字段被 ... 截断={len(truncated_problems)} 条 (应 0)')
assert len(truncated_problems) == 0, f"❌ Layer 6 FAIL: {len(truncated_problems)} 个 paper problem 含 '...' (issue23 永久修)"

# Layer 7: ALL <p> 字段无 ... 截断
all_p = re.findall(r'<p[^>]*>([\s\S]+?)</p>', html)
truncated_all = [p for p in all_p if p.rstrip().endswith('...')]
print(f'Layer 7: ALL <p> 字段被 ... 截断={len(truncated_all)} 条 (应 0)')
assert len(truncated_all) == 0, f"❌ Layer 7 FAIL: {len(truncated_all)} 个 <p> 段结尾 '...'"

# Layer 8: 字段值合理性抽样 (issue25 永久修: 不只是非空, 长度要合理)
insights = re.findall(r'💡\s*([\s\S]+?)</p>', html)
short_insights = [i for i in insights if len(re.sub(r'<[^>]+>', '', i).strip()) < 200]
print(f'Layer 8.1: news insight={len(insights)} 条, < 200 字符={len(short_insights)} (应 0)')
assert len(insights) >= 6 and len(short_insights) == 0, f"❌ Layer 8.1: news insight 长度 < 200 字符"

results_clean = [re.sub(r'<[^>]+>', '', r).strip() for r in results]
methods_clean = [re.sub(r'<[^>]+>', '', m).strip() for m in methods]
assert all(len(r) >= 50 for r in results_clean), f"❌ paper result 字段 < 50 字符"
assert all(len(m) >= 30 for m in methods_clean), f"❌ paper method 字段 < 30 字符"
print(f'✅ Layer 8.2/8.3: paper result/method 字段值合理')

# paper 链接 + meta
arxiv_links = re.findall(r'arxiv\.org/abs/(\d+\.\d+)', html)
assert len(arxiv_links) == 5, f"❌ paper 应 5 个真实 arxiv_id, got {len(arxiv_links)}"
fake_meta = re.findall(r'arXiv:p0[1-5]\s*·', html)
assert len(fake_meta) == 0, f"❌ paper meta 用 p0X 假标签"
print(f'✅ paper 5 真实 arxiv_id + 0 meta 假标签')

# 抽样输出
print()
print('=== 5 paper arxiv 链接 ===')
for l in re.findall(r'href="(https://arxiv\.org/[^"]+)"', html):
    print(f'  {l}')

print()
print('=== 6 news 链接 ===')
for l in links:
    if any(d in l for d in ['nvidianews', 'ir.amd', 'blogs.nvidia', 'coreweave', 'thelec', 'together.ai', 'broadcom', 'cambricon', 'lumentum', 'eoptolink', 'innolight']):
        print(f'  {l}')

print()
print(f'✅✅✅ ALL 5 LAYERS + Layer 6/7/8 PASSED ({len(html)} bytes)')
