"""Data Store — SQLAlchemy ORM models using 1.3 patterns (legacy Column style)."""

from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, backref

from data_store.database import Base


class WeatherStation(Base):
    """Weather station metadata."""

    __tablename__ = "weather_stations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    station_id = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(256), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    city = Column(String(128), nullable=True)
    country = Column(String(64), nullable=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    readings = relationship("WeatherObservation", backref=backref("station", lazy="joined"), lazy="dynamic")


class WeatherObservation(Base):
    """Stored weather observation — historical data."""

    __tablename__ = "weather_observations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    station_id = Column(String(64), ForeignKey("weather_stations.station_id"), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    temperature_celsius = Column(Float, nullable=False)
    humidity_percent = Column(Float, nullable=False)
    wind_speed_kmh = Column(Float, nullable=False)
    wind_direction_degrees = Column(Integer, nullable=False)
    pressure_hpa = Column(Float, nullable=False)
    precipitation_mm = Column(Float, default=0.0)
    conditions = Column(String(64), default="unknown")
    raw_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class UserAccount(Base):
    """User account for authentication."""

    __tablename__ = "user_accounts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(256), unique=True, nullable=False, index=True)
    password_hash = Column(String(256), nullable=False)
    name = Column(String(256), nullable=False)
    subscription_tier = Column(String(32), default="free")
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
