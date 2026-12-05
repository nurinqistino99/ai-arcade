# Runs every test, then the eval harness on the free practice model. Run it before every pull request.
# Exit code 0 only when everything passed. Nothing here calls a paid model.
$root = Split-Path $PSScriptRoot -Parent
$failed = @()

foreach ($service in "gateway", "mystery", "kitchen", "quiz") {
    Write-Host "== $service tests" -ForegroundColor Cyan
    Push-Location (Join-Path $root $service)
    & .\.venv\Scripts\python.exe -m pytest -q
    if ($LASTEXITCODE -ne 0) { $failed += $service }
    Pop-Location
}

Write-Host "== shared, harness, player and repository tests" -ForegroundColor Cyan
Push-Location $root
& .\gateway\.venv\Scripts\python.exe -m pytest -q shared/tests harness/tests tests player/tests
if ($LASTEXITCODE -ne 0) { $failed += "shared/harness/repository" }

Write-Host "== page tests" -ForegroundColor Cyan
Push-Location (Join-Path $root "web")
npm test
if ($LASTEXITCODE -ne 0) { $failed += "web" }
Pop-Location

Write-Host "== eval harness (practice model)" -ForegroundColor Cyan
# Saved in a temporary folder: evals\results\ keeps the last real run, which the grader reads.
& .\gateway\.venv\Scripts\python.exe evals\run.py --model fake --results (Join-Path $env:TEMP "arcade-evals")
if ($LASTEXITCODE -ne 0) { $failed += "evals" }
Pop-Location

if ($failed) {
    Write-Host "FAILED: $($failed -join ', ')" -ForegroundColor Red
    exit 1
}
Write-Host "Everything passed." -ForegroundColor Green
