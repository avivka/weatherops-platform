"""DRF serializers for user auth — Django REST Framework 3.10 style."""

from typing import Dict, Optional

from rest_framework import serializers

from user_auth_service.auth_app.models import WeatherUser


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Registration serializer — DRF 3.10 pattern."""

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = WeatherUser
        fields = ["email", "name", "password", "subscription_tier"]

    def create(self, validated_data):
        import uuid
        password = validated_data.pop("password")
        validated_data["user_id"] = f"user_{uuid.uuid4().hex[:8]}"
        user = WeatherUser.objects.create_user(
            password=password, **validated_data
        )
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Profile serializer with tier limits."""

    tier_limits = serializers.SerializerMethodField()

    class Meta:
        model = WeatherUser
        fields = [
            "user_id",
            "email",
            "name",
            "subscription_tier",
            "tier_limits",
            "is_active",
            "created_at",
            "last_login",
        ]
        read_only_fields = ["user_id", "created_at", "last_login"]

    def get_tier_limits(self, obj):
        # type: (WeatherUser) -> Dict
        return obj.tier_limits


class LoginSerializer(serializers.Serializer):
    """Login request serializer."""

    email = serializers.EmailField()
    password = serializers.CharField()
