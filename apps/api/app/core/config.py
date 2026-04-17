"""Core configuration for CITE API."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    APP_NAME: str = "CITE Drop-Off Prediction API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Database (PostgreSQL)
    DATABASE_URL: str = "postgresql://cite:cite_secret_2024@localhost:5432/cite_dropoff"
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # JWT Authentication
    JWT_SECRET: str = "cite_jwt_secret_key_change_in_production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60

    # OpenAI Assistant
    OPENAI_API_KEY: str = ""
    OPENAI_ASSISTANT_MODEL: str = "gpt-4.1-mini"
    OPENAI_TIMEOUT_SECONDS: float = 45.0
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:4173",
        "http://localhost:4174",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:4173",
        "http://127.0.0.1:4174",
        "https://elegant-donut-301700.netlify.app",
    ]
    
    # Model paths
    MODEL_ARTIFACTS_PATH: str = "data/processed/models"
    
    # Risk thresholds
    RISK_HIGH_THRESHOLD: int = 70
    RISK_MEDIUM_THRESHOLD: int = 40
    
    # Fairness
    FAIRNESS_DISPARITY_THRESHOLD: float = 0.10
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    settings = Settings()
    if settings.DATABASE_URL.startswith("postgres://"):
        settings.DATABASE_URL = settings.DATABASE_URL.replace("postgres://", "postgresql://", 1)
    return settings


settings = get_settings()
