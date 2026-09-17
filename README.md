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

The API is available at `http://localhost:8000/docs`. Run `make test`, `make lint`, and `make typecheck` before committing. The fixture barcode is `5012345678900` (EAN-13), so local development requires no provider credentials. Produce code `4011` (banana) resolves offline against the built-in Australian catalog.

On first launch, create an account or sign in. User profiles, meals, scans, summaries, recommendations, exports, and deletion are bound to that authenticated account. Development may use the built-in signing secret; set a random `FOODTASTE_AUTH_SECRET` of at least 32 characters before any non-development run. Open Food Facts lookup is enabled by default with a bounded timeout and falls back safely when unavailable.

## Mobile development

The mobile application uses Expo SDK 57, React 19.2.3, and React Native 0.86.3. The New Architecture is mandatory from SDK 55 onward, so `newArchEnabled` no longer exists as a config option. Node.js `^20.19.4`, `^22.13.0`, `^24.3.0` or `^25.0.0` is required.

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

### Scanning Australian fresh food

Loose fruit and vegetables in Coles, Woolworths and IGA carry no barcode, so the
scanner alone cannot see them. "Produce code" accepts the IFPS PLU number from
the sticker (`4011` banana, `94011` organic banana) and resolves it against the
Australian catalog. Weighed packs printed as GS1 DataMatrix carry their net
weight in the symbol, which fills the portion in directly — this is what makes
meat workable. Store-printed variable-weight EAN-13 labels are refused with an
explanation, because their embedded five-digit field could be grams or cents and
the symbol does not say which. See `docs/SCANNING_AUSTRALIAN_FOOD.md`.

### Taste standard

Every catalog food is scored against a 21-metric taste and mouthfeel standard,
each metric a 0-100 degree scale anchored on two physical substances. Four of
the metrics are computed from the food's own composition; the rest carry seed
reference scores, and the two are always distinguished. The confirm screen shows
the profile. See `docs/TASTE_STANDARD.md` and the web demonstration at
<https://claude.ai/artifact/AE6VzbSVaLhu7HH2gJUAce>.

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

**Mobile app for testers (Expo Go + a public update link):** testers install Expo
Go and open a link. No build, no Apple Developer membership, no cost.

The one rule: **never send an `expo.dev/accounts/...` dashboard URL.** That page
belongs to a private Expo project and redirects anyone outside the account to a
login form — which is exactly why the first external tester could not open the
app while it worked fine on the owner's phone. Send a link that carries no auth:

```
https://qr.expo.dev/eas-update?projectId=381c55fd-2682-4dd8-951a-9c7d675f138c&groupId=<group-id>&slug=foodtaste-ai&host=u.expo.dev
```

or, for one platform, the deep link `exp://u.expo.dev/update/<update-id>` pasted
into the phone's browser. `npx eas-cli update:list --branch production` prints
the group id. See `docs/SHARING_WITH_TESTERS.md`, which also records why the
"Expo Go can't load EAS updates" reading of the 204 from the channel endpoint is
wrong — the permalink path does not negotiate on runtime version.

Publish a new snapshot after mobile changes:

```bash
cd apps/mobile
rm -rf /tmp/metro-cache dist .expo   # Metro's export cache does not key on env changes; stale IPs get silently reused otherwise
npx eas-cli update --branch production --environment production --message "<what changed>"
```

Each publish prints a new update group; share that link. Old links keep serving
their original snapshot, so a tester left on an old link never sees new work.
Whoever publishes needs `npx eas-cli login`, once per machine.
`apps/mobile/.env.production` supplies `EXPO_PUBLIC_API_URL` (the EC2 Elastic IP)
and is committed, since the value is not secret.

`--environment` is required for projects on SDK 55 or later; without it the
command fails.

Verify a tester link before sending it — the runtime version in the header is the
part that matters:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H "expo-platform: ios" \
  -H "expo-runtime-version: exposdk:57.0.0" -H "expo-protocol-version: 1" \
  "https://u.expo.dev/update/<update-id>"
# 200 = Expo Go will load it
```

A tester's Expo Go must be built for the same SDK as the project. Expo Go ships
one SDK at a time, so an SDK 54 bundle will not run in an SDK 57 Expo Go —
keeping the project on the current SDK is what keeps the tester link working.

**When a build becomes necessary:** only once the app gains native modules Expo
Go does not bundle, or testers need a real installed app. `eas.json` carries
`preview` profiles for that (Android APK is free; iOS needs a paid Apple
Developer membership). Not required today.
