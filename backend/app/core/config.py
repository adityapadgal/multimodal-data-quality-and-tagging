from pydantic_settings import BaseSettings
from typing import Optional, List
import os


class Settings(BaseSettings):
    # API Settings
    PROJECT_NAME: str = "DataEngine"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "postgresql://dataengine:password@localhost:5432/dataengine"
    )
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]
    
    # Data Quality Settings
    ENABLE_AUTO_VALIDATION: bool = os.getenv("ENABLE_AUTO_VALIDATION", "true").lower() == "true"
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "1000"))
    REQUIRED_TAGS: List[str] = os.getenv("REQUIRED_TAGS", "driving_condition,location").split(",")
    
    # Quality Thresholds
    MIN_COMPLETENESS_SCORE: float = float(os.getenv("MIN_COMPLETENESS_SCORE", "0.7"))
    MIN_ACCURACY_SCORE: float = float(os.getenv("MIN_ACCURACY_SCORE", "0.8"))
    
    # Redis (for caching)
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    class Config:
        case_sensitive = True
        env_file = ".env"


settings = Settings()
