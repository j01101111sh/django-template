"""Tests for the operations dashboard and the panels of ``core``."""

from collections.abc import Callable
from typing import Never

import pytest
from cryptography.fernet import Fernet
from django.test import Client
from django.urls import reverse
from pytest_django import Settings

from accounts.tests.factories import UserFactory
from config.runtime_settings import RUNTIME_SETTINGS, RuntimeSetting
from core.services import ops_dashboard, readiness_panel, runtime_settings
from core.services.ops_dashboard import (
    OpsPanel,
    can_view_ops_dashboard,
    register_panel,
    visible_panels,
)
from core.services.readiness import CheckResult
from core.services.settings_panel import build_settings_panel
from core.services.tables import Table

pytestmark = pytest.mark.django_db

URL = "/ops/"
PARTIAL = {"HX-Request-Type": "partial"}


def panel_url(slug: str) -> str:
    """Return the URL that a panel refreshes from."""
    return reverse("ops_panel", args=[slug])


def make_panel(
    slug: str = "sample",
    *,
    build: Callable[[], dict[str, object]] = lambda: {"checks": []},
    template_name: str = "core/ops/readiness.html",
    permission: str = "",
) -> OpsPanel:
    """Return a panel for a test to register."""
    return OpsPanel(
        slug=slug,
        title=f"The {slug} panel",
        template_name=template_name,
        build=build,
        permission=permission,
    )


@pytest.fixture(autouse=True)
def own_registry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Forget the panels that a test registers."""
    monkeypatch.setattr(ops_dashboard, "_panels", dict(ops_dashboard._panels))


@pytest.fixture
def staff_client(client: Client) -> Client:
    """Return a client signed in as staff without any permissions."""
    user = UserFactory.create(is_staff=True)
    client.force_login(user)
    return client


@pytest.mark.parametrize("url", [URL, "/ops/panels/readiness/"])
def test_anonymous_is_sent_to_log_in(client: Client, url: str) -> None:
    """Anonymous visitors log in first and come back afterwards."""
    response = client.get(url)
    assert response.status_code == 302
    assert response["Location"] == f"{reverse('login')}?next={url}"


@pytest.mark.parametrize("url", [URL, "/ops/panels/readiness/"])
def test_other_users_are_refused(client: Client, url: str) -> None:
    """A signed-in user who is not staff gets a 403."""
    user = UserFactory.create()
    client.force_login(user)
    assert client.get(url).status_code == 403


def test_inactive_staff_are_refused() -> None:
    """The access rule needs an active account."""
    user = UserFactory.create(is_staff=True, is_active=False)
    assert not can_view_ops_dashboard(user)
    assert visible_panels(user) == []


def test_staff_see_the_panels(staff_client: Client) -> None:
    """The whole page has every panel, each with the URL it refreshes from."""
    response = staff_client.get(URL)
    html = response.content.decode()
    assert "<!DOCTYPE html>" in html
    for slug in ("readiness", "settings"):
        assert f'id="panel-{slug}"' in html
        assert f'hx-get="{panel_url(slug)}"' in html
    assert "could not be loaded" not in html
    assert "no-store" in response["Cache-Control"]


@pytest.mark.usefixtures("frozen_now")
def test_htmx_gets_only_the_panel(staff_client: Client) -> None:
    """A refresh returns one panel, and does not build the others."""
    register_panel(make_panel(build=pytest.fail))
    response = staff_client.get(panel_url("readiness"), headers=PARTIAL)
    html = response.content.decode()
    assert html.strip().startswith('<section id="panel-readiness"')
    assert html.count("<section") == 1
    assert 'hx-trigger="every 30s"' in html
    assert "Updated 12:00:00 UTC" in html
    assert "HX-Request-Type" in response["Vary"]


def test_a_panel_url_opened_as_a_page_shows_the_dashboard(
    staff_client: Client,
) -> None:
    """Logging in again after a session ended leads there."""
    html = staff_client.get(panel_url("readiness")).content.decode()
    assert "<!DOCTYPE html>" in html
    assert 'id="panel-settings"' in html


def test_an_unknown_panel_is_not_found(staff_client: Client) -> None:
    """A slug that no app registered is a 404."""
    assert staff_client.get(panel_url("nope"), headers=PARTIAL).status_code == 404


def test_a_panel_can_need_a_permission(client: Client, staff_client: Client) -> None:
    """Staff without it do not see the panel, and cannot fetch it either."""
    register_panel(make_panel(permission="blog.view_post"))
    assert "The sample panel" not in staff_client.get(URL).content.decode()
    url = panel_url("sample")
    assert staff_client.get(url, headers=PARTIAL).status_code == 404
    superuser = UserFactory.create(is_staff=True, is_superuser=True)
    client.force_login(superuser)
    assert "The sample panel" in client.get(URL).content.decode()


def fail() -> Never:
    """Raise an error with a detail that must not be shown."""
    raise RuntimeError("no route to db.internal")


@pytest.mark.parametrize(
    "broken",
    [
        make_panel(build=fail),
        make_panel(build=lambda: {"checks": (fail() for _ in [1])}),
        make_panel(template_name="no/such/template.html"),
    ],
    ids=["data", "lazy data", "template"],
)
def test_a_broken_panel_leaves_the_rest_of_the_page(
    broken: OpsPanel,
    staff_client: Client,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Its place says so, the other panels are there, and the log has the cause."""
    register_panel(broken)
    response = staff_client.get(URL)
    html = response.content.decode()
    assert response.status_code == 200
    assert html.count("could not be loaded") == 1
    assert "db.internal" not in html
    assert "Migrations" in html
    assert "The operations panel sample failed" in caplog.text
    part = staff_client.get(panel_url("sample"), headers=PARTIAL)
    assert part.status_code == 200
    assert "could not be loaded" in part.content.decode()


