# Send the Muse SDK token (mgst_...) to a flashed gadget over its serial console.
#   .\tools\send_token.ps1 -Port COM4
# Asks for the token without echoing it, writes ">sdk_token=<token>" to the console
# (SDK README, Build), and waits for "@sdk_token ok"; the board stores it in NVS and
# restarts. The token goes only to the board: it isn't saved or logged here.
# Run it in your own terminal (it prompts).
param([Parameter(Mandatory)][string]$Port)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'no .venv: run .\tools\setup.ps1 first' }

$sec = Read-Host -AsSecureString 'SDK token (mgst_...)'
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
try { $env:HAYATO_SDK_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr).Trim() }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
$script = Join-Path $PSScriptRoot 'send_token.py'
try { & $python -I $script $Port; $rc = $LASTEXITCODE }
finally { Remove-Item Env:HAYATO_SDK_TOKEN -ErrorAction SilentlyContinue }
if ($rc -ne 0) { Write-Error 'the board did not confirm the token'; exit 1 }
Write-Host 'token stored; the board restarts. Pair it in the Muse app next.'
