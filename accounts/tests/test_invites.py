"""Tests for invite links and their admin pages."""

import re
import secrets
import threading
from datetime import timedelta

import pytest
import time_machine
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.db import connection
from django.test import Client, RequestFactory
from django.urls import reverse

from accounts.models import AccountEvent, AccountEventKind, Invite, User
from accounts.services.invites import (
    InvalidInviteError,
    InviteStatus,
    invite_status,
    issue_invite,
    redeem_invite,
    revoke_invites,
)
from accounts.tests.factories import InviteFactory, UserFactory
from core.log.redaction import redact
from core.services import runtime_settings

pytestmark = pytest.mark.django_db

LISTING = "admin:accounts_invite_changelist"
ADD = "admin:accounts_invite_add"
DOES_NOT_WORK = "This Link Does Not Work"


def staff_user(*codenames: str) -> User:
    """Return a member of staff with these permissions, who is no superuser."""
    staff = UserFactory.create(is_staff=True)
    staff.user_permissions.add(*Permission.objects.filter(codename__in=codenames))
    return User.objects.get(pk=staff.pk)


def make_link(*, max_uses: int | None = 1, days: int = 7) -> str:
    """Create an invite and return its path, which is what the test client takes."""
    url = issue_invite(
        Invite(max_uses=max_uses),
        actor=staff_user("add_invite"),
        lifetime=timedelta(days=days),
        request=RequestFactory().get("/"),
    )
    return url.removeprefix("http://localhost:8000")


def join(client: Client, path: str, username: str) -> int:
    """Create an account on an invite's page, and return the status code."""
    password = secrets.token_urlsafe(16)
    return client.post(
        path,
        {"username": username, "password1": password, "password2": password},
    ).status_code


def test_a_link_for_one_account_works_once(client: Client) -> None:
    """A form with a mistake does not use it up."""
    path = make_link()
    page = client.get(path)
    assert page.status_code == 200
    assert "no-store" in page.headers["Cache-Control"]
    assert join(client, path, "not valid!") == 200
    assert join(client, path, "ada") == 302
    user = User.objects.get(username="ada")
    assert (user.is_staff, user.is_superuser) == (False, False)
    assert invite_status(Invite.objects.get()) is InviteStatus.USED_UP
    assert join(client, path, "bob") == 404
    assert not User.objects.filter(username="bob").exists()


@pytest.mark.parametrize(
    ("max_uses", "codes"),
    [(2, [302, 302, 404]), (None, [302] * 3)],
)
def test_a_link_can_serve_several_people(
    client: Client,
    max_uses: int | None,
    codes: list[int],
) -> None:
    """Up to its number of accounts, or without a limit."""
    path = make_link(max_uses=max_uses)
    assert [join(client, path, name) for name in ("a1", "a2", "a3")] == codes
    assert Invite.objects.get().use_count == codes.count(302)


def test_a_link_expires(client: Client, clock: time_machine.Traveller) -> None:
    """It works until the last moment, and not after it."""
    path = make_link(days=1)
    clock.shift(timedelta(hours=23, minutes=59))
    assert client.get(path).status_code == 200
    clock.shift(timedelta(minutes=1))
    assert DOES_NOT_WORK in client.get(path).content.decode()
    assert join(client, path, "late") == 404
    assert invite_status(Invite.objects.get()) is InviteStatus.EXPIRED


def test_every_bad_link_gets_the_same_answer(client: Client) -> None:
    """The page does not tell a revoked link from one that never existed."""
    path = make_link()
    Invite.objects.update(revoked_at="2026-01-01T00:00Z")
    pages = [client.get(path), client.get(reverse("invite", args=["made-up"]))]
    assert [page.status_code for page in pages] == [404, 404]
    assert all(DOES_NOT_WORK in page.content.decode() for page in pages)


