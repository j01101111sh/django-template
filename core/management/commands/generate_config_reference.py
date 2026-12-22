"""Management command that writes, or checks, ``docs/configuration.md``."""

from argparse import ArgumentParser
from pathlib import Path
from typing import override

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from config.env import env
from core.services.config_reference import render_config_reference

REFERENCE_PATH = Path(settings.BASE_DIR) / "docs" / "configuration.md"


class Command(BaseCommand):
    """Generate the configuration reference from the settings registry."""

    help = "Write docs/configuration.md. With --check, fail if it is out of date."

    @override
    def add_arguments(self, parser: ArgumentParser) -> None:
        """Add ``--check``."""
        parser.add_argument(
            "--check",
            action="store_true",
            help="Write nothing; exit with an error if the file is out of date.",
        )

    @override
    def handle(self, *args: object, **options: object) -> None:
        """Write the reference, or compare it with the file on disk."""
        text = render_config_reference(env.variables)
        if not options["check"]:
            REFERENCE_PATH.parent.mkdir(exist_ok=True)
            REFERENCE_PATH.write_text(text, encoding="utf-8")
            self.stdout.write(f"Wrote {REFERENCE_PATH}.")
            return
        if (
            not REFERENCE_PATH.exists()
            or REFERENCE_PATH.read_text(encoding="utf-8") != text
        ):
            raise CommandError(
                "docs/configuration.md is out of date. Run "
                "`uv run python manage.py generate_config_reference` "
                "and commit the result.",
            )
        self.stdout.write("docs/configuration.md is up to date.")
