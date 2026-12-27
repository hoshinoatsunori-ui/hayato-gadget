# Build the Muse firmware for the M5StickS3 with this repo's overlay and avatar.
#   .\tools\build.ps1 [-Cjk unifont|noto|none] [-StockAvatar] [-NoOverlay] [-Art <art.json>] [-IdfActivate <C:\Espressif\tools\Microsoft.v6.0.3.PowerShell_profile.ps1>]
# -NoOverlay leaves out config\sdkconfig.hayato (the SDK's own reply layout), for A/B checks.
# Art: avatar\local\art.json when it exists (personal, git-ignored), else avatar\art.json.
# PowerShell counterpart of tools/build.sh. Needs ESP-IDF v6.0.3 (.\tools\setup.ps1 -Install).
# The SDK token file ($HOME\.config\muse-gadgets\sdkconfig.sdk_token, or
# $env:MUSE_SDK_TOKEN_FRAGMENT) is added last when it exists; without it the image
# builds and the token can be sent over serial later (SDK README, Build).
# Build output goes to -BuildRoot (default $env:HAYATO_BUILD_ROOT, else
# %LOCALAPPDATA%\hayato-gadget): outside Documents, because security software
# that guards Documents (e.g. Trend Micro Folder Shield) blocks the compiler there.
param(
    [ValidateSet('unifont', 'noto', 'none')][string]$Cjk = 'unifont',
    [switch]$StockAvatar,
    [switch]$NoOverlay,
    [string]$Art,
    [string]$IdfActivate,
    [string]$BuildRoot
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$AppSlot = 0x3E0000
function Slash([string]$p) { $p -replace '\\', '/' }

. (Join-Path $PSScriptRoot 'sdk.ps1')
$venvPy = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPy)) { throw 'no .venv: run .\tools\setup.ps1 first' }

# Avatar first, with the repo's Python (ESP-IDF's environment has no Pillow).
$avatarDst = Join-Path $env:MUSE_SDK 'components\muse\avatar\muse_pixel.c'
if ($StockAvatar) {
    Remove-Item -Force $avatarDst -ErrorAction SilentlyContinue
    $tag = "$Cjk-stock"
} else {
    if (-not $Art) {
        $local = Join-Path $root 'avatar\local\art.json'
        $Art = if (Test-Path $local) { $local } else { Join-Path $root 'avatar\art.json' }
    }
    Write-Host "art: $Art"
    $gen = Join-Path (Split-Path -Parent (Resolve-Path $Art)) 'generated\muse_pixel.c'
    & $venvPy (Join-Path $PSScriptRoot 'png2pixel.py') $Art -o $gen
    if ($LASTEXITCODE -ne 0) { exit 1 }
    New-Item -ItemType Directory -Force (Split-Path $avatarDst) | Out-Null
    # Only a changed avatar is copied: a new timestamp alone would recompile and relink it.
    $same = (Test-Path $avatarDst) -and ((Get-FileHash $gen).Hash -eq (Get-FileHash $avatarDst).Hash)
    if (-not $same) { Copy-Item -Force $gen $avatarDst }
    $tag = $Cjk
}

# ESP-IDF environment
if (-not $IdfActivate) {
    $found = Get-ChildItem 'C:\Espressif' -Recurse -Filter 'Microsoft.v6.0.3.PowerShell_profile.ps1' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) { $IdfActivate = $found.FullName }
}
if ($IdfActivate) { . $IdfActivate | Out-Null }
elseif ($env:IDF_PATH -and (Test-Path (Join-Path $env:IDF_PATH 'export.ps1'))) { . (Join-Path $env:IDF_PATH 'export.ps1') | Out-Null }
else { throw 'ESP-IDF v6.0.3 not found: run .\tools\setup.ps1 -Install, or pass -IdfActivate' }

$overlays = @('sdkconfig.defaults', 'devices/sdkconfig.muse', 'devices/sdkconfig.muse-m5stack-sticks3')
switch ($Cjk) {
    'unifont' { $overlays += 'devices/sdkconfig.muse-cjk' }
    'noto' { $overlays += 'devices/sdkconfig.muse-cjk-noto' }
}
if (-not $NoOverlay) { $overlays += Slash (Join-Path $root 'config\sdkconfig.hayato') }
else { $tag = "$tag-sdk" }
$tokenFile = if ($null -ne $env:MUSE_SDK_TOKEN_FRAGMENT) { $env:MUSE_SDK_TOKEN_FRAGMENT }
             else { Join-Path $HOME '.config\muse-gadgets\sdkconfig.sdk_token' }
