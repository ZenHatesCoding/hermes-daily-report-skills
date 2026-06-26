---
name: windows-admin-elevation-handoff
description: Reference for the exact pattern when the agent needs to remove/reinstall a Windows Scheduled Task but cannot itself obtain admin elevation. Documents the 2026-06-02 incident: Hermes_Gateway Task pointed to a non-existent .cmd, Unregister required admin, and the agent's first attempt (self-elevating .ps1 on the user's desktop) was a usability disaster.
type: reference
---

# Windows admin-elevation handoff — when the agent can't do it itself

## Symptom pattern

- A `hermes gateway` lifecycle operation (Unregister, reinstall, modify `RestartCount`/`LogonType` on the Scheduled Task `Hermes_Gateway`) returns `0x80070005 Access Denied` from PowerShell.
- `hermes gateway uninstall` either errors out or silently no-ops.
- The Terminal/agent process is `IsAdmin: False` (verified by `([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)`).
- The user is currently on mobile (Feishu) and can't easily type long PowerShell commands.

## Why this happens

- Hermes CLI runs as a non-admin process. There is no `runas`/UAC-bypass channel exposed through the hermes tools.
- Scheduled Tasks at the `\` root path are considered "system" tasks and require admin to register, modify, or unregister, even when the current user owns them.
- The `hermes gateway install/uninstall` Windows path uses `schtasks`/ScheduledTask API under the hood, and does not auto-elevate.

## What NOT to do (verified bad pattern, 2026-06-02)

I (the agent) wrote a `.ps1` to the user's desktop with this logic:

```powershell
# Detect non-admin and self-elevate
$isAdmin = ... 
if (-not $isAdmin) {
    Start-Process PowerShell -Verb RunAs -ArgumentList "-NoProfile -Command `"& '$PSCommandPath'`""
    exit
}
# ... actual delete + verification + pause
pause
```

**Why this was wrong:**
1. The user double-clicked it. PowerShell ran, detected non-admin, spawned an **elevated** PowerShell via UAC. The user clicked "Yes" on UAC.
2. The elevated window inherited the script and ran all of it, including the **trailing `pause`**. So the elevated window refused to close.
3. The original (non-elevated) window also ran the non-admin branch and called `Start-Process` again — but the user said "蓝窗口关都关不掉" (blue windows flooding, can't close them). Multiple stacked PowerShell windows opened.
4. The agent then had to clean up: kill stray `powershell` processes, delete the .ps1 and the .cmd helper, verify the desktop is clean.
5. User reaction: **"你写的什么垃圾"** — explicit frustration signal.

## The correct pattern

1. Diagnose the situation, confirm `IsAdmin: False` and confirm `0x80070005` is the error code.
2. **Write a `.txt` file to `C:\Users\ZhenpingXing\Desktop\`** (NOT a .ps1, NOT a .bat, NOT a self-elevating script).
3. The .txt contains:
   - The exact single-line command to run (use **single-quoted** PowerShell args — no bash `$` interpolation hazard)
   - A 2-3 step launch sequence: open Start → search "powershell" → right-click "Run as administrator" → click "Yes" on UAC → paste → Enter
   - What success looks like (no error) vs. failure (red "拒绝访问")
4. Do NOT add `pause`, do NOT add UAC logic in the file. The user types one line in an admin window, sees the result, closes the window — done.

Example .txt body (for unregistering a broken `Hermes_Gateway` Task):

```
右键开始菜单 → 选 "终端 (管理员)" 或 "Windows PowerShell (管理员)" → 弹窗点 "是" → 在蓝色窗口里粘贴下面这一行 → 回车：

Unregister-ScheduledTask -TaskName 'Hermes_Gateway' -Confirm:$false

成功后窗口不报错、可以随手关掉。失败会显示红色 "拒绝访问"，截给我看。
```

## Why single-quotes matter for the user-pasted command

- Inside PowerShell, `-Confirm:$false` is valid (the `:`-suffix style). Single quotes around the whole PowerShell argument prevent bash/MSYS from interpreting `$false` as a shell variable.
- When the user pastes it into their own **admin PowerShell** (not bash), the quoting is harmless — the inner single-quotes are PowerShell single-quoted strings and work as expected.
- If the agent tries to run it itself from bash: `powershell -Command "Unregister-ScheduledTask ... -Confirm:$false"` → bash eats `$false`. Symptom: `ParameterRequiresArgument` error. Workarounds: `.cmd` wrapper, `-File` form, or single-quoted `-Command` with internal escaping.

## Generalization

This pattern applies to **any** Windows admin-required task the user might need to run, not just Scheduled Task deletion:
- Registering a system-level service (`New-Service` with `-StartupType Automatic` + `-Description`)
- Modifying firewall rules that require elevation
- Installing device drivers
- Modifying registry at `HKEY_LOCAL_MACHINE`

In all of these: same diagnosis (check `IsAdmin`, confirm `0x80070005`), same handoff (`.txt` on desktop with single-line command + launch steps), no self-elevating scripts.

## Related session artifacts

- 2026-06-02 08:33 session: First discovered the bad Task, tried to delete, hit Access Denied.
- 2026-06-02 08:39 session (followup): Wrote the broken self-elevating .ps1, user pushed back. Wrote the correct .txt, user accepted.
- Skill `hermes-gateway-platforms` `SKILL.md` carries the workflow-level lesson.
