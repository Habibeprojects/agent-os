# Agent OS installer (Windows). Usage: powershell -ExecutionPolicy Bypass -File scripts\install.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = $null
foreach ($c in @("py", "python", "python3")) { if (Get-Command $c -ErrorAction SilentlyContinue) { $py = $c; break } }
if (-not $py) { Write-Host "Python 3 not found. Install it from python.org (tick 'Add to PATH'), then run again."; exit 1 }
$pyArgs = @()
if ($py -eq "py") { $pyArgs = @("-3") }
& $py @pyArgs "$root\scripts\os.py" install @args
& $py @pyArgs "$root\scripts\os.py" doctor
Write-Host ""
Write-Host "Optional (recommended): $py $($pyArgs -join ' ') scripts\os.py settings   -> review, then add --apply"
