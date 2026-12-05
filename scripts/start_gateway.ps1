$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

$env:DATABASE_URL = "postgresql+psycopg://arcade:arcade_dev_only@127.0.0.1:5442/arcade"
$env:REDIS_URL = "redis://127.0.0.1:6390/0"
# The Nuxt page server (and Caddy) on this computer pass on the player's address in X-Forwarded-For.
# The gateway believes that header only from these addresses, so each player gets their own rate limit.
$env:TRUSTED_PROXIES = "127.0.0.1,::1"
# Secure cookies are sent over HTTPS only, so they are on only when Caddy serves HTTPS (start_all.ps1 -Https).
$env:COOKIE_SECURE = if ($env:ARCADE_HTTPS -eq "1") { "true" } else { "false" }
if (-not $env:JWT_SECRET) {
    $env:JWT_SECRET = & "$root\gateway\.venv\Scripts\python.exe" -c "import secrets; print(secrets.token_hex(32))"
}

docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --wait postgres redis mailpit

Set-Location (Join-Path $root "gateway")
& .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8300 --no-access-log
