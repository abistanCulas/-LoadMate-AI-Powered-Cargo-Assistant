"""
LoadMate Configuration Module
Handles environment variables and system settings.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "LoadMate Agricultural Logistics Engine"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    
    # Database configuration (PostgreSQL with SQLite fallback)
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        f"sqlite:///{BASE_DIR / 'loadmate.db'}"
    )
    
    # External APIs
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_WEBHOOK_URL: str = os.getenv("TELEGRAM_WEBHOOK_URL", "")
    
    # Routing (OSRM Base URL - defaults to public OSRM demo or local router)
    OSRM_BASE_URL: str = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org")
    
    # Secret Key for Auth/JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "loadmate-super-secret-key-2026")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Pricing defaults (Sri Lankan Rupees)
    BASE_FARE_LKR: float = 2000.0
    RATE_PER_KM_LKR: float = 65.0
    RATE_PER_KG_LKR: float = 15.0
    DETOUR_RATE_PER_KM_LKR: float = 85.0
    PLATFORM_FEE_PERCENT: float = 5.0
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