def test_registering_twice_changes_nothing_but_a_slug_is_unique() -> None:
    """Startup code can run again, and two apps cannot take the same name."""
    panel = make_panel()
    register_panel(panel)
    register_panel(panel)
    user = UserFactory.create(is_staff=True)
    assert visible_panels(user).count(panel) == 1
    with pytest.raises(ValueError, match="already an operations panel called sample"):
        register_panel(make_panel(permission="blog.view_post"))


def test_readiness_panel_shows_each_check(
    staff_client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failed check gives its reason."""
    results = [
        CheckResult("database", ok=True),
        CheckResult("cache", ok=False, reason="cache is unreachable"),
    ]
    monkeypatch.setattr(readiness_panel, "run_readiness_checks", lambda: results)
    html = staff_client.get(panel_url("readiness"), headers=PARTIAL).content.decode()
    assert "Database" in html
    assert html.count(">OK<") == 1
    assert "Failed: cache is unreachable" in html


def test_settings_panel_shows_sources_but_no_values(
    staff_client: Client,
    monkeypatch: pytest.MonkeyPatch,
    settings: Settings,
) -> None:
    """Each source is named, and neither the data nor the page has a value."""
    settings.FIELD_ENCRYPTION_KEY = Fernet.generate_key().decode()
    secret = RuntimeSetting(
        key="TEST_SECRET",
        kind="str",
        default="",
        description="A secret.",
        secret=True,
    )
    monkeypatch.setitem(RUNTIME_SETTINGS, secret.key, secret)
    runtime_settings.save("TEST_SECRET", "hunter2")
    monkeypatch.setenv("FEATURE_ANNOUNCEMENTS", "off")

    panel = build_settings_panel()
    assert ("Announcements", "Off") in cells(panel["features_table"])
    sources = cells(panel["sources_table"])
    assert [key for key, _ in sources] == list(RUNTIME_SETTINGS)
    assert ("SITE_NAME", "Default") in sources
    assert ("FEATURE_ANNOUNCEMENTS", "Environment") in sources
    assert ("TEST_SECRET", "Database") in sources
    html = staff_client.get(panel_url("settings"), headers=PARTIAL).content.decode()
    assert "TEST_SECRET" in html
    assert "hunter2" not in html


def cells(table: object) -> list[tuple[object, ...]]:
    """Return the values in each row of a table."""
    assert isinstance(table, Table)
    return [tuple(cell.value for cell in row) for row in table.rows]
