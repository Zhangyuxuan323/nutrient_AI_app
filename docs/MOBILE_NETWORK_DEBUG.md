# Mobile Network Debug

Measured on 2026-08-12. Re-run the commands after a WSL restart, Wi-Fi change, or VPN change because WSL and Windows addresses can change.

## Current topology

| Component | Observed address or mode | Interpretation |
|---|---|---|
| WSL Ubuntu | `172.18.80.154` | WSL2 NAT address; not a supported iPhone destination |
| WSL networking | NAT | No user `.wslconfig` was present; Windows localhost relay works, LAN relay does not |
| Windows Wi-Fi | `192.168.15.114/23` on `Unifi`, Public profile | Current active default-route address; the iPhone API destination after forwarding is enabled |
| FastAPI | `0.0.0.0:8002` | Development process is correctly listening on every WSL interface |
| PostgreSQL | `postgresql+psycopg://foodtaste:foodtaste@localhost:5432/foodtaste` | FastAPI reaches the Docker Compose PostgreSQL port from WSL |
| Expo Metro | WSL `*:8081` | Metro is running in WSL |
| Expo tunnel | `https://2uidy7u-anonymous-8081.exp.direct` | Temporary Metro tunnel observed in this session; it does not expose FastAPI |
| Broken iOS bundle API URL | `http://localhost:8000` | Direct Expo launch omitted `EXPO_PUBLIC_API_URL`; on iPhone this means the phone itself |
| Correct bundle API URL pattern | `http://<CURRENT_WINDOWS_WIFI_IPV4>:8002` | Injected by `make mobile-device`, never hard-coded |

## Connectivity matrix

| Source | Tested address | Result | HTTP | Interpretation |
|---|---|---:|---:|---|
| WSL | `http://127.0.0.1:8002/health` | Success | 200 | FastAPI process and route are healthy |
| WSL | `http://localhost:8002/health` | Success | 200 | WSL loopback is healthy |
| WSL | `http://172.18.80.154:8002/health` | Success | 200 | FastAPI is bound to `0.0.0.0`, not loopback only |
| Windows | `http://localhost:8002/health` | Success | 200 | Windows WSL localhost relay reaches FastAPI |
| Windows | `http://192.168.15.114:8002/health` | Failure before forwarding | N/A | No Windows LAN listener/portproxy existed |
| iPhone Safari | `http://192.168.15.114:8002/health` | Pending forwarding and manual check | N/A | Must return `{"status":"ok"}` before opening the app |
| iPhone FoodTaste | Development diagnostics | Failure with broken bundle | N/A | Bundle contained `http://localhost:8000`; clean runtime injection is required |

## Root cause

Two independent configuration failures were observed:

1. Expo was launched directly from `apps/mobile` without `EXPO_PUBLIC_API_URL`. The generated iOS bundle was inspected and contained the fallback `http://localhost:8000`. On a physical iPhone, `localhost` is the phone.
2. WSL2 uses NAT. Windows could reach WSL FastAPI through `localhost:8002`, but the current Windows Wi-Fi address could not. There was no `netsh interface portproxy` entry or FoodTaste firewall rule. The prior setup script also allowed only the Private firewall profile while the current Wi-Fi is Public.

This is a TCP/routing and bundle-configuration failure, not a profile API failure and not a CORS failure. React Native requests in Expo Go are not browser CORS requests. Development CORS remains narrowly configured for Expo Web localhost origins.

## Stable physical-device path

The selected solution is one Windows portproxy, not competing tunnels:

- Windows listens on TCP 8002 and forwards to the current WSL IPv4 on TCP 8002.
- Windows Firewall allows only TCP 8002, only on the current Windows Wi-Fi address, only from `LocalSubnet`, and only on Public/Private profiles.
- `infra/windows/Enable-FoodTasteDeviceApi.ps1` refreshes the WSL target after WSL address changes.
- `infra/windows/Disable-FoodTasteDeviceApi.ps1` removes both forwarding and firewall state.
- `make mobile-device` discovers the current Windows Wi-Fi address, verifies Windows receives HTTP 200 from `/health`, injects `EXPO_PUBLIC_API_URL`, and starts Expo tunnel with a clean cache.

Run the enable/disable scripts only from Administrator PowerShell. They intentionally modify persistent Windows forwarding/firewall state and print what they changed.

## Diagnostics

The development panel displays the API base URL, health state, HTTP status when available, and a failure category: `configuration`, `timeout`, `dns`, `connection-refused`, `connection`, `http`, or `unexpected-response`. iOS may expose only a generic connection error, so Safari `/health` remains the layer-discriminating check.

Plain HTTP is used only for this local Expo Go path. Do not weaken production transport policy. If Safari cannot open the endpoint after forwarding and the devices are on the same subnet, check client isolation/VPN policy before considering one dedicated HTTPS API tunnel.