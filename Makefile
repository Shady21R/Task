.PHONY: all

SHELL=/bin/bash -e

.DEFAULT_GOAL := help


help: ## This help
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "\033[36m%-30s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

lint:
	poetry run python -m flake8 ./
	poetry run python -m mypy ./

format:
	poetry run autopep8 --aggressive --experimental -r -i ./
	poetry run python -m isort ./
	poetry run black --fast ./ --skip-string-normalization

pre-commit-enable: ## Enable pre-commit
	poetry run pre-commit install

pre-commit-disable: ## Disable pre-commit
	poetry run pre-commit uninstall

run: ## Run project
	uvicorn ${SCRIPT_DIR}.main:app --host 0.0.0.0 --port 8000 --reload

build: ## build dev images
	./build.sh

up: ## start docker dev environment
	docker-compose up -d
	docker-compose ps

down: ## stop docker dev environment
	docker-compose down

purge: ## stop docker dev environment and remove orphans and volumes
	docker-compose down --volumes --remove-orphans

test:  ## run pytest
	pytest tests

logs:  ## show logs for app container
	docker-compose logs -f web

precommit-check: ## used precommit for all files
	pre-commit run --all-files
