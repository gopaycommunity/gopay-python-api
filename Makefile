# Development commands, everything runs in Docker (compose.yaml), the host needs
# only Docker with Compose and make. `make` or `make help` lists the targets.
#
# Python version for single-version targets: make test-unit PY=3.9 (default 3.14,
# the version of the CI integration and audit jobs)

PY ?= 3.14
PY_VERSIONS := 3.9 3.10 3.11 3.12 3.13 3.14 3.15

# compose.yaml service of a Python version: 3.14 -> py314
service = py$(subst .,,$(1))

# containers run as the host user, so files in the project are not root-owned
export HOST_UID := $(shell id -u)
export HOST_GID := $(shell id -g)

COMPOSE := docker compose
RUN := $(COMPOSE) run --rm
RUN_PY := $(RUN) $(call service,$(PY))
POETRY_INSTALL := poetry install --no-interaction --no-root

.DEFAULT_GOAL := help
.PHONY: help setup build rebuild install update poetry shell test test-unit \
	test-integration coverage test-all lint format-check format pyright audit \
	pre-commit check check-integration hooks clean \
	$(addprefix test-unit-,$(PY_VERSIONS))

help: ## List targets
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z0-9_.-]+:.*## / {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo
	@echo "  PY=<version> selects the Python version ($(PY_VERSIONS)), default 3.14"

## Setup

# sequential on purpose (also with make -j): the hook needs the installed environment
setup: ## First run: build images, poetry install, pre-commit hook running in Docker
	$(MAKE) build
	$(MAKE) install
	$(MAKE) hooks

## Docker images

build: ## Build images for all Python versions
	$(COMPOSE) build

rebuild: ## Rebuild images from fresh base images, without cache
	$(COMPOSE) build --pull --no-cache

## Dependencies

install: ## poetry install (dev group included) for PY
	$(RUN_PY) $(POETRY_INSTALL)

update: ## poetry update: newest allowed versions into poetry.lock
	$(RUN_PY) poetry update --no-interaction

poetry: ## Any Poetry command: make poetry ARGS="show --outdated"
	$(RUN_PY) poetry $(ARGS)

shell: ## Bash in the container: make shell PY=3.9
	$(RUN_PY) bash

## Tests

test: ## All tests with coverage (integration tests call the GoPay sandbox)
	$(RUN_PY) poetry run pytest tests/

test-unit: ## Offline unit tests
	$(RUN_PY) poetry run pytest tests/unit/

test-integration: ## Integration tests against the GoPay sandbox (create sandbox payments)
	$(RUN_PY) poetry run pytest tests/integration/

coverage: ## All tests + HTML report in htmlcov/ and coverage.xml (as the CI integration job)
	$(RUN_PY) poetry run pytest tests/ --cov-report=term --cov-report=xml --cov-report=html

test-all: $(addprefix test-unit-,$(PY_VERSIONS)) ## Unit tests on every supported Python version

# installs first: every Python version has its own virtualenv (no-op when up to date)
$(addprefix test-unit-,$(PY_VERSIONS)): test-unit-%:
	@echo "==> unit tests on Python $*"
	$(RUN) $(call service,$*) sh -c '$(POETRY_INSTALL) --quiet && poetry run pytest tests/unit/'

## Code quality

lint: ## Ruff lint
	$(RUN_PY) poetry run ruff check .

format-check: ## Ruff format check with diff
	$(RUN_PY) poetry run ruff format --check --diff .

format: ## Apply Ruff lint fixes and formatting
	$(RUN_PY) sh -c 'poetry run ruff check --fix . && poetry run ruff format .'

pyright: ## Pyright type check (gopay/ strict)
	$(RUN_PY) poetry run pyright

audit: ## pip-audit of the locked runtime and dev dependencies (as CI)
	$(RUN_PY) sh -c 'poetry run pip freeze --exclude-editable > /tmp/requirements-audit.txt \
		&& pip-audit --strict --disable-pip --no-deps -r /tmp/requirements-audit.txt'

pre-commit: ## All pre-commit hooks over the repo
	$(RUN_PY) poetry run pre-commit run --all-files

## CI

# install first, also with make -j: the other targets run in the PY virtualenv
check: ## What CI runs, without integration tests
	$(MAKE) install
	$(MAKE) lint format-check pyright audit test-all
	@echo "All checks passed."

check-integration: check ## check + integration tests with coverage on Python 3.14 (CI integration job)
	$(MAKE) coverage PY=3.14

## Other

# A plain hook script instead of `pre-commit install`: the hook pre-commit writes
# calls the Python of the container's virtualenv, which does not exist on the host.
hooks: ## Install the git pre-commit hook running in Docker (no Python needed on the host)
	@hook="$$(git rev-parse --git-path hooks)/pre-commit"; \
	printf '%s\n' \
		'#!/bin/sh' \
		'# Installed by `make hooks`: runs pre-commit in Docker (Python $(PY))' \
		'HOST_UID=$$(id -u) HOST_GID=$$(id -g) exec docker compose run --rm -T $(call service,$(PY)) poetry run pre-commit run --hook-stage pre-commit' \
		> "$$hook"; \
	chmod +x "$$hook"; \
	echo "Installed $$hook"

clean: ## Remove containers, the cache volume (virtualenvs) and the images
	$(COMPOSE) down --volumes --rmi all
