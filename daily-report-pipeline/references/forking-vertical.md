# Forking a vertical off `daily-report-pipeline` (3-place pitfall + skeleton test)

Captured 2026-06-23 when forking `daily-ai-infra` off v3. The umbrella SKILL.md says scripts are "shared" between verticals. **They are not fork-safe** — removing a module (e.g. OSS) requires coordinated edits in **3 different scripts**. Miss any one and `build_html.py` crashes on missing state file or produces HTML with stale OSS section.

## When this matters

You want to fork a vertical and **drop one of the standard modules** (news / paper / oss / standards / patent). Examples:
- AI infra = news + paper, drop OSS
- A future vertical = paper + oss, drop news
- A future vertical = news + paper + oss + standards, drop patent

**You do NOT need this** if all 5 modules stay (just change sources) — use vertical Mode A in the umbrella SKILL.md "Adding a new vertical" section.

## The 3-place pitfall (must edit in lockstep)

When removing module X (e.g. oss), edit ALL 3:

### 1. `scripts/build_html.py`

- **HTML_TEMPLATE string**: remove the `<h2>🔥 开源热点</h2>{oss_items}</section>` block AND the `<div class="stat oss">` in the stats row
- **`main()` validation loop**: remove the `("oss", oss, ...)` entry from the `for name, items, predicate in [...]` list
- **`main()` filter**: remove `valid_oss = ...` and `oss_html = "\n".join(render_oss_card(o) for o in valid_oss)` and the `oss_items=oss_html` arg in `HTML_TEMPLATE.format(...)`
- **`render_oss_card`** function — delete (or leave dead, but cleaner to remove)
- **`REPO_OWNER` / `REPO_NAME`** — point to the new repo (`ZenHatesCoding/<vertical>-reports`)

### 2. `scripts/patch_state_for_html.py`

- **`patch_oss()`** function — delete
- **`main()`**: remove the `oss_raw = ...` load + the `oss_html = patch_oss(items_oss)` call + the `oss_html_ready.json` write
- **`src_map` and tier tables** — extend with the new vertical's company domains (chip/optical/cluster for AI infra, etc.)

### 3. `scripts/build_prompts.py`

- **`build_oss_prompts(date)`** function — delete
- **`main()`**: remove the `+ build_oss_prompts(date)` from the prompts list
- **`KEYWORD_TO_OBJECT` dict** — add the new vertical's keyword→metaphor mappings (AI infra added HBM/NVLink/CPO/scale-out/rail-optimized etc.)

### 4. `templates/push_via_api.py`

- **`api = "https://api.github.com/repos/ZenHatesCoding/..."`** — point to the new repo
- **`src_dir = r".../<skill-name>/output"`** — point to the new skill's output
- **commit message** — update module count text
- **`-v2`/`-v3` suffix support** — keep it (6/23 patch is permanent, do not regress)

## Skeleton validation test (跑前必做, 5 分钟)

**Before declaring the new skill "ready", run a 1-card-or-2-card end-to-end test**:

