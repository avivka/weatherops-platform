"""Service configuration for the WeatherOps platform.

Uses Pydantic v1 BaseModel for config (not BaseSettings — keeps it simple for 3.7).
"""

import os
from typing import List, Optional

from pydantic import BaseModel, Field


class DatabaseConfig(BaseModel):
    """PostgreSQL database configuration."""

    host: str = Field(default_factory=lambda: os.getenv("DB_HOST", "localhost"))
    port: int = Field(default_factory=lambda: int(os.getenv("DB_PORT", "5432")))
    database: str = Field(default_factory=lambda: os.getenv("DB_NAME", "weatherops"))
    username: str = Field(default_factory=lambda: os.getenv("DB_USER", "weatherops"))
    password: str = Field(default_factory=lambda: os.getenv("DB_PASSWORD", "weatherops_dev"))
    pool_size: int = 5

    @property
    def connection_url(self) -> str:
        return f"postgresql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"


class RedisConfig(BaseModel):
    """Redis configuration."""

    host: str = Field(default_factory=lambda: os.getenv("REDIS_HOST", "localhost"))
    port: int = Field(default_factory=lambda: int(os.getenv("REDIS_PORT", "6379")))
    db: int = 0

    @property
    def connection_url(self) -> str:
        return f"redis://{self.host}:{self.port}/{self.db}"


class ServiceConfig(BaseModel):
    """Base configuration for all WeatherOps services."""

    service_name: str
    api_host: str = Field(default_factory=lambda: os.getenv("API_HOST", "0.0.0.0"))
    api_port: int = Field(default_factory=lambda: int(os.getenv("API_PORT", "8000")))
    debug: bool = Field(default_factory=lambda: os.getenv("DEBUG", "false").lower() == "true")
    cors_origins: List[str] = Field(default_factory=lambda: ["*"])
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    redis: RedisConfig = Field(default_factory=RedisConfig)
