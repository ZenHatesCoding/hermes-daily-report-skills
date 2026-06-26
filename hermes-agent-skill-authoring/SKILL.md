---
name: hermes-agent-skill-authoring
description: "Author in-repo SKILL.md: frontmatter, validator, structure."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, authoring, hermes-agent, conventions, skill-md]
    related_skills: [writing-plans, requesting-code-review, ai-tech-daily-v3, minimax-image-generator]
---

# Authoring Hermes-Agent Skills (in-repo)

## Overview

There are two places a SKILL.md can live:

1. **User-local:** `~/.hermes/skills/<maybe-category>/<name>/SKILL.md` — personal, not shared. Created via `skill_manage(action='create')`.
2. **In-repo (this skill is about this case):** `/home/bb/hermes-agent/skills/<category>/<name>/SKILL.md` — committed, shipped with the package. Use `write_file` + `git add`. `skill_manage(action='create')` does NOT target this tree.

## When to Use

- User asks you to add a skill "in this branch / repo / commit"
- You're committing a reusable workflow that should ship with hermes-agent
- You're editing an existing skill under `/home/bb/hermes-agent/skills/` (use `patch` for small edits, `write_file` for rewrites; `skill_manage` still works for patch on in-repo skills, but not for `create`)

## Required Frontmatter

Source of truth: `tools/skill_manager_tool.py::_validate_frontmatter`. Hard requirements:

- Starts with `---` as the first bytes (no leading blank line).
- Closes with `\n---\n` before the body.
- Parses as a YAML mapping.
- `name` field present.
- `description` field present, ≤ **1024 chars** (`MAX_DESCRIPTION_LENGTH`).
- Non-empty body after the closing `---`.

Peer-matched shape used by every skill under `skills/software-development/`:

```yaml
---
name: my-skill-name               # lowercase, hyphens, ≤64 chars (MAX_NAME_LENGTH)
description: Use when <trigger>. <one-line behavior>.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [short, descriptive, tags]
    related_skills: [other-skill, another-skill]
---
```

`version` / `author` / `license` / `metadata` are NOT enforced by the validator, but every peer has them — omit and your skill sticks out.

## Size Limits

- Description: ≤ 1024 chars (enforced).
- Full SKILL.md: ≤ 100,000 chars (enforced as `MAX_SKILL_CONTENT_CHARS`, ~36k tokens).
- Peer skills in `software-development/` sit at **8-14k chars**. Aim for that range. If you're pushing past 20k, split into `references/*.md` and reference them from SKILL.md.

## Peer-Matched Structure

Every in-repo skill follows roughly:

```
# <Title>

## Overview
One or two paragraphs: what and why.

## When to Use
- Bulleted triggers
- "Don't use for:" counter-triggers

## <Topic sections specific to the skill>
- Quick-reference tables are common
- Code blocks with exact commands
- Hermes-specific recipes (tests via scripts/run_tests.sh, ui-tui paths, etc.)

## Common Pitfalls
Numbered list of mistakes and their fixes.

## Verification Checklist
- [ ] Checkbox list of post-action verifications

## One-Shot Recipes (optional)
Named scenarios → concrete command sequences.
```

Not every section is mandatory, but `Overview` + `When to Use` + actionable body + pitfalls are the minimum for the skill to feel like a peer.

## Directory Placement

```
skills/<category>/<skill-name>/SKILL.md
```

Categories currently in repo (confirm with `ls skills/`): `autonomous-ai-agents`, `creative`, `data-science`, `devops`, `dogfood`, `email`, `gaming`, `github`, `leisure`, `mcp`, `media`, `mlops/*`, `note-taking`, `productivity`, `red-teaming`, `research`, `smart-home`, `social-media`, `software-development`.

Pick the closest existing category. Don't invent new top-level categories casually.

## Workflow

1. **Survey peers** in the target category:
   ```
   ls skills/<category>/
   ```
   Read 2-3 peer SKILL.md files to match tone and structure.
