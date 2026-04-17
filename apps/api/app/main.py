"""
CITE Drop-Off Prediction API
=============================
FastAPI application for clinical trial participant dropout prediction.
"""

from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .core.config import settings
from .core.database import init_db
from .routers import auth, assistant, alerts, participants, predictions, dashboards, models


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    print("Starting CITE Drop-Off Prediction API...")
    print(f"DEBUG: Allowed CORS Origins: {settings.CORS_ORIGINS}")
    # Initialize database tables
    init_db()
    yield
    print("Shutting down CITE Drop-Off Prediction API...")


app = FastAPI(
    title="CITE Drop-Off Prediction API",
    description="""
## Clinical Trial Participant Dropout Prediction

**⚠️ DECISION SUPPORT ONLY - HUMAN REVIEW REQUIRED**

This API provides risk predictions for participant dropout in clinical trials.
    """,
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,

    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=r"https://.*\.netlify\.app",  # Allow all Netlify deployments
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
app.include_router(assistant.router, prefix="/assistant", tags=["assistant"])
app.include_router(participants.router, prefix="/participants", tags=["participants"])
app.include_router(predictions.router, prefix="/predict", tags=["predictions"])
app.include_router(dashboards.router, prefix="/dashboards", tags=["dashboards"])
app.include_router(models.router, prefix="/model_versions", tags=["models"])


@app.get("/health", tags=["system"])
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "0.1.0",
        "disclaimer": "Decision Support Only - Human Review Required"
    }


@app.get("/", tags=["system"])
def root():
    """Root endpoint with API information."""
    return {
        "name": "CITE Drop-Off Prediction API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }
