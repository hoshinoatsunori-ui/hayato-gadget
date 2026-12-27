# Dot-source this file:  . .\tools\sdk.ps1
# Fetches the Muse Gadget SDK at the pinned commit into third_party\muse-gadget-sdk
# (once) and sets $env:MUSE_SDK to <that>\esp32. Throws if an existing checkout is
# at a different commit. PowerShell counterpart of tools/sdk.sh.
$MuseSdkCommit = '8dc5508a6942bbadd88c2e8cd77f230300dc5678'
$repoRoot = Split-Path -Parent $PSScriptRoot
$sdkDir = Join-Path $repoRoot 'third_party\muse-gadget-sdk'

if (-not (Test-Path (Join-Path $sdkDir '.git'))) {
    New-Item -ItemType Directory -Force $sdkDir | Out-Null
    git -C $sdkDir init -q
    git -C $sdkDir remote add origin https://github.com/facebookincubator/muse-gadget-sdk.git
    git -C $sdkDir fetch -q --depth 1 origin $MuseSdkCommit
    if ($LASTEXITCODE -ne 0) { throw "sdk.ps1: could not fetch the SDK at $MuseSdkCommit" }
    git -C $sdkDir -c advice.detachedHead=false checkout -q FETCH_HEAD
    if ($LASTEXITCODE -ne 0) { throw "sdk.ps1: checkout failed" }
}
$have = (git -C $sdkDir rev-parse HEAD).Trim()
if ($have -ne $MuseSdkCommit) {
    throw "sdk.ps1: $sdkDir is at $have, expected $MuseSdkCommit"
}
$env:MUSE_SDK = Join-Path $sdkDir 'esp32'
