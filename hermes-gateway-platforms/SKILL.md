---
name: hermes-gateway-platforms
description: "Configure, debug, and optimize messaging platform integrations for Hermes Gateway (Feishu, Telegram, Discord, Slack, WhatsApp, Signal, Email, SMS, Matrix, WeCom, DingTalk, Weixin, BlueBubbles, and more)."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [gateway, messaging, platform, feishu, telegram, discord, slack, configuration, troubleshooting]
    related_skills: [hermes-agent, systematic-debugging]
    absorbed_skills: [feishu-file-delivery]
---

# Hermes Gateway Messaging Platforms

Configure and troubleshoot platform integrations connected to the Hermes Gateway. Each platform is configured via environment variables in `~/.hermes/.env`, with shared settings in `~/.hermes/config.yaml`.

**Docs:** https://hermes-agent.nousresearch.com/docs/user-guide/messaging/

> **References:** `references/windows-task-scheduler-gateway-death.md` — full diagnostic transcript for the Windows Scheduled Task "Task Exists But Process Is Dead" pattern. `references/feishu-tool-progress-flood.md` — per-platform `tool_progress: off` fix and config.yaml security-lock handoff. `references/feishu-file-delivery-pitfalls.md` — **document-class** delivery (PDF/PPT/DOCX/XLSX): allowlist dirs (`document_cache`), the backtick-vs-naked path-format quirk (06-16 verified naked Windows path works, backticks are cross-version-safe), `extract_media` regex, `_FEISHU_DOC_UPLOAD_TYPES` → `.ppt/.pptx → file_type="ppt"`. Sister to `feishu-media-delivery.md` (mp4/video). `references/windows-admin-elevation-handoff.md` — the .txt-on-desktop handoff pattern when admin elevation is needed. `references/cron-auto-delivery-and-send.md` — **CRITICAL for cron jobs**: the final response IS the delivery (do not double-call `hermes send` to the home target), plus the `hermes send` programmatic invocation pattern and the `hermes.exe`/Device-Guard + `execute_code`-in-cron-mode workarounds. `references/thread-topics-routing.md` — **thread/topic routing across platforms** (Feishu forum topics, Discord threads, Slack threads, Telegram forum topics): `thread_id` extraction, reply-in-thread sending logic, `build_session_key` isolation rules, `group_sessions_per_user` / `thread_sessions_per_user` knobs, Feishu app permissions + events required for forum groups, anti-noise display config, verification recipe.

## Platform Configuration Reference

Each platform adapter is in `gateway/platforms/<name>.py`. Shared gateway config lives in `config.yaml`'s `display` section.

## User Allowlist (Critical — Silent Drop Pattern)

**Every platform has an allowlist.** If users are silently ignored (no response, no error), the allowlist is almost always the culprit.

```
FEISHU_ALLOW_ALL_USERS=false      # default
FEISHU_ALLOWED_USERS=             # empty = nobody allowed
TELEGRAM_ALLOWED_USERS=           # empty = nobody
DISCORD_ALLOWED_USERS=           # empty = nobody
SLACK_ALLOWED_USERS=             # empty = nobody
```

**When a user messages the bot and gets no response:**
1. Check the gateway log: `tail -30 ~/.hermes/logs/gateway.log`
2. Look for `denied` or `allowlist` — that's the diagnosis
3. Authorize via the pairing flow:

```bash
# Step 1: User sends a message to the bot in the platform app
# Step 2: Approve the pending pairing request
hermes pairing list          # see pending tokens
hermes pairing approve <platform> <token>
hermes pairing revoke <platform> <token>   # remove access
```

Or open up globally in `~/.hermes/.env`:
```
FEISHU_ALLOW_ALL_USERS=true     # allow all Feishu users
TELEGRAM_ALLOW_ALL_USERS=true   # allow all Telegram users
```

