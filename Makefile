.PHONY: api api-device mobile-device test lint typecheck migrate mobile

api:
	PYTHONPATH=services/api uvicorn foodtaste_api.main:app --reload

api-device:
	FOODTASTE_DATABASE_URL=$${FOODTASTE_DATABASE_URL:-postgresql+psycopg://foodtaste:foodtaste@localhost:5432/foodtaste} FOODTASTE_ENVIRONMENT=development PYTHONPATH=services/api uvicorn foodtaste_api.main:app --host 0.0.0.0 --port 8002 --reload

test:
	python3 -m pytest

lint:
	python3 -m ruff check services/api

typecheck:
	python3 -m mypy services/api/foodtaste_api

migrate:
	PYTHONPATH=services/api alembic upgrade head

mobile:
	cd apps/mobile && npm start

mobile-device:
	./scripts/start-mobile-device.sh
