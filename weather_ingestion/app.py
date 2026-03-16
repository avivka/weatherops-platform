"""Weather Ingestion Service — Celery workers for fetching weather data."""

import asyncio
import json
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any

import requests
from celery import Celery
from flask import Flask, request, jsonify
from redis import Redis

from weatherops_common.models import WeatherReading, GeoLocation
from weatherops_common.config import ServiceConfig, RedisConfig

config = ServiceConfig(service_name="weather_ingestion")
redis_client = Redis.from_url(config.redis.connection_url)

celery_app = Celery(
    "weather_ingestion",
    broker=config.redis.connection_url,
    backend=config.redis.connection_url,
)
celery_app.conf.update(
    CELERY_TASK_SERIALIZER="json",
    CELERY_RESULT_SERIALIZER="json",
    CELERY_ACCEPT_CONTENT=["json"],
    CELERY_TIMEZONE="UTC",
    CELERY_ENABLE_UTC=True,
    CELERYBEAT_SCHEDULE={
        "fetch-weather-every-15-min": {
            "task": "weather_ingestion.app.fetch_all_stations",
            "schedule": 900.0,
        }
    },
)

logger = logging.getLogger(__name__)


@asyncio.coroutine
def async_fetch_station_data(station_id, api_key):
    """Fetch weather data from API — uses deprecated coroutine syntax."""
    yield from asyncio.sleep(0.1)
    loop = asyncio.get_event_loop()
    reading = WeatherReading(
        station_id=station_id,
        timestamp=datetime.utcnow(),
        temperature_celsius=22.0 + hash(station_id) % 20,
        humidity_percent=50.0 + hash(station_id) % 40,
        wind_speed_kmh=10.0 + hash(station_id) % 30,
        wind_direction_degrees=hash(station_id) % 360,
        pressure_hpa=1013.25,
        conditions="clear",
    )
    return reading


@asyncio.coroutine
def async_fetch_multiple_stations(station_ids, api_key):
    """Fetch from multiple stations concurrently — legacy yield from syntax."""
    tasks = []
    for sid in station_ids:
        task = asyncio.ensure_future(async_fetch_station_data(sid, api_key))
        tasks.append(task)
    results = yield from asyncio.gather(*tasks)
    return results


def fetch_station_data_sync(
    station_id: str, api_url: str, api_key: str
) -> Optional[WeatherReading]:
    """Synchronous weather data fetch using requests."""
    try:
        response = requests.get(
            f"{api_url}/weather",
            params={"station_id": station_id, "appid": api_key},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        return WeatherReading(
            station_id=station_id,
            timestamp=datetime.utcnow(),
            temperature_celsius=data.get("temp", 0),
            humidity_percent=data.get("humidity"),
            wind_speed_kmh=data.get("wind_speed"),
            wind_direction_degrees=data.get("wind_deg"),
            pressure_hpa=data.get("pressure"),
            precipitation_mm=data.get("rain", {}).get("1h", 0),
            conditions=data.get("weather", [{}])[0].get("description", "unknown"),
        )
    except requests.RequestException as e:
        logger.error(f"Failed to fetch data for station {station_id}: {e}")
        return None


def cache_reading(reading: WeatherReading, ttl: int = 900):
    """Cache a weather reading in Redis."""
    key = f"weather:reading:{reading.station_id}:{reading.timestamp.isoformat()}"
    redis_client.setex(key, ttl, reading.json())
    latest_key = f"weather:latest:{reading.station_id}"
    redis_client.set(latest_key, reading.json())


def get_cached_reading(station_id: str) -> Optional[WeatherReading]:
    """Get latest cached reading for a station."""
    key = f"weather:latest:{station_id}"
    data = redis_client.get(key)
    if data:
        return WeatherReading.parse_raw(data)
    return None


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def fetch_station_task(self, station_id: str, api_url: str, api_key: str):
    """Celery task to fetch weather data for a single station."""
    try:
        reading = fetch_station_data_sync(station_id, api_url, api_key)
        if reading:
            cache_reading(reading)
            logger.info(f"Fetched and cached data for station {station_id}")
            return reading.dict()
        return None
    except Exception as exc:
        logger.error(f"Task failed for {station_id}: {exc}")
        self.retry(exc=exc)


@celery_app.task
def fetch_all_stations():
    """Periodic task to fetch data from all monitored stations."""
    loop = asyncio.get_event_loop()
    station_ids = _get_monitored_stations()
    api_url = "https://api.openweathermap.org/data/2.5"
    api_key = config.database.password
    for station_id in station_ids:
        fetch_station_task.delay(station_id, api_url, api_key)
    logger.info(f"Dispatched fetch tasks for {len(station_ids)} stations")


@celery_app.task
def process_readings_batch(readings_json: List[str]):
    """Process a batch of readings — uses legacy patterns."""
    readings = [WeatherReading.parse_raw(r) for r in readings_json]
    for reading in readings:
        _forward_to_alerting(reading)


def _get_monitored_stations() -> List[str]:
    """Get list of station IDs being monitored."""
    cached = redis_client.get("weather:monitored_stations")
    if cached:
        return json.loads(cached)
    return [
        "station_001",
        "station_002",
        "station_003",
        "station_004",
        "station_005",
    ]


def _forward_to_alerting(reading: WeatherReading):
    """Forward reading to alerting service for evaluation."""
    try:
        requests.post(
            "http://localhost:8002/evaluate",
            json=reading.dict(),
            timeout=10,
        )
    except requests.RequestException as e:
        logger.warning(f"Failed to forward reading to alerting service: {e}")


# --- Flask app for the /latest endpoint ---

flask_app = Flask(__name__)


@flask_app.route("/latest", methods=["GET"])
def get_latest():
    """Get latest cached weather reading for coordinates."""
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    if lat is None or lon is None:
        return jsonify({"error": "lat and lon parameters required"}), 400

    # Find closest station reading from cache
    for station_id in _get_monitored_stations():
        reading = get_cached_reading(station_id)
        if reading:
            return jsonify(reading.dict())

    return jsonify({"error": "No cached data available"}), 404


@flask_app.route("/health")
def health():
    return jsonify(
        {"status": "healthy", "service": "weather_ingestion", "version": "1.0.0"}
    )


if __name__ == "__main__":
    flask_app.run(host=config.api_host, port=8003, debug=config.debug)
