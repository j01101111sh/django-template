"""Tests for showing the running version and commit."""

import pytest
from django.test import Client
from django.urls import reverse
from pytest_django import Settings

from accounts.tests.factories import UserFactory
from core.services.build_info import BuildInfo

COMMIT = "0ff8ff8a1b2c3d4e5f60718293a4b5c6d7e8f901"


@pytest.fixture(autouse=True)
def released_version(settings: Settings) -> None:
    """Run as a released image."""
    settings.APP_VERSION = "1.2.3"
    settings.APP_COMMIT = COMMIT


def test_label_without_a_commit_is_the_version() -> None:
    """Code run outside an image has no commit to show."""
    assert BuildInfo(version="dev", commit="").label == "dev"


@pytest.mark.django_db
def test_site_footer_shows_the_version(client: Client) -> None:
    """Every page shows the version and the short commit."""
    footer = client.get(reverse("splash")).content.decode().partition("<footer")[2]
    assert "Version 1.2.3 (0ff8ff8)" in footer


@pytest.mark.django_db
def test_admin_footer_shows_the_version(client: Client) -> None:
    """The admin shows it too, and its login page still works."""
    assert client.get(reverse("admin:login")).status_code == 200
    client.force_login(UserFactory.create(is_staff=True, is_superuser=True))
    footer = client.get(reverse("admin:index")).content.decode().partition("<footer")[2]
    assert "Version 1.2.3 (0ff8ff8)" in footer
