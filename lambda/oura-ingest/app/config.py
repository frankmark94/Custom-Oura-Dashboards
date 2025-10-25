"""
Configuration management for Oura data ingestion.

Loads configuration from environment variables with sensible defaults.
Supports both Lambda (AWS) and local development environments.
"""

import os
from typing import Optional


class Config:
    """Application configuration."""

    # Oura API settings
    OURA_TOKEN: str = os.environ.get("OURA_TOKEN", "")
    OURA_TOKEN_SSM_PATH: str = os.environ.get("OURA_TOKEN_SSM_PATH", "")
    OURA_API_BASE: str = "https://api.ouraring.com/v2/usercollection"

    # Database connection
    PGHOST: str = os.environ.get("PGHOST", "localhost")
    PGPORT: int = int(os.environ.get("PGPORT", "5432"))
    PGDATABASE: str = os.environ.get("PGDATABASE", "oura")
    PGUSER: str = os.environ.get("PGUSER", "grafana")
    PGPASSWORD: str = os.environ.get("PGPASSWORD", "")

    # Data collection settings
    BACKFILL_DAYS: int = int(os.environ.get("BACKFILL_DAYS", "35"))

    # AWS settings (only used in Lambda)
    AWS_REGION: str = os.environ.get("AWS_REGION", "us-east-1")

    # Logging
    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")

    @classmethod
    def get_connection_string(cls) -> str:
        """Get PostgreSQL connection string."""
        return (
            f"host={cls.PGHOST} "
            f"port={cls.PGPORT} "
            f"dbname={cls.PGDATABASE} "
            f"user={cls.PGUSER} "
            f"password={cls.PGPASSWORD}"
        )

    @classmethod
    def validate(cls) -> None:
        """Validate required configuration is present."""
        errors = []

        if not cls.OURA_TOKEN and not cls.OURA_TOKEN_SSM_PATH:
            errors.append("Either OURA_TOKEN or OURA_TOKEN_SSM_PATH must be set")

        if not cls.PGPASSWORD:
            errors.append("PGPASSWORD must be set")

        if errors:
            raise ValueError(f"Configuration errors: {'; '.join(errors)}")

    @classmethod
    def is_aws_environment(cls) -> bool:
        """Check if running in AWS Lambda environment."""
        return "AWS_LAMBDA_FUNCTION_NAME" in os.environ


# Singleton instance
config = Config()
