# FoodTaste AI Nutritionist

A modular-monolith baseline for inspectable nutrition tracking. The first vertical slice resolves a scanned identifier through a provider adapter, stores canonical nutrients with provenance, confirms a meal item, and calculates daily totals.

## Local setup

```bash
cp .env.example .env
python3 -m pip install -e '.[dev]'
docker compose up -d postgres
make migrate
make api
```

The API is available at `http://localhost:8000/docs`. Run `make test`, `make lint`, and `make typecheck` before committing. The fixture barcode is `5012345678900` (EAN-13), so local development requires no provider credentials.

On first launch, create an account or sign in. User profiles, meals, scans, summaries, recommendations, exports, and deletion are bound to that authenticated account. Development may use the built-in signing secret; set a random `FOODTASTE_AUTH_SECRET` of at least 32 characters before any non-development run. Open Food Facts lookup is enabled by default with a bounded timeout and falls back safely when unavailable.

## Mobile development

The mobile application uses Expo SDK 54, React 19.1, React Native 0.81, and the New Architecture. Node.js 20.19.4 or newer is required by Metro.

Install the mobile dependencies once:

```bash
cd apps/mobile
npm install
cd ../..
```

Run mobile commands from the repository root. For browser or simulator development, start Metro with:

```bash
make mobile
```

At the Expo prompt, press `w` for web, `a` for Android, or `i` for an iOS simulator. The equivalent direct commands are:

```bash
cd apps/mobile
npm run web       # Expo Web
npm run android   # Android emulator
npm run ios       # iOS simulator; requires macOS and Xcode
```

The app defaults to `http://localhost:8000` in browser/simulator development. Start the local API in a separate terminal before exercising API-backed flows:

```bash
docker compose up -d postgres
make migrate
make api
```

Validate the mobile project with:

```bash
cd apps/mobile
npm test
npm run typecheck
npx expo-doctor
```

Physical-iPhone development must use the guarded workflow below so the bundle receives an API address reachable from the phone. Camera permission is requested by the `expo-camera` config plugin; the scanner supports EAN-13, EAN-8, UPC-A, UPC-E, QR, Data Matrix, and GS1 Digital Link identifiers.

“Photograph food” is a separate workflow: capture or retake a photo, review recognition candidates and confidence, correct through canonical catalog search, enter consumed grams manually, preview server-calculated nutrition, and explicitly add the item to the meal. The canonical development catalog covers common fruits and vegetables. Recognition defaults to a deterministic fixture; to send actual image bytes to a hosted classifier, set `FOODTASTE_VISION_PROVIDER=huggingface` and `FOODTASTE_HUGGINGFACE_TOKEN`, then restart the API. The model is configurable with `FOODTASTE_HUGGINGFACE_VISION_MODEL`, but the default `google/vit-base-patch16-224` is a generic ImageNet-1k classifier: it only recognizes the produce classes ImageNet was trained on (banana, orange, lemon, fig, pineapple, pomegranate, jackfruit, strawberry, custard apple, apple, broccoli, cauliflower, zucchini, squash varieties, cucumber, artichoke, bell pepper, cardoon, mushroom). Any other fruit or vegetable (mango, kiwi, grape, tomato, carrot, potato, onion, etc.) has no matching ImageNet class and cannot be recognized by this model; it still works through manual catalog search. Candidate identity still requires confirmation, nutrients come from canonical food records, and automatic portion estimation is not implemented.

### Physical iPhone with WSL 2

Expo tunnel mode tunnels Metro only; it does not expose FastAPI. WSL2 NAT also does not expose a Linux listener on the Windows Wi-Fi address by default.

1. Start PostgreSQL: `docker compose up -d postgres`.
2. Run migrations: `make migrate`.
3. Start FastAPI in WSL: `make api-mobile`.
4. From **Administrator PowerShell**, run `infra/windows/Enable-FoodTasteDeviceApi.ps1`. Re-run it after the WSL address changes. It forwards Windows TCP 8002 to WSL and permits only the current Wi-Fi address/local subnet on Public or Private profiles.
5. Read the exact Safari URL printed by the script.
6. Open that `/health` URL in iPhone Safari and require `{"status":"ok"}` before continuing.
7. Start Expo from a separate WSL terminal with `make mobile-device`. This discovers the current Windows Wi-Fi IPv4, rejects a stale firewall rule, verifies `/health` from Windows, injects `EXPO_PUBLIC_API_URL`, clears Metro's cache, and starts `--tunnel`.
8. Open the new QR code in Expo Go. Do not reuse a bundle started before the environment change.
9. In FoodTaste, verify Development connection shows the same API URL, `reachable`, and HTTP 200.
10. Save and reload a profile, then complete the fixture barcode flow.

