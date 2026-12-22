"""App configuration for ``core``."""

from typing import override

from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Configuration for ``core``."""

    name = "core"

    @override
    def ready(self) -> None:
        """Import signals when the app is ready."""
        import core.signals  # noqa: F401  # registers the signal receivers
