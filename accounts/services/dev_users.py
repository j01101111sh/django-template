"""Accounts for development, with well-known passwords."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured


def create_dev_users() -> list[str]:
    """Create the ``admin`` and ``dev`` accounts, and return the usernames created.

    Each password is the username. An existing account is left as it is.

    Raises:
        ImproperlyConfigured: If ``DEBUG`` is off, because the passwords are public.
    """
    if not settings.DEBUG:
        raise ImproperlyConfigured(
            "Development accounts have public passwords, so they are only created "
            "when DEBUG is on.",
        )
    users = get_user_model().objects
    created = []
    if not users.filter(username="admin").exists():
        users.create_superuser("admin", "admin@example.com", "admin")
        created.append("admin")
    if not users.filter(username="dev").exists():
        users.create_user("dev", "dev@example.com", "dev")
        created.append("dev")
    return created
