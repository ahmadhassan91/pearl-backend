# Runbook: CITE Drop-Off Prediction PoC

## Quick Start

### Prerequisites

1. **Docker & Docker Compose** installed
2. **Python 3.12+** with pip
3. **Node.js 18+** with npm
4. **Make** utility
5. (Optional) **Java 11+** for Synthea

### Full Setup (5 minutes)

```bash
# 1. Clone and enter project
cd cite-dropoff-poc

# 2. Start infrastructure
make up

# 3. Generate synthetic data (skip if no Java)
make gen-data

# 4. Run database migrations
make migrate

# 5. Seed data into database
make seed

# 6. Train ML models
make train

# 7. Generate predictions
make predict
```

Access the application:
- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **API Health**: http://localhost:8000/health

### Default Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@cite.io | admin123 |
| Coordinator | coord@cite.io | coord123 |

---

## Common Tasks

### Start/Stop Services

```bash
# Start all services
make up

# Stop all services
make down

# View logs
make logs
```

### Data Generation

```bash
# Generate Synthea data + build PoC dataset
make gen-data

# Fetch ClinicalTrials.gov metadata
make fetch-ctg

# Fetch Kaggle no-show dataset (requires credentials)
make fetch-noshow
```

### Database Operations

```bash
# Run migrations
make migrate

# Create new migration
make migrate-new

# Seed data
make seed
```

### ML Pipeline

```bash
# Train models
make train

# Generate predictions
make predict
```

### Development

```bash
# Run API in dev mode (without Docker)
make dev-api

# Run frontend in dev mode
make dev-web

# Install all dependencies
make install-deps

# Run tests
make test

# Run linting
make lint

# Format code
make format
```

---

## Troubleshooting

### Database Connection Failed

```bash
# Check if PostgreSQL is running
docker ps | grep cite-db

# Restart database
docker compose -f infra/compose.yaml restart db
```

### Port Already in Use

```bash
# Check what's using the port
lsof -i :8000  # API
lsof -i :3000  # Frontend
lsof -i :5432  # PostgreSQL

# Kill the process or use different ports
```

### No Data in UI

1. Check if data is seeded: `make seed`
2. Check if predictions exist: `make predict`
3. Check API health: http://localhost:8000/health
4. Check browser console for errors

### Model Training Fails

```bash
# Ensure features CSV exists
ls -la data/processed/features.csv

# Run labeling first
python -c "from packages.ml.labeling import generate_labels; ..."

# Check Python dependencies
pip install -r packages/ml/requirements.txt
```

---

## Architecture Reference

```
cite-dropoff-poc/
├── apps/
│   ├── api/          # FastAPI backend (port 8000)
│   └── web/          # React frontend (port 3000)
├── packages/
│   └── ml/           # ML training & inference
├── data/
│   ├── raw/          # Downloaded/generated data
│   └── processed/    # Transformed data + models
├── infra/            # Docker & compose files
├── docs/             # Documentation
└── scripts/          # Data scripts
```

---

## Production Notes

⚠️ **This is a PoC. For production:**

1. Change all secrets (JWT_SECRET, database passwords)
2. Use proper SSL/TLS certificates
3. Set up proper authentication (OAuth2, SSO)
4. Configure database backups
5. Set up monitoring and alerting
6. Conduct security audit
7. Validate models on real data
8. Obtain necessary regulatory approvals
