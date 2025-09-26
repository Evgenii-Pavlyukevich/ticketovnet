from typing import List, Optional
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings
from pydantic import validator
import secrets
import os


class Settings(BaseSettings):
    # App configuration
    APP_NAME: str = "WB Video Cutter"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", secrets.token_urlsafe(32))
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Database
    DB_NAME: str = os.getenv("DB_NAME", "wb_video_cutter")
    DB_USER: str = os.getenv("DB_USER", "postgres")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_HOST: str = os.getenv("DB_HOST", "db")
    DB_PORT: int = int(os.getenv("DB_PORT", "5432"))
    
    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://redis:6379")
    
    # YandexGPT API
    YANDEX_GPT_API_KEY: str = os.getenv("YANDEX_GPT_API_KEY", "")
    YANDEX_GPT_FOLDER_ID: str = os.getenv("YANDEX_GPT_FOLDER_ID", "")
    YANDEX_GPT_MODEL: str = os.getenv("YANDEX_GPT_MODEL", "yandexgpt-lite")
    
    # Yandex Disk OAuth
    YANDEX_DISK_CLIENT_ID: str = os.getenv("YANDEX_DISK_CLIENT_ID", "")
    YANDEX_DISK_CLIENT_SECRET: str = os.getenv("YANDEX_DISK_CLIENT_SECRET", "")
    YANDEX_DISK_REDIRECT_URI: str = os.getenv("YANDEX_DISK_REDIRECT_URI", "")
    
    # ipeye.ru credentials
    IPEYE_LOGIN: str = os.getenv("IPEYE_LOGIN", "")
    IPEYE_PASSWORD: str = os.getenv("IPEYE_PASSWORD", "")
    
    # Yandex Object Storage
    YANDEX_OBJECT_STORAGE_ACCESS_KEY: str = os.getenv("YANDEX_OBJECT_STORAGE_ACCESS_KEY", "")
    YANDEX_OBJECT_STORAGE_SECRET_KEY: str = os.getenv("YANDEX_OBJECT_STORAGE_SECRET_KEY", "")
    YANDEX_OBJECT_STORAGE_BUCKET: str = os.getenv("YANDEX_OBJECT_STORAGE_BUCKET", "wb-video-cutter")
    YANDEX_OBJECT_STORAGE_REGION: str = os.getenv("YANDEX_OBJECT_STORAGE_REGION", "ru-central1")
    YANDEX_OBJECT_STORAGE_ENDPOINT: str = os.getenv("YANDEX_OBJECT_STORAGE_ENDPOINT", "https://storage.yandexcloud.net")
    
    # OCR Configuration
    TESSERACT_PATH: str = os.getenv("TESSERACT_PATH", "/usr/bin/tesseract")
    TESSERACT_LANG: str = os.getenv("TESSERACT_LANG", "rus+eng")
    
    # Celery Configuration
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/0")
    CELERY_TASK_SOFT_TIME_LIMIT: int = int(os.getenv("CELERY_TASK_SOFT_TIME_LIMIT", "900"))  # 15 minutes
    CELERY_TASK_TIME_LIMIT: int = int(os.getenv("CELERY_TASK_TIME_LIMIT", "1200"))      # 20 minutes
    
    # Playwright Configuration
    PLAYWRIGHT_BROWSER_TIMEOUT: int = int(os.getenv("PLAYWRIGHT_BROWSER_TIMEOUT", "30000"))
    PLAYWRIGHT_NAVIGATION_TIMEOUT: int = int(os.getenv("PLAYWRIGHT_NAVIGATION_TIMEOUT", "60000"))
    PLAYWRIGHT_DOWNLOAD_TIMEOUT: int = int(os.getenv("PLAYWRIGHT_DOWNLOAD_TIMEOUT", "300000"))
    
    # Video Processing
    VIDEO_FRAGMENT_DURATION: int = int(os.getenv("VIDEO_FRAGMENT_DURATION", "120"))  # 2 minutes
    VIDEO_DOWNLOAD_PATH: str = os.getenv("VIDEO_DOWNLOAD_PATH", "/tmp/videos")
    VIDEO_MAX_SIZE: int = int(os.getenv("VIDEO_MAX_SIZE", "100"))  # MB
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000", 
        "http://localhost", 
        "*"  # Add production URLs via environment variables
    ]
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "json")
    LOG_FILE: Optional[str] = os.getenv("LOG_FILE", None)
    
    # Monitoring
    SENTRY_DSN: Optional[str] = os.getenv("SENTRY_DSN", None)
    
    @property
    def database_url(self) -> str:
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    @property
    def async_database_url(self) -> str:
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    @validator("CORS_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v):
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()