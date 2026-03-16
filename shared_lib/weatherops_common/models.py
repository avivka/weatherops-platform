"""Shared Pydantic models for the WeatherOps platform.

All services import from this module. These models define the API contracts.
Uses Pydantic v1 patterns (0.32 / 1.x) — migration target is v2.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, validator


class GeoLocation(BaseModel):
    """Geographic coordinates with optional city/country metadata."""

    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    city: Optional[str] = None
    country: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "latitude": 32.0853,
                "longitude": 34.7818,
                "city": "Tel Aviv",
                "country": "IL",
            }
        }


class WeatherReading(BaseModel):
    """A single weather observation from a station or API."""

    station_id: str
    timestamp: datetime
    temperature_celsius: float
    humidity_percent: float
    wind_speed_kmh: float
    wind_direction_degrees: int = Field(..., ge=0, le=360)
    pressure_hpa: float
    precipitation_mm: Optional[float] = 0.0
    conditions: str = "unknown"
    location: Optional[GeoLocation] = None

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class WeatherForecast(BaseModel):
    """A weather prediction for a specific location and time."""

    location: GeoLocation
    forecast_time: datetime
    predicted_temp_celsius: float
    predicted_humidity: float
    predicted_conditions: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    model_version: str
    generated_at: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class AlertRule(BaseModel):
    """User-defined weather alert threshold rule."""

    rule_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    location: GeoLocation
    metric: str = Field(..., regex="^(temperature|humidity|wind_speed|precipitation|pressure)$")
    operator: str = Field(..., regex="^(gt|lt|gte|lte|eq)$")
    threshold_value: float
    notification_channels: List[str] = Field(default_factory=lambda: ["email"])
    active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

    @validator("notification_channels", each_item=True)
    def valid_channel(cls, v):
        allowed = {"email", "sms", "webhook", "push"}
        if v not in allowed:
            raise ValueError(f"Invalid channel: {v}. Must be one of {allowed}")
        return v

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class AlertEvent(BaseModel):
    """A triggered alert event."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    rule: AlertRule
    triggered_at: datetime
    actual_value: float
    reading: WeatherReading

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class UserProfile(BaseModel):
    """User account with subscription tier and limits."""

    user_id: str
    email: str
    name: str
    subscription_tier: str = Field("free", regex="^(free|basic|pro|enterprise)$")
    max_alert_rules: int = 5
    max_batch_locations: int = 5
    api_rate_limit: int = 100
    created_at: datetime = Field(default_factory=datetime.utcnow)

    @validator("max_alert_rules", pre=True, always=True)
    def set_limits_by_tier(cls, v, values):
        tier_limits = {
            "free": {"max_alert_rules": 5, "max_batch_locations": 5, "api_rate_limit": 100},
            "basic": {"max_alert_rules": 25, "max_batch_locations": 20, "api_rate_limit": 500},
            "pro": {"max_alert_rules": 100, "max_batch_locations": 50, "api_rate_limit": 2000},
            "enterprise": {"max_alert_rules": 1000, "max_batch_locations": 200, "api_rate_limit": 10000},
        }
        tier = values.get("subscription_tier", "free")
        return tier_limits.get(tier, tier_limits["free"])["max_alert_rules"]

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class PaginatedResponse(BaseModel):
    """Generic paginated response wrapper."""

    items: List[Dict[str, Any]]
    total: int
    page: int = 1
    page_size: int = 20

    @property
    def total_pages(self) -> int:
        return max(1, (self.total + self.page_size - 1) // self.page_size)
