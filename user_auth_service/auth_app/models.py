"""User models for the auth service — Django 2.2 style."""

from datetime import datetime

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models


class WeatherUserManager(BaseUserManager):
    """Custom user manager — Django 2.2 pattern."""

    def create_user(self, email, name, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("subscription_tier", "enterprise")
        return self.create_user(email, name, password, **extra_fields)


class WeatherUser(AbstractBaseUser):
    """Custom user model for WeatherOps platform."""

    user_id = models.CharField(max_length=64, unique=True, db_index=True)
    email = models.EmailField(unique=True, db_index=True)
    name = models.CharField(max_length=256)
    subscription_tier = models.CharField(
        max_length=32,
        default="free",
        choices=[
            ("free", "Free"),
            ("basic", "Basic"),
            ("pro", "Pro"),
            ("enterprise", "Enterprise"),
        ],
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=datetime.utcnow)
    last_login = models.DateTimeField(null=True, blank=True)

    objects = WeatherUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        app_label = "auth_app"
        db_table = "weather_users"

    def __str__(self):
        return f"{self.name} ({self.email})"

    @property
    def tier_limits(self):
        """Get tier-specific limits — uses typing.Dict (legacy)."""
        limits = {
            "free": {"max_alert_rules": 5, "max_batch_locations": 5, "api_rate_limit": 100},
            "basic": {"max_alert_rules": 25, "max_batch_locations": 20, "api_rate_limit": 500},
            "pro": {"max_alert_rules": 100, "max_batch_locations": 50, "api_rate_limit": 2000},
            "enterprise": {"max_alert_rules": 1000, "max_batch_locations": 200, "api_rate_limit": 10000},
        }
        return limits.get(self.subscription_tier, limits["free"])
