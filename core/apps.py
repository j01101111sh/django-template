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
        """Connect the signal receivers and start error reporting."""
        from config.error_reporting import start_error_reporting
        from core.signals import create_cache_table

        post_migrate.connect(create_cache_table, sender=self)
        start_error_reporting(
            settings.SENTRY_DSN,
            environment=settings.SENTRY_ENVIRONMENT,
        )
