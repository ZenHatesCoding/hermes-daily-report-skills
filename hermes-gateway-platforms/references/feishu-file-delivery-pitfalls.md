# Feishu File Delivery Pitfalls (PDF/PPT/Document)

Companion to `feishu-media-delivery.md` (which covers mp4 / video). This file covers the **document-class** delivery (PDF, DOCX, XLSX, PPT, PPTX) plus the cross-version MEDIA tag path-format quirks learned across multiple Feishu bot updates.

## Core pattern

User asks to send a generated report/content to Feishu:

```
1. Generate content (PDF/HTML/PPT/etc.)
2. Save to Hermes' media delivery allowlist directory
3. Send via send_message + MEDIA:<path> tag
```

## Step 1: Generate content

### PDF generation (reportlab)

**Note on Chinese content**: if you write Python source with full-width punctuation (，` U+FF0C, 。 U+3002, " " U+201C/U+201D, （） U+FF08/U+FF09, etc.) it may be mis-encoded as `\uff0c` etc. and cause SyntaxError.

**Fix**: after writing the Python file, do global replacement:
```python
replacements = {
    '\uff0c': ',', '\uff08': '(', '\uff09': ')', '\u3002': '.',
    '\u201c': '"', '\u201d': '"', '\uff1a': ':', '\uff1f': '?',
}
for old, new in replacements.items():
    content = content.replace(old, new)
```

**reportlab basic usage (Chinese supported)**:
```python
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_JUSTIFY

doc = SimpleDocTemplate("output.pdf", pagesize=A4,
    rightMargin=2*cm, leftMargin=2*cm, topMargin=2.5*cm, bottomMargin=2.5*cm)
body_style = ParagraphStyle('Body', fontName='Helvetica', fontSize=10,
    leading=15, alignment=TA_JUSTIFY, spaceAfter=6)
story = []
story.append(Paragraph("中文内容", body_style))
doc.build(story)
```

## Step 2: Save to the correct cache directory

**Key**: file MUST be in one of Hermes' media delivery allowlist directories, otherwise the MEDIA tag is silently dropped and only the path text is sent.

Allowed directories (`_HERMES_HOME = C:/Users/<user>/AppData/Local/hermes`):
- `document_cache` ← **use this for PDFs**
- `image_cache`
- `audio_cache`
- `video_cache`

**NOT allowed** (will be silently dropped):
- `cron/output`
- `media_cache`

After save, verify:
```bash
ls -la C:/Users/<user>/AppData/Local/hermes/document_cache/<filename>.pdf
```

## Step 3: Send via MEDIA tag

### Pitfall 3: MEDIA tag path format (the most subtle one)

`extract_media` regex (`base.py:2415`) accepts paths in these formats:
- Backtick-wrapped: `` `path` ``
- Double-quoted: `"path"`
- Single-quoted: `'path'`
- Unix absolute: `/path/to/file`
- Unix home: `~/path/to/file`

**Windows absolute path `C:/Users/...` actually works (2026-06-16 verified .pptx 105 KB delivery success, message_id returned, user received attachment)** — but for **cross-version safety, use backticks around the path**. Naked `MEDIA:C:/Users/.../file.pptx` works in some Hermes builds but not others, behavior is inconsistent.

```python
# ✅ Most stable: backtick-wrapped Windows absolute path (cross-version compatible)
message = "Report generated: MEDIA:`C:/Users/ZhenpingXing/AppData/Local/hermes/document_cache/report.pdf`"

# ✅ Verified working (06-16): naked Windows absolute path
message = "Report generated: MEDIA:C:/Users/ZhenpingXing/AppData/Local/hermes/document_cache/aphy_pon_retrans.pptx"

# ❌ Fails: relative path (document_cache/xxx.pdf) not recognized
message = "Report generated: MEDIA:document_cache/report.pdf"
```

**Supported file types (06-16 verified)**:
- `image` (.jpg/.jpeg/.png/.webp/.gif) — via `im/v1/images`
- `media` (.mp4/.mov/.avi/.mkv/.3gp) — via `im/v1/files` + media_type="video" (06-13 verified 13.4MB mp4)
- `opus/ogg voice` — via `im/v1/files` voice message
- **`document`** (.pdf/.doc/.docx/.xls/.xlsx/.**ppt/.pptx**) — via `im/v1/files` + file_type="pdf"/"doc"/"xls"/"ppt" (06-16 verified 105KB .pptx)
- Confirmed in `gateway/platforms/feishu.py:178-186` `_FEISHU_DOC_UPLOAD_TYPES`: .ppt/.pptx → file_type="ppt"

**Critical insight**: feishu bot delivery → terminal log `message_id` returned + `success=true` ≠ user actually sees attachment. **The only source of truth is the user saying "收到了" (got it).** If user says "没看到附件" (don't see attachment) or "只看到文字" (only see text), don't suspect the tool is broken — switch path format (backticks vs naked) and retry.

### Complete example

```python
send_message(
    target="feishu:oc_8c97a0a72128b17c3f71bf476475ef38",
    message="IEEE 802.3cz research report: [PDF attachment](MEDIA:`C:/Users/ZhenpingXing/AppData/Local/hermes/document_cache/ieee_8023cz_report.pdf`)"
)
```

## MEDIA tag path validation mechanism

`validate_media_delivery_path()` logic (`base.py:972`):

1. **Path allowlist**: file MUST be inside `document_cache`, `image_cache`, etc.
2. **Freshness trust**: recently-generated files can bypass the allowlist (default 600s); files older than 600s MUST be in the allowlist

**Therefore**: for older files (>600s), must be in `document_cache` to pass validation.

## Known pitfalls

### Pitfall 1: File not in allowlist, only path text sent

**Symptom**: `send_message` returns `success=true`, but user only receives the path text, no file attachment.

**Diagnosis**: check if file is in `document_cache` or another allowlist dir. Absolute path outside allowlist is also invalid.

### Pitfall 2: MEDIA tag Windows path format wrong (most subtle — 06-16 partial update)

**Symptom**: same as pitfall 1 — `success=true` but user gets plain text path.

**Root cause**: historically `extract_media` regex `(?:~/|/)\S+` strictly required Unix path format or backtick-wrapping; naked `C:/Users/...` paths couldn't be extracted. But **06-16 verified** newer Hermes behavior is inconsistent — naked `MEDIA:C:/Users/.../file.pptx` can also succeed (via `im/v1/files` API, file_type="ppt").

**Safe practice**: use backtick-wrapping for Windows paths, cross-version compatible (see above). If user says "I don't see the attachment", just switch to backtick format and retry, don't suspect the tool is broken.

**Diagnosis**: in Hermes, verify regex matches:
```python
import re
pattern = r'`((?:~/|/)\S+)`'
# test your own path
```

### Pitfall 3: Feishu mobile doesn't show attachment

**Symptom**: file uploaded successfully (API returns `success=true`), but Feishu mobile shows as a text link, not a downloadable attachment.

**Verification**: confirm `send_message` returns non-empty `message_id` and `success=true`. If upload succeeded but user still can't see, this is a Feishu platform-side issue — try resending or use a different filename.

## Feishu chat ID

Current user's Feishu chat ID: `oc_8c97a0a72128b17c3f71bf476475ef38`

(each user is different; get via `send_message(action='list')`)

## Related references (this umbrella)

- `references/feishu-media-delivery.md` — mp4 / video MEDIA tag delivery (sister pattern)
- `references/cron-auto-delivery-and-send.md` — cron delivery rules (final response IS the delivery, don't double-call)
- `references/feishu-tool-progress-flood.md` — per-platform `tool_progress: off` fix
