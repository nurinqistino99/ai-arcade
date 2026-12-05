# Stops every part of the AI Arcade that is running on this computer: the gateway (8300), the three games
# (8301-8303), the website (3100) and Caddy (8443, 8080). The Docker containers keep running.
# Use it before start_all.ps1 when something is half running.
$ports = [ordered]@{ 8300 = "gateway"; 8301 = "mystery"; 8302 = "kitchen"; 8303 = "quiz"; 3100 = "website";
                     8443 = "Caddy HTTPS"; 8080 = "Caddy HTTP" }
foreach ($port in $ports.Keys) {
    $owners = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($id in $owners) {
        try {
            Stop-Process -Id $id -Force -ErrorAction Stop
            Write-Host "Stopped the $($ports[$port]) (port $port)."
        } catch {
            Write-Host "Could not stop the $($ports[$port]) (port $port): close its window by hand." -ForegroundColor Yellow
        }
    }
}
Write-Host "Done. Start again with .\scripts\start_all.ps1" -ForegroundColor Green
