#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
powershell="/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"

if [[ ! -x "$powershell" ]]; then
    echo "This command expects WSL with Windows PowerShell available." >&2
    exit 1
fi

windows_ip="$($powershell -NoProfile -Command "(Get-NetIPConfiguration -InterfaceAlias 'Wi-Fi').IPv4Address.IPAddress" | tr -d '\r')"
if [[ -z "$windows_ip" ]]; then
    echo "Could not determine the Windows Wi-Fi IPv4 address." >&2
    exit 1
fi

if ! "$powershell" -NoProfile -Command \
    "\$addresses = @((Get-NetFirewallRule -DisplayName 'FoodTaste API (Local Development)' -ErrorAction SilentlyContinue | Where-Object Enabled -eq 'True' | Get-NetFirewallAddressFilter).LocalAddress); if (\$addresses -notcontains '$windows_ip') { exit 1 }"; then
    echo "The FoodTaste Windows firewall rule does not allow the current Wi-Fi address $windows_ip." >&2
    echo "Re-run infra/windows/Enable-FoodTasteDeviceApi.ps1 in Administrator PowerShell, then retry." >&2
    exit 1
fi

export EXPO_PUBLIC_API_URL="http://${windows_ip}:8002"
if ! "$powershell" -NoProfile -Command \
    "\$response = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 '${EXPO_PUBLIC_API_URL}/health'; if (\$response.StatusCode -ne 200) { exit 1 }" >/dev/null; then
    echo "Windows cannot reach ${EXPO_PUBLIC_API_URL}/health." >&2
    echo "Start 'make api-mobile', then run infra/windows/Enable-FoodTasteDeviceApi.ps1 in Administrator PowerShell." >&2
    exit 1
fi

echo "EXPO_PUBLIC_API_URL=$EXPO_PUBLIC_API_URL"
echo "Verify on iPhone Safari before opening Expo Go: ${EXPO_PUBLIC_API_URL}/health"
echo "Expo tunnel exposes Metro only; FastAPI uses the Windows forwarding path above."
cd "$repo_root/apps/mobile"
exec npx --yes --package=node@20.19.4 node node_modules/expo/bin/cli start --tunnel --clear