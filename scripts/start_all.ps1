# Starts the three games (each in its own window) and then the gateway (in this window).
# All four share one INTERNAL_SECRET: from .env if you set one there, otherwise a new random one.
# With -Https, Caddy (tools\caddy.exe, 2.11.9 or newer) also serves https://localhost:8443 in front of the gateway.
param([switch]$Https)
$ErrorActionPreference = "Stop"
$MinCaddy = [version]"2.11.9"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

if (-not $env:INTERNAL_SECRET) {
    $env:INTERNAL_SECRET = & "$root\gateway\.venv\Scripts\python.exe" -c "from arcade import setting; import secrets; print(setting('INTERNAL_SECRET', '') or secrets.token_hex(32))"
}

$games = [ordered]@{ mystery = 8301; kitchen = 8302; quiz = 8303 }

# Stop early if an old window still holds a port, or the new service there would fail to start.
$busy = foreach ($port in @(8300) + @($games.Values)) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) { $port }
}
if ($busy) {
    Write-Host "These ports are still in use: $($busy -join ', ')." -ForegroundColor Red
    Write-Host "Close the old game and gateway windows (or press Ctrl+C in them), then run this again." -ForegroundColor Red
    exit 1
}
foreach ($name in $games.Keys) {
    $dir = Join-Path $root $name
    $port = $games[$name]
    # A new, minimised window. It inherits this window's settings, including INTERNAL_SECRET. Keep it open: it is the game.
    Start-Process powershell -WindowStyle Minimized -ArgumentList "-NoExit", "-Command",
        "`$host.UI.RawUI.WindowTitle = 'AI Arcade: $name ($port)'; Set-Location '$dir'; .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port $port --no-access-log"
}

if ($Https) {
    $caddy = Join-Path $root "tools\caddy.exe"
    if (-not (Test-Path $caddy)) {
        Write-Host "Caddy is missing. Put caddy.exe in the tools folder: $root\tools (see SECURITY.md)." -ForegroundColor Red
        exit 1
    }
    $found = (& $caddy version) -replace '^v([0-9.]+).*', '$1'
    if ([version]$found -lt $MinCaddy) {
        Write-Host "Caddy $found is too old. Use $MinCaddy or newer (security fixes, see SECURITY.md)." -ForegroundColor Red
        exit 1
    }
    $env:ARCADE_HTTPS = "1"
    Start-Process powershell -WindowStyle Minimized -ArgumentList "-NoExit", "-Command",
        "`$host.UI.RawUI.WindowTitle = 'AI Arcade: Caddy HTTPS (8443)'; Set-Location '$root'; & '$caddy' run --config Caddyfile --adapter caddyfile"
    Write-Host "HTTPS: https://localhost:8443  (http://localhost:8080 redirects there)" -ForegroundColor Green
} else {
    $env:ARCADE_HTTPS = "0"
}

& "$PSScriptRoot\start_gateway.ps1"
