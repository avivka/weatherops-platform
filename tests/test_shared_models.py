"""Tests for shared_lib Pydantic models — validates API contracts."""

import json
from datetime import datetime

import pytest

from weatherops_common.models import (
    GeoLocation,
    WeatherReading,
    WeatherForecast,
    AlertRule,
    AlertEvent,
    UserProfile,
    PaginatedResponse,
)


class TestGeoLocation:
    def test_valid_location(self):
        loc = GeoLocation(latitude=32.08, longitude=34.78, city="Tel Aviv")
        assert loc.latitude == 32.08
        assert loc.longitude == 34.78
        assert loc.city == "Tel Aviv"

    def test_invalid_latitude(self):
        with pytest.raises(Exception):
            GeoLocation(latitude=91, longitude=34.78)

    def test_invalid_longitude(self):
        with pytest.raises(Exception):
            GeoLocation(latitude=32.08, longitude=181)

    def test_serialization(self):
        loc = GeoLocation(latitude=32.08, longitude=34.78, city="Tel Aviv", country="IL")
        data = loc.dict()
        assert data["latitude"] == 32.08
        assert data["city"] == "Tel Aviv"


class TestWeatherReading:
    def test_create_reading(self):
        reading = WeatherReading(
            station_id="station_001",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            temperature_celsius=22.5,
            humidity_percent=65.0,
            wind_speed_kmh=12.0,
            wind_direction_degrees=180,
            pressure_hpa=1013.25,
            conditions="partly_cloudy",
        )
        assert reading.station_id == "station_001"
        assert reading.temperature_celsius == 22.5
        assert reading.conditions == "partly_cloudy"

    def test_json_serialization(self):
        reading = WeatherReading(
            station_id="station_001",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            temperature_celsius=22.5,
            humidity_percent=65.0,
            wind_speed_kmh=12.0,
            wind_direction_degrees=180,
            pressure_hpa=1013.25,
        )
        json_str = reading.json()
        data = json.loads(json_str)
        assert data["station_id"] == "station_001"
        assert data["temperature_celsius"] == 22.5

    def test_parse_obj(self):
        data = {
            "station_id": "station_002",
            "timestamp": "2024-01-15T12:00:00",
            "temperature_celsius": 18.0,
            "humidity_percent": 70.0,
            "wind_speed_kmh": 8.0,
            "wind_direction_degrees": 90,
            "pressure_hpa": 1015.0,
        }
        reading = WeatherReading.parse_obj(data)
        assert reading.station_id == "station_002"
        assert reading.temperature_celsius == 18.0

    def test_wind_direction_bounds(self):
        with pytest.raises(Exception):
            WeatherReading(
                station_id="s1",
                timestamp=datetime.now(),
                temperature_celsius=20,
                humidity_percent=50,
                wind_speed_kmh=10,
                wind_direction_degrees=400,
                pressure_hpa=1013,
            )


class TestWeatherForecast:
    def test_create_forecast(self):
        forecast = WeatherForecast(
            location=GeoLocation(latitude=32.08, longitude=34.78),
            forecast_time=datetime(2024, 1, 16, 12, 0, 0),
            predicted_temp_celsius=24.0,
            predicted_humidity=60.0,
            predicted_conditions="sunny",
            confidence_score=0.85,
            model_version="linear_v1.0",
            generated_at=datetime(2024, 1, 15, 12, 0, 0),
        )
        assert forecast.predicted_temp_celsius == 24.0
        assert forecast.confidence_score == 0.85

    def test_confidence_bounds(self):
        with pytest.raises(Exception):
            WeatherForecast(
                location=GeoLocation(latitude=0, longitude=0),
                forecast_time=datetime.now(),
                predicted_temp_celsius=20,
                predicted_humidity=50,
                predicted_conditions="clear",
                confidence_score=1.5,  # > 1.0 should fail
                model_version="v1",
                generated_at=datetime.now(),
            )


class TestAlertRule:
    def test_create_rule(self):
        rule = AlertRule(
            user_id="user_1234",
            location=GeoLocation(latitude=32.08, longitude=34.78),
            metric="temperature",
            operator="gt",
            threshold_value=35.0,
            notification_channels=["email", "webhook"],
        )
        assert rule.user_id == "user_1234"
        assert rule.metric == "temperature"
        assert rule.operator == "gt"
        assert len(rule.notification_channels) == 2

    def test_invalid_metric(self):
        with pytest.raises(Exception):
            AlertRule(
                user_id="user_1",
                location=GeoLocation(latitude=0, longitude=0),
                metric="invalid_metric",
                operator="gt",
                threshold_value=10,
            )

    def test_invalid_operator(self):
        with pytest.raises(Exception):
            AlertRule(
                user_id="user_1",
                location=GeoLocation(latitude=0, longitude=0),
                metric="temperature",
                operator="invalid_op",
                threshold_value=10,
            )

    def test_invalid_channel(self):
        with pytest.raises(Exception):
            AlertRule(
                user_id="user_1",
                location=GeoLocation(latitude=0, longitude=0),
                metric="temperature",
                operator="gt",
                threshold_value=10,
                notification_channels=["telegram"],
            )

    def test_serialization_contract(self):
        """Serialized JSON must contain all expected fields."""
        rule = AlertRule(
            rule_id="test-rule-id",
            user_id="user_1",
            location=GeoLocation(latitude=32.08, longitude=34.78, city="Tel Aviv"),
            metric="temperature",
            operator="gte",
            threshold_value=30.0,
            notification_channels=["email"],
        )
        data = rule.dict()
        assert "rule_id" in data
        assert "user_id" in data
        assert "location" in data
        assert "metric" in data
        assert "operator" in data
        assert "threshold_value" in data
        assert "notification_channels" in data
        assert "active" in data
        assert data["location"]["city"] == "Tel Aviv"


class TestUserProfile:
    def test_free_tier_limits(self):
        user = UserProfile(
            user_id="u1", email="test@test.com", name="Test User", subscription_tier="free"
        )
        assert user.max_alert_rules == 5

    def test_pro_tier_limits(self):
        user = UserProfile(
            user_id="u1", email="test@test.com", name="Test User", subscription_tier="pro"
        )
        assert user.max_alert_rules == 100


class TestPaginatedResponse:
    def test_paginated_response(self):
        resp = PaginatedResponse(
            items=[{"id": 1}, {"id": 2}],
            total=50,
            page=1,
            page_size=20,
        )
        assert resp.total == 50
        assert resp.total_pages == 3

    def test_single_page(self):
        resp = PaginatedResponse(items=[{"id": 1}], total=1, page=1, page_size=20)
        assert resp.total_pages == 1
