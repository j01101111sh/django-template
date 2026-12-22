"""Tests for feature switches."""

import pytest
from django.test import Client
from django.urls import reverse

from accounts.tests.factories import UserFactory
from config.runtime_settings import RUNTIME_SETTINGS
from core.services import features, runtime_settings

pytestmark = pytest.mark.django_db


def test_every_feature_has_a_boolean_setting() -> None:
    """A feature cannot point at a missing or unsuitable setting."""
    for feature in features.FEATURES:
        assert RUNTIME_SETTINGS[feature.setting_key].kind == "bool"


def test_feature_on_shows_its_pages_and_links(client: Client) -> None:
    """Announcements are on by default."""
    url = reverse("blog:post_list")
    assert features.is_enabled("announcements")
    assert client.get(url).status_code == 200
    assert f'href="{url}"' in client.get("/").content.decode()


def test_feature_off_hides_its_pages_and_links(client: Client) -> None:
    """Every page of the feature is a 404, for staff too; other pages still work."""
    runtime_settings.save("FEATURE_ANNOUNCEMENTS", "false")
    user, _ = UserFactory.create(is_staff=True)
    client.force_login(user)
    list_url = reverse("blog:post_list")
    detail_url = reverse("blog:post_detail", kwargs={"slug": "any"})
    for url in (list_url, detail_url):
        assert client.get(url).status_code == 404
    home = client.get("/")
    assert home.status_code == 200
    assert f'href="{list_url}"' not in home.content.decode()


def test_environment_can_switch_a_feature_off(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The environment wins over the admin here too."""
    runtime_settings.save("FEATURE_ANNOUNCEMENTS", "true")
    monkeypatch.setenv("FEATURE_ANNOUNCEMENTS", "off")
    assert client.get(reverse("blog:post_list")).status_code == 404
