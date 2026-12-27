# Convert avatar\art.json and render one GIF per Muse state (no board needed).
#   .\tools\preview.ps1 [-OutDir <dir>] [-Art <art.json>]   default: avatar\preview
# Art: avatar\local\art.json when it exists (personal, git-ignored), else avatar\art.json.
param([string]$OutDir, [string]$Art)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'sdk.ps1')
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw "no .venv: run .\tools\setup.ps1 first" }
$args_ = @((Join-Path $PSScriptRoot 'preview.py'))
if ($OutDir) { $args_ += $OutDir }
if ($Art) { $args_ += @('--art', $Art) }
& $python @args_
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
