"""URL configuration for user_auth_service — Django 2.2 style."""

from django.urls import path

from user_auth_service.auth_app import views

urlpatterns = [
    path("api/auth/register", views.register_user, name="register"),
    path("api/auth/login", views.login_user, name="login"),
    path("api/auth/profile", views.get_profile, name="profile"),
    path("api/auth/profile/update", views.update_profile, name="update-profile"),
    path("health", views.health_check, name="health"),
]
