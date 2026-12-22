"""App configuration for ``accounts``."""

from typing import override

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Configuration for the accounts app."""

    name = "accounts"

    @override
    def ready(self) -> None:
        """Import signals when the app is ready."""
        import accounts.checks  # registers the system checks
        import accounts.signals  # noqa: F401  # registers the signal receivers
