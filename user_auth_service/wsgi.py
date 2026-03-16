"""WSGI config for user_auth_service."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "user_auth_service.settings")
application = get_wsgi_application()
