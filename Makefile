.PHONY: install run test lint format typecheck
install:
	pip install -e ".[dev]"
run:
	uvicorn app.main:app --reload
test:
	pytest -q
lint:
	ruff check .
format:
	ruff format .
typecheck:
	mypy app
