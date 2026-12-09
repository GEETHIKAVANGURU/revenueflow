.PHONY: install up down reset db-init acquire convert profile data test test-integration lint format ci

PY ?= python

install:            ## Create the editable install with dev tools (run inside your venv)
	$(PY) -m pip install -e ".[dev]"

up:                 ## Start PostgreSQL and wait until it is healthy
	docker compose up -d --wait

down:               ## Stop containers, keep data
	docker compose down

reset:              ## Stop containers AND delete the database volume
	docker compose down -v

db-init: up
	revenueflow db-init

acquire:
	revenueflow acquire

convert:
	revenueflow convert

profile:
	revenueflow profile

data: acquire convert profile   ## Full Milestone 1 data path

test:
	pytest -m "not integration"

test-integration: db-init
	pytest -m integration

lint:
	ruff check .
	ruff format --check .

format:
	ruff format .
	ruff check --fix .

ci: lint test test-integration
