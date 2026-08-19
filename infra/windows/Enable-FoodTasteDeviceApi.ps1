#Requires -RunAsAdministrator
$ErrorActionPreference = "Stop"

$wslIp = (wsl.exe hostname -I).Trim().Split(" ")[0]
if (-not $wslIp) {
    throw "Could not determine the WSL IPv4 address."
}

$windowsIp = (Get-NetIPConfiguration -InterfaceAlias "Wi-Fi").IPv4Address.IPAddress
if (-not $windowsIp) {
    throw "Could not determine the Windows Wi-Fi IPv4 address."
}

netsh interface portproxy delete v4tov4 listenaddress=0.0.0.0 listenport=8002 | Out-Null
netsh interface portproxy add v4tov4 listenaddress=0.0.0.0 listenport=8002 connectaddress=$wslIp connectport=8002 | Out-Null

Get-NetFirewallRule -DisplayName "FoodTaste API (Private LAN)" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
Get-NetFirewallRule -DisplayName "FoodTaste API (Local Development)" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule `
    -DisplayName "FoodTaste API (Local Development)" `
    -Direction Inbound `
    -Action Allow `
    -Protocol TCP `
    -LocalPort 8002 `
    -LocalAddress $windowsIp `
    -Profile Private, Public `
    -RemoteAddress LocalSubnet | Out-Null

Write-Host "FoodTaste API forwarding enabled: ${windowsIp}:8002 -> ${wslIp}:8002"
Write-Host "iPhone Safari health check: http://${windowsIp}:8002/health"