"""Tests for Alerting Service — tests the threshold logic without requiring a database."""

import json
from datetime import datetime

import pytest

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'shared_lib'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'alerting_service'))

from alerting_service.app import _check_threshold, _get_metric_value
from weatherops_common.models import WeatherReading, AlertRule, GeoLocation


class TestThresholdChecks:
    def test_gt_true(self):
        assert _check_threshold(36.0, "gt", 35.0) is True

    def test_gt_false(self):
        assert _check_threshold(34.0, "gt", 35.0) is False

    def test_lt_true(self):
        assert _check_threshold(10.0, "lt", 15.0) is True

    def test_lt_false(self):
        assert _check_threshold(20.0, "lt", 15.0) is False

    def test_gte_equal(self):
        assert _check_threshold(35.0, "gte", 35.0) is True

    def test_gte_above(self):
        assert _check_threshold(36.0, "gte", 35.0) is True

    def test_lte_equal(self):
        assert _check_threshold(35.0, "lte", 35.0) is True

    def test_lte_below(self):
        assert _check_threshold(34.0, "lte", 35.0) is True

    def test_eq_match(self):
        assert _check_threshold(35.0, "eq", 35.0) is True

    def test_eq_close(self):
        assert _check_threshold(35.005, "eq", 35.0) is True

    def test_eq_not_match(self):
        assert _check_threshold(36.0, "eq", 35.0) is False

    def test_unknown_operator(self):
        assert _check_threshold(36.0, "unknown", 35.0) is False


class TestMetricExtraction:
    @pytest.fixture
    def reading(self):
        return WeatherReading(
            station_id="s1",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            temperature_celsius=22.5,
            humidity_percent=65.0,
            wind_speed_kmh=12.0,
            wind_direction_degrees=180,
            pressure_hpa=1013.25,
            precipitation_mm=2.5,
        )

    def test_temperature(self, reading):
        assert _get_metric_value(reading, "temperature") == 22.5

    def test_humidity(self, reading):
        assert _get_metric_value(reading, "humidity") == 65.0

    def test_wind_speed(self, reading):
        assert _get_metric_value(reading, "wind_speed") == 12.0

    def test_precipitation(self, reading):
        assert _get_metric_value(reading, "precipitation") == 2.5

    def test_pressure(self, reading):
        assert _get_metric_value(reading, "pressure") == 1013.25

    def test_unknown_metric(self, reading):
        assert _get_metric_value(reading, "unknown") is None


class TestFlaskRoutes:
    """Test Flask routes using the test client (no DB required for health)."""

    @pytest.fixture
    def client(self):
        from alerting_service.app import app
        app.config["TESTING"] = True
        with app.test_client() as c:
            yield c

    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = json.loads(resp.data)
        assert data["status"] == "healthy"
        assert data["service"] == "alerting_service"

    def test_list_rules_missing_user_id(self, client):
        resp = client.get("/rules")
        assert resp.status_code == 400
