"""Tests for Forecast Engine endpoints."""

import json
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'shared_lib'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'forecast_engine'))

from forecast_engine.app import app, load_historical_data, compute_features, predict_temperature


@pytest.fixture
def client():
    return TestClient(app)


class TestForecastEndpoint:
    def test_single_forecast(self, client):
        resp = client.post(
            "/forecast",
            json={
                "location": {"latitude": 32.08, "longitude": 34.78, "city": "Tel Aviv"},
                "hours_ahead": 24,
                "include_hourly": False,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "forecast" in data
        assert data["forecast"]["model_version"] == "linear_v1.0"
        assert data["forecast"]["confidence_score"] > 0

    def test_forecast_with_hourly(self, client):
        resp = client.post(
            "/forecast",
            json={
                "location": {"latitude": 32.08, "longitude": 34.78},
                "hours_ahead": 12,
                "include_hourly": True,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["hourly_breakdown"] is not None
        assert len(data["hourly_breakdown"]) == 12

    def test_forecast_invalid_hours(self, client):
        resp = client.post(
            "/forecast",
            json={
                "location": {"latitude": 32, "longitude": 34},
                "hours_ahead": 0,
            },
        )
        assert resp.status_code == 422  # Validation error

    def test_forecast_max_hours(self, client):
        resp = client.post(
            "/forecast",
            json={
                "location": {"latitude": 32, "longitude": 34},
                "hours_ahead": 169,  # > 168 max
            },
        )
        assert resp.status_code == 422


class TestBatchForecast:
    def test_batch_forecast(self, client):
        resp = client.post(
            "/forecast/batch",
            json={
                "locations": [
                    {"latitude": 32.08, "longitude": 34.78},
                    {"latitude": 31.76, "longitude": 35.21},
                ],
                "hours_ahead": 24,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 2
        assert len(data["forecasts"]) == 2

    def test_batch_duplicate_locations(self, client):
        resp = client.post(
            "/forecast/batch",
            json={
                "locations": [
                    {"latitude": 32.08, "longitude": 34.78},
                    {"latitude": 32.08, "longitude": 34.78},
                ],
                "hours_ahead": 24,
            },
        )
        assert resp.status_code == 422  # Duplicate validation error


class TestModelStats:
    def test_get_model_stats(self, client):
        resp = client.get("/model/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert data["model_name"] == "linear_v1.0"
        assert data["r_squared"] == 0.87
        assert data["training_samples"] == 87600


class TestHealth:
    def test_health_check(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["service"] == "forecast_engine"


class TestMLFunctions:
    def test_load_historical_data(self):
        df, daily_stats = load_historical_data("test_station", days=7)
        assert len(df) == 7 * 24
        assert "temperature" in df.columns
        assert "humidity" in df.columns

    def test_compute_features(self):
        df, _ = load_historical_data("test_station", days=7)
        features = compute_features(df)
        assert features.shape[0] == len(df)
        assert features.shape[1] == 9  # 9 features

    def test_predict_temperature(self):
        df, _ = load_historical_data("test_station", days=7)
        features = compute_features(df)
        predictions, confidence = predict_temperature(features, 24)
        assert len(predictions) == 24
        assert len(confidence) == 24
        assert all(0 < c <= 1.0 for c in confidence)
