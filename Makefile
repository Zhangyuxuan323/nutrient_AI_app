.PHONY: api api-device api-mobile mobile-device mobile-remote test lint typecheck migrate mobile

api:
	PYTHONPATH=services/api uvicorn foodtaste_api.main:app --reload

api-mobile:
	@echo "Development only: FastAPI will listen on all WSL interfaces at port 8002."
	FOODTASTE_DATABASE_URL=$${FOODTASTE_DATABASE_URL:-postgresql+psycopg://foodtaste:foodtaste@localhost:5432/foodtaste} FOODTASTE_ENVIRONMENT=development PYTHONPATH=services/api uvicorn foodtaste_api.main:app --host 0.0.0.0 --port 8002 --reload

api-device: api-mobile

test:
	python3 -m pytest

lint:
	python3 -m ruff check services/api

typecheck:
	python3 -m mypy services/api/foodtaste_api

migrate:
	PYTHONPATH=services/api alembic upgrade head

mobile:
	cd apps/mobile && EXPO_PUBLIC_API_URL=$${EXPO_PUBLIC_API_URL:-http://localhost:8000} npm start

mobile-device:
	./scripts/start-mobile-device.sh

mobile-remote:
	./scripts/start-mobile-remote.sh
