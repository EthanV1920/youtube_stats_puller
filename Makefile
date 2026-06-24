PYTHON ?= /opt/homebrew/bin/python3.12
VENV := .venv
PIP := $(VENV)/bin/pip
PYTEST := $(VENV)/bin/pytest
UVICORN := $(VENV)/bin/uvicorn
COMPOSE := docker compose

VERSION := 0.2.1

.PHONY: help init-env setup install run run-op test clean package docker-build docker-up docker-up-op docker-down docker-logs

help:
	@echo "Targets:"
	@echo "  make init-env     Copy .env.example to .env if missing"
	@echo "  make setup        Create .venv and install dependencies"
	@echo "  make run          Start the app locally on http://127.0.0.1:8000"
	@echo "  make run-op       Start the app locally with 1Password-backed secrets"
	@echo "  make test         Run tests"
	@echo "  make package      Build Python release artifacts into dist/"
	@echo "  make clean        Remove local caches and virtualenv"
	@echo "  make docker-build Build the Docker image"
	@echo "  make docker-up    Start the app with Docker Compose"
	@echo "  make docker-up-op Start the app with Docker Compose using 1Password secrets"
	@echo "  make docker-down  Stop Docker Compose services"
	@echo "  make docker-logs  Tail Docker Compose logs"

init-env:
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env from .env.example"; else echo ".env already exists"; fi

$(VENV)/bin/python:
	$(PYTHON) -m venv $(VENV)

setup: $(VENV)/bin/python
	$(PIP) install -e '.[dev]'

install: setup

run: $(VENV)/bin/python
	$(UVICORN) app.main:app --reload --host 127.0.0.1 --port 8000

run-op: $(VENV)/bin/python
	op run --env-file=.env -- $(UVICORN) app.main:app --reload --host 127.0.0.1 --port 8000

test: $(VENV)/bin/python
	$(PYTEST) -q

package: setup
	rm -rf dist build *.egg-info
	$(VENV)/bin/python -m build

clean:
	rm -rf $(VENV) .pytest_cache .data dist build *.egg-info
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

docker-build:
	$(COMPOSE) build --build-arg APP_VERSION=$(VERSION)

docker-up:
	mkdir -p .data
	$(COMPOSE) up --build

docker-up-op:
	mkdir -p .data
	op run --env-file=.env -- $(COMPOSE) up --build

docker-down:
	$(COMPOSE) down

docker-logs:
	$(COMPOSE) logs -f
