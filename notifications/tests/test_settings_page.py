"""Tests for the switches."""

import pytest
from django.test import Client
from django.urls import reverse

from accounts.tests.factories import UserFactory
from notifications.models import NotificationKind, NotificationOptOut
from notifications.services.preferences import enabled_kinds
from notifications.tests.factories import NotificationOptOutFactory

pytestmark = pytest.mark.django_db

URL = "/notifications/settings/"
MEMBER_KIND = NotificationKind.PASSWORD_CHANGED
STAFF_KIND = NotificationKind.SIGN_IN_LOCKOUT


def test_visitors_have_to_sign_in(client: Client) -> None:
    """The choices belong to an account."""
    assert client.get(URL)["Location"] == f"{reverse('login')}?next={URL}"


def test_a_member_switches_a_kind_off_and_on(client: Client) -> None:
    """Every kind starts on, and nobody else's choices change."""
    user = UserFactory.create()
    other = NotificationOptOutFactory.create()
    client.force_login(user)
    assert client.get(URL).context["form"][MEMBER_KIND].initial is True

    response = client.post(URL, {}, follow=True)
    assert response.redirect_chain == [(reverse("notifications:list"), 302)]
    assert "Your notification settings are saved." in response.content.decode()
    assert enabled_kinds(user) == set()
    assert client.get(URL).context["form"][MEMBER_KIND].initial is False

    client.post(URL, {MEMBER_KIND: "on"})
    assert enabled_kinds(user) == {MEMBER_KIND}
    assert NotificationOptOut.objects.get() == other


def test_members_have_no_switch_for_staff_kinds(client: Client) -> None:
    """Sending its name anyway does nothing."""
    user = UserFactory.create()
    client.force_login(user)
    assert list(client.get(URL).context["form"].fields) == [MEMBER_KIND]
    client.post(URL, {MEMBER_KIND: "on", STAFF_KIND: "on"})
    assert enabled_kinds(user) == {MEMBER_KIND}


def test_staff_have_a_switch_for_every_kind(client: Client) -> None:
    """They get the kinds that members get as well."""
    user = UserFactory.create(is_staff=True)
    client.force_login(user)
    assert list(client.get(URL).context["form"].fields) == [MEMBER_KIND, STAFF_KIND]
    client.post(URL, {MEMBER_KIND: "on"})
    assert enabled_kinds(user) == {MEMBER_KIND}
