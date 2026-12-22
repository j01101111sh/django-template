"""Tests for editing a profile."""

from typing import override

from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import DEFAULT_PASSWORD, UserFactory


class ProfileEditViewTests(TestCase):
    """The profile edit page."""

    @override
    def setUp(self) -> None:
        """Create the user whose profile is edited."""
        self.user = UserFactory.create()
        self.url = reverse("profile_edit")

    def test_redirect_if_not_logged_in(self) -> None:
        """Test that unauthenticated users are redirected to the login page."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_page_renders_for_logged_in_user(self) -> None:
        """Test that the profile edit page renders correctly for authenticated users."""
        self.client.login(username=self.user.username, password=DEFAULT_PASSWORD)
        response = self.client.get(self.url)

        assert response.status_code == 200
        self.assertTemplateUsed(response, "accounts/user_edit.html")
        self.assertContains(response, "Bio")  # Check for form field label
        self.assertContains(response, self.user.bio)  # Check pre-filled data

    def test_page_shows_nothing_about_the_password(self) -> None:
        """The admin's read-only password field stays out of the profile form."""
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        assert list(response.context["form"].fields) == ["bio", "location", "website"]
        self.assertNotContains(response, self.user.password)
        self.assertNotContains(response, 'name="password"')

    def test_update_profile_success(self) -> None:
        """Test that a user can successfully update their profile."""
        self.client.login(username=self.user.username, password=DEFAULT_PASSWORD)

        data = {
            "bio": "Updated bio content.",
            "location": "New Location, NY",
            "website": "https://updated-site.com",
        }
        response = self.client.post(self.url, data)

        # The view redirects back to the same page (success_url = reverse_lazy("profile_edit"))
        self.assertRedirects(response, self.url)

        # Reload user from DB to verify changes
        self.user.refresh_from_db()
        assert self.user.bio == "Updated bio content."
        assert self.user.location == "New Location, NY"
        assert self.user.website == "https://updated-site.com"

        # Check for success message
        messages = list(get_messages(response.wsgi_request))
        assert len(messages) == 1
        assert str(messages[0]) == "Your profile has been updated successfully."

    def test_update_profile_invalid_url(self) -> None:
        """Test that invalid data (e.g. bad URL) prevents update and shows errors."""
        self.client.login(username=self.user.username, password=DEFAULT_PASSWORD)

        old_bio = self.user.bio
        data = {
            "bio": "This should not save",
            "location": "Nowhere",
            "website": "not-a-valid-url",  # Invalid URL format
        }
        response = self.client.post(self.url, data)

        # Should return 200 (re-render form) instead of redirect
        assert response.status_code == 200

        form = response.context["form"]
        assert form.errors
        assert "website" in form.errors
        assert form.errors["website"] == ["Enter a valid URL."]

        # Verify DB was NOT updated
        self.user.refresh_from_db()
        assert self.user.bio == old_bio
