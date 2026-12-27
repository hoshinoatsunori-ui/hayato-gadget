# One-time setup of the Windows development environment for this repo.
#   .\tools\setup.ps1            check and set up (.venv, SDK)
#   .\tools\setup.ps1 -Install   also install missing Python / GCC / ESP-IDF with winget + EIM
# Safe to run again.
param([switch]$Install)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$IdfVersion = 'v6.0.3'
$IdfBase = 'C:\Espressif'

function Update-SessionPath {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' +
                [Environment]::GetEnvironmentVariable('Path', 'Machine')
}
Update-SessionPath   # pick up tools installed since this terminal opened
function Test-Cmd([string]$name) { [bool](Get-Command $name -ErrorAction SilentlyContinue) }
function Install-Winget([string]$id, [string[]]$extra = @()) {
    winget install --id $id --silent --accept-package-agreements --accept-source-agreements @extra
    Update-SessionPath
}

# Python 3.13 (the Microsoft Store alias in WindowsApps is not a real install)
$hasPy = (Test-Cmd 'py') -and ((& py -3.13 --version 2>$null) -match '3\.13')
if (-not $hasPy) {
    if ($Install) { Install-Winget 'Python.Python.3.13' @('--scope', 'user') }
    else { throw 'Python 3.13 not found: run .\tools\setup.ps1 -Install' }
}
Write-Host "python : $(& py -3.13 --version)"

# Host C compiler for tests and previews
if (-not ((Test-Cmd 'gcc') -or (Test-Cmd 'clang') -or (Test-Cmd 'cc') -or $env:CC)) {
    if ($Install) { Install-Winget 'BrechtSanders.WinLibs.POSIX.UCRT' }
    else { throw 'no C compiler (gcc): run .\tools\setup.ps1 -Install' }
}
if (Test-Cmd 'gcc') { Write-Host "gcc    : $((gcc --version)[0])" }

# Repo virtual environment
$venvPy = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPy)) { & py -3.13 -m venv (Join-Path $root '.venv') }
& $venvPy -m pip install -q --upgrade pip
& $venvPy -m pip install -q -r (Join-Path $root 'requirements-dev.txt')
Write-Host "venv   : $venvPy"

# Muse Gadget SDK at the pinned commit
. (Join-Path $PSScriptRoot 'sdk.ps1')
Write-Host "sdk    : $env:MUSE_SDK"

# ESP-IDF (only needed for firmware builds)
$activate = Get-ChildItem $IdfBase -Recurse -Filter "Microsoft.$IdfVersion.PowerShell_profile.ps1" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $activate -and $Install) {
    if (-not (Test-Cmd 'eim')) { Install-Winget 'Espressif.EIM-CLI' }
    eim install -i $IdfVersion -t esp32s3 -p $IdfBase -n true -a true
    $activate = Get-ChildItem $IdfBase -Recurse -Filter "Microsoft.$IdfVersion.PowerShell_profile.ps1" -ErrorAction SilentlyContinue | Select-Object -First 1
}
if ($activate) { Write-Host "esp-idf: $($activate.FullName)" }
else { Write-Host "esp-idf: not installed (previews and tests work; builds need: .\tools\setup.ps1 -Install)" }
