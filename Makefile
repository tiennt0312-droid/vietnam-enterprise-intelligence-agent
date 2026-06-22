.PHONY: dev test lint migrate seed etl
dev:
	docker compose up --build
test:
	pytest -q
lint:
	ruff check .
migrate:
	alembic upgrade head
seed:
	python -m src.etl.cli seed
etl:
	python -m src.etl.cli run

