# Feishu tool-progress flood — diagnostic transcript (2026-06-04)

User complaint: "你每次都把中间思考过程工具调用通过飞书发给我，我飞书消息太多了" — followed by clarification that the noise was the tool-call chrome messages themselves (not the assistant's progress narration).

## Root cause

- Global default `display.tool_progress: all` is in effect for Feishu.
- `gateway/platforms/feishu.py` does NOT override `format_tool_event()` → falls through to `BasePlatformAdapter.format_tool_event()` in `gateway/platforms/base.py:1955` → returns `f"{emoji} {event.tool_name}: \"{preview}\""` for every tool.
- Feishu adapter has no message-edit capability, so each tool event becomes a **separate Feishu message** (unlike Telegram which streams into one draft).
- Net result: a 5-tool task sends 5 chrome bubbles + the final answer = 6 messages instead of 1.

## Fix (per-platform override)

Added under existing `display.platforms` block in `~/.hermes/config.yaml`:

```yaml
platforms:
  feishu:
    streaming: false
    tool_progress: off
```

(Slack and Telegram already have `tool_progress: off` as built-in defaults in `gateway/display_config.py:118`; Feishu didn't, which is why it was flooding.)

## Why the agent can't just write the config

`hermes-agent` blocks `patch` / `write_file` on `config.yaml`:
> Refusing to write to Hermes config file: ... Agent cannot modify security-sensitive configuration.

User has to either:
- Run `hermes config set display.platforms.feishu.tool_progress off` (and same for `streaming: false`), then `hermes gateway restart`.
- Edit `~/.hermes/config.yaml` directly.

## Pitfalls

- Don't confuse `display.tool_progress` (global default) with `display.tool_progress_command` (controls `/tool` slash command output, unrelated).
- `display.platforms.<name>.tool_progress` overrides global for that platform only; global stays in effect for all other platforms.
- The agent's security lock on `config.yaml` is intentional and survives even when the file is clearly a config (not a binary). Don't try `terminal sed -i` as a workaround unless the user explicitly authorizes it — the lock is there to prevent drift, and bypassing it confuses the security model.
- Restart is required; config is read at gateway startup, not on every message.
- `streaming: false` for Feishu is **paired with** `tool_progress: off` — flipping only one still leaves noise.

## Verification

After restart, send a multi-tool task from Feishu. Expected:
- 1 incoming message: the user's task
- 0 intermediate tool-chrome bubbles
- 1 outgoing message: the final answer
- (Optionally) a `tool_progress_prompt` seen-flag set in `~/.hermes/config.yaml` under `seen:` — the one-time wizard prompt gets suppressed once acknowledged.

## Related code locations

- `gateway/platforms/base.py:1955` — `format_tool_event()` default chrome renderer
- `gateway/display_config.py:118` — per-platform defaults (Slack/Telegram off)
- `config.yaml:280-294` — `display.platforms` and `display.tool_progress`