if ($tokenFile -and (Test-Path $tokenFile)) {
    if ($tokenFile.Contains(';')) { throw "a ';' in $tokenFile would split SDKCONFIG_DEFAULTS" }
    $overlays += Slash $tokenFile
}
$defaults = $overlays -join ';'

if (-not $BuildRoot) {
    $BuildRoot = if ($env:HAYATO_BUILD_ROOT) { $env:HAYATO_BUILD_ROOT } else { Join-Path $env:LOCALAPPDATA 'hayato-gadget' }
}
New-Item -ItemType Directory -Force $BuildRoot | Out-Null
$build = Join-Path $BuildRoot "build-sticks3-$tag"
$log = "$build.log"
# A stale sdkconfig would keep old settings, but regenerating it rewrites sdkconfig.h and
# recompiles everything (~20 min). So it is regenerated only when the overlays (their list
# or any file's contents) differ from the ones it was made from, kept as a hash beside it.
$sha = [System.Security.Cryptography.SHA256]::Create()
$text = ($overlays | ForEach-Object {
    $p = if ([IO.Path]::IsPathRooted($_)) { $_ } else { Join-Path $env:MUSE_SDK $_ }
    "$_`n" + [IO.File]::ReadAllText($p)
}) -join "`n--`n"
$stamp = -join ($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($text)) | ForEach-Object { $_.ToString('x2') })
$stampFile = Join-Path $build 'hayato-overlays.sha256'
$sdkconfig = Join-Path $build 'sdkconfig'
$fresh = (Test-Path $sdkconfig) -and (Test-Path $stampFile) -and ((Get-Content $stampFile -Raw).Trim() -eq $stamp)
if ($fresh) { Write-Host 'sdkconfig: overlays unchanged, kept (incremental build)' }
else {
    Write-Host 'sdkconfig: overlays changed, regenerated (full build)'
    Remove-Item -Force $sdkconfig, $stampFile -ErrorAction SilentlyContinue
}
Push-Location $env:MUSE_SDK
try {
    # Windows PowerShell 5.1 turns a native command's stderr (ESP-IDF's NOTE lines)
    # into errors, which 'Stop' would make fatal: run it under 'Continue' and log
    # every line as plain text.
    $ErrorActionPreference = 'Continue'
    idf.py -B (Slash $build) -DIDF_TARGET=esp32s3 "-DSDKCONFIG=$(Slash $build)/sdkconfig" "-DSDKCONFIG_DEFAULTS=$defaults" build 2>&1 |
        ForEach-Object { if ($_ -is [System.Management.Automation.ErrorRecord]) { $m = $_.Exception.Message; if ($m -eq 'System.Management.Automation.RemoteException') { '' } else { $m } } else { "$_" } } |
        Set-Content -Encoding utf8 $log
    $rc = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
} finally { Pop-Location }
Select-String -Path $log -Pattern 'Custom avatar|ERROR|error:|Project build complete' | ForEach-Object { $_.Line }
if ($rc -ne 0) { Write-Error "build failed (exit $rc): see $log"; exit 1 }
# The overlays this sdkconfig came from. .NET, not Set-Content: here Windows PowerShell 5.1's
# Set-Content -NoNewline silently wrote nothing.
[IO.File]::WriteAllText($stampFile, $stamp)
if (-not (Test-Path $stampFile)) { Write-Warning "couldn't write ${stampFile}: the next build is a full one" }

$desc = Get-Content (Join-Path $build 'project_description.json') -Raw | ConvertFrom-Json
$bin = Join-Path $build $desc.app_bin
$size = (Get-Item $bin).Length
'app bin: {0} / 0x3E0000 ({1}%)  {2}' -f $size, [int][math]::Floor($size * 100 / $AppSlot), $bin
Select-String -Path (Join-Path $build 'sdkconfig') -Pattern '^CONFIG_MUSE_SMALL_FULL_REPLY|^# CONFIG_MUSE_SMALL_FULL_REPLY|^CONFIG_MUSE_CJK' | ForEach-Object { $_.Line }
if ($size -gt $AppSlot) { Write-Error 'app bin is larger than the app slot'; exit 1 }
