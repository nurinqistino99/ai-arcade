# Starts the whole arcade, each part in its own window: the three games, the gateway and the website.
# This window stays free for your own commands. Stop everything with .\scripts\stop_all.ps1
# All four share one INTERNAL_SECRET: from .env if you set one there, otherwise a new random one.
# With -Https, Caddy (tools\caddy.exe, 2.11.9 or newer) also serves https://localhost:8443 in front of the website.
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
$busy = foreach ($port in @(8300) + @($games.Values) + @(3100)) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) { $port }
}
if ($busy) {
    Write-Host "These ports are still in use: $($busy -join ', ')." -ForegroundColor Red
    Write-Host "Run .\scripts\stop_all.ps1 first (or close the old arcade windows), then run this again." -ForegroundColor Red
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

# The gateway in its own window (it starts the Docker containers first), and the website in another.
# "-ExecutionPolicy Bypass" lets only these two windows run our own start scripts; nothing changes system-wide.
Start-Process powershell -ArgumentList "-ExecutionPolicy", "Bypass", "-NoExit", "-Command",
    "`$host.UI.RawUI.WindowTitle = 'AI Arcade: gateway (8300)'; & '$PSScriptRoot\start_gateway.ps1'"
Start-Process powershell -WindowStyle Minimized -ArgumentList "-ExecutionPolicy", "Bypass", "-NoExit", "-Command",
    "`$host.UI.RawUI.WindowTitle = 'AI Arcade: website (3100)'; & '$PSScriptRoot\start_web.ps1'"

# Wait until the website can reach the gateway through its /api (that is what the browser uses).
Write-Host "Starting the arcade. Keep the new windows open; this window stays free for your commands."
$page = if ($Https) { "https://localhost:8443" } else { "http://127.0.0.1:3100" }
$deadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
    try {
        $answer = Invoke-WebRequest "http://127.0.0.1:3100/api/health" -UseBasicParsing -TimeoutSec 3
        if ($answer.StatusCode -eq 200) {
            Write-Host "Ready: open $page" -ForegroundColor Green
            exit 0
        }
    } catch { }
    Start-Sleep -Seconds 2
}
Write-Host "Not ready after 3 minutes. Look at the 'AI Arcade: gateway' and 'AI Arcade: website' windows for the error." -ForegroundColor Red
exit 1
