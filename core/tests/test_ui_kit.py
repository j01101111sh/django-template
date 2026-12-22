"""Tests for the UI kit page and the components it shows."""

import pytest
from django.http import QueryDict
from django.test import Client
from django.urls import reverse

from accounts.tests.factories import UserFactory
from core.services.ui_kit import PAGE_SIZE, build_samples, can_view_ui_kit

URL = "/ui-kit/"


@pytest.fixture
def staff_client(client: Client) -> Client:
    """Return a client signed in as staff."""
    user, _ = UserFactory.create(is_staff=True)
    client.force_login(user)
    return client


@pytest.mark.django_db
def test_anonymous_is_sent_to_log_in(client: Client) -> None:
    """Anonymous visitors log in first and come back afterwards."""
    response = client.get(URL)
    assert response.status_code == 302
    assert response["Location"] == f"{reverse('login')}?next={URL}"


@pytest.mark.django_db
def test_other_users_are_refused(client: Client) -> None:
    """A signed-in user who is not staff gets a 403."""
    user, _ = UserFactory.create()
    client.force_login(user)
    assert client.get(URL).status_code == 403


@pytest.mark.django_db
def test_inactive_staff_are_refused() -> None:
    """The access rule needs an active account."""
    user, _ = UserFactory.create(is_staff=True, is_active=False)
    assert not can_view_ui_kit(user)


@pytest.mark.django_db
def test_staff_see_every_component(staff_client: Client) -> None:
    """The page shows each shared component."""
    html = staff_client.get(URL).content.decode()
    for marker in (
        'aria-label="Primary"',
        "Sample projects</caption>",
        'aria-label="Pagination"',
        "No projects yet",
        "border-l-danger",
        'id="sample-drawer"',
    ):
        assert marker in html


@pytest.mark.django_db
def test_htmx_gets_only_the_table(staff_client: Client) -> None:
    """A partial request returns the region alone, and caches keep the two apart."""
    page = staff_client.get(URL, {"sort": "tasks"})
    part = staff_client.get(
        URL,
        {"sort": "tasks"},
        headers={"HX-Request-Type": "partial"},
    )
    assert b"<!DOCTYPE html>" in page.content
    assert part.content.strip().startswith(b'<div id="sample-table">')
    assert b'aria-sort="ascending"' in part.content
    assert b"UI kit" not in part.content
    for response in (page, part):
        assert "HX-Request-Type" in response["Vary"]


@pytest.mark.django_db
def test_htmx_full_request_gets_the_page(staff_client: Client) -> None:
    """Going back makes htmx ask for the whole page."""
    response = staff_client.get(URL, headers={"HX-Request-Type": "full"})
    assert b"<!DOCTYPE html>" in response.content


def test_samples_sort_and_page() -> None:
    """The query string orders the rows, and unknown keys are ignored."""
    first = build_samples(QueryDict("sort=-tasks"))
    assert len(first.table.rows) == PAGE_SIZE
    assert [row[2].value for row in first.table.rows] == [27, 21, 18, 15, 12]
    default = build_samples(QueryDict(""))
    assert build_samples(QueryDict("sort=password")).table.rows == default.table.rows
    assert build_samples(QueryDict("page=3")).page.number == 3
