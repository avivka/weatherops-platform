"""Data Store — Repository pattern for database access (SQLAlchemy 1.3 query style)."""

from datetime import datetime
from typing import List, Optional

from data_store.database import get_session
from data_store.models import WeatherStation, WeatherObservation, UserAccount


# --- Weather Station Repositories ---

def get_station(station_id: str) -> Optional[WeatherStation]:
    """Get a weather station by ID — uses deprecated query() API."""
    session = get_session()
    try:
        return session.query(WeatherStation).filter_by(station_id=station_id).first()
    finally:
        session.close()


def get_all_active_stations() -> List[WeatherStation]:
    """Get all active weather stations — uses deprecated query() API."""
    session = get_session()
    try:
        return session.query(WeatherStation).filter_by(active=True).all()
    finally:
        session.close()


def create_station(station_id: str, name: str, latitude: float, longitude: float,
                   city: str = None, country: str = None) -> WeatherStation:
    """Create a new weather station."""
    session = get_session()
    try:
        station = WeatherStation(
            station_id=station_id,
            name=name,
            latitude=latitude,
            longitude=longitude,
            city=city,
            country=country,
        )
        session.add(station)
        session.commit()
        session.refresh(station)
        return station
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# --- Weather Observation Repositories ---

def store_observation(station_id: str, timestamp: datetime,
                      temperature: float, humidity: float,
                      wind_speed: float, wind_direction: int,
                      pressure: float, precipitation: float = 0.0,
                      conditions: str = "unknown") -> WeatherObservation:
    """Store a weather observation."""
    session = get_session()
    try:
        obs = WeatherObservation(
            station_id=station_id,
            timestamp=timestamp,
            temperature_celsius=temperature,
            humidity_percent=humidity,
            wind_speed_kmh=wind_speed,
            wind_direction_degrees=wind_direction,
            pressure_hpa=pressure,
            precipitation_mm=precipitation,
            conditions=conditions,
        )
        session.add(obs)
        session.commit()
        session.refresh(obs)
        return obs
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_latest_observation(station_id: str) -> Optional[WeatherObservation]:
    """Get the latest observation for a station — uses deprecated query() API."""
    session = get_session()
    try:
        return (
            session.query(WeatherObservation)
            .filter_by(station_id=station_id)
            .order_by(WeatherObservation.timestamp.desc())
            .first()
        )
    finally:
        session.close()


def get_observations_range(station_id: str, start: datetime,
                           end: datetime) -> List[WeatherObservation]:
    """Get observations in a time range — uses deprecated query() API."""
    session = get_session()
    try:
        return (
            session.query(WeatherObservation)
            .filter(
                WeatherObservation.station_id == station_id,
                WeatherObservation.timestamp.between(start, end),
            )
            .order_by(WeatherObservation.timestamp.asc())
            .all()
        )
    finally:
        session.close()


# --- User Account Repositories ---

def get_user_by_email(email: str) -> Optional[UserAccount]:
    """Get user by email — uses deprecated query() API."""
    session = get_session()
    try:
        return session.query(UserAccount).filter_by(email=email).first()
    finally:
        session.close()


def get_user_by_id(user_id: str) -> Optional[UserAccount]:
    """Get user by ID — uses deprecated query() API."""
    session = get_session()
    try:
        return session.query(UserAccount).filter_by(user_id=user_id).first()
    finally:
        session.close()


def create_user(user_id: str, email: str, password_hash: str,
                name: str, tier: str = "free") -> UserAccount:
    """Create a new user account."""
    session = get_session()
    try:
        user = UserAccount(
            user_id=user_id,
            email=email,
            password_hash=password_hash,
            name=name,
            subscription_tier=tier,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
