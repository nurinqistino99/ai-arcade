# Starts the AI Arcade website on http://localhost:3100 (run start_all.ps1 first, in another window).
# The page talks only to its own /api, which passes each call on to the gateway on 127.0.0.1:8300.
$ErrorActionPreference = "Stop"
$web = Join-Path (Split-Path $PSScriptRoot -Parent) "web"
Set-Location $web
if (-not (Test-Path "node_modules")) { npm ci }
# --takeover: if Nuxt still remembers an old server on 3100, replace it instead of waiting for an answer.
npm run dev -- --takeover
