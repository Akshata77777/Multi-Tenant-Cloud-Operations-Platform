"""
Application configuration loaded from environment variables.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "Multi-Tenant Cloud Operations Platform"
    ENV: str = "development"

    # Database
    DATABASE_URL: str = "postgresql://cloudops:cloudops123@db:5432/cloudops_db"

    # JWT
    JWT_SECRET_KEY: str = "CHANGE_THIS_SECRET_KEY_IN_PRODUCTION"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 8  # 8 hours

    # CORS
    ALLOWED_ORIGINS: list = ["*"]

    # Monitoring
    DEFAULT_MONITORING_INTERVAL_SECONDS: int = 30

    # Email (SMTP) - simple config, mock-friendly
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = "noreply@cloudops.local"
    SMTP_PASSWORD: str = ""
    EMAIL_ENABLED: bool = False

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
