#Requires -RunAsAdministrator
$ErrorActionPreference = "Stop"

netsh interface portproxy delete v4tov4 listenaddress=0.0.0.0 listenport=8002 | Out-Null
Get-NetFirewallRule -DisplayName "FoodTaste API (Private LAN)" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
Get-NetFirewallRule -DisplayName "FoodTaste API (Local Development)" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
Write-Host "FoodTaste API forwarding and firewall rule removed."