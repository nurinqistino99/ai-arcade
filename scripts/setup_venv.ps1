param([Parameter(Mandatory = $true)][string]$Service)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$dir = Join-Path $root $Service
$python = Join-Path $dir ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) { py -3.12 -m venv (Join-Path $dir ".venv") }
& $python -m pip install --quiet --upgrade pip
& $python -m pip install --quiet -r (Join-Path $dir "requirements.txt")

$site = & $python -c "import sysconfig; print(sysconfig.get_paths()['purelib'])"
# shared/ (arcade, recorder, fake_model) and harness/ (guard) are importable from every service.
Set-Content -Path (Join-Path $site "arcade_shared.pth") -Value @((Join-Path $root "shared"), (Join-Path $root "harness"))
Write-Host "$Service is ready: $python"