**Allowlist logic:**
- `ALLOW_ALL_USERS=true` → everyone allowed
- `ALLOW_ALL_USERS=false` + `ALLOWED_USERS=<comma-separated IDs>` → only listed users
- `ALLOW_ALL_USERS=false` + `ALLOWED_USERS=` (empty) → nobody allowed (silent drop)

## Gateway Lifecycle

```bash
# Start
hermes gateway run --replace     # foreground (Ctrl+C to stop)
hermes gateway install           # install as background service

# Control
hermes gateway start/stop/restart
hermes gateway status            # check if running

# On Windows: uses Task Scheduler (Scheduled Task "Hermes_Gateway")
# On Linux/macOS: uses systemd user service
```

## Platform-Specific Notes

### Feishu (Lark)

```env
FEISHU_APP_ID=cli_xxxx
FEISHU_APP_SECRET=xxxx
FEISHU_DOMAIN=feishu
FEISHU_CONNECTION_MODE=websocket   # or webhook
FEISHU_ALLOW_ALL_USERS=false
FEISHU_ALLOWED_USERS=
FEISHU_GROUP_POLICY=open
```

Key files: `gateway/platforms/feishu.py`, `feishu_comment.py`, `feishu_comment_rules.py`.

### Telegram

```env
TELEGRAM_BOT_TOKEN=123456:ABC-DEF
TELEGRAM_ALLOWED_USERS=
TELEGRAM_ALLOW_ALL_USERS=false
```

### Discord

```env
DISCORD_BOT_TOKEN=xxxx
DISCORD_ALLOWED_USERS=
DISCORD_ALLOW_ALL_USERS=false
DISCORD_GUILD_MODE=auto   # auto-join DM channels
```

### Slack

```env
SLACK_BOT_TOKEN=xoxb-xxxx
SLACK_ALLOWED_USERS=
SLACK_ALLOW_ALL_USERS=false
```

## Tool Progress — Controlling Mid-Task Notifications

When the agent is running tools (web search, file ops, etc.), the gateway can send progress messages to the platform. This generates **many messages** on messaging apps.

**Config:** `display.tool_progress` in `~/.hermes/config.yaml`

| Value | Effect |
|-------|--------|
| `all` (default) | Send a message each time a tool starts and finishes |
| `final` | Send only one message when all tools are done, summarizing the task |
| `errors` | Silent until an error occurs |

**Recommendation for messaging platforms:**
- Use `final` to reduce message noise
- Use `errors` for quiet/silent operation

```yaml
display:
  tool_progress: final    # hide tool-by-tool progress, show only final result
```

**Per-platform override (preferred for chatty platforms):**

`display.tool_progress` is a *global* default; individual platforms can override it under `display.platforms.<name>.tool_progress`. Use this when one platform floods (e.g. Feishu — every tool call is a new message; unlike Telegram which streams into a draft) but you want to keep `all` everywhere else.

