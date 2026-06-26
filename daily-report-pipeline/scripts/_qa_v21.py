"""HTML 5 层 QA - v3 第 21 期 6/21"""
import re

DATE = "2026-06-21"
html = open(f'output/daily_{DATE}.html', encoding='utf-8').read()

# Layer 1: h3 标题非空
h3s = re.findall(r'<h3>.*?</h3>', html)
empty_h3 = [h for h in h3s if h.strip() in ['<h3></h3>', '<h3><a href="#" target="_blank"></a></h3>']]
print(f'Layer 1: h3 数={len(h3s)}, 空 h3={len(empty_h3)}')
assert len(empty_h3) == 0, f"❌ Layer 1 FAIL: {len(empty_h3)} 个空 h3"

# Layer 2: img src 路径正确 (带日期子目录)
imgs = re.findall(r'<img src="([^"]+)"', html)
bad_imgs = [i for i in imgs if 'images/images' in i or i.count('/') < 3]
print(f'Layer 2: img 数={len(imgs)}, 坏 src={len(bad_imgs)}')
assert len(bad_imgs) == 0, f"❌ Layer 2 FAIL: {bad_imgs[:3]}"

# Layer 3: 全部外链 (含 arxiv)
links = re.findall(r'href="(https?://[^"]+)"', html)
fake_arxiv = [l for l in links if re.search(r'arxiv\.org/abs/p0[1-5]$', l)]
print(f'Layer 3: 外链数={len(links)}, 假 arxiv(arxiv.org/abs/p0X)={len(fake_arxiv)}')
assert len(fake_arxiv) == 0, f"❌ Layer 3 FAIL: {len(fake_arxiv)} 个假 arxiv"

# Layer 4: paper 字段都非空
papers_section = re.search(r'<h2>📄 论文深度解读</h2>(.*?)</section>', html, re.S)
assert papers_section, "❌ paper section 缺失"
paper_html = papers_section.group(1)
methods = re.findall(r'⚙️ 方法：</span>([^<]+)', paper_html)
problems = re.findall(r'<p style="color:#ccc;">([^<]+)', paper_html)
print(f'Layer 4: paper 方法字段={len(methods)} 条, 正文段={len(problems)} 条')
assert len(methods) == 5, f"❌ paper 方法应 5 条 实际 {len(methods)}"
for i, m in enumerate(methods):
    assert len(m.strip()) >= 20, f"❌ paper[{i}] 方法字段过短: {m[:50]}"

# Layer 5: oss desc 非空
oss_section = re.search(r'<h2>🔥 开源热点</h2>(.*?)</section>', html, re.S)
assert oss_section, "❌ oss section 缺失"
oss_html = oss_section.group(1)
oss_p = re.findall(r'<p>(.{20,}?)</p>', oss_html, re.S)
print(f'Layer 5: oss 描述段={len(oss_p)} (>=20 字符)')
assert len(oss_p) >= 6, f"❌ oss 描述应 6 段 实际 {len(oss_p)}"

# 抽样
print()
print('=== 5 paper arxiv 链接 (验证用 arxiv_id) ===')
arxiv_links = re.findall(r'href="(https://arxiv\.org/[^"]+)"', html)
for l in arxiv_links:
    print(f'  {l}')

print()
print('=== 6 news 链接 ===')
news_links = [l for l in links if 'openai.com' in l or 'anthropic.com' in l or 'deepmind.google' in l or 'techcrunch.com' in l or 'qbitai.com' in l or 'technologyreview.com' in l]
for l in news_links:
    print(f'  {l}')

print()
print('=== 6 oss 链接 ===')
oss_links = [l for l in links if 'github.com' in l or 'huggingface.co' in l]
for l in oss_links:
    print(f'  {l}')

print()
print('✅ 5 层 QA 全部通过')
print(f'HTML size: {len(html)} bytes, 17 cards expected')