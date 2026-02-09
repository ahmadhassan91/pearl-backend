# CITE Drop-Off Prediction PoC

> ⚠️ **IMPORTANT DISCLAIMERS**
> - **Shadow Mode Only**: This system is for decision support and does not trigger automated clinical actions.
> - **Synthetic + Public Datasets**: All data used is synthetic (Synthea) or publicly available (ClinicalTrials.gov API).
> - **Not for Clinical Decision-Making**: This is a proof-of-concept. Human review is always required.

## Overview

A clinical decision support system for predicting participant dropout risk in clinical trials. The system provides:

- **Risk Scoring**: 0-100 score with risk bands (Low/Medium/High)
- **Explainability**: SHAP-based explanations for each prediction
- **Fairness Monitoring**: Equity metrics across demographic groups
- **Retention Analytics**: Site-level dashboards with forecast vs actual

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   React/Mantine │────▶│    FastAPI      │────▶│   PostgreSQL    │
│     Frontend    │◀────│    Backend      │◀────│    Database     │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
                                 │
                        ┌────────▼────────┐
                        │   ML Pipeline   │
                        │ (Survival/LGBM) │
                        └─────────────────┘
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.12+
- Node.js 18+
- Make

### Setup & Run

```bash
# 1. Start infrastructure
make up

# 2. Generate synthetic data
make gen-data

# 3. Run database migrations
make migrate

# 4. Seed data into database
make seed

# 5. Train ML models
make train

# 6. Generate predictions
make predict

# 7. Access the UI at http://localhost:3000
```

### Default Credentials

- **Admin**: admin@cite.io / admin123
- **Coordinator**: coord@cite.io / coord123

## Project Structure

```
cite-dropoff-poc/
├── apps/
│   ├── api/                 # FastAPI backend
│   └── web/                 # React + Mantine frontend
├── packages/
│   ├── ml/                  # ML training & inference
│   └── shared/              # Shared schemas
├── data/
│   ├── raw/                 # Downloaded/generated data
│   ├── processed/           # Transformed data + models
│   └── docs/                # Data dictionaries
├── infra/
│   └── docker/              # Dockerfiles
├── docs/                    # Documentation
├── scripts/                 # Data fetch/generation scripts
├── Makefile
└── docker-compose.yaml
```

## Data Sources

| Source | Type | Purpose | Access |
|--------|------|---------|--------|
| [Synthea](https://github.com/synthetichealth/synthea) | Synthetic | Primary training data | Open source |
| [ClinicalTrials.gov API](https://clinicaltrials.gov/data-api/api) | Public | Trial metadata | Public API |
| [Kaggle No-Show](https://www.kaggle.com/datasets/joniarroba/noshowappointments) | Public | Proxy dataset (optional) | Requires Kaggle credentials |
| [MIMIC-IV](https://physionet.org/content/mimiciv/) | Restricted | Not used (requires credentialing) | DUA required |

## Key Features

### For Coordinators
- View participant risk list with filtering
- See detailed explanations for each prediction
- Track engagement timeline (visits + calls)

### For Site Managers
- Retention curve visualization
- Forecast vs actual enrollment
- KPI dashboards

### For Administrators
- Model version management
- Fairness/equity monitoring
- Audit logs

## Model Details

### 1. Survival Model (Time-to-Event)
- Cox Proportional Hazards via `lifelines`
- Outputs survival probability curves
- Evaluated by C-index

### 2. 30-Day Classifier
- LightGBM with isotonic calibration
- Outputs calibrated probability → 0-100 score
- Evaluated by AUC, Precision@K, Recall@K

### 3. Explainability
- SHAP TreeExplainer for per-prediction explanations
- Top 3 features shown with contribution values
- Natural language narrative generation

## API Documentation

Once running, access the interactive API docs at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Fairness Monitoring

The system tracks the following metrics by demographic group (sex, age_band, language):
- AUC by group
- Precision@K by group
- False Positive Rate (FPR)
- False Negative Rate (FNR)
- Disparity flags (threshold: >0.10 absolute difference)

## Development

```bash
# Run tests
make test

# Run linting
make lint

# Format code
make format
```

## Contributing

This is a PoC. For production use, additional considerations are required:
- HIPAA compliance review
- Model bias auditing
- Clinical validation studies
- IRB approval if applicable

## License

MIT License - See LICENSE file

---

**Built for clinical trial research purposes only. Not FDA approved or validated for clinical use.**
