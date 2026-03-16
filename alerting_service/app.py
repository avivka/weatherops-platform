"""Alerting Service — Threshold-based weather alerts with SQLAlchemy 1.3 patterns."""

import smtplib
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Union
from email.mime.text import MIMEText

import cgi
import imghdr

from flask import Flask, request, jsonify
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, backref
from sqlalchemy.dialects.postgresql import JSON

from weatherops_common.models import AlertRule, AlertEvent, WeatherReading, GeoLocation
from weatherops_common.config import ServiceConfig

config = ServiceConfig(service_name="alerting_service")
Base = declarative_base()

# Lazy engine initialization — connect only when needed (not at import time)
_engine = None
_Session = None


def _get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(config.database.connection_url, pool_size=config.database.pool_size)
    return _engine


def Session():
    global _Session
    if _Session is None:
        _Session = sessionmaker(bind=_get_engine())
    return _Session()


class AlertRuleDB(Base):
    """Alert rule database model — uses Column() style (legacy)."""

    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id = Column(String(64), unique=True, nullable=False, index=True)
    user_id = Column(String(64), nullable=False, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    city = Column(String(128), nullable=True)
    metric = Column(String(32), nullable=False)
    operator = Column(String(8), nullable=False)
    threshold_value = Column(Float, nullable=False)
    notification_channels = Column(JSON, default=list)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    events = relationship(
        "AlertEventDB", backref=backref("rule", lazy="joined"), lazy="dynamic"
    )

    def to_pydantic(self):
        """Convert to Pydantic model — uses deprecated .dict() pattern."""
        return AlertRule(
            rule_id=self.rule_id,
            user_id=self.user_id,
            location=GeoLocation(
                latitude=self.latitude,
                longitude=self.longitude,
                city=self.city,
            ),
            metric=self.metric,
            operator=self.operator,
            threshold_value=self.threshold_value,
            notification_channels=self.notification_channels,
            active=self.active,
            created_at=self.created_at,
        )


class AlertEventDB(Base):
    """Alert event database model."""

    __tablename__ = "alert_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(64), unique=True, nullable=False, index=True)
    rule_id = Column(String(64), ForeignKey("alert_rules.rule_id"), nullable=False)
    triggered_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    actual_value = Column(Float, nullable=False)
    reading_data = Column(JSON, nullable=False)
    notifications_sent = Column(JSON, default=list)


def get_active_rules_for_location(
    lat: float, lon: float, radius_km: float = 50
) -> List[AlertRuleDB]:
    """Get all active rules near a location — uses deprecated query() API."""
    session = Session()
    try:
        rules = (
            session.query(AlertRuleDB)
            .filter(
                AlertRuleDB.active == True,
                AlertRuleDB.latitude.between(lat - 0.5, lat + 0.5),
                AlertRuleDB.longitude.between(lon - 0.5, lon + 0.5),
            )
            .all()
        )
        return rules
    finally:
        session.close()


def get_rules_by_user(user_id: str) -> List[AlertRuleDB]:
    """Get all rules for a user — uses deprecated query() API."""
    session = Session()
    try:
        rules = (
            session.query(AlertRuleDB)
            .filter_by(user_id=user_id)
            .order_by(AlertRuleDB.created_at.desc())
            .all()
        )
        return rules
    finally:
        session.close()


def create_alert_rule(rule: AlertRule) -> AlertRuleDB:
    """Create a new alert rule — uses legacy session pattern."""
    session = Session()
    try:
        db_rule = AlertRuleDB(
            rule_id=rule.rule_id,
            user_id=rule.user_id,
            latitude=rule.location.latitude,
            longitude=rule.location.longitude,
            city=rule.location.city,
            metric=rule.metric,
            operator=rule.operator,
            threshold_value=rule.threshold_value,
            notification_channels=rule.notification_channels,
            active=rule.active,
        )
        session.add(db_rule)
        session.commit()
        session.refresh(db_rule)
        return db_rule
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def count_user_rules(user_id: str) -> int:
    """Count rules for a user — uses deprecated query().count()."""
    session = Session()
    try:
        return session.query(AlertRuleDB).filter_by(user_id=user_id).count()
    finally:
        session.close()


def evaluate_reading(reading: WeatherReading) -> List[AlertEvent]:
    """Evaluate a weather reading against all matching rules."""
    if reading.location is None:
        return []

    rules = get_active_rules_for_location(
        reading.location.latitude, reading.location.longitude
    )
    triggered_events = []

    for rule_db in rules:
        rule = rule_db.to_pydantic()
        actual_value = _get_metric_value(reading, rule.metric)
        if actual_value is None:
            continue

        if _check_threshold(actual_value, rule.operator, rule.threshold_value):
            event = AlertEvent(
                event_id=str(uuid.uuid4()),
                rule=rule,
                triggered_at=datetime.utcnow(),
                actual_value=actual_value,
                reading=reading,
            )
            triggered_events.append(event)
            _persist_event(event)
            _send_notifications(event)

    return triggered_events


def _get_metric_value(reading: WeatherReading, metric: str) -> Optional[float]:
    """Extract metric value from a weather reading."""
    mapping = {
        "temperature": reading.temperature_celsius,
        "humidity": reading.humidity_percent,
        "wind_speed": reading.wind_speed_kmh,
        "precipitation": reading.precipitation_mm,
        "pressure": reading.pressure_hpa,
    }
    return mapping.get(metric)


def _check_threshold(actual, operator, threshold):
    """Check if a value exceeds the threshold."""
    ops = {
        "gt": lambda a, t: a > t,
        "lt": lambda a, t: a < t,
        "gte": lambda a, t: a >= t,
        "lte": lambda a, t: a <= t,
        "eq": lambda a, t: abs(a - t) < 0.01,
    }
    return ops.get(operator, lambda a, t: False)(actual, threshold)


def _persist_event(event: AlertEvent):
    """Save alert event to database."""
    session = Session()
    try:
        db_event = AlertEventDB(
            event_id=event.event_id,
            rule_id=event.rule.rule_id,
            triggered_at=event.triggered_at,
            actual_value=event.actual_value,
            reading_data=event.reading.dict(),
            notifications_sent=[],
        )
        session.add(db_event)
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _send_notifications(event: AlertEvent):
    """Send notifications for a triggered alert — uses legacy cgi module."""
    for channel in event.rule.notification_channels:
        if channel == "email":
            subject = cgi.escape(
                f"Weather Alert: {event.rule.metric} {event.rule.operator} {event.rule.threshold_value}"
            )
            _send_email_notification(event, subject)


def _send_email_notification(event: AlertEvent, subject: str):
    """Send email notification — placeholder."""
    pass


def _send_webhook_notification(event: AlertEvent):
    """Send webhook notification — placeholder."""
    pass


def _check_image_attachment(filepath: str) -> Optional[str]:
    """Check image type for alert attachments — uses imghdr (REMOVED in 3.13)."""
    return imghdr.what(filepath)


# --- Flask routes ---

app = Flask(__name__)


@app.route("/rules", methods=["GET"])
def list_rules():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id required"}), 400
    rules = get_rules_by_user(user_id)
    return jsonify([r.to_pydantic().dict() for r in rules])


@app.route("/rules", methods=["POST"])
def create_rule():
    data = request.get_json()
    rule = AlertRule.parse_obj(data)
    db_rule = create_alert_rule(rule)
    return jsonify(db_rule.to_pydantic().dict()), 201


@app.route("/rules/<rule_id>", methods=["DELETE"])
def delete_rule(rule_id):
    session = Session()
    try:
        rule = session.query(AlertRuleDB).filter_by(rule_id=rule_id).first()
        if not rule:
            return jsonify({"error": "Rule not found"}), 404
        session.delete(rule)
        session.commit()
        return jsonify({"deleted": rule_id}), 200
    finally:
        session.close()


@app.route("/evaluate", methods=["POST"])
def evaluate_endpoint():
    data = request.get_json()
    reading = WeatherReading.parse_obj(data)
    events = evaluate_reading(reading)
    return jsonify(
        {"triggered_alerts": len(events), "events": [e.dict() for e in events]}
    )


@app.route("/health")
def health():
    return jsonify(
        {"status": "healthy", "service": "alerting_service", "version": "1.0.0"}
    )


if __name__ == "__main__":
    Base.metadata.create_all(_get_engine())
    app.run(host=config.api_host, port=config.api_port, debug=config.debug)
