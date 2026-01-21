"""
Market Data Pipeline Configuration

Loads environment variables and provides type-safe settings.
"""

from pathlib import Path
from functools import lru_cache
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    project_name: str = "market-data-pipeline"
    environment: str = "production"

    database_url: str = Field(
        ..., description="Neon PostgreSQL connection string"
    )

    gmail_address: Optional[str] = None
    gmail_app_password: Optional[str] = None
    alert_email: Optional[str] = None

    log_level: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR)$")
    log_format: str = "json"

    chunk_size: int = Field(default=500, ge=100, le=2000)
    max_retries: int = Field(default=3, ge=0, le=10)
    retry_delay: int = Field(default=5, ge=1)
    retry_backoff: int = Field(default=2, ge=1, le=5)

    yfinance_requests_per_minute: int = Field(default=60, ge=10, le=200)
    yfinance_timeout: int = Field(default=30, ge=10, le=120)

    alert_on_failure: bool = True
    alert_on_partial_success: bool = True
    failure_threshold_percent: float = Field(default=5.0, ge=0.0, le=100.0)

    backfill_start_year: int = Field(default=1985, ge=1970, le=2025)
    parallel_chunks: int = Field(default=10, ge=1, le=50)

    aws_region: str = "us-east-1"

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not v.startswith("postgresql"):
            raise ValueError("DATABASE_URL must be a PostgreSQL connection string")
        return v

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
