"""Tests for API Gateway endpoints."""

import json
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

import jwt
import pytest

# Set up the import path
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'shared_lib'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'api_gateway'))

from api_gateway.app import app, JWT_SECRET, JWT_ALGORITHM


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def auth_token():
    """Generate a valid JWT token for testing."""
    token = jwt.encode(
        {
            "user_id": "test_user_123",
            "tier": "pro",
            "exp": datetime.utcnow() + timedelta(hours=1),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    # PyJWT 1.x returns bytes, 2.x returns str
    return token.decode("utf-8") if isinstance(token, bytes) else token


@pytest.fixture
def free_token():
    """Generate a free-tier JWT token."""
    token = jwt.encode(
        {
            "user_id": "free_user",
            "tier": "free",
            "exp": datetime.utcnow() + timedelta(hours=1),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return token.decode("utf-8") if isinstance(token, bytes) else token


class TestHealthEndpoint:
    def test_health_check(self, client):
        with patch("api_gateway.app.requests.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = {"status": "healthy"}
            mock_get.return_value = mock_resp
            resp = client.get("/api/v1/health")
            assert resp.status_code == 200
            data = json.loads(resp.data)
            assert data["service"] == "api_gateway"


class TestAuthEndpoints:
    def test_login_success(self, client):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "password123"},
        )
        assert resp.status_code == 200
        data = json.loads(resp.data)
        assert "token" in data
        assert data["expires_in"] == 86400

    def test_login_missing_fields(self, client):
        resp = client.post("/api/v1/auth/login", json={"email": "test@example.com"})
        assert resp.status_code == 400

    def test_protected_endpoint_no_token(self, client):
        resp = client.get("/api/v1/weather/current?lat=32&lon=34")
        assert resp.status_code == 401

    def test_protected_endpoint_invalid_token(self, client):
        resp = client.get(
            "/api/v1/weather/current?lat=32&lon=34",
            headers={"Authorization": "Bearer invalid_token"},
        )
        assert resp.status_code == 401


class TestWeatherEndpoints:
    def test_current_weather_missing_params(self, client, auth_token):
        resp = client.get(
            "/api/v1/weather/current",
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert resp.status_code == 400

    @patch("api_gateway.app.requests.get")
    def test_current_weather_success(self, mock_get, client, auth_token):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "station_id": "s1",
            "timestamp": "2024-01-15T12:00:00",
            "temperature_celsius": 22.5,
            "humidity_percent": 65.0,
            "wind_speed_kmh": 12.0,
            "wind_direction_degrees": 180,
            "pressure_hpa": 1013.25,
        }
        mock_get.return_value = mock_resp
        resp = client.get(
            "/api/v1/weather/current?lat=32.08&lon=34.78",
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert resp.status_code == 200

    @patch("api_gateway.app.requests.post")
    def test_forecast(self, mock_post, client, auth_token):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"forecast": {"predicted_temp": 25}}
        mock_post.return_value = mock_resp
        resp = client.post(
            "/api/v1/weather/forecast",
            json={"location": {"latitude": 32, "longitude": 34}, "hours_ahead": 24},
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert resp.status_code == 200


class TestBatchForecast:
    @patch("api_gateway.app.requests.post")
    def test_batch_forecast_pro_tier(self, mock_post, client, auth_token):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"forecasts": [], "count": 0}
        mock_post.return_value = mock_resp
        resp = client.post(
            "/api/v1/weather/forecast/batch",
            json={"locations": [{"latitude": 32, "longitude": 34}]},
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert resp.status_code == 200

    def test_batch_forecast_free_tier_blocked(self, client, free_token):
        resp = client.post(
            "/api/v1/weather/forecast/batch",
            json={"locations": [{"latitude": 32, "longitude": 34}]},
            headers={"Authorization": f"Bearer {free_token}"},
        )
        assert resp.status_code == 403


class TestAlertEndpoints:
    @patch("api_gateway.app.requests.get")
    def test_list_rules(self, mock_get, client, auth_token):
        mock_resp = MagicMock()
        mock_resp.json.return_value = []
        mock_get.return_value = mock_resp
        resp = client.get(
            "/api/v1/alerts/rules",
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert resp.status_code == 200

    @patch("api_gateway.app.requests.post")
    def test_create_rule(self, mock_post, client, auth_token):
        mock_resp = MagicMock()
        mock_resp.status_code = 201
        mock_resp.json.return_value = {"rule_id": "r1"}
        mock_post.return_value = mock_resp
        resp = client.post(
            "/api/v1/alerts/rules",
            json={
                "location": {"latitude": 32, "longitude": 34},
                "metric": "temperature",
                "operator": "gt",
                "threshold_value": 35,
            },
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert resp.status_code == 201

    @patch("api_gateway.app.requests.delete")
    def test_delete_rule(self, mock_delete, client, auth_token):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"deleted": "rule_123"}
        mock_delete.return_value = mock_resp
        resp = client.delete(
            "/api/v1/alerts/rules/rule_123",
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert resp.status_code == 200
