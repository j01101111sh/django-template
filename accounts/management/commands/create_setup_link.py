"""Management command that prints a link for creating the first administrator."""

from typing import override

from django.core.management.base import BaseCommand, CommandError

from accounts.services.first_admin import (
    SETUP_LINK_LIFETIME,
    AdminExistsError,
    create_setup_link,
)


class Command(BaseCommand):
    """Print the link to the terminal only. It never goes through the logs."""

    help = "Prints a one-time link for creating the site's first administrator."

    @override
    def handle(self, *args: object, **options: object) -> None:
        """Create a link, which replaces any earlier one."""
        try:
            url = create_setup_link()
        except AdminExistsError:
            raise CommandError("This site already has an administrator.") from None
        hours = int(SETUP_LINK_LIFETIME.total_seconds() // 3600)
        self.stdout.write(
            f"Open this link to create the administrator. It works once, for {hours} "
            "hours, and replaces any earlier link:",
        )
        self.stdout.write(url)
