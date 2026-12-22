from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "accounts"

    def ready(self) -> None:
        """
        Import signals when the app is ready.
        """
        import accounts.signals  # noqa: F401
