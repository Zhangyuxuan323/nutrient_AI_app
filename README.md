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

For mobile, set `EXPO_PUBLIC_API_URL` to an address reachable from the device, then run `cd apps/mobile && npm install && npm start`.
