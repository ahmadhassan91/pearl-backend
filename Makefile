.PHONY: up down gen-data fetch-ctg migrate seed train predict test lint format clean help

# Default target
help:
	@echo "CITE Drop-Off Prediction PoC - Available Commands"
	@echo "================================================="
	@echo ""
	@echo "Infrastructure:"
	@echo "  make up          - Start all services (Docker Compose)"
	@echo "  make down        - Stop all services"
	@echo "  make logs        - View service logs"
	@echo ""
	@echo "Data Generation:"
	@echo "  make gen-data    - Generate Synthea data + build PoC dataset"
	@echo "  make fetch-ctg   - Fetch ClinicalTrials.gov metadata"
	@echo "  make fetch-noshow - Fetch Kaggle no-show dataset (requires credentials)"
	@echo ""
	@echo "Database:"
	@echo "  make migrate     - Run database migrations"
	@echo "  make seed        - Seed processed data into database"
	@echo ""
	@echo "ML Pipeline:"
	@echo "  make train       - Train ML models"
	@echo "  make predict     - Generate predictions for all participants"
	@echo ""
	@echo "Development:"
	@echo "  make test        - Run all tests"
	@echo "  make lint        - Run linters (ruff, mypy)"
	@echo "  make format      - Format code (black, ruff)"
	@echo "  make clean       - Clean generated files"
	@echo ""
	@echo "Full Pipeline:"
	@echo "  make all         - Run full pipeline (gen-data → seed → train → predict)"

# =============================================================================
# Infrastructure
# =============================================================================

up:
	docker compose -f infra/compose.yaml up -d
	@echo "Services started. API: http://localhost:8000, UI: http://localhost:3000"

down:
	docker compose -f infra/compose.yaml down

logs:
	docker compose -f infra/compose.yaml logs -f

# =============================================================================
# Data Generation & Fetching
# =============================================================================

gen-data:
	@echo "Generating Synthea data..."
	bash scripts/generate_synthea.sh
	@echo "Building PoC dataset..."
	python scripts/build_poc_dataset.py

fetch-ctg:
	@echo "Fetching ClinicalTrials.gov metadata..."
	python scripts/fetch_clinicaltrials.py

fetch-noshow:
	@echo "Fetching Kaggle no-show dataset..."
	python scripts/fetch_kaggle_noshow.py

# =============================================================================
# Database Operations
# =============================================================================

migrate:
	cd apps/api && alembic upgrade head

migrate-new:
	@read -p "Migration message: " msg; \
	cd apps/api && alembic revision --autogenerate -m "$$msg"

seed:
	python scripts/seed_database.py

# =============================================================================
# ML Pipeline
# =============================================================================

train:
	@echo "Training ML models..."
	python -m packages.ml.train

predict:
	@echo "Generating predictions..."
	python -m packages.ml.predict

# =============================================================================
# Development & QA
# =============================================================================

test:
	pytest apps/api/tests -v
	pytest packages/ml/tests -v

test-cov:
	pytest apps/api/tests packages/ml/tests -v --cov=apps/api --cov=packages/ml --cov-report=html

lint:
	ruff check apps/ packages/ scripts/
	mypy apps/api packages/ml --ignore-missing-imports

format:
	black apps/ packages/ scripts/
	ruff check apps/ packages/ scripts/ --fix

# =============================================================================
# Clean
# =============================================================================

clean:
	rm -rf data/raw/synthea/*
	rm -rf data/processed/*
	rm -rf .pytest_cache
	rm -rf **/__pycache__
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

# =============================================================================
# Full Pipeline
# =============================================================================

all: gen-data migrate seed train predict
	@echo "Full pipeline completed successfully!"
	@echo "Access the UI at http://localhost:3000"

# =============================================================================
# Development Servers (for local development without Docker)
# =============================================================================

dev-api:
	cd apps/api && uvicorn app.main:app --reload --port 8000

dev-web:
	cd apps/web && npm run dev

install-deps:
	pip install -r apps/api/requirements.txt
	pip install -r packages/ml/requirements.txt
	cd apps/web && npm install
