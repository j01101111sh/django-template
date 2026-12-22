"""Management command that fills the database with development data."""

from typing import override

from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand, CommandError

from accounts.services.dev_users import create_dev_users


class Command(BaseCommand):
    """Add development data. Running it again adds only what is missing.

    Call each app's own data service from ``handle``.
    """

    help = "Adds development data: the accounts admin and dev. Needs DEBUG."

    @override
    def handle(self, *args: object, **options: object) -> None:
        """Create the development data that does not exist yet."""
        try:
            created = create_dev_users()
        except ImproperlyConfigured as exc:
            raise CommandError(str(exc)) from exc
        for username in created:
            self.stdout.write(f"Created the account {username}, password {username}.")
        self.stdout.write(self.style.SUCCESS("Development data is ready."))
