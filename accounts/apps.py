"""App configuration for ``accounts``."""

from typing import override

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Configuration for the accounts app."""

    name = "accounts"

    @override
    def ready(self) -> None:
        """Register the checks, the signal receivers and the operations panel."""
        import accounts.checks  # registers the system checks
        import accounts.signals  # noqa: F401  # registers the signal receivers
        from accounts.services.sign_in_panel import SIGN_IN_PANEL
        from core.services.ops_dashboard import register_panel

        register_panel(SIGN_IN_PANEL)
