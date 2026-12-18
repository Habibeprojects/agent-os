# Open the Agent OS Command Centre (Windows). Usage: powershell -ExecutionPolicy Bypass -File scripts\cc.ps1
$root = Split-Path -Parent $PSScriptRoot
$py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
$a = @(); if ($py -eq "py") { $a = @("-3") }
& $py @a "$root\apps\command-centre\server.py"
