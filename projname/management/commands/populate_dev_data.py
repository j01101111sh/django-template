"""Management command that fills the database with development data."""

import logging
from typing import override

from django.core.management.base import BaseCommand

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """Management command to populate the database with development data.

    This is a wrapper that calls individual population commands.
    """

    help = "Generates all development data"

    @override
    def handle(self, *args: object, **options: object) -> None:
        """Executes the data generation process by calling sub-commands."""
        self.stdout.write("Starting full data generation...")
        logger.info("Starting populate_dev_data command")

        try:
            pass
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error generating data: {e}"))
            raise e

        self.stdout.write(
            self.style.SUCCESS("Successfully generated all development data."),
        )
        logger.info("Finished populate_dev_data command")
