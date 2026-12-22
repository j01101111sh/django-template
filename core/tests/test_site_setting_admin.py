"""Tests for the runtime settings admin."""

import pytest
from cryptography.fernet import Fernet
from django.contrib.auth.models import Permission
from django.test import Client
from django.urls import reverse
from pytest_django import DjangoCaptureOnCommitCallbacks
from pytest_django.fixtures import SettingsWrapper

from accounts.tests.factories import UserFactory
from config.runtime_settings import RUNTIME_SETTINGS, RuntimeSetting
from core.models import SiteSetting
from core.services import runtime_settings

pytestmark = pytest.mark.django_db

LIST_URL = "/admin/core/sitesetting/"
ADD_URL = f"{LIST_URL}add/?key="


@pytest.fixture
def secret_key(monkeypatch: pytest.MonkeyPatch, settings: SettingsWrapper) -> str:
    """Define a secret setting and return its key."""
    setting = RuntimeSetting(
        key="TEST_SECRET",
        kind="str",
        default="",
        description="A secret.",
        secret=True,
    )
    monkeypatch.setitem(RUNTIME_SETTINGS, setting.key, setting)
    settings.FIELD_ENCRYPTION_KEY = Fernet.generate_key().decode()
    return setting.key


def change_url(key: str) -> str:
    """Return the address of the form for a saved setting."""
    pk = SiteSetting.objects.get(key=key).pk
    return reverse("admin:core_sitesetting_change", args=[pk])


def test_list_shows_every_setting_and_its_source(
    admin_client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Unsaved settings are listed too, and only editable ones have links."""
    monkeypatch.setenv("SITE_NAME", "From env")
    page = admin_client.get(LIST_URL).content.decode()
    assert "From env" in page
    assert "Environment" in page
    assert "(locked)" in page
    assert "add/?key=SITE_NAME" not in page
    assert "Default" in page
    assert "add/?key=FEATURE_ANNOUNCEMENTS" in page


def test_setting_is_saved_changed_and_reset(
    admin_client: Client,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    """The site follows each step without a restart."""
    form = admin_client.get(f"{ADD_URL}SITE_NAME").content.decode()
    assert 'value="Django Template"' in form
    steps = [(f"{ADD_URL}SITE_NAME", "First"), (None, "Second")]
    for url, name in steps:
        with django_capture_on_commit_callbacks(execute=True):
            response = admin_client.post(
                url or change_url("SITE_NAME"),
                {"value": name},
            )
        assert response.status_code == 302
        assert name in admin_client.get("/").content.decode()
    assert "Reset" in admin_client.get(LIST_URL).content.decode()
    delete_url = change_url("SITE_NAME").replace("change", "delete")
    with django_capture_on_commit_callbacks(execute=True):
        admin_client.post(delete_url, {"post": "yes"})
    assert "Django Template" in admin_client.get("/").content.decode()


def test_boolean_is_a_choice(admin_client: Client) -> None:
    """A switch offers On and Off, and refuses anything else."""
    url = f"{ADD_URL}FEATURE_ANNOUNCEMENTS"
    assert "<select" in admin_client.get(url).content.decode()
    assert admin_client.post(url, {"value": "maybe"}).status_code == 200
    assert not SiteSetting.objects.exists()
    assert admin_client.post(url, {"value": "false"}).status_code == 302
    assert SiteSetting.objects.get().value == "false"


def test_environment_locks_a_setting(
    admin_client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A locked setting cannot be added, changed or reset by address either."""
    runtime_settings.save("SITE_NAME", "Saved")
    url = change_url("SITE_NAME")
    monkeypatch.setenv("SITE_NAME", "From env")
    monkeypatch.setenv("FEATURE_ANNOUNCEMENTS", "true")
    assert admin_client.get(url).status_code == 403
    assert admin_client.post(url, {"value": "x"}).status_code == 403
    delete_url = url.replace("change", "delete")
    assert admin_client.post(delete_url, {"post": "yes"}).status_code == 403
    admin_client.post(f"{ADD_URL}FEATURE_ANNOUNCEMENTS", {"value": "false"})
    assert SiteSetting.objects.get().value == "Saved"


def test_add_page_goes_where_it_can(admin_client: Client) -> None:
    """Without a usable key it returns to the list; with a saved one, to its form."""
    for key in ("", "UNKNOWN"):
        assert admin_client.get(f"{ADD_URL}{key}")["Location"] == LIST_URL
    runtime_settings.save("SITE_NAME", "Saved")
    response = admin_client.get(f"{ADD_URL}SITE_NAME")
    assert response["Location"] == change_url("SITE_NAME")


def test_secret_is_never_shown(
    admin_client: Client,
    secret_key: str,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    """Neither the value nor the encrypted text reaches a page."""
    assert "(not set)" in admin_client.get(LIST_URL).content.decode()
    with django_capture_on_commit_callbacks(execute=True):
        response = admin_client.post(
            f"{ADD_URL}{secret_key}",
            {"value": "correct-horse"},
        )
    assert response.status_code == 302
    stored = SiteSetting.objects.get().value
    for url in (LIST_URL, change_url(secret_key)):
        page = admin_client.get(url).content.decode()
        assert "correct-horse" not in page
        assert stored not in page
    assert "(set)" in admin_client.get(LIST_URL).content.decode()
    assert runtime_settings.get_str(secret_key) == "correct-horse"


def test_secret_without_an_encryption_key_is_a_form_error(
    admin_client: Client,
    secret_key: str,
    settings: SettingsWrapper,
) -> None:
    """The form says what to set, and saves nothing."""
    settings.FIELD_ENCRYPTION_KEY = ""
    response = admin_client.post(f"{ADD_URL}{secret_key}", {"value": "correct-horse"})
    assert "FIELD_ENCRYPTION_KEY is missing" in response.content.decode()
    assert not SiteSetting.objects.exists()


def test_permissions_are_respected(client: Client) -> None:
    """Staff need a permission to see the list, and another to change it."""
    for url in (LIST_URL, f"{ADD_URL}SITE_NAME"):
        assert client.get(url)["Location"].startswith("/admin/login/")
    member, _ = UserFactory.create()
    client.force_login(member)
    assert client.get(LIST_URL)["Location"].startswith("/admin/login/")
    user, _ = UserFactory.create(is_staff=True)
    client.force_login(user)
    assert client.get(LIST_URL).status_code == 403
    user.user_permissions.add(Permission.objects.get(codename="view_sitesetting"))
    page = client.get(LIST_URL)
    assert page.status_code == 200
    assert "add/?key=" not in page.content.decode()
    assert client.get(f"{ADD_URL}SITE_NAME").status_code == 403
    runtime_settings.save("SITE_NAME", "Saved")
    assert client.get(change_url("SITE_NAME")).status_code == 403
