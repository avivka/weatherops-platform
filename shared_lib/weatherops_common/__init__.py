"""WeatherOps Common — Shared models and configuration for all services."""

from weatherops_common.models import (
    GeoLocation,
    WeatherReading,
    WeatherForecast,
    AlertRule,
    AlertEvent,
    UserProfile,
    PaginatedResponse,
)
from weatherops_common.config import ServiceConfig, DatabaseConfig, RedisConfig

__version__ = "1.0.0"
