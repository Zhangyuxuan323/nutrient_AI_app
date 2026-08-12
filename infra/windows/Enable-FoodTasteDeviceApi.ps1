#Requires -RunAsAdministrator
$ErrorActionPreference = "Stop"

$wslIp = (wsl.exe hostname -I).Trim().Split(" ")[0]
if (-not $wslIp) {
    throw "Could not determine the WSL IPv4 address."
}

netsh interface portproxy delete v4tov4 listenaddress=0.0.0.0 listenport=8002 | Out-Null
netsh interface portproxy add v4tov4 listenaddress=0.0.0.0 listenport=8002 connectaddress=$wslIp connectport=8002 | Out-Null

Get-NetFirewallRule -DisplayName "FoodTaste API (Private LAN)" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule `
    -DisplayName "FoodTaste API (Private LAN)" `
    -Direction Inbound `
    -Action Allow `
    -Protocol TCP `
    -LocalPort 8002 `
    -Profile Private `
    -RemoteAddress LocalSubnet | Out-Null

Write-Host "FoodTaste API forwarding enabled: Windows port 8002 -> WSL ${wslIp}:8002"