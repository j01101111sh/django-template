from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "core"

    def ready(self) -> None:
        """
        Import signals when the app is ready.
        """
        import core.signals  # noqa: F401
