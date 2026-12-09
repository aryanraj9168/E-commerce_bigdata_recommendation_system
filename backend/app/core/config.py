"""Application configuration via Pydantic Settings."""
from functools import lru_cache
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
DB_FILE = BASE_DIR / "database" / "ecommerce.db"
DEFAULT_SQLITE_URL = f"sqlite+aiosqlite:///{DB_FILE.as_posix()}"
DEFAULT_SQLITE_SYNC = f"sqlite:///{DB_FILE.as_posix()}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    # App
    APP_NAME:    str = "ECommerce Big Data Platform"
    APP_ENV:     str = "development"
    APP_VERSION: str = "1.0.0"
    DEBUG:       bool = False

    @field_validator("DEBUG", mode="before")
    @classmethod
    def parse_debug(cls, v):
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "t", "y", "debug", "dev")
        return bool(v)

    # API
    API_V1_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:8000"

    # Database
    DATABASE_URL:      str = DEFAULT_SQLITE_URL
    DATABASE_URL_SYNC: str = DEFAULT_SQLITE_SYNC
    DB_POOL_SIZE:      int = 10
    DB_MAX_OVERFLOW:   int = 20


    # Redis
    REDIS_URL:                  str = "redis://redis:6379/0"
    REDIS_TTL_RECOMMENDATIONS:  int = 3600
    REDIS_TTL_ANALYTICS:        int = 300
    REDIS_TTL_TRENDING:         int = 60
    REDIS_TTL_SESSION:          int = 86400

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"

    # HDFS
    HDFS_URL:  str = "hdfs://hadoop-namenode:9000"
    SPARK_MASTER_URL: str = "spark://spark-master:7077"

    # JWT
    SECRET_KEY:                    str = "change-me-in-production"
    JWT_SECRET_KEY:                str = "change-me-jwt-secret"
    JWT_ALGORITHM:                 str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_TOKEN_EXPIRE_DAYS:   int = 7

    # Logging
    LOG_LEVEL: str = "INFO"

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 100

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]

    def model_post_init(self, __context) -> None:
        if "postgresql" in self.DATABASE_URL:
            import socket
            online = False
            for host in ["localhost", "127.0.0.1"]:
                try:
                    s = socket.create_connection((host, 5432), timeout=0.15)
                    s.close()
                    online = True
                    break
                except Exception:
                    pass
            if not online:
                self.DATABASE_URL = DEFAULT_SQLITE_URL
                self.DATABASE_URL_SYNC = DEFAULT_SQLITE_SYNC



@lru_cache
def get_settings() -> Settings:
    return Settings()
