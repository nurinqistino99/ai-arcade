# Sets up the developer build once: a virtual environment for each Python service, and the page's packages.
# Needs Python 3.12 (the "py" launcher), Node.js (current LTS) and Docker Desktop. Run it again after a
# requirements.txt or package-lock.json changes. It never creates or reads .env (copy .env.example yourself).
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent

foreach ($service in "gateway", "mystery", "kitchen", "quiz") {
    & "$PSScriptRoot\setup_venv.ps1" -Service $service
}
Set-Location (Join-Path $root "web")
npm ci
Set-Location $root

if (-not (Test-Path (Join-Path $root ".env"))) {
    Write-Host "No .env yet. Make one with:  copy .env.example .env   (the practice model needs no key)." -ForegroundColor Yellow
}
Write-Host "Setup done. Start the arcade with: .\scripts\start_all.ps1" -ForegroundColor Green
