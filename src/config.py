"""Application configuration"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional


# Get base directory
BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    database_url: str = f"sqlite+aiosqlite:///{BASE_DIR}/data/spasinnya.db"
    
    # Security
    secret_key: str = "dev-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Admin credentials
    admin_username: str = "admin"
    admin_password: str = "admin123"
    
    # Application
    app_name: str = "Spasinnya Food System"
    app_version: str = "0.3.9"
    debug: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
