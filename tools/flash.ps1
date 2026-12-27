# Flash the firmware built by tools\build.ps1 to an M5StickS3.
#   .\tools\flash.ps1 -Port COM5 -Backup   first time: back up the factory flash, then flash Muse
#   .\tools\flash.ps1 -Port COM5           later flashes
#   .\tools\flash.ps1 -Port COM5 -Monitor  flash, then open the serial monitor (Ctrl+] to quit)
# The first time, the stick must already show up as a USB JTAG/serial port: see
# docs/DESIGN.md §3.6 (UiFlow2 REPL step). Until Muse is on, a reset boots UiFlow2,
# so the backup runs with --after no-reset.
# The backup goes to %LOCALAPPDATA%\muse-gadgets\backups (outside the repo, never committed).
param(
    [Parameter(Mandatory)][string]$Port,
    [switch]$Backup,
    [switch]$Monitor,
    [ValidateSet('unifont', 'noto', 'none')][string]$Cjk = 'unifont',
    [switch]$StockAvatar,
    [switch]$NoOverlay,
    [string]$IdfActivate,
    [string]$BuildRoot
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'sdk.ps1')

if (-not $BuildRoot) {
    $BuildRoot = if ($env:HAYATO_BUILD_ROOT) { $env:HAYATO_BUILD_ROOT } else { Join-Path $env:LOCALAPPDATA 'hayato-gadget' }
}
$tag = if ($StockAvatar) { "$Cjk-stock" } else { $Cjk }
if ($NoOverlay) { $tag = "$tag-sdk" }
$build = Join-Path $BuildRoot "build-sticks3-$tag"
if (-not (Test-Path (Join-Path $build 'flash_args'))) { throw "no build in ${build}: run .\tools\build.ps1 first" }

if (-not $IdfActivate) {
    $found = Get-ChildItem 'C:\Espressif' -Recurse -Filter 'Microsoft.v6.0.3.PowerShell_profile.ps1' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) { $IdfActivate = $found.FullName }
}
if (-not $IdfActivate) { throw 'ESP-IDF v6.0.3 not found: run .\tools\setup.ps1 -Install, or pass -IdfActivate' }
. $IdfActivate | Out-Null

# Native stderr (esptool's progress) must not be fatal under Windows PowerShell 5.1.
$ErrorActionPreference = 'Continue'
if ($Backup) {
    $bk = python (Join-Path $env:MUSE_SDK 'tools\flash_backup.py') sticks3 --chip esp32s3 -p $Port --after no-reset 0 0x800000
    $rc = $LASTEXITCODE
    if ($rc -eq 3) { Write-Host 'backup: this unit already has one, kept' }
    elseif ($rc -ne 0) { Write-Error "backup failed (exit $rc): nothing was written to the stick"; exit 1 }
    else {
        $bk = "$bk".Trim()
        Write-Host "backup: $bk"
        Write-Host "sha256: $((Get-FileHash -Algorithm SHA256 $bk).Hash)"
    }
}

Push-Location $build
try {
    python -m esptool --chip esp32s3 -p $Port -b 460800 --before default-reset --after hard-reset write-flash '@flash_args'
    $rc = $LASTEXITCODE
} finally { Pop-Location }
if ($rc -ne 0) { Write-Error "flash failed (exit $rc). Don't power-cycle the stick: retry the same command."; exit 1 }
Write-Host 'flashed.'

if ($Monitor) {
    Push-Location $env:MUSE_SDK
    try { idf.py -B ($build -replace '\\', '/') -p $Port monitor --no-reset } finally { Pop-Location }
}
