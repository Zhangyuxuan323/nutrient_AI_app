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

## Mobile development

The mobile application uses Expo SDK 54, React 19.1, React Native 0.81, and the New Architecture. Node.js 20.19.4 or newer is required by Metro.

Set `EXPO_PUBLIC_API_URL` to an API address reachable from the phone. For devices on the same network, use the development machine's LAN address rather than `localhost`. Then start Expo:

```bash
cd apps/mobile
npm install
npx expo start
```

Open the QR code with the current Expo Go on iPhone. If LAN discovery is unavailable, use `npx expo start --tunnel`. Tunnel mode uses the locally declared `@expo/ngrok` package. Camera permission is requested by the `expo-camera` config plugin; the scanner supports EAN-13, EAN-8, UPC-A, UPC-E, QR, and Data Matrix identifiers.

Run `npm run typecheck` for TypeScript validation and `npm run web` to start Expo Web. `npx expo-doctor` should report all checks passing after dependency changes.
