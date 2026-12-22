"""App configuration for ``users``."""

from typing import override

from django.apps import AppConfig


class UsersConfig(AppConfig):
    """Configuration for the users app."""

    name = "users"

    @override
    def ready(self) -> None:
        """Import signals when the app is ready."""
        import users.signals  # noqa: F401  # registers the signal receivers
