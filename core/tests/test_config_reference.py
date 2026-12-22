"""Tests for the configuration reference and ``.env.example``."""

from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase

from config.env import env
from core.services.config_reference import render_config_reference

COMMAND = "generate_config_reference"
PATH_NAME = f"core.management.commands.{COMMAND}.REFERENCE_PATH"


class ConfigReferenceTests(SimpleTestCase):
    """The documentation matches the registered variables."""

    def test_committed_reference_is_current(self) -> None:
        """``--check`` passes on the committed file."""
        call_command(COMMAND, "--check", stdout=StringIO())

    def test_check_fails_until_the_file_is_generated(self) -> None:
        """``--check`` rejects a missing or stale file and leaves it alone."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "configuration.md"
            with patch(PATH_NAME, path):
                with self.assertRaisesMessage(CommandError, "out of date"):
                    call_command(COMMAND, "--check", stdout=StringIO())
                path.write_text("old", encoding="utf-8")
                with self.assertRaisesMessage(CommandError, "out of date"):
                    call_command(COMMAND, "--check", stdout=StringIO())
                self.assertEqual(path.read_text(encoding="utf-8"), "old")
                call_command(COMMAND, stdout=StringIO())
                call_command(COMMAND, "--check", stdout=StringIO())

    def test_secret_defaults_are_hidden(self) -> None:
        """A secret's default never reaches the document."""
        self.assertNotIn("django-insecure", render_config_reference(env.variables))

    def test_env_example_lists_every_variable(self) -> None:
        """``.env.example`` names exactly the registered variables."""
        text = (Path(settings.BASE_DIR) / ".env.example").read_text(encoding="utf-8")
        names = {
            line.partition("=")[0]
            for line in text.splitlines()
            if line and not line.startswith("#")
        }
        self.assertEqual(names, {var.name for var in env.variables})
