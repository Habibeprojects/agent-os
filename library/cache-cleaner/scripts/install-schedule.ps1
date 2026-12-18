# Registers (or updates) the daily "Cache Cleaner (Claude)" task for the current user. No admin rights needed.
#   powershell -ExecutionPolicy Bypass -File install-schedule.ps1 [-Time 13:00]
# Remove it:   Unregister-ScheduledTask -TaskName 'Cache Cleaner (Claude)' -Confirm:$false
# Run it now:  Start-ScheduledTask -TaskName 'Cache Cleaner (Claude)'
param([string]$Time = '13:00')
$vbs = Join-Path $PSScriptRoot 'run-hidden.vbs'
$action = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument ('"' + $vbs + '"')
$trigger = New-ScheduledTaskTrigger -Daily -At $Time
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1)
$task = Register-ScheduledTask -TaskName 'Cache Cleaner (Claude)' -Action $action -Trigger $trigger -Settings $settings -Description 'Removes only rebuildable caches (build caches, Python caches, junk files, temp older than 7 days) from projects untouched for 7+ days. Project caches are held 3 days (undo: node ~/.claude/skills/cache-cleaner/scripts/clean.mjs --restore). Log: ~/.claude/cache-cleaner/logs' -Force
"registered '$($task.TaskName)': daily at $Time (runs at next start if the PC was off)"
