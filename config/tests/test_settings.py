"""Tests for the settings modules."""

import os
import subprocess  # nosec B404  # runs settings in a clean process
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from config.env import env

PROD_ENV = {
    "SECRET_KEY": "test-only-key",  # nosec B105  # not a real secret
    "APP_BASE_URL": "https://example.com",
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
    return subprocess.run(  # nosec B603  # fixed command, no shell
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
        assert result.returncode != 0
        assert (
            "Missing required environment variables: "
            "SECRET_KEY, APP_BASE_URL, DATABASE_URL" in result.stderr
        )

    def test_every_environment_needs_an_explicit_database(self) -> None:
        """Nothing falls back to SQLite, and the error shows both options."""
        for module in ("dev", "test", "prod"):
            with self.subTest(module=module):
                result = run_with_env(f"import config.settings.{module}")
                assert result.returncode != 0
                assert "postgres://" in result.stderr
                assert "sqlite:///" in result.stderr

    def test_redis_url_selects_the_cache(self) -> None:
        """Every environment caches in Redis when it can, else in the database."""
        for module in ("dev", "test", "prod"):
            for url, backend in (
                ("redis://localhost:6379/0", "RedisCache"),
                ("", "DatabaseCache"),
            ):
                with self.subTest(module=module, url=url):
                    result = run_with_env(
                        f"from config.settings.{module} import CACHES as c; "
                        "print(c['default']['BACKEND'])",
                        **(PROD_ENV | {"REDIS_URL": url}),
                    )
                    assert result.returncode == 0, result.stderr
                    assert result.stdout.strip().endswith(backend)

    def test_prod_accepts_postgres_parts_instead_of_a_url(self) -> None:
        """``PGDATABASE`` replaces ``DATABASE_URL``."""
        values = PROD_ENV | {"DATABASE_URL": "", "PGDATABASE": "name", "PGHOST": "db"}
        result = run_with_env(
            "from config.settings.prod import DATABASES as d; print(d['default'])",
            **values,
        )
        assert result.returncode == 0, result.stderr
        assert "'HOST': 'db'" in result.stdout

    def test_data_dir_holds_the_sqlite_file_and_saved_keys(self) -> None:
        """A relative SQLite path and missing keys both come from ``DATA_DIR``."""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "secret_key").write_text("saved-key\n", encoding="ascii")
            result = run_with_env(
                "from config.settings import prod as s; "
                "print(s.SECRET_KEY, s.DATABASES['default']['NAME'])",
                APP_BASE_URL="https://example.com",
                DATABASE_URL="sqlite:///db.sqlite3",
                DATA_DIR=folder,
            )
            assert result.returncode == 0, result.stderr
            assert result.stdout.split() == ["saved-key", f"{folder}/db.sqlite3"]

    def test_gunicorn_listens_on_the_port_variable(self) -> None:
        """Hosts such as Railway choose the port through ``PORT``."""
        for values, port in (({}, "8000"), ({"PORT": "9001"}, "9001")):
            with self.subTest(port=port):
                result = run_with_env(
                    "from config.gunicorn import bind; print(bind)",
                    **PROD_ENV,
                    **values,
                )
                assert result.returncode == 0, result.stderr
                assert result.stdout.strip().rpartition(":")[2] == port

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
                assert result.returncode == 0, result.stderr
                assert result.stdout.splitlines()[-1] == module

    def test_address_decides_cookies_and_proxy_header(self) -> None:
        """HTTPS turns on secure cookies and, unless refused, the proxy header."""
        show = (
            "from config.settings import prod as s; print(s.ALLOWED_HOSTS, "
            "s.CSRF_TRUSTED_ORIGINS, s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE, "
            "s.SECURE_PROXY_SSL_HEADER is not None, sep='|')"
        )
        for url, proxy, expected in (
            ("https://a.com", "", "['a.com']|['https://a.com']|True|True|True"),
            ("https://a.com", "false", "['a.com']|['https://a.com']|True|True|False"),
            ("http://a.com:81", "", "['a.com']|['http://a.com:81']|False|False|False"),
        ):
            with self.subTest(url=url, proxy=proxy):
                values = {"APP_BASE_URL": url, "TRUST_PROXY_HEADERS": proxy}
                result = run_with_env(show, **(PROD_ENV | values))
                assert result.returncode == 0, result.stderr
                assert result.stdout.strip() == expected

    def test_unusable_address_stops_startup(self) -> None:
        """The error names the variable and the reason."""
        values = PROD_ENV | {"APP_BASE_URL": "https://a.com/app"}
        result = run_with_env("import config.settings.prod", **values)
        assert result.returncode != 0
        assert "APP_BASE_URL is invalid" in result.stderr
        assert "without a path" in result.stderr

    def test_admin_is_served_at_its_setting(self) -> None:
        """``ADMIN_URL`` moves the admin, and nothing stays at ``/admin/``."""
        result = run_with_env(
            "import os; os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.prod'; "
            "import django; django.setup(); "
            "from django.urls import is_valid_path, reverse; "
            "print(reverse('admin:index'), bool(is_valid_path('/admin/')))",
            **(PROD_ENV | {"ADMIN_URL": "/staff-7f3k"}),
        )
        assert result.returncode == 0, result.stderr
        assert result.stdout.strip() == "/staff-7f3k/ False"

    def test_report_only_policy_blocks_nothing(self) -> None:
        """``CSP_REPORT_ONLY`` moves the policy to the header that only reports."""
        for value, expected in (("", "True False"), ("true", "False True")):
            with self.subTest(value=value):
                result = run_with_env(
                    "from config.settings import prod as s; "
                    "print(bool(s.SECURE_CSP), bool(s.SECURE_CSP_REPORT_ONLY))",
                    **(PROD_ENV | {"CSP_REPORT_ONLY": value}),
                )
                assert result.returncode == 0, result.stderr
                assert result.stdout.strip() == expected

    def test_whitenoise_directly_follows_security_middleware(self) -> None:
        """WhiteNoise must come straight after ``SecurityMiddleware``."""
        security = settings.MIDDLEWARE.index(
            "django.middleware.security.SecurityMiddleware",
        )
        assert (
            settings.MIDDLEWARE[security + 1]
            == "whitenoise.middleware.WhiteNoiseMiddleware"
        )
