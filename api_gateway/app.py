"""API Gateway — Public-facing REST API with Flask 1.x."""

import functools
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Union

import jwt
import requests
from flask import Flask, request, jsonify, g, send_from_directory
from flask_cors import CORS

from weatherops_common.models import (
    WeatherReading,
    WeatherForecast,
    AlertRule,
    UserProfile,
    GeoLocation,
    PaginatedResponse,
)
from weatherops_common.config import ServiceConfig

config = ServiceConfig(service_name="api_gateway")
app = Flask(__name__)
CORS(app, resources={"/api/*": {"origins": config.cors_origins}})

FORECAST_URL = "http://localhost:8001"
ALERTING_URL = "http://localhost:8002"
INGESTION_URL = "http://localhost:8003"
AUTH_URL = "http://localhost:8004"

JWT_SECRET = "your-secret-key-change-in-production"
JWT_ALGORITHM = "HS256"


def require_auth(f):
    """Authentication decorator — uses legacy Flask patterns."""

    @functools.wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token:
            return jsonify({"error": "Missing authorization token"}), 401
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            g.user_id = payload["user_id"]
            g.subscription_tier = payload.get("tier", "free")
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
        return f(*args, **kwargs)

    return decorated


def rate_limit_check():
    """Simple rate limiting — placeholder."""
    pass


@app.route("/api/v1/weather/current", methods=["GET"])
@require_auth
def get_current_weather():
    """Get current weather for a location."""
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    if lat is None or lon is None:
        return jsonify({"error": "lat and lon parameters required"}), 400
    try:
        location = GeoLocation(latitude=lat, longitude=lon)
        resp = requests.get(
            f"{INGESTION_URL}/latest",
            params={"lat": lat, "lon": lon},
            timeout=10,
        )
        if resp.status_code == 200:
            reading = WeatherReading.parse_obj(resp.json())
            return jsonify(reading.dict())
        return jsonify({"error": "No data available"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/v1/weather/forecast", methods=["POST"])
@require_auth
def get_forecast():
    """Get weather forecast — proxies to forecast engine."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body required"}), 400
    try:
        resp = requests.post(f"{FORECAST_URL}/forecast", json=data, timeout=30)
        return jsonify(resp.json()), resp.status_code
    except requests.RequestException as e:
        return jsonify({"error": f"Forecast service unavailable: {e}"}), 503


@app.route("/api/v1/weather/forecast/batch", methods=["POST"])
@require_auth
def batch_forecast():
    """Batch forecast — tier-limited."""
    if g.subscription_tier == "free":
        return (
            jsonify({"error": "Batch forecasts require basic tier or above"}),
            403,
        )
    data = request.get_json()
    try:
        resp = requests.post(
            f"{FORECAST_URL}/forecast/batch", json=data, timeout=60
        )
        return jsonify(resp.json()), resp.status_code
    except requests.RequestException as e:
        return jsonify({"error": f"Forecast service unavailable: {e}"}), 503


@app.route("/api/v1/alerts/rules", methods=["GET"])
@require_auth
def list_alert_rules():
    """List user's alert rules."""
    try:
        resp = requests.get(
            f"{ALERTING_URL}/rules",
            params={"user_id": g.user_id},
            timeout=10,
        )
        rules_data = resp.json()
        rules = [AlertRule.parse_obj(r) for r in rules_data]
        paginated = PaginatedResponse(
            items=[r.dict() for r in rules],
            total=len(rules),
            page=int(request.args.get("page", 1)),
            page_size=int(request.args.get("page_size", 20)),
        )
        return jsonify(paginated.dict())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/v1/alerts/rules", methods=["POST"])
@require_auth
def create_alert_rule():
    """Create a new alert rule."""
    data = request.get_json()
    data["user_id"] = g.user_id
    try:
        rule = AlertRule.parse_obj(data)
        resp = requests.post(
            f"{ALERTING_URL}/rules", json=rule.dict(), timeout=10
        )
        return jsonify(resp.json()), resp.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/v1/alerts/rules/<rule_id>", methods=["DELETE"])
@require_auth
def delete_alert_rule(rule_id):
    """Delete an alert rule."""
    try:
        resp = requests.delete(f"{ALERTING_URL}/rules/{rule_id}", timeout=10)
        return jsonify(resp.json()), resp.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/v1/auth/login", methods=["POST"])
def login():
    """User login — returns JWT token."""
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")
    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400
    token = jwt.encode(
        {
            "user_id": f"user_{hash(email) % 10000}",
            "tier": "pro",
            "exp": datetime.utcnow() + timedelta(hours=24),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    # PyJWT 1.x returns bytes, 2.x returns str
    if isinstance(token, bytes):
        token = token.decode("utf-8")
    return jsonify({"token": token, "expires_in": 86400})


@app.route("/api/v1/health")
def health():
    """Gateway health check."""
    services_status = {}
    for name, url in [("forecast", FORECAST_URL), ("alerting", ALERTING_URL)]:
        try:
            resp = requests.get(f"{url}/health", timeout=5)
            services_status[name] = resp.json().get("status", "unknown")
        except Exception:
            services_status[name] = "unavailable"

    return jsonify(
        {
            "status": "healthy",
            "service": "api_gateway",
            "version": "1.0.0",
            "downstream_services": services_status,
        }
    )


FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend")


@app.route("/app")
def serve_frontend():
    """Serve the web dashboard."""
    return send_from_directory(FRONTEND_DIR, "index.html")


if __name__ == "__main__":
    app.run(host=config.api_host, port=config.api_port, debug=config.debug)