2. **Check validator constraints** in `tools/skill_manager_tool.py` if unsure.
3. **Draft** with `write_file` to `skills/<category>/<name>/SKILL.md`.
4. **Validate locally**:
   ```python
   import yaml, re, pathlib
   content = pathlib.Path("skills/<category>/<name>/SKILL.md").read_text()
   assert content.startswith("---")
   m = re.search(r'\n---\s*\n', content[3:])
   fm = yaml.safe_load(content[3:m.start()+3])
   assert "name" in fm and "description" in fm
   assert len(fm["description"]) <= 1024
   assert len(content) <= 100_000
   ```
5. **Git add + commit** on the active branch.
6. **Note:** the CURRENT session's skill loader is cached — `skill_view` / `skills_list` will not see the new skill until a new session. This is expected, not a bug.

## User-local Skills (sister case)

The above principles apply **equally** to user-local skills at `~/.hermes/skills/<maybe-category>/<name>/SKILL.md`. The only differences from in-repo:

- **Create with** `skill_manage(action='create', name=..., content=...)` (NOT `write_file` — that won't target the right tree)
- **Edit with** `skill_manage(action='patch' | 'edit' | 'write_file', ...)` (all work for user-local)
- **No validator on size / no peer pressure** — the `version` / `author` / `license` / `metadata.hermes` blocks are not enforced. Still recommended to match the peer shape so the agent's skill loader treats it as a first-class skill (especially `tags` and `related_skills` for discoverability).
- **The description field is the agent's matching key.** For user-local skills, write a description that starts with "Use when ..." and names the trigger class — that's what `skill_view` and the auto-loader match on.

**Don't maintain a parallel "user-local authoring" skill** — the principles are identical. If the user-local case ever diverges meaningfully (e.g. its own size cap, different validator), fork this skill then.

## Cross-Referencing Other Skills

`metadata.hermes.related_skills` unions both trees (`skills/` in-repo and `~/.hermes/skills/`) at load time. You CAN reference a user-local skill from an in-repo skill, but it won't resolve for other users who clone the repo fresh. Prefer referencing only in-repo skills from in-repo skills. If a frequently-referenced skill lives only in `~/.hermes/skills/`, consider promoting it to the repo.

## Editing Existing In-Repo Skills

- **Small fix (typo, added pitfall, tightened trigger):** `skill_manage(action='patch', name=..., old_string=..., new_string=...)` works fine on in-repo skills.
- **Major rewrite:** `write_file` the whole SKILL.md. `skill_manage(action='edit')` also works but requires supplying the full new content.
- **Adding supporting files:** `write_file` to `skills/<category>/<name>/references/<file>.md`, `templates/<file>`, or `scripts/<file>`. `skill_manage(action='write_file')` also works and enforces the references/templates/scripts/assets subdir allowlist.
- **Always commit** the edit — in-repo skills are source, not runtime state.

## User Preference: "Document what to do, not what not to do" (2026-06-02)

**Rule**: When authoring or rewriting a skill, the body should be written in **imperative "do this" form** — never as a "don't do X" / "pitfall" / "anti-pattern" list. Document the correct workflow, schema, and recipes.

**Why**: Skill content gets loaded into future sessions where context is compressed. Negative statements ("don't use REST API", "subagent shouldn't read news file") get paraphrased or dropped on compression, and the *surviving* fragment can be read as a partial instruction to do the forbidden thing. Positive statements ("use `git push` for upload", "subagent reads the arxiv file at `<absolute path>`") survive compression intact and steer behavior correctly.

**What this means in practice**:
- ✅ Write "Subagent prompt must include the absolute Windows path" (do this)
- ❌ Don't write "Subagent must NOT be told to read state/ — that caused a bug last time" (don't do that)
- ✅ Write "Use `browser_navigate` then wait 5-8s for SPAs" (do this)
- ❌ Don't write "Don't use curl on Next.js SPAs — it returns empty shell" (don't do that)
- ✅ Write "Cron jobs are for lightweight triggers (≤1 message); pipeline runs in the main conversation" (do this)
- ❌ Don't write "Cron jobs blow up at 5min on long pipelines" (don't do that)

