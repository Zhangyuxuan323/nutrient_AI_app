.PHONY: api test lint typecheck migrate mobile

api:
	PYTHONPATH=services/api uvicorn foodtaste_api.main:app --reload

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
