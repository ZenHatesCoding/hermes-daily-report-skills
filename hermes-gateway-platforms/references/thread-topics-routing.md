# Thread / Topic Routing Across Platforms

How Hermes routes messages in "threaded" conversations (Feishu forum topics,
Discord threads, Slack threads, Telegram forum topics). **Topic support is
native — the gateway already extracts `thread_id`, routes by it, and replies
into the right thread. No custom patching required.**

## Core Concept: `thread_id` is a First-Class Field

`gateway/session.py::SessionSource` carries `thread_id` and `parent_chat_id`
as named fields. Every adapter that supports threads populates these on
inbound, and `build_session_key()` uses them to bucket the session.

- `thread_id` — the thread/topic's own ID (in Feishu = `om_xxxx`/`thread_xxxx`)
- `parent_chat_id` — the parent group/channel the thread lives in

A message without `thread_id` lands in the parent chat's session. With one,
it lands in `agent:main:<platform>:<chat_type>:<chat_id>:<thread_id>`.

## Feishu (Lark) — Forum Topics

### Inbound: `thread_id` is auto-extracted

`gateway/platforms/feishu.py` line 3061:
```python
thread_id = getattr(message, "thread_id", None) or getattr(message, "root_id", None) or None
```
Both are populated by the SDK depending on event version — `root_id` is the
fallback for older event payloads. Source is then built with `thread_id=...`.

### Outbound: replies land in the topic

Line 4396–4413 — `_send_raw_message()`:
```python
reply_in_thread = bool((metadata or {}).get("thread_id"))
if effective_reply_to:
    body = self._build_reply_message_body(..., reply_in_thread=reply_in_thread, ...)
    request = self._build_reply_message_request(effective_reply_to, body)
    return await asyncio.to_thread(self._client.im.v1.message.reply, request)

# Fallback: when reply→create, use thread_id as receive_id so the message
# lands in the topic instead of the main chat.
_thread_id = (metadata or {}).get("thread_id")
if _thread_id:
    body = self._build_create_message_body(...)
    request = self._build_create_message_request("thread_id", body)
```
Two-pronged: if there's a `reply_to`, build a threaded reply (with
`reply_in_thread=True`); otherwise fall back to creating a new message and
pass `thread_id` as the `receive_id` so the API knows to place it inside the
topic rather than the main chat.

### Required Feishu app permissions + events

Open Feishu developer console → your app:

1. **Permissions** (under "权限管理"):
   - `im:message` — receive/send messages
   - `im:message.group_at_msg` — only get @bot mentions (recommended; cuts noise)
   - `im:chat` or `im:chat:readonly` — read chat metadata for name resolution
2. **Event subscriptions** (under "事件订阅"):
   - `im.message.receive_v1` (mapped to `register_p2_im_message_receive_v1` in feishu.py:1618)
   - Scope: **"机器人所在的所有群"** (all groups the bot is in) — covers all
     forum topics automatically.
3. **Add the bot to the target forum group.** Bots receive zero events until
   they're a group member. In the group, send `@bot hello` to trigger first
   handshake.

### Session isolation knobs (config.yaml)

`build_session_key()` in `gateway/session.py` line 595–660 governs per-thread
session routing:

| Knob | Default | Effect |
|------|---------|--------|
| `platforms.<plat>.extra.group_sessions_per_user` | `True` | In non-threaded groups, isolate each user → separate session per user |
| `platforms.<plat>.extra.thread_sessions_per_user` | `False` | In threads, default to **shared session** (all participants see same context) |

Set via CLI:
```bash
hermes config set platforms.feishu.extra.thread_sessions_per_user true   # per-user in topics
hermes config set platforms.feishu.extra.group_sessions_per_user true    # per-user in main chat
```

**Read the session_key docstring** (session.py:619–626) for the full rule:
> When `thread_sessions_per_user=False` (default), threads are *shared*
> across all participants — user_id is NOT appended, so every user in the
> thread shares a single session. This is the expected UX for threaded
> conversations.

### Group access policy (.env)

```env
FEISHU_GROUP_POLICY=open        # open | allowlist | blacklist | admin_only | disabled
FEISHU_ALLOW_ALL_USERS=true
FEISHU_ALLOWED_USERS=            # only when policy=allowlist
```

`open` = bot responds in any group it's added to (any user can trigger).

## Other Platforms (Same Pattern, Different Field Names)

| Platform | Where threads live | SDK field |
|----------|--------------------|-----------|
| Discord | Forum channels, thread channels | `thread` object on message; channel is the thread |
| Slack | Thread parent + replies | `thread_ts` on message |
| Telegram | Forum topics (supergroups with topics enabled) | `message_thread_id` on `Message` |
| Feishu | Forum topics | `thread_id` / `root_id` |

All adapters follow the same SessionSource template: extract thread-like ID
→ `build_source(thread_id=...)` → `build_session_key()` handles isolation.

## Anti-Noise Config for Topic-Heavy Groups

Feishu (and any non-edit-in-place platform) cannot stream-edit one message;
every tool call = one new bubble. In a topic with 50 messages that's 50
extra bubbles of noise. Mitigation:

```yaml
display:
  tool_progress: final              # or 'errors' for true silence
  platforms:
    feishu:
      streaming: false              # Feishu has no message-edit
      tool_progress: off            # silence tool chrome on Feishu specifically
```

Or via CLI:
```bash
hermes config set display.platforms.feishu.tool_progress off
hermes config set display.platforms.feishu.streaming false
hermes gateway restart
```

## Verification Recipe

1. Add bot to a forum group.
2. Create a topic inside the group.
3. In the topic: `@bot hello`.
4. Check `hermes sessions list` — should see a key like
   `agent:main:feishu:group:oc_<group>:om_<topic>` (the `om_<topic>` part
   is the per-topic isolation).
5. In another topic: `@bot hello again`. New key with different `om_xxx`.
   Same user, different topic → different session = per-topic isolation ✓.
6. In topic A, send a follow-up without `@bot`. If
   `im:message.group_at_msg` is set, bot ignores it. If you opened full
   `im:message`, bot replies — and the reply stays in topic A (verify by
   checking the reply is under the topic, not under the main group chat).

## Common Pitfall: "Topic" vs "Regular Group" on Feishu

A regular group has no threads. `thread_id` is always `None`. The bot still
works — every message goes into the parent group's session (with
`group_sessions_per_user` deciding whether to subdivide per user).

A forum group has topics. Each topic = one thread. Bot works as above.

If a user complains "the bot's replies are showing up in the main group
instead of the topic" — confirm the group is actually a forum group (has
"话题" toggle in group settings) and that the inbound message has a
`thread_id`. If `thread_id` is `None` on inbound, the user is @-ing the bot
from the main group, not from inside a topic.