Built-in platform defaults from `gateway/display_config.py` (overridable):
- Telegram → `off` (mobile inbox is noisy; tool chrome wastes space)
- Slack → `off` (Bolt posts can't be edited like CLI; tools would flood channels)
- Feishu, Discord, others → inherit global default (`all`)

```yaml
display:
  tool_progress: all                # global default
  platforms:
    feishu:
      streaming: false              # Feishu has no message-edit, so each tool = new bubble
      tool_progress: off            # silence tool chrome on Feishu specifically
    telegram:
      streaming: true               # default, shown for reference
    discord:
      streaming: false
      tool_progress: off
```

**Why `streaming: false` matters for Feishu:** Telegram can edit a draft message in place, so tool progress streams as a single block. Feishu (and most chat platforms) cannot — every chunk/tool becomes a separate message. Pair `streaming: false` with `tool_progress: off` to make Feishu behave like a "final answer only" channel.

**To set via CLI (avoids the security lock on `config.yaml`):**
```bash
hermes config set display.platforms.feishu.tool_progress off
hermes config set display.platforms.feishu.streaming false
```

**Restart required** — the config is read at gateway startup. After editing:
```bash
hermes gateway restart
```

**Diagnostic recipe when "too many tool messages" appears:**
1. Check current value: `hermes config get display.tool_progress`
2. Check per-platform: `hermes config get display.platforms` (may not list unless set)
3. Look at `display.platforms` in `~/.hermes/config.yaml` directly
4. The agent cannot write `config.yaml` directly (security lock); user must run `hermes config set` or edit the file themselves
5. The chrome being suppressed is the emoji-prefixed `tool_name: preview` from `BasePlatformAdapter.format_tool_event()` in `gateway/platforms/base.py`. Returning `None` from that method eats the event entirely

## Shared Display Settings

```yaml
display:
  tool_progress_command: false    # hide /tool slash command output
  tool_preview_length: 0         # 0 = no preview truncation
  cleanup_progress: false         # don't delete progress messages
  streaming: true                # stream responses as they arrive
```

## Troubleshooting Silent Drops

**Symptom:** User sends a message on a platform, bot never responds.

**Diagnosis:**
```bash
tail -30 ~/.hermes/logs/gateway.log | grep -i "denied\|allowlist\|feishu\|telegram"
```

**Common causes:**
1. User not on allowlist → fix with `hermes pairing approve`
2. Gateway not running → fix with `hermes gateway start`
3. Platform not connected → check `gateway.log` for platform-specific errors
4. Webhook mode: wrong endpoint URL registered with the platform
5. WebSocket mode: connection dropped → check platform adapter logs

**Gateway not running on Windows:**
```bash
hermes gateway start
```
If already running, you'll see "Gateway already running (PID N)". Use `restart` instead.

### Windows: "gateway start" doesn't actually start it

**Pitfall:** `hermes gateway start` on Windows doesn't spawn a new process — it triggers the Scheduled Task `Hermes_Gateway` and waits 6s for it to come up. If the Task itself is broken, you'll see:
```
⚠ Launched gateway via Scheduled Task 'Hermes_Gateway', but no process detected after 6s.
```

**Before assuming "just start it":** verify the Task actually works. Check `LastTaskResult` and the `Execute` path:

```powershell
# Check Task state
Get-ScheduledTaskInfo -TaskName 'Hermes_Gateway' | Format-List LastRunTime,LastTaskResult,NextRunTime

# Check what the Task is trying to run
(Get-ScheduledTask -TaskName 'Hermes_Gateway').Actions | Format-List Execute,Arguments
```

**Common Windows Task failure modes** (all show `LastTaskResult=1`):

| Symptom | Root cause | Fix |
|---|---|---|
| `Execute` path points to `gateway-service\Hermes_Gateway.cmd` but that directory doesn't exist | Stale install / wrong path | `hermes gateway install` to re-register, or fix the path manually |
| `LogonType=Interactive` and system is locked/no user session | Can't run in non-interactive session | Reinstall with `hermes gateway install` (sets `S4U`/service logon) |
| `RestartCount=0` + `StartWhenAvailable=False` | Gateway died, Task won't auto-recover | Patch the Task: `Set-ScheduledTask ... -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)` |
| `MultipleInstances=IgnoreNew` + zombie process | Old `hermes.exe` holding port/socket but not serving | `Get-Process hermes \| Stop-Process -Force` then `hermes gateway start` |
| `LastRunTime` is recent but `gateway.log` not updated | Child process started but didn't inherit log handle (path issue or no_stdout redirect) | Check `gateway-stdio.log`; the .cmd wrapper may need the working dir set |

**Quick "is the gateway alive right now" check** (Windows):
```powershell
Get-Process python -ErrorAction SilentlyContinue |
  Where-Object { $_.Path -like '*hermes*' -or $_.CommandLine -like '*gateway*' } |
  Format-Table Id,StartTime,CPU,WorkingSet64
```
Note: invoke from **plain PowerShell** or quote `$_.Path` carefully. In git-bash the `$_` and `$_.Path` will be expanded by bash BEFORE PowerShell sees it, breaking the filter — prefer:
```powershell
Get-Process python -ErrorAction SilentlyContinue | Format-Table Id,StartTime
```
and visually scan for hermes-gateway processes (StartTime within last few minutes, large WorkingSet64 ~150-400MB).

**Quick recovery (gateway died, Task broken):**
```bash
# 1. Stop any zombie
powershell -NoProfile -Command "Get-Process python -ErrorAction SilentlyContinue | Where-Object StartTime -gt (Get-Date).AddMinutes(-5) | Stop-Process -Force"

# 2. Try Task-based start (works if Task is healthy)
hermes gateway start

# 3. If Task fails: run gateway directly in foreground or as background terminal process
#    (lasts only until logout/reboot; fix the Task for permanence)
C:\Users\ZhenpingXing\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe gateway run
```

**When the Task itself needs to be removed/reinstalled (admin required):**

The Hermes CLI runs as a non-admin process by default. Scheduled Tasks at the `\` root path require **admin elevation** to `Unregister-ScheduledTask`, even when the current user owns the Task. `hermes gateway uninstall` on Windows also requires admin (it doesn't fall back gracefully). The agent **cannot** silently elevate — there is no `runas` / UAC bypass available through hermes tools.

**Handoff pattern when admin is needed and the user is on mobile (Feishu):**

1. **Do NOT write a self-elevating .ps1/.bat to the desktop.** Earlier attempts (e.g. a script that does `Start-Process PowerShell -Verb RunAs` to trigger UAC) leak multiple PowerShell windows, the `pause` at the end of the elevated branch leaves an unkillable window, and the desktop gets polluted with junk the agent has to clean up afterward. The user explicitly flagged this as garbage.
2. **Do NOT paste long PowerShell commands into the Feishu chat.** The user is often on mobile and can't easily copy multi-line quoted strings.
3. **The correct handoff:** write a **plain `.txt` file to the user's desktop** (`C:\Users\ZhenpingXing\Desktop\`) containing:
   - The exact 1-line command to run (single-quoted PowerShell args, no bash-interpolation hazards)
   - The 2-3 step launch sequence (Start → right-click PowerShell → "Run as administrator" → paste → Enter)
   - What success looks like vs. what failure looks like

Example `.txt` content (for the broken `Hermes_Gateway` Task):
```
右键开始菜单 → 选 "终端 (管理员)" 或 "Windows PowerShell (管理员)" → 弹窗点 "是" → 在蓝色窗口里粘贴下面这一行 → 回车：

Unregister-ScheduledTask -TaskName 'Hermes_Gateway' -Confirm:$false

成功后窗口不报错、可以随手关掉。失败会显示红色 "拒绝访问"，截给我看。
```

**Why the bash `$false` quoting hazard matters here:** `powershell -Command "Unregister-ScheduledTask ... -Confirm:$false"` invoked from a git-bash terminal silently strips `$false` to empty (the `:` is bash parameter expansion). Symptom: `ParameterRequiresArgument` error. Workarounds when the agent must run the command itself:
- Write the command to a `.cmd` file and invoke via `cmd.exe //c <file>` (no bash expansion inside the .cmd body)
- Use single-quoted PowerShell: `powershell -NoProfile -Command '...'` (no bash expansion, but then internal quotes need escaping)
- Use the `-File` form: `powershell -File script.ps1`

When delegating to the user via .txt, prefer the **single-quoted** form so they can paste it as-is into a fresh admin PowerShell.

## Platform Connection Testing

Test a platform connection by sending a message from the platform to the bot. If no response:
1. Check gateway log for the inbound message
2. If no inbound → platform-side webhook/websocket issue
3. If inbound but no response → allowlist or platform config issue

## Adding a New Platform

See `gateway/platforms/ADDING_A_PLATFORM.md` for the adapter interface.
Each platform needs:
- `~/.hermes/.env` credentials
- Platform-specific env vars (`_ALLOW_ALL_USERS`, `_ALLOWED_USERS`, etc.)
- Bot token / app credentials from the platform developer portal