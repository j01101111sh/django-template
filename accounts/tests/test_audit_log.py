"""Tests for the audit log and its admin pages."""

import pytest
from django.contrib.auth import user_logged_out
from django.core import serializers
from django.test import Client
from django.urls import reverse

from accounts.models import AccountEvent, AccountEventKind, User
from accounts.services.audit_log import account_name, record_event
from accounts.tests.factories import DEFAULT_PASSWORD, UserFactory

pytestmark = pytest.mark.django_db


def kinds(user_id: int) -> list[str]:
    """Return what happened to an account, oldest first."""
    events = AccountEvent.objects.filter(user_id=user_id).order_by("pk")
    return list(events.values_list("kind", flat=True))


def test_signing_in_and_out_is_recorded_with_the_address(client: Client) -> None:
    """Each event has the account and the address, and no separate actor."""
    user = UserFactory.create()
    client.post(
        reverse("login"),
        {"username": user.username, "password": DEFAULT_PASSWORD},
    )
    response = client.post(reverse("logout"), follow=True)
    assert "You are logged out." in response.content.decode()
    assert kinds(user.pk) == ["created", "signed_in", "signed_out"]
    event = AccountEvent.objects.filter(kind=AccountEventKind.SIGNED_IN).get()
    assert (event.ip_address, event.actor_id) == ("127.0.0.1", None)
    assert str(event) == f"Signed in (account {user.pk})"


def test_a_sign_out_without_an_account_is_not_recorded() -> None:
    """The session may have ended before."""
    user_logged_out.send(sender=User, request=None, user=None)
    assert not AccountEvent.objects.exists()


def test_loading_a_fixture_records_nothing() -> None:
    """Restoring accounts does not look like creating them."""
    user = UserFactory.create()
    saved = serializers.serialize("json", [user])
    AccountEvent.objects.all().delete()
    user.delete()
    for item in serializers.deserialize("json", saved):
        item.save()
    assert not AccountEvent.objects.exists()


def test_an_event_names_accounts_that_are_gone() -> None:
    """Events outlive the account, by its number."""
    user = UserFactory.create(username="member")
    staff = UserFactory.create(username="helper")
    event = record_event(
        AccountEventKind.PASSWORD_CHANGED,
        user_id=user.pk,
        actor=staff,
    )
    assert account_name(event, "user") == "member"
    assert account_name(event, "actor") == "helper"

    user_id = user.pk
    user.delete()
    event = AccountEvent.objects.get(pk=event.pk)
    assert account_name(event, "user") == f"Deleted account {user_id}"
    joined = AccountEvent.objects.select_related("user").get(pk=event.pk)
    assert account_name(joined, "user") == f"Deleted account {user_id}"
    unknown = record_event(AccountEventKind.SIGN_IN_FAILED, user_id=None)
    assert account_name(unknown, "user") == "-"


def test_the_admin_shows_events_but_changes_none(admin_client: Client) -> None:
    """Even a superuser can only read them."""
    user = UserFactory.create(username="member")
    event = AccountEvent.objects.get(user=user)
    listing = admin_client.get(reverse("admin:accounts_accountevent_changelist"))
    assert "member" in listing.content.decode()
    page = reverse("admin:accounts_accountevent_change", args=[event.pk])
    assert admin_client.get(page).status_code == 200
    assert admin_client.post(page, {"kind": "deleted"}).status_code == 403
    for name, args in (("add", []), ("delete", [event.pk])):
        url = reverse(f"admin:accounts_accountevent_{name}", args=args)
        assert admin_client.post(url, {"post": "yes"}).status_code == 403
    event.refresh_from_db()
    assert event.kind == AccountEventKind.CREATED
