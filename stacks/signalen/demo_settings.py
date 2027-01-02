"""Local Django-admin settings only; no OIDC provider is part of this demo."""
from django.conf import settings
from signals.settings import *  # noqa: F403 - keep the pinned image's normal settings

# Local authentication still checks the generated password and Django permissions.
AUTHENTICATION_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]


def local_login_context(request):
    return {"ADMIN_ENABLE_LOCAL_LOGIN": settings.ADMIN_ENABLE_LOCAL_LOGIN}


# 2.51.1 reads the local-login flag but its template context does not expose it.
TEMPLATES[0]["OPTIONS"]["context_processors"].append("demo_settings.local_login_context")  # noqa: F405
