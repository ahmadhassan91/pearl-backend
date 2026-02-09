# Architecture Overview

## System Architecture

```
                                    ┌─────────────────────────────┐
                                    │       React Frontend        │
                                    │    (Mantine + Recharts)     │
                                    └──────────────┬──────────────┘
                                                   │ HTTPS
                                                   ▼
                                    ┌─────────────────────────────┐
                                    │       FastAPI Backend       │
                                    │         (REST API)          │
                                    └──────────────┬──────────────┘
                                                   │
                    ┌──────────────────────────────┼──────────────────────────────┐
                    │                              │                              │
                    ▼                              ▼                              ▼
        ┌───────────────────┐        ┌───────────────────┐        ┌───────────────────┐
        │    PostgreSQL     │        │       Redis       │        │   ML Pipeline     │
        │    (Data Store)   │        │     (Cache)       │        │  (LightGBM/Cox)   │
        └───────────────────┘        └───────────────────┘        └───────────────────┘
```

## Component Overview

### Frontend (apps/web)
- **Framework**: React 18 with TypeScript
- **UI Library**: Mantine 7.x
- **State Management**: TanStack Query (React Query)
- **Charts**: Recharts
- **Routing**: React Router v6

### Backend (apps/api)
- **Framework**: FastAPI with Python 3.12+
- **ORM**: SQLAlchemy 2.0 (async)
- **Migrations**: Alembic
- **Auth**: JWT with RBAC (Admin, Coordinator)
- **Validation**: Pydantic v2

### ML Pipeline (packages/ml)
- **Classifier**: LightGBM with isotonic calibration
- **Survival**: Cox Proportional Hazards (lifelines)
- **Explainability**: SHAP TreeExplainer
- **Fairness**: Custom metrics by demographic group

### Data Flow

1. **Data Ingestion**
   - Synthea synthetic data generation
   - ClinicalTrials.gov API for trial metadata
   - Optional Kaggle no-show dataset

2. **Feature Engineering**
   - Visit adherence features (missed visits, adherence ratio)
   - Engagement features (calls, answered ratio)
   - Structural features (distance, demographics)

3. **Model Training**
   - Weekly time slices for training data
   - Cross-validation and hyperparameter tuning
   - Probability calibration

4. **Inference**
   - Batch predictions for all participants
   - Real-time explanations via SHAP
   - Risk band classification (Low/Medium/High)

5. **API Layer**
   - RESTful endpoints with OpenAPI docs
   - Pagination and filtering
   - Audit logging

6. **Visualization**
   - Risk list with detail views
   - Retention curves and forecasts
   - Fairness dashboards

## Security Considerations

- JWT tokens with expiration
- Role-based access control
- Audit logging for all actions
- No PHI in synthetic data

## Deployment

- Docker Compose for local development
- Separate containers for each service
- Health checks on all services
- Environment-based configuration
