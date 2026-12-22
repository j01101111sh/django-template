"""App configuration for ``accounts``."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Configuration for the accounts app."""

    name = "accounts"

    def ready(self) -> None:
        """Import signals when the app is ready."""
        import accounts.signals  # noqa: F401  # registers the signal receivers
