"""Auth views — Django 2.2 + DRF 3.10 function-based views."""

import jwt
from datetime import datetime, timedelta
from typing import Optional

from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from user_auth_service.auth_app.models import WeatherUser
from user_auth_service.auth_app.serializers import (
    UserRegistrationSerializer,
    UserProfileSerializer,
    LoginSerializer,
)

JWT_SECRET = getattr(settings, "SECRET_KEY", "dev-secret-key")
JWT_ALGORITHM = "HS256"


@api_view(["POST"])
@permission_classes([AllowAny])
def register_user(request):
    """Register a new user."""
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        profile = UserProfileSerializer(user)
        return Response(
            {"user": profile.data, "message": "Registration successful"},
            status=status.HTTP_201_CREATED,
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([AllowAny])
def login_user(request):
    """Authenticate user and return JWT token."""
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    email = serializer.validated_data["email"]
    password = serializer.validated_data["password"]

    try:
        user = WeatherUser.objects.get(email=email)
    except WeatherUser.DoesNotExist:
        return Response(
            {"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED
        )

    if not user.check_password(password):
        return Response(
            {"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED
        )

    # Update last login — uses datetime.utcnow() (deprecated in 3.12+)
    user.last_login = datetime.utcnow()
    user.save(update_fields=["last_login"])

    token = jwt.encode(
        {
            "user_id": user.user_id,
            "tier": user.subscription_tier,
            "exp": datetime.utcnow() + timedelta(hours=24),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )

    return Response(
        {
            "token": token,
            "expires_in": 86400,
            "user": UserProfileSerializer(user).data,
        }
    )


@api_view(["GET"])
def get_profile(request):
    """Get current user profile from JWT token."""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        return Response(
            {"error": "Missing authorization token"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = WeatherUser.objects.get(user_id=payload["user_id"])
        return Response(UserProfileSerializer(user).data)
    except (jwt.InvalidTokenError, WeatherUser.DoesNotExist):
        return Response(
            {"error": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED
        )


@api_view(["PUT"])
def update_profile(request):
    """Update user profile."""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        return Response(
            {"error": "Missing authorization token"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = WeatherUser.objects.get(user_id=payload["user_id"])
    except (jwt.InvalidTokenError, WeatherUser.DoesNotExist):
        return Response(
            {"error": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED
        )

    serializer = UserProfileSerializer(user, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Health check endpoint."""
    return Response(
        {"status": "healthy", "service": "user_auth_service", "version": "1.0.0"}
    )
