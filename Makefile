.PHONY: help install dev test lint format clean docker-build docker-up docker-down migrate

# Default target
help:
	@echo "DataEngine - Available commands:"
	@echo "  install     - Install dependencies"
	@echo "  dev         - Start development server"
	@echo "  test        - Run tests"
	@echo "  test-cov    - Run tests with coverage"
	@echo "  lint        - Run linting"
	@echo "  format      - Format code"
	@echo "  clean       - Clean up temporary files"
	@echo "  docker-build - Build Docker images"
	@echo "  docker-up   - Start services with Docker Compose"
	@echo "  docker-down - Stop Docker Compose services"
	@echo "  migrate     - Run database migrations"
	@echo "  cli-install - Install CLI tool"

# Development setup
install:
	pip install -r requirements.txt
	pip install -e .

dev:
	uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

# Testing
test:
	pytest tests/ -v

test-cov:
	pytest tests/ -v --cov=backend --cov-report=html --cov-report=term

test-unit:
	pytest tests/unit/ -v

test-integration:
	pytest tests/integration/ -v

# Code quality
lint:
	flake8 backend/ cli/ tests/
	mypy backend/ cli/

format:
	black backend/ cli/ tests/
	isort backend/ cli/ tests/

# Cleanup
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf build/
	rm -rf dist/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .pytest_cache/

# Docker operations
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-prod-up:
	docker-compose -f docker-compose.prod.yml up -d

docker-prod-down:
	docker-compose -f docker-compose.prod.yml down

# Database operations
migrate:
	alembic upgrade head

migrate-create:
	alembic revision --autogenerate -m "$(name)"

migrate-downgrade:
	alembic downgrade -1

# CLI operations
cli-install:
	pip install -e .

cli-test:
	dataengine --help

# Development database setup
db-setup:
	createdb dataengine || true
	alembic upgrade head

db-reset:
	dropdb dataengine || true
	createdb dataengine
	alembic upgrade head

# Production deployment
deploy-prod: docker-build
	docker-compose -f docker-compose.prod.yml up -d

# Health checks
health-check:
	curl -f http://localhost:8000/health || exit 1

# Load sample data
load-sample-data:
	python scripts/load_sample_data.py

# Generate API documentation
docs:
	python scripts/generate_docs.py
