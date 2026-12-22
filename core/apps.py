"""App configuration for ``core``."""

from typing import override

from django.apps import AppConfig
from django.conf import settings
from django.db.models.signals import post_migrate


class CoreConfig(AppConfig):
    """Configuration for ``core``."""

    name = "core"

    @override
    def ready(self) -> None:
        """Connect the signal receivers, add panels and start error reporting."""
        from config.error_reporting import start_error_reporting
        from core.services.ops_dashboard import register_panel
        from core.services.readiness_panel import READINESS_PANEL
        from core.services.settings_panel import SETTINGS_PANEL
        from core.signals import create_cache_table

        post_migrate.connect(create_cache_table, sender=self)
        register_panel(READINESS_PANEL)
        register_panel(SETTINGS_PANEL)
        start_error_reporting(
            settings.SENTRY_DSN,
            environment=settings.SENTRY_ENVIRONMENT,
        )
