$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

$env:DATABASE_URL = "postgresql+psycopg://arcade:arcade_dev_only@127.0.0.1:5442/arcade"
$env:REDIS_URL = "redis://127.0.0.1:6390/0"
$env:COOKIE_SECURE = "false"
if (-not $env:JWT_SECRET) {
    $env:JWT_SECRET = & "$root\gateway\.venv\Scripts\python.exe" -c "import secrets; print(secrets.token_hex(32))"
}

docker compose up -d --wait postgres redis mailpit

Set-Location (Join-Path $root "gateway")
& .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8300
