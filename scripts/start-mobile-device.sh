#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
powershell="/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"

if [[ ! -x "$powershell" ]]; then
    echo "This command expects WSL with Windows PowerShell available." >&2
    exit 1
fi

windows_ip="$($powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias 'Wi-Fi' | Where-Object AddressState -eq 'Preferred' | Select-Object -First 1 -ExpandProperty IPAddress)" | tr -d '\r')"
if [[ -z "$windows_ip" ]]; then
    echo "Could not determine the Windows Wi-Fi IPv4 address." >&2
    exit 1
fi

export EXPO_PUBLIC_API_URL="http://${windows_ip}:8002"
echo "FoodTaste API: $EXPO_PUBLIC_API_URL"
cd "$repo_root/apps/mobile"
exec npx --yes --package=node@20.19.4 node node_modules/expo/bin/cli start --tunnel