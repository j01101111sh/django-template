"""App configuration for ``core``."""

from typing import override

from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CoreConfig(AppConfig):
    """Configuration for ``core``."""

    name = "core"

    @override
    def ready(self) -> None:
        """Connect the signal receivers when the app is ready."""
        from core.signals import create_cache_table

        post_migrate.connect(create_cache_table, sender=self)
