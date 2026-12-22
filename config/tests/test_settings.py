"""Tests for the settings modules."""

import os
import subprocess  # nosec B404
import sys

from django.conf import settings
from django.test import SimpleTestCase

from config.env import env

PROD_ENV = {
    "SECRET_KEY": "test-only-key",  # nosec B105
    "ALLOWED_HOSTS": "example.com",
    "DATABASE_URL": "sqlite://:memory:",
}


def run_with_env(code: str, **values: str) -> subprocess.CompletedProcess[str]:
    """Run ``code`` in a new process where only ``values`` are configured.

    Every other registered variable is blank rather than absent, so a developer's
    ``.env`` file cannot fill it in.
    """
    blank = {var.name: "" for var in env.variables}
    environ = os.environ | blank | values
    environ.pop("DJANGO_SETTINGS_MODULE", None)
    return subprocess.run(  # nosec B603
        [sys.executable, "-c", code],
        cwd=settings.BASE_DIR,
        env=environ,
        capture_output=True,
        text=True,
        check=False,
    )


class SettingsTests(SimpleTestCase):
    """Each environment gets the settings it needs."""

    def test_prod_names_every_missing_variable(self) -> None:
        """Production refuses to start and lists all missing variables."""
        result = run_with_env("import config.settings.prod")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "Missing required environment variables: "
            "SECRET_KEY, ALLOWED_HOSTS, DATABASE_URL",
            result.stderr,
        )

    def test_prod_accepts_postgres_parts_instead_of_a_url(self) -> None:
        """``PGDATABASE`` replaces ``DATABASE_URL``."""
        values = PROD_ENV | {"DATABASE_URL": "", "PGDATABASE": "name", "PGHOST": "db"}
        result = run_with_env(
            "from config.settings.prod import DATABASES as d; print(d['default'])",
            **values,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("'HOST': 'db'", result.stdout)

    def test_entry_points_choose_their_settings(self) -> None:
        """WSGI and ASGI run production settings; ``manage.py`` runs development."""
        show = "; from django.conf import settings as s; print(s.SETTINGS_MODULE)"
        manage = (
            "import sys, manage; sys.argv = ['manage.py', 'version']; manage.main()"
        )
        for code, module in (
            ("import config.wsgi", "config.settings.prod"),
            ("import config.asgi", "config.settings.prod"),
            (manage, "config.settings.dev"),
        ):
            with self.subTest(code=code):
                result = run_with_env(code + show, **PROD_ENV)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines()[-1], module)

    def test_whitenoise_directly_follows_security_middleware(self) -> None:
        """WhiteNoise must come straight after ``SecurityMiddleware``."""
        security = settings.MIDDLEWARE.index(
            "django.middleware.security.SecurityMiddleware",
        )
        self.assertEqual(
            settings.MIDDLEWARE[security + 1],
            "whitenoise.middleware.WhiteNoiseMiddleware",
        )
