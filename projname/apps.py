"""App configuration for ``projname``."""

from django.apps import AppConfig


class ProjNameConfig(AppConfig):
    """Configuration for ``projname``."""

    name = "projname"

    def ready(self) -> None:
        """Import signals when the app is ready."""
        import projname.signals  # noqa: F401  # registers the signal receivers