Use three terminals for the normal WSL physical-device workflow. Run the Windows forwarding script between terminals 2 and 3 as described above:

```bash
# Terminal 1: database setup (migrations can exit when complete)
docker compose up -d postgres
make migrate

# Terminal 2: keep the device-facing API running
make api-mobile

# Administrator PowerShell, after Terminal 2 is ready
# .\infra\windows\Enable-FoodTasteDeviceApi.ps1

# Terminal 3: keep Metro running and scan its new QR code
make mobile-device
```

Do not replace `make mobile-device` with `npx expo start --tunnel` for a physical iPhone. The direct Expo command does not discover the Windows Wi-Fi address, verify the API forwarding path, or inject `EXPO_PUBLIC_API_URL` into the bundle.

After any Wi-Fi network/address change, re-run `Enable-FoodTasteDeviceApi.ps1` before `make mobile-device`. A Windows-local health request can succeed even when an old firewall `LocalAddress` still blocks the iPhone; the launcher now checks for this mismatch and exits with the repair command.

The final mobile value always follows `EXPO_PUBLIC_API_URL=http://<current-windows-wifi-ip>:8002`; neither `localhost` nor the WSL `172.x` address is valid from the phone. `.env.example` is documentation and is not loaded by Expo from `apps/mobile`. To remove Windows forwarding, run `infra/windows/Disable-FoodTasteDeviceApi.ps1` from Administrator PowerShell. See `docs/MOBILE_NETWORK_DEBUG.md` for the measured test matrix and troubleshooting evidence.

Run `npm run typecheck` for TypeScript validation and `npm run web` to start Expo Web. `npx expo-doctor` should report all checks passing after dependency changes.

## Cloud deployment (demo stage)

Two independent pieces make the app usable by testers without the developer's laptop staying on. Neither the "Physical iPhone with WSL 2" section nor `make mobile`/`make mobile-device`/`make mobile-remote` above are used for this; those start a local Metro/API tied to the developer's machine and remain for local development only.

**Backend (AWS EC2):** the API and Postgres run continuously on a single EC2 instance (`infra/docker/docker-compose.prod.yml`). See `docs/DECISIONS.md` (ADR-011) for why EC2 + Docker Compose was chosen. To redeploy after changes, whoever holds the SSH key runs `./scripts/deploy.sh` (reads the server address from the gitignored `infra/aws/host.txt`; rsyncs the repo and rebuilds containers, leaving the server's `.env` secrets untouched). The server's `.env` is never committed; it holds `FOODTASTE_AUTH_SECRET`, `FOODTASTE_POSTGRES_PASSWORD`, and `FOODTASTE_GEMINI_API_KEY`.

**Mobile bundle (EAS Update):** testers do not run Metro themselves. Instead, the app bundle is published to Expo's CDN with EAS Update, and testers open a stable link in their phone's browser and tap "Open in Expo Go" (or scan the QR shown on that page):

```
https://expo.dev/accounts/lucaszhang123/projects/foodtaste-ai/updates/<latest-update-group-id>
```

`apps/mobile/.env.production` supplies `EXPO_PUBLIC_API_URL` (the EC2 Elastic IP) for this build; it is committed since the value isn't secret. Whoever publishes needs to be logged in (`npx eas-cli login`, once per machine). To publish a new snapshot after mobile code changes:

```bash
cd apps/mobile
rm -rf /tmp/metro-cache dist .expo   # Metro's export cache does not key on env changes; stale IPs/URLs get silently reused otherwise
npx eas-cli update --branch production --message "<what changed>"
```

The command prints a new "EAS Dashboard" URL each time — share that one with testers; old links keep serving their original snapshot.

A branch alone is not servable — Expo Go/`expo-updates` resolve updates through a **channel**, and a channel must exist and be linked to the branch (`npx eas-cli channel:create production` once; it links to the existing `production` branch automatically). Without it, every client request 404s with "There is no channel named production...", indistinguishable from the client side from the env-var bug above. Sanity-check the whole pipeline end-to-end (not just the local `dist/` bundle) after any change:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H "expo-platform: ios" -H "expo-runtime-version: 0.1.0" -H "expo-channel-name: production" -H "expo-protocol-version: 1" "https://u.expo.dev/381c55fd-2682-4dd8-951a-9c7d675f138c"
# expect 200; a 404 means the channel/branch link is missing
```
