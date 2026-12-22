"""Tests for the user admin."""

import secrets

from django.test import TestCase
from django.urls import reverse

from accounts.models import AccountEvent, AccountEventKind, User
from accounts.tests.factories import DEFAULT_PASSWORD, UserFactory


class UserAdminTests(TestCase):
    """The page where staff change a user."""

    def test_change_page_edits_profile_and_links_to_password(self) -> None:
        """Staff can edit the profile fields and reach the password form."""
        staff = UserFactory.create(is_staff=True, is_superuser=True)
        user = UserFactory.create()
        self.client.force_login(staff)
        url = reverse("admin:accounts_user_change", args=[user.pk])

        page = self.client.get(url)
        self.assertContains(page, 'name="bio"')
        self.assertContains(page, "../password/")

        response = self.client.post(
            url,
            {
                "username": user.username,
                "bio": "Edited by staff",
                "is_active": "on",
                "date_joined_0": "2026-01-02",
                "date_joined_1": "03:04:05",
            },
        )
        assert response.status_code == 302
        user.refresh_from_db()
        assert user.bio == "Edited by staff"
        assert user.check_password(DEFAULT_PASSWORD)

    def test_staff_add_a_user(self) -> None:
        """The add page works, with the profile fields on it."""
        staff = UserFactory.create(is_staff=True, is_superuser=True)
        self.client.force_login(staff)
        url = reverse("admin:accounts_user_add")
        self.assertContains(self.client.get(url), 'name="bio"')

        password = secrets.token_urlsafe(16)
        response = self.client.post(
            url,
            {
                "username": "added",
                "usable_password": "true",  # nosec B105  # a yes or no
                "password1": password,
                "password2": password,
                "email": "added@example.com",
            },
        )
        assert response.status_code == 302
        assert User.objects.get(username="added").check_password(password)

    def test_password_changes_and_deletions_name_the_staff_member(self) -> None:
        """The audit log tells who changed or deleted someone else's account."""
        staff = UserFactory.create(is_staff=True, is_superuser=True)
        users = [UserFactory.create() for _ in range(3)]
        self.client.force_login(staff)
        url = reverse("admin:auth_user_password_change", args=[users[0].pk])
        password = secrets.token_urlsafe(16)
        self.client.post(url, {"password1": password, "password2": "different"})
        self.client.post(
            url,
            {
                "password1": password,
                "password2": password,
                "usable_password": "true",  # nosec B105  # a yes or no
            },
        )
        self.client.post(
            reverse("admin:accounts_user_delete", args=[users[0].pk]),
            {"post": "yes"},
        )
        self.client.post(
            reverse("admin:accounts_user_changelist"),
            {
                "action": "delete_selected",
                "_selected_action": [users[1].pk, users[2].pk],
                "post": "yes",
            },
        )
        events = AccountEvent.objects.filter(actor=staff).order_by("pk")
        assert [(event.kind, event.user_id) for event in events] == [
            (AccountEventKind.PASSWORD_CHANGED, users[0].pk),
            (AccountEventKind.DELETED, users[0].pk),
            (AccountEventKind.DELETED, users[1].pk),
            (AccountEventKind.DELETED, users[2].pk),
        ]
