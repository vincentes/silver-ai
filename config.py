from pydantic import BaseSettings
from typing import Optional
import os
from decouple import config


class Settings(BaseSettings):
    """Application configuration settings"""
    
    # Application
    APP_NAME: str = "Budget Automation System"
    VERSION: str = "1.0.0"
    DEBUG: bool = config("DEBUG", default=False, cast=bool)
    
    # Database
    DATABASE_URL: str = config("DATABASE_URL", default="sqlite:///./budget_system.db")
    
    # Email Configuration
    EMAIL_HOST: str = config("EMAIL_HOST", default="imap.gmail.com")
    EMAIL_PORT: int = config("EMAIL_PORT", default=993, cast=int)
    EMAIL_USERNAME: str = config("EMAIL_USERNAME", default="")
    EMAIL_PASSWORD: str = config("EMAIL_PASSWORD", default="")
    EMAIL_USE_TLS: bool = config("EMAIL_USE_TLS", default=True, cast=bool)
    
    # SMTP Configuration for sending responses
    SMTP_HOST: str = config("SMTP_HOST", default="smtp.gmail.com")
    SMTP_PORT: int = config("SMTP_PORT", default=587, cast=int)
    SMTP_USERNAME: str = config("SMTP_USERNAME", default="")
    SMTP_PASSWORD: str = config("SMTP_PASSWORD", default="")
    
    # OpenAI API (for xAI API alternative)
    OPENAI_API_KEY: Optional[str] = config("OPENAI_API_KEY", default=None)
    
    # Cost Rules (these would normally come from the client)
    ALUMINUM_COST_PER_M2: float = config("ALUMINUM_COST_PER_M2", default=50.0, cast=float)
    GLASS_COST_PER_M2: float = config("GLASS_COST_PER_M2", default=30.0, cast=float)
    HARDWARE_BASE_COST: float = config("HARDWARE_BASE_COST", default=400.0, cast=float)
    LABOR_COST_MULTIPLIER: float = config("LABOR_COST_MULTIPLIER", default=1.2, cast=float)
    
    # File Processing
    UPLOAD_DIR: str = config("UPLOAD_DIR", default="./uploads")
    PROCESSED_DIR: str = config("PROCESSED_DIR", default="./processed")
    
    # Logging
    LOG_LEVEL: str = config("LOG_LEVEL", default="INFO")
    LOG_FILE: str = config("LOG_FILE", default="budget_system.log")
    
    class Config:
        env_file = ".env"


settings = Settings()