def test_links_work_when_open_and_not_when_disabled(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Disabling registration stops invites too, without using them up."""
    path = make_link()
    monkeypatch.setenv("REGISTRATION_MODE", "disabled")
    assert client.get(path).status_code == 403
    assert join(client, path, "ada") == 403
    monkeypatch.setenv("REGISTRATION_MODE", "open")
    assert join(client, path, "ada") == 302


def test_a_link_used_up_while_the_form_was_open(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The last check is made when the account is saved."""
    monkeypatch.setattr("accounts.views.invite.invite_works", lambda _: True)
    assert join(client, reverse("invite", args=["gone"]), "ada") == 404
    assert not User.objects.exists()


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="SQLite allows one writer at a time",
)
@pytest.mark.django_db(transaction=True)
def test_two_people_cannot_take_the_last_use() -> None:
    """Of two simultaneous sign-ups, one creates an account."""
    token = make_link().split("/")[-2]
    barrier = threading.Barrier(2)
    results: list[str] = []

    def redeem(username: str) -> None:
        """Use the link at the same moment as the other thread."""
        try:
            barrier.wait(10)
            redeem_invite(token, User(username=username))
            results.append("created")
        except InvalidInviteError:
            results.append("refused")
        finally:
            connection.close()

    threads = [threading.Thread(target=redeem, args=[name]) for name in ("a", "b")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert sorted(results) == ["created", "refused"]
    assert User.objects.filter(username__in=["a", "b"]).count() == 1


def test_the_token_is_neither_saved_nor_logged(
    client: Client,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The database has a hash, and Django's own request log is masked."""
    path = make_link()
    token = path.split("/")[-2]
    assert len(token) >= 43
    assert token not in str(Invite.objects.values().get())
    assert join(client, path, "ada") == 302
    assert client.get(path).status_code == 404
    assert "Invite used" in caplog.text
    # Django logs the address of a page that answers 404. The console masks it.
    assert token not in redact(caplog.text)


def test_staff_create_a_link_in_the_admin(client: Client) -> None:
    """The link is shown once, works, and the audit log names who made it."""
    staff = staff_user("add_invite", "view_invite")
    client.force_login(staff)
    assert client.get(reverse(ADD)).status_code == 200
    response = client.post(
        reverse(ADD),
        {"note": "Book club", "max_uses": "3", "lifetime": "30"},
        follow=True,
    )
    text = response.content.decode()
    found = re.search(r"http://localhost:8000(/\S+/invite/[^\s<]+)", text)
    assert found is not None
    assert found[1] not in client.get(reverse(LISTING)).content.decode()

    invite = Invite.objects.get()
    assert (invite.note, invite.max_uses, invite.created_by) == ("Book club", 3, staff)
    assert invite.expires_at - invite.created_at > timedelta(days=29)
    event = AccountEvent.objects.get(kind=AccountEventKind.INVITE_CREATED)
    assert (event.user_id, event.actor_id) == (None, staff.pk)
    assert join(Client(), found[1], "ada") == 302


def test_the_admin_refuses_a_link_for_no_accounts(admin_client: Client) -> None:
    """Zero is a mistake; an empty field means no limit."""
    data = {"note": "", "max_uses": "0", "lifetime": "7"}
    assert admin_client.post(reverse(ADD), data).status_code == 200
    assert not Invite.objects.exists()
    data["max_uses"] = ""
    assert admin_client.post(reverse(ADD), data).status_code == 302
    assert Invite.objects.get().max_uses is None


def test_the_admin_warns_when_registration_is_disabled(admin_client: Client) -> None:
    """Otherwise staff would pass on a link that does not work."""
    runtime_settings.save("REGISTRATION_MODE", "disabled")
    response = admin_client.post(
        reverse(ADD),
        {"note": "", "max_uses": "1", "lifetime": "7"},
        follow=True,
    )
    assert "the link does not work until" in response.content.decode()


def test_staff_revoke_a_link(client: Client) -> None:
    """Revoking twice records it once, and the page about it stays."""
    path = make_link()
    invite = Invite.objects.get()
    staff = staff_user("change_invite")
    client.force_login(staff)
    for count in (1, 0):
        response = client.post(
            reverse(LISTING),
            {"action": "revoke", "_selected_action": [invite.pk]},
            follow=True,
        )
        assert f"Invites revoked: {count}." in response.content.decode()
    assert Client().get(path).status_code == 404
    event = AccountEvent.objects.get(kind=AccountEventKind.INVITE_REVOKED)
    assert event.actor_id == staff.pk
    page = client.get(reverse("admin:accounts_invite_change", args=[invite.pk]))
    assert "Revoked" in page.content.decode()


def test_permissions_in_the_admin(client: Client) -> None:
    """Being staff is not enough, and nobody edits an invite."""
    invite = InviteFactory.create()
    change = reverse("admin:accounts_invite_change", args=[invite.pk])

    client.force_login(staff_user())
    assert client.get(reverse(LISTING)).status_code == 403
    assert client.get(reverse(ADD)).status_code == 403

    client.force_login(staff_user("view_invite"))
    page = client.get(reverse(LISTING)).content.decode()
    assert "Revoke selected" not in page
    assert client.get(reverse(ADD)).status_code == 403

    client.force_login(UserFactory.create(is_staff=True, is_superuser=True))
    assert client.post(change, {"note": "x"}).status_code == 403

    for visitor in (Client(), Client()):
        assert visitor.get(reverse(LISTING)).status_code == 302
        visitor.force_login(UserFactory.create())


def test_the_services_check_permissions_themselves() -> None:
    """Whoever calls them. A permission without staff status is not enough."""
    request = RequestFactory().get("/")
    member = staff_user("add_invite", "change_invite")
    member.is_staff = False
    with pytest.raises(PermissionDenied, match="may not create"):
        issue_invite(Invite(), actor=member, lifetime=timedelta(1), request=request)
    with pytest.raises(PermissionDenied, match="may not revoke"):
        revoke_invites(Invite.objects.all(), actor=member, request=request)
    assert not Invite.objects.exists()


def test_an_invite_outlives_its_creator() -> None:
    """Deleting an account does not break the links it gave out."""
    creator = UserFactory.create()
    invite = InviteFactory.create(created_by=creator, note="Book club")
    creator.delete()
    invite.refresh_from_db()
    assert invite.created_by is None
    assert invite_status(invite) is InviteStatus.ACTIVE
    assert str(invite) == f"Invite {invite.pk} (Book club)"
