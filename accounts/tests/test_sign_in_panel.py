"""Tests for the operations panel about failed sign-ins."""

from datetime import timedelta

import pytest
import time_machine
from django.contrib.auth.models import Permission
from django.test import Client
from django.urls import reverse

from accounts.models import AccountEvent, AccountEventKind
from accounts.services.sign_in_panel import EVENT_LIMIT, build_sign_in_panel
from accounts.tests.factories import AccountEventFactory, UserFactory
from core.services.tables import Table

pytestmark = pytest.mark.django_db

URL = "/ops/panels/sign-ins/"
PARTIAL = {"HX-Request-Type": "partial"}


def event_rows() -> list[tuple[object, ...]]:
    """Return the rows of the panel's table."""
    table = build_sign_in_panel()["events_table"]
    assert isinstance(table, Table)
    return [tuple(cell.value for cell in row) for row in table.rows]


def test_only_staff_who_may_view_account_events_see_it(client: Client) -> None:
    """Other staff get the dashboard without the panel, and cannot fetch it."""
    staff = UserFactory.create(is_staff=True)
    client.force_login(staff)
    assert "Failed sign-ins" not in client.get("/ops/").content.decode()
    assert client.get(URL, headers=PARTIAL).status_code == 404

    permission = Permission.objects.get(
        content_type__app_label="accounts",
        codename="view_accountevent",
    )
    staff.user_permissions.add(permission)
    assert "Failed sign-ins" in client.get("/ops/").content.decode()
    html = client.get(URL, headers=PARTIAL).content.decode()
    assert "There were none in the last 24 hours." in html
    log_url = reverse("admin:accounts_accountevent_changelist")
    assert f'href="{log_url}"' in html
    assert client.get(log_url).status_code == 200


def test_it_shows_failures_and_lockouts_of_the_last_day(
    clock: time_machine.Traveller,
) -> None:
    """Older events and other kinds are left out, and the newest comes first."""
    member = UserFactory.create(username="member")
    AccountEventFactory.create(kind=AccountEventKind.SIGN_IN_FAILED, user=member)
    clock.shift(timedelta(hours=24, seconds=1))
    AccountEventFactory.create(kind=AccountEventKind.SIGNED_IN, user=member)
    AccountEventFactory.create(kind=AccountEventKind.SIGN_IN_FAILED, user=member)
    clock.shift(timedelta(minutes=5))
    AccountEventFactory.create(
        kind=AccountEventKind.SIGN_IN_FAILED,
        user=None,
        ip_address=None,
    )
    AccountEventFactory.create(kind=AccountEventKind.LOCKED_OUT, user=member)

    panel = build_sign_in_panel()
    assert (panel["failed"], panel["lockouts"]) == (2, 1)
    assert event_rows() == [
        ("2026-01-16 12:05", "Locked out", "member", "192.0.2.1"),
        ("2026-01-16 12:05", "Sign-in failed", "No such account", "Unknown"),
        ("2026-01-16 12:00", "Sign-in failed", "member", "192.0.2.1"),
    ]


def test_a_deleted_account_is_named_by_its_number() -> None:
    """Its events outlive it."""
    user = UserFactory.create()
    AccountEventFactory.create(kind=AccountEventKind.SIGN_IN_FAILED, user=user)
    number = user.pk
    user.delete()
    assert [row[2] for row in event_rows()] == [f"Deleted account {number}"]


def test_the_table_is_short_but_everything_is_counted() -> None:
    """An attack does not make the page long."""
    AccountEvent.objects.bulk_create(
        AccountEvent(kind=AccountEventKind.SIGN_IN_FAILED)
        for _ in range(EVENT_LIMIT + 1)
    )
    assert build_sign_in_panel()["failed"] == EVENT_LIMIT + 1
    assert len(event_rows()) == EVENT_LIMIT
