' Runs cache-cleaner with no console window. Used by the "Cache Cleaner (Claude)" scheduled task.
' The scheduled run only cleans caches untouched for scheduledMinAgeDays (config.json) and purges expired holds.
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
script = fso.BuildPath(fso.GetParentFolderName(WScript.ScriptFullName), "clean.mjs")
sh.Run "node """ & script & """ --apply --scheduled", 0, False
