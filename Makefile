.PHONY: setup check test lint typecheck run

setup:
	python -m venv .venv
	.venv/Scripts/python -m pip install --upgrade pip
	.venv/Scripts/python -m pip install -r requirements.txt

check:
	python scripts/setup_check.py

test:
	python -m pytest

lint:
	python -m ruff check backend ai_services crawlers catalogue database auth scripts tests

typecheck:
	python -m mypy backend ai_services crawlers catalogue database auth

run:
	python -m uvicorn backend.app.main:app --reload