1. Write a tiny fake state: 1 news item + 1 paper item, all fields populated, verdict="pass", image set to `news_items_v2_<DATE>_00.jpg` and `paper_summaries_v2_<DATE>_00.jpg` (these jpgs don't need to exist yet, build_html only checks the `image` field is non-empty).
2. Run `python scripts/patch_state_for_html.py <DATE>` — should print "✅ news_html_ready.json: 1 cards" + "✅ paper_html_ready.json: 1 cards" (no OSS mention).
3. Run `python scripts/build_html.py <DATE>` — should print "顶部 NEWS=1 PAPER=1" + "实际渲染 card=2" + "✅ Wrote output/daily_<DATE>.html (XXXX bytes)".
4. Run grep self-check on the produced HTML:
   ```bash
   HTML=output/daily_<DATE>.html
   grep -c '<h3>' $HTML                        # = 2 (1 news + 1 paper)
   grep -oE '\[.+\] 1级信源' $HTML | head -3   # source 中文名正确
   grep -oE 'arXiv:[0-9]+\.[0-9]+ ·' $HTML     # real arxiv_id, not p0X
   grep -c '\.\.\.</' $HTML                    # = 0 (no truncation)
   grep -c '开源热点' $HTML                    # = 0 (no OSS section)
   grep -c '<title>.*洞察日报' $HTML           # = 1 (right title)
   ```
5. **Any failure = missed one of the 3 places. Go back, grep scripts for the missing module name, fix it, rerun.**

6/23 AI infra fork: 2 cards / 7614 bytes / 0 truncation / 0 OSS section / real arxiv_id / right source zh names. Skeleton passed first try because the 3 places were edited before running.

## Common mistakes (things I almost did wrong on 6/23)

- **Deleting only `patch_oss` and forgetting the `oss_raw` load in `main()`** → `FileNotFoundError` on first run, looks like a state file issue but is actually patch_state bug.
- **Removing `<h2>开源热点</h2>` from HTML_TEMPLATE but leaving `render_oss_card` in the imports** → harmless but `valid_oss = []` still gets passed to format() and KeyError on missing arg.
- **Forgetting to point push_via_api.py to the new repo** → 推完后 404 链接 (v3 旧 repo 仍接受 push, 但 CDN 看不到新文件).
- **Not extending `src_map` for the new vertical's domains** → news 卡片显示 "nvidianews.nvidia.com" 而不是 "NVIDIA 官方", 看起来像没跑 patch_state 其实是 patch_state 没认识这个域名.

## What you DON'T need to do

- Don't change `run_images_sequential.py` (it's in `minimax-image-generator/` skill, not in the vertical's scripts).
- Don't change `gen_images.py` (same — separate skill).

## 🚨 `_qa_vN.py` cannot be copied verbatim (Bug II.2, 6/26 ai-infra 第 3 期发现)

**The previous "Don't change `_qa_vN.py`" line above is wrong.** Even when you copy `_qa_vN.py` from v3 to the new vertical, **the title strings inside it are hardcoded to v3's actual HTML output** — not to your vertical's. Examples:

- v3 has `<h2>🔥 行业动态</h2>` for news section header
- v3 has `<h2>📄 论文深度解读</h2>` for paper section header
- ai-infra has `<h2>🏢 AI Infra 商业新闻</h2>` and `<h2>📄 arXiv Infra 论文深度解读</h2>`

If you copy v3's `_qa_v22.py` verbatim into ai-infra, the Layer 4/5 regex `re.search(r'<h2>📄 论文深度解读</h2>(.*?)</section>', html)` finds **zero matches** in ai-infra's HTML (because ai-infra's actual heading is `📄 arXiv Infra 论文深度解读`) → `assert papers_section, "❌ paper section 缺失"` → fail immediately.

**Why "6/24 + 6/25 都跑通 = 后续也稳态" is FALSE for this bug class**: ai-infra's own `_qa_v22.py` is itself a v3 fork that was never re-run against ai-infra HTML until 6/26. The 6/24+6/25 ai-infra runs used a **different QA approach** (inline QA 临时拼, see `daily-ai-infra/references/2026-06-25-issue02-second-run.md`) that didn't have this hardcoded-string bug, so the bug was hidden.

**Fix (mandatory when copying `_qa_vN.py`)**:
1. **Diff the new vertical's actual HTML headings against v3's**:
   ```bash
   grep -nE '<h[12]>' <new-vertical>/output/daily_<DATE>.html | head -10
   grep -nE '<h[12]>' <v3-umbrella>/output/daily_<DATE>.html | head -10
   ```
2. **Patch all `re.search(r'<h2>...old title...</h2>', html)` in the copied `_qa_vN.py`** to use the new vertical's actual headings:
   ```python
   # Before (v3 hardcoded)
   papers_section = re.search(r'<h2>📄 论文深度解读</h2>(.*?)</section>', html, re.S)
   # After (forked, matches ai-infra)
   papers_section = re.search(r'<h2>📄 arXiv Infra 论文深度解读</h2>(.*?)$', html, re.S)
   ```
3. **Also patch method/result regex to support both `<p>` and `<div>` containers** — v3 uses `<p>` for these fields, ai-infra uses `<div class="row">` (different visual style). Add a fallback:
   ```python
   methods = re.findall(r'⚙️ 方法：</span>([\s\S]+?)</p>', paper_html)
   if not methods:
       methods = re.findall(r'⚙️ 方法：</span>([\s\S]+?)</div>', paper_html)
   ```
4. **Strip HTML tags from field values before length check** — ai-infra's row format puts span labels inside the value, so a "method ≥ 20 chars" check would otherwise fail on the leading `⚙️ 方法：` HTML residue:
   ```python
   m_clean = re.sub(r'<[^>]+>', '', m).strip()
   assert len(m_clean) >= 20, f"❌ paper[{i}] 方法字段过短: {m_clean[:50]}"
   ```
5. **Always run the QA script end-to-end with a real date before declaring the fork ready**:
   ```bash
   python scripts/_qa_vN.py <DATE>  # must exit 0 with "ALL 5 LAYERS + Layer 6/7/8 PASSED"
   ```
   If it doesn't even reach Layer 1 (because of a string mismatch in Layer 4/5), the bug is one of the above.

**Hard rule for future forks**:
- Any vertical that **changes section headings, card container structure, or visual HTML format** relative to v3 must re-write `_qa_vN.py`, not copy it.
- The "skeleton test" above (which runs the QA script via `subprocess.run`) would have caught this — extend `scripts/smoke_test.py` to also run `python scripts/_qa_vN.py <DATE>` and `assert exit_code == 0`.
- The pre-run checklist item "跑前 5 秒必跑一次 `_qa_vN.py ${DATE}`" is the operator's defense — copy-pasting a "PASS" log from a previous run is exactly how this bug class hides.

**完整 ai-infra 第 3 期跑通记录**: `daily-ai-infra/references/2026-06-26-issue03-third-run.md` (Bug II.2 永久修段)
**ai-infra SKILL.md 硬规则 #18.2**: 标题字符串硬编码 v3 老标题

## Skeleton validation script template (recommended for the new skill)

Save as `scripts/smoke_test.py` in the new skill:

```python
"""Run me once after forking — proves the pipeline works end-to-end with fake data."""
import json
import subprocess
from pathlib import Path

SKILL = Path(__file__).parent.parent
STATE = SKILL / "state"
DATE = "test"

(STATE / "news_items_v2.json").write_text(json.dumps({
    "date": DATE, "items": [{
        "id": "n01", "title": "TEST", "url": "https://example.com",
        "source": "nvidianews.nvidia.com", "date": DATE, "verdict": "pass",
        "summary_zh": "x" * 100, "insight": "y" * 100, "vendor": "TEST",
        "image": f"news_items_v2_{DATE}_00.jpg", "image_keywords": ["x"]
    }]
}, ensure_ascii=False), encoding="utf-8")

(STATE / "paper_summaries_v2.json").write_text(json.dumps({
    "date": DATE, "items": [{
        "id": "p01", "title": "TEST", "authors": "A", "affiliations": "X",
        "arxiv_id": "9999.99999", "url": "https://arxiv.org/abs/9999.99999",
        "summary_zh": "p" * 200, "method": "m" * 200, "tradeoff": "t" * 100,
        "result": "r" * 100, "image": f"paper_summaries_v2_{DATE}_00.jpg",
        "image_keywords": ["x"]
    }]
}, ensure_ascii=False), encoding="utf-8")

# Drop the 3rd module file if it exists
for mod in ("oss_summaries_v2.json", "patent_items.json", "standards_items.json"):
    p = STATE / mod
    if p.exists(): p.unlink()

subprocess.run(["python", "scripts/patch_state_for_html.py", DATE], cwd=SKILL, check=True)
subprocess.run(["python", "scripts/build_html.py", DATE], cwd=SKILL, check=True)

# Also run the _qa_vN.py script (Bug II.2, 6/26: hardcoded title strings in
# v3-forked _qa_vN.py will silently fail to match this vertical's headings).
qa_scripts = sorted(SKILL.glob("scripts/_qa_v*.py"))
if not qa_scripts:
    print("⚠️  no _qa_v*.py in scripts/ — Bug II.2 prevention needs at least one")
else:
    qa = subprocess.run(["python", str(qa_scripts[-1]), DATE], cwd=SKILL)
    assert qa.returncode == 0, (
        f"❌ {qa_scripts[-1].name} failed (returncode={qa.returncode}). "
        f"Most common cause: title strings in _qa_vN.py hardcoded to v3's headings, "
        f"not your vertical's. See 'references/forking-vertical.md' Bug II.2 section."
    )

html = (SKILL / "output" / f"daily_{DATE}.html").read_text(encoding="utf-8")
assert html.count('<h3>') == 2, f"❌ h3 count = {html.count('<h3>')}, expected 2"
assert "...</" not in html, "❌ truncation detected"
assert "开源热点" not in html, "❌ OSS section still present (mode B broken)"
assert '<title>.*洞察日报' in html, "❌ wrong title"
print("✅ skeleton OK — 2 cards, no truncation, no OSS section, right title, _qa_v*.py passed")
```

Run with `python scripts/smoke_test.py`. 30 lines, catches the 3-place pitfall.

## Lessons encoded as umbrella SKILL.md addition

The umbrella SKILL.md "Adding a new vertical" section now has Mode A vs Mode B with the 3-place fork list and a one-line pointer to this reference. Future "做 X 行业日报" requests will see this and pick the right mode immediately.
