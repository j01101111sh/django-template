"""Tests for the user admin."""

from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import UserFactory


class UserAdminTests(TestCase):
    """The page where staff change a user."""

    def test_change_page_edits_profile_and_links_to_password(self) -> None:
        """Staff can edit the profile fields and reach the password form."""
        staff, _ = UserFactory.create(is_staff=True, is_superuser=True)
        user, password = UserFactory.create()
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
        assert user.check_password(password)