**Exception**: Genuine safety/irreversibility constraints still go in — written as a *recipe* (run X, verify Y) not as a list of forbidden actions. Example: "Before `git reset --hard`, confirm with the user" (do this) is fine; "Don't `git reset --hard` without consent" (don't do that) is the version to avoid.

**Applies to**: SKILL.md bodies, references/*.md, and inline skill text. Does not apply to memory (where factual "what happened" logs are fine and useful) or to per-skill Common Pitfalls sections in in-repo skills *if* they're written as "fix recipe" not as "doom list".

## User Preference: "Skill-splitting decision: reuse > decoupling" (2026-06-02)

**Rule**: When deciding whether to extract a piece of a project skill into its own standalone skill, evaluate on two axes — in this order:

1. **Reuse potential** — can this extracted skill be used by **other tasks/projects** outside the current one? (Other daily-report types, PPT generators, blog cover generators, any "give this text an image" workflow, etc.) Reuse is the **primary** signal.
2. **Functional decoupling** — can the piece be cleanly separated without dragging in too much project-specific state, paths, or schemas? Decoupling is the **secondary** signal.

**Why this order**: A piece that's perfectly decoupled but only useful to one project is over-engineering (you just moved code around, no architectural win). A piece that's tightly coupled to one project but wildly reusable elsewhere is still worth extracting — clean the coupling as part of the extraction.

**Decision matrix**:

| Reuse | Decoupling | Action |
|---|---|---|
| High | Clean | **Extract** to a standalone skill (preferred case) |
| High | Tangled | **Extract anyway** — clean the coupling as part of the work |
| Low  | Clean | **Don't extract** — over-engineering, stay inline |
| Low  | Tangled | **Don't extract** — definitely stay inline |

**Naming the extracted skill** (critical): the extracted skill is **NOT** called `v3` / `v_n+1` / `<project>-v2`. It is its own skill, named for **what it does**, not for the project that prompted the extraction. The project that originally contained the piece may then create a v3 (= copy of v2 + delegate that step to the new skill), but the new skill stands on its own.

**Canonical example (2026-06-02)**: `ai-tech-daily-v2` had an internal `gen_images.py` coupled to v2 state files. Reuse potential: HIGH (any "text → 16:9 image" workflow can use it). Decoupling: needed work (drop state coupling, parameterize input). Action: extracted to `minimax-image-generator` skill, then v3 was created as a copy of v2 with the image step pointing at the new skill. v2 stayed untouched as a reference. v3's only difference from v2 is one line in SKILL.md and one deleted script.

**The v_n / v_n+1 / "copy and modify" pattern**:
- `v_n` is **always** the untouched reference.
- `v_n+1` is `v_n` copied wholesale, then **one** thing is changed (e.g. one line in SKILL.md, one deleted script, one added call to a delegated skill).
- Never edit `v_n` in place. If you need to evolve, copy to `v_n+1` first, then modify.
- v2/v3/v4 are siblings in the same category; v2 doesn't depend on v3, v3 doesn't depend on v2.

**Where the decision lives**: the skill-splitting decision is made **before** any file is touched. State the decision ("reuse: HIGH, decoupling: needs work, action: extract") then proceed. The user does not want to be asked "should I split this?" after the work is half-done.

## User Preference: "General principles go to MEMORY/USER, not into project skills" (2026-06-02)

**Rule**: When extracting a lesson, ask: "Is this principle **specific to this project**, or is it **general across projects**?"

- **Project-specific** (this skill's news scraper, this skill's image endpoint, this skill's data schema) → goes in the project skill's `SKILL.md` or `references/`.
- **General** (subagent discipline, progressive disclosure, "don't trust subagent self-reports", write-before-delete, shell quoting pitfalls) → goes in **MEMORY** or in an **umbrella skill** like this one. **Do not** dump general principles into a specific project skill "because that's where the bug surfaced."

**Why**: If you stuff "how to write a good subagent prompt" into the news-daily skill, the next project that spawns subagents (and is nothing to do with news) won't find it. The lesson becomes project-scoped, not transferable. The user called this out explicitly: "你要区分好什么是这个skill应该记录的，什么是通用的" (2026-06-02).

**Test before placing a lesson**: ask "if I deleted this project tomorrow, would the lesson still apply elsewhere?" If yes → MEMORY or umbrella. If no → project skill.

**Where the user's own preferences belong**: anything the user has stated about *how they want work done* (style, format, cadence, approval gates) goes in **USER.md** (or USER-anchored references), not in MEMORY. MEMORY is the agent's working notes; USER.md is the user-profile.

## User Preference: "Skill-version retirement: clean all four locations in one pass" (2026-06-09)

**Rule**: When retiring a deprecated skill version (e.g. retiring `ai-tech-daily` in favor of `ai-tech-daily-v2` + `v3`), perform all four cleanups as a single atomic action — not piecemeal across sessions:

1. **Skill directory** — delete the deprecated `skills/<name>/` tree (or move to `archive/` if the user wants the bytes preserved). Confirm with `ls skills/` afterward.
2. **Companion scripts** — if the deprecated skill had scheduler / runtime scripts (e.g. `scripts/archive/run_<name>_v1.{ps1,bat}`), delete those too. Check `scripts/` and `scripts/archive/` for residuals.
3. **Surviving skill references** — the **newer versions** often have `references/验收与边界.md` or `references/原始需求.md` segments that say "v1 保留参考用，禁止修改/删除" pointing at the now-deleted skill. Patch those segments to "v_n retired (date)" in every surviving version (e.g. both v2 and v3 if both exist). One `grep -rln` first to enumerate them.
4. **Memory** — `USER.md` and any `memories/references/<project>.md` that mention the retired version need their one-line "v1 已删" entry replaced with the full retirement record (date + what was deleted + what was rewritten). MEMORY is for facts, not action logs, so the retirement record itself belongs on disk in the skill's `references/`, with a 1-line index pointer in memory.

**Why all four in one pass**: leaving any one of them creates a "phantom reference" — docs or memory mention a path/script that no longer exists, and a future session wastes time hunting for it. The user's standard line: "文档和 skill 统一" — keep them consistent in one shot, not "I'll fix the docs next week".

**Diagnostic when user asks "when did you delete X" and session_search returns nothing**: the delete action may never have been logged in chat. Check in this order:
- `ls <skill-root>/` — does the directory exist?
- `grep -rln "<old-name>"` across `skills/` and `memories/` — does anything still mention it?
- `<script-root>/archive/` — were the runtime scripts cleaned up?
- `<newer-skill>/references/原始需求.md` and `验收与边界.md` — is there a "保留规则" segment contradicting reality?

This 4-point diagnostic is itself a useful response shape: "X is gone, Y/Z are inconsistent, here's the cleanup plan."

**Concretely for memory edits during retirement**: the `memory` tool's `old_text` matching is exact-substring, **including leading bullet markers** (`-`, `**`, `- **`). If the line is `- v1 已删` in memory, the `old_text` must include the leading `- `. If the matcher fails, re-read the file with `read_file` and copy the exact line including the bullet prefix. The skill sees `old_text: 'v1 已删'` as a non-match for `- v1 已删` — don't waste a retry without verifying the exact bytes.



**Rule**: When refactoring a doc, skill, or memory file:
1. **Write the new content to a `.new` or `.draft` file first** (same directory, different name).
2. **Verify the new file is readable** (open it, count lines, sanity-check).
3. **Then** patch / overwrite the old file.

**Why**: The user has watched the agent patch-then-rewrite-then-patch-again, ending up with no record of what changed. "先写再删" means: you can always diff the .draft against the final state. If something goes wrong, the .draft is the rollback. The user said "你要养成习惯" (2026-06-02) — this is a habit, not a one-off.

**Concretely for memory edits**: when MEMORY is at 100% and you need to split, write each new `references/<topic>.md` first, then `memory remove` the old entries, then `memory add` the index pointer. Never remove before writing.

**Concretely for SKILL.md rewrites**: write the new SKILL.md to `SKILL.md.new`, read it back to verify shape/byte count, then overwrite the original. The `.new` file is the safety net — delete it only after the original is committed and verified.



**Rule**: When **any index document** approaches its size limit, **split into `references/*.md` with their own YAML frontmatter** — never truncate or cut content. The index stays slim; detail moves to references. **This rule is universal — it applies to SKILL.md AND MEMORY.md AND USER.md AND long docstrings AND changelogs AND any other long doc**, not just skills.

**Why**: The user has explicit quality requirements and a "lossy compression" pain point. Cutting content to fit a size cap loses detail permanently. YAML progressive disclosure keeps the index scannable AND keeps every piece of detail loadable on demand. **Being dogmatic and only applying it to skills is a failure mode the user has called out** ("别教条啊" — 2026-06-02).

**Frontmatter requirement for reference files** (this is a structural rule, not optional):

```yaml
---
name: <kebab-case-name>            # lowercase, hyphens, matches filename
description: <one-line what this reference covers>  # ≤ 1024 chars
---
```

The same `name` + `description` validator that runs on SKILL.md also runs on every reference file. A reference without frontmatter is a structural bug — `hermes` skill loader may silently skip it or surface it without metadata.

**How to split (applies to any index doc)**:

1. **SKILL.md** keeps: frontmatter, title, "what is this / when to use" paragraph, **5-7 step outline** of the workflow, a 1-line pointer per reference file in a "References" section, key paths, key schemas (summary), and a verification checklist.
2. **MEMORY.md** keeps: short declarative facts about the user / situation / environment. When it hits 80% of its 2200-char hard limit, split into `~/AppData/Local/hermes/memories/references/<topic>.md` and add a 1-line pointer in MEMORY.md. Each memory-reference is a standalone .md (no frontmatter required since the memory loader is different from the skill loader).
3. **USER.md** keeps: short declarative facts about who the user is. Same split pattern as MEMORY.md when it grows.
4. **Long docstrings / module headers** in `scripts/*.py`: keep the function signature + 1-line summary in the docstring; move detailed notes to `references/<module>-detail.md` and reference it from the docstring.
5. **Changelogs / long logs**: split by time period (e.g. `changelog-2026-05.md` / `changelog-2026-06.md`); keep a 1-line index in the parent file.
6. `references/<topic>.md` holds: detailed steps, exact commands, full schemas, error-code tables, prompt templates, edge-case recipes.
7. **Every skill reference file gets frontmatter** matching its filename. The index grows a 1-line pointer per reference.

**The split trigger**: if the index is over ~80% of its limit and still growing, **add a new reference file** rather than trimming. If the user is asking "where is X documented" and the answer involves "I cut it", you cut wrong. **80% threshold, not 100%** — don't wait for the error to force the split.

## Common Pitfalls

1. **Using `skill_manage(action='create')` for an in-repo skill.** It writes to `~/.hermes/skills/`, not the repo tree. Use `write_file` for in-repo creation.

2. **Leading whitespace before `---`.** The validator checks `content.startswith("---")`; any leading blank line or BOM fails validation.

3. **Description too generic.** Peer descriptions start with "Use when ..." and describe the *trigger class*, not the one task. "Use when debugging X" > "Debug X".

4. **Forgetting the author/license/metadata block.** Not validator-enforced, but every peer has it; omitting makes the skill look half-finished.

5. **Writing a skill that duplicates a peer.** Before creating, `ls skills/<category>/` and open 2-3 peers. Prefer extending an existing skill to creating a narrow sibling.

6. **Expecting the current session to see the new skill.** It won't. The skill loader is initialized at session start. Verify in a fresh session or via `skill_view` using the exact path.

7. **Linking to skills that don't exist in-repo.** `related_skills: [some-user-local-skill]` works for you but breaks for other clones. Prefer only in-repo links.

8. **Writing pitfalls as "don't do X" lists.** This violates the user preference above. Phrase as a fix recipe: "Do X. If Y happens, do Z" — not "Don't do X because Y".

9. **Trimming SKILL.md to fit a size cap instead of adding reference files.** When SKILL.md is tight, add a new `references/<topic>.md` with frontmatter and link it. Never cut content to make it fit.

10. **Writing reference files without YAML frontmatter.** Every `references/*.md` must start with `---\nname: ...\ndescription: ...\n---`. A reference file without frontmatter is a structural bug — the loader may not surface it correctly. If a reference was imported from elsewhere (e.g. an old skill version), prepend the frontmatter.

11. **Calling the extracted sub-skill "v3" or "<project>-v2".** The extracted skill is named for what it does (`minimax-image-generator`), not for the project that spawned it. The project that delegated to it gets its own version bump (v2 → v3), but the new skill is a peer, not a child version.

12. **Editing v2 in place when "evolving" the skill.** v2 is the reference. To change behavior, copy to v3 first, then modify v3. v2 stays byte-identical to its last known-good state. The user has explicit quality requirements and treats v2 as a control.

13. **Retiring a skill version but leaving the documentation pointing at it.** When a deprecated skill (`v1`, `v_n`) is deleted, every surviving skill's `references/` (typically `验收与边界.md` and `原始需求.md`) needs a search-and-replace of "v1 保留参考用" → "v1 已退役 (date)". Plus the companion scripts in `scripts/archive/`, plus the memory entry. Do all four in one pass; leaving any of them creates a phantom reference the next session will chase.

## Verification Checklist

- [ ] File is at `skills/<category>/<name>/SKILL.md` (not in `~/.hermes/skills/`)
- [ ] Frontmatter starts at byte 0 with `---`, closes with `\n---\n`
- [ ] `name`, `description`, `version`, `author`, `license`, `metadata.hermes.{tags, related_skills}` all present
- [ ] Name ≤ 64 chars, lowercase + hyphens
- [ ] Description ≤ 1024 chars and starts with "Use when ..."
- [ ] Total file ≤ 100,000 chars (aim for 8-15k)
- [ ] Structure: `# Title` → `## Overview` → `## When to Use` → body → `## Common Pitfalls` → `## Verification Checklist`
- [ ] Body is in imperative "do this" form, not "don't do that" lists (see User Preference section)
- [ ] **Every `references/*.md` has its own YAML frontmatter** with `name` + `description` (≤ 1024 chars). Reference files without frontmatter are structural bugs.
- [ ] If SKILL.md is over ~12k, detail is in `references/*.md` with frontmatter, not trimmed from SKILL.md
- [ ] SKILL.md has a "References" section naming each file with a 1-line purpose
- [ ] `related_skills` references resolve in-repo (or are explicitly OK to be user-local)
- [ ] If extracting a sub-skill from a project, **state the split decision first** (reuse HIGH/LOW + decoupling CLEAN/TANGLED → action) before touching files
- [ ] If using v2/v3 versioning: v2 is **always** the untouched reference; v3 is a copy with one change; the extracted sub-skill has its own name (not v3)
- [ ] If retiring a deprecated skill version: all four locations (skill dir, companion scripts, surviving skills' references, memory entries) are updated in the same pass; a `grep -rln "<old-name>"` returns no surviving in-scope references
- [ ] `git add skills/<category>/<name>/ && git commit` completed on the intended branch
