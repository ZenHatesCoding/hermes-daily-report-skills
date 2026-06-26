---
name: windows-task-scheduler-gateway-death
description: Reference for diagnosing Hermes gateway death on Windows when Scheduled Task 'Hermes_Gateway' shows LastTaskResult=1, NextRunTime empty, and gateway.log has not been touched in minutes despite the memory_monitor heartbeat being recent.
type: reference
---

# Windows Task Scheduler gateway death — diagnostic transcript

## Symptom pattern (2026-06-02 incident)

- User reports: "飞书断联了" / "I sent a message, no response"
- `tail gateway.log` shows last entry is `INFO memory_monitor` from N minutes ago — no `[Feishu] Received raw message`
- `Get-ScheduledTaskInfo -TaskName 'Hermes_Gateway' | Format-List`:
  - `LastRunTime` = recent (e.g. 8:38:47) — Task DID try to start
  - `LastTaskResult` = **1** (not 0x800710E0 "operator declined", not 0x80041321 "service not installed" — generic failure)
  - `NextRunTime` = **empty** (Task is done; won't auto-resume)
  - `NumberOfMissedRuns` = 0 (Task only runs on demand, not on schedule)
- `hermes gateway start` returns:
  ```
  ⚠ Launched gateway via Scheduled Task 'Hermes_Gateway', but no process detected after 6s.
  ```
  → `hermes gateway start` does NOT spawn a process directly; it re-triggers the broken Task.

## Root cause

The Task's `Actions[0].Execute` points to a path that **no longer exists**, or `LogonType=Interactive` blocks it from running in the current session. Either way the Task exits within milliseconds, returning Result=1, and `RestartCount=0` + `StartWhenAvailable=False` means the Task will never auto-recover.

Verify with:
```powershell
(Get-ScheduledTask -TaskName 'Hermes_Gateway').Actions | Format-List Execute,Arguments
(Get-ScheduledTask -TaskName 'Hermes_Gateway').Principal | Format-List Id,UserId,RunLevel,LogonType
```

Concrete example (this incident):
```
Execute : C:\Users\ZhenpingXing\AppData\Local\hermes\gateway-service\Hermes_Gateway.cmd
LogonType : Interactive
RunLevel  : Limited
```
The `gateway-service` directory does not exist (`ls: cannot access ... No such file or directory`).

## Why gateway.log is misleading

The `memory_monitor` INFO log line is written by the **gateway Python process**. When the Task can't start the process, no new lines are written. So:
- 5 minutes of silence in `gateway.log` ⇒ gateway process is dead, not "just busy"
- `hermes logs gateway --since 1h --level WARNING` returning empty past the cutoff confirms it

## Quick recovery (manual)

```bash
# Direct foreground (lasts until Ctrl+C or logout)
C:\Users\ZhenpingXing\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe gateway run

# Or background-friendly: start it via Task Scheduler
# After fixing the Task or running `hermes gateway install`:
hermes gateway start
```

## Permanent fix (reinstall the Task correctly)

```bash
hermes gateway install   # registers a new Scheduled Task with correct path
hermes gateway start
```

The new Task should have:
- `LogonType` = S4U or Service (not Interactive)
- `RunLevel` = Highest (no UAC prompt)
- `RestartCount` = 3
- `RestartInterval` = PT1M
- `StartWhenAvailable` = True (if you want catch-up on wake)

If `hermes gateway install` is unavailable, patch manually:
```powershell
$task = Get-ScheduledTask -TaskName 'Hermes_Gateway'
$task.Settings.RestartCount = 3
$task.Settings.RestartInterval = 'PT1M'
$task.Settings.StartWhenAvailable = $true
$task | Set-ScheduledTask
```

## Bash/PowerShell quoting gotcha

`$_.Path` in a PowerShell `Where-Object` script block **will be expanded by git-bash** if you invoke `powershell -NoProfile -Command "..."` from a bash shell. The `$_` and `$_.Path` get bash-variable-expanded to empty strings, breaking the filter silently. Workarounds:
- Avoid `$_.X` filters in `powershell -Command "..."` from bash
- Use a non-pipeline approach: `Get-Process python | Format-Table Id,StartTime` and visually scan
- Or write a `.ps1` file and invoke `powershell -File script.ps1` (no bash expansion)

## PowerShell path: cannot use hermes-cli subcommand from bash

Some `hermes` subcommands (`platforms`, `platforms test`, etc.) **don't exist** in this version. Correct top-level subcommands: `hermes gateway {start,stop,restart,status,install,uninstall,list,setup}`, `hermes logs {agent,errors,gateway,gui}`. Trying a non-existent one just dumps the help — easy to mistake for "command not found" or "needs install".
