#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if ! command -v tailscale >/dev/null 2>&1; then
    echo "Tailscale is not installed in this WSL distro." >&2
    echo "Install it with: curl -fsSL https://tailscale.com/install.sh | sh" >&2
    exit 1
fi

tailscale_ip="$(tailscale ip -4 2>/dev/null || true)"
if [[ -z "$tailscale_ip" ]]; then
    echo "Could not determine this machine's Tailscale IPv4 address." >&2
    echo "Run 'sudo tailscale up' and log in, then retry." >&2
    exit 1
fi

export EXPO_PUBLIC_API_URL="http://${tailscale_ip}:8002"
if ! curl -s -o /dev/null -w '%{http_code}' --max-time 5 "${EXPO_PUBLIC_API_URL}/health" | grep -q "^200$"; then
    echo "This machine cannot reach ${EXPO_PUBLIC_API_URL}/health." >&2
    echo "Start 'make api-mobile' in another terminal, then retry." >&2
    exit 1
fi

echo "EXPO_PUBLIC_API_URL=$EXPO_PUBLIC_API_URL"
echo "Have the remote tester verify on their device before opening Expo Go: ${EXPO_PUBLIC_API_URL}/health"
echo "Their device must be joined to this Tailscale tailnet (Tailscale admin console > Invite external user)."
cd "$repo_root/apps/mobile"
# Advertise the Tailscale IP over LAN mode instead of --tunnel: the tailnet already
# gives the tester's device a direct route, so no ngrok tunnel is needed for Metro.
export REACT_NATIVE_PACKAGER_HOSTNAME="$tailscale_ip"
exec npx --yes --package=node@20.19.4 node node_modules/expo/bin/cli start --lan --clear
