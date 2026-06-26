# Vehicle Optical Comms Daily — Vertical

The vehicle optical communication industry daily. Manual trigger only (low news density). Sister vertical to the AI tech daily, sharing the same 5-step pipeline.

## Module structure (3 modules = 13 items)

- **News (6)** — 6 vendor/media news items from the vehicle optical industry (e.g. Marvell, Broadcom, Mobileye, NVIDIA DRIVE, Hesai, RoboSense, etc.)
- **Standards (4)** — 4 standards-dynamic items (IEEE 802.3cz, A-PHY, SerDes standards, ISO, GB/T, etc.)
- **Patents (3)** — 3 patent items (Google Patents primary, USPTO / CNIPA fallback)

**Total: 13 items per day** (vs AI tech's 23). Lower news density → manual trigger only.

## Vertical-specific state schema

State files in `state/vehicle-optical/`:

- `news_items_v2.json` — 6 news items
- `standards_items.json` — 4 standards items
- `patent_items.json` — 3 patent items

**Important**: the schema uses `news_items_v2.json` (same name as AI vertical) but the **shared scripts have been forking per-vertical** — see Pitfalls below.

## Trigger phrases

- "跑车载光通信日报"
- "做今天的 vehicle-optical 日报"
- "跑 vehicle-optical-daily"
- "Vehicle optical daily" (English)

**NOT cron-triggered** — news density is too low (v3 cron is because AI news events are dense). The umbrella should never set up a cron for this vertical.

## Data sources (vertical-specific)

| Module | Source | URL pattern | Notes |
|--------|--------|-------------|-------|
| News (vendors) | Marvell | `https://www.marvell.com/company/newsroom/` | HTML scrape |
| News (vendors) | Broadcom | `https://www.broadcom.com/company/newsroom/` | HTML scrape |
| News (vendors) | Mobileye | `https://www.mobileye.com/news/` | HTML scrape |
| News (vendors) | Hesai | `https://www.hesaitech.com/news` | HTML scrape |
| News (others) | industry trade press | various | |
| Standards | IEEE 802.3 working group | `https://www.ieee802.org/3/` | HTML scrape |
| Standards | A-PHY / MIPI | various | |
| Standards | ISO/SAE | various | |
| Standards | GB/T standards | `http://www.std.samr.gov.cn/` | may need captcha |
| Patents | Google Patents | `https://patents.google.com/` | primary, query-based |
| Patents | USPTO | `https://www.uspto.gov/patents` | fallback |
| Patents | CNIPA | `https://pss-system.cnipa.gov.cn/` | fallback (CN patents) |

**专利以 Google Patents 为主**（USPTO / CNIPA 兜底）——聚合好、URL query 简单。

## Vertical-specific references

- `references/专利subagent抓取指引.md` — patent subagent scrape guide
- `references/专利字段定义.md` — patent item field schema
- `references/配图实物隐喻表.md` — image prompt metaphor table (vehicle optical specific)
- `references/spa-search-engine-detection.md` — how to detect SPA-rendered pages and fall back to browser tool
- `references/SOP.md` — vehicle-optical-specific SOP (vs the 12-run AI SOP)

## Anti-pattern (LESSON LEARNED 2026-06)

The "5-second rule" (each item must tell a vertical practitioner why they care within 5s) **applies to this daily** (quick-scan format). It does **NOT** apply to:

- Standards/whitepaper/long-document PPT briefings (covered by `powerpoint` skill)
- Any "explanation-oriented" long-form content
- Training materials, teaching decks

**Anti-pattern**: writing "5-minute scan-read" as a top-level goal on a non-scan deck. Got yelled at on QC/T 1217 (2026-06) — documented in umbrella SKILL.md "When NOT to use the 5-second rule".

User's exact words (2026-06): "做 ppt 是为了讲解，标准追求的是严谨而不是可读性" (PPT is for explanation, standards value rigor over readability).

## Pitfalls (vertical-specific)

1. **Lower news density** — if a fetcher returns 0 items on a given day, don't pad with low-quality content; let the daily ship with fewer items (still ship, with a note)
2. **Standards URLs are static** — most standards bodies don't RSS, you scrape HTML. The `references/spa-search-engine-detection.md` covers this
3. **Patents on Google Patents** — query syntax differs by jurisdiction; use `?q=...&oq=...&hl=en` for English results
4. **CN standards portals may need captcha** — see `web-document-acquisition` skill for the pattern

## Vertical config (current values)

- GitHub Pages repo: `ZenHatesCoding/vehicle-optical-comm-reports`
- CDN: `https://zenhatescoding.github.io/vehicle-optical-comm-reports`
- Branch: `gh-pages`
- Output filename: `daily_YYYY-MM-DD.html`
- Feishu chat: same as AI vertical (`oc_8c97a0a72128b17c3f71bf476475ef38`)
