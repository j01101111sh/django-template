"""Tests for the mail settings."""

import pytest
from django.core.exceptions import ImproperlyConfigured

from config.mail import mailers_from_url


def test_no_url_and_console_choose_a_backend() -> None:
    """Neither needs any options."""
    assert mailers_from_url("")["default"]["BACKEND"].endswith("smtp.EmailBackend")
    assert mailers_from_url("console:")["default"] == {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    }


@pytest.mark.parametrize(
    ("url", "port", "tls_option"),
    [
        ("smtp://me%40example.com:p%2Fw@mail.example.com", 587, "use_tls"),
        ("smtps://me%40example.com:p%2Fw@mail.example.com", 465, "use_ssl"),
        ("smtp://me%40example.com:p%2Fw@mail.example.com:2525", 2525, "use_tls"),
    ],
)
def test_a_server_url_is_taken_apart(url: str, port: int, tls_option: str) -> None:
    """The name and password are decoded, and the connection is always encrypted."""
    assert mailers_from_url(url)["default"]["OPTIONS"] == {
        "host": "mail.example.com",
        "port": port,
        "username": "me@example.com",
        "password": "p/w",  # nosec B105  # made up
        tls_option: True,
        "timeout": 10,
    }


@pytest.mark.parametrize(
    "url",
    [
        "mail.example.com",
        "http://user:hunter2@mail.example.com",
        "smtp://",
        "smtp://user:hunter2@mail.example.com:port",
    ],
)
def test_an_unusable_url_is_refused_without_repeating_it(url: str) -> None:
    """The message must not put the password in a log."""
    with pytest.raises(ImproperlyConfigured, match="EMAIL_URL cannot be used") as error:
        mailers_from_url(url)
    assert "hunter2" not in str(error.value)
    assert error.value.__suppress_context__
