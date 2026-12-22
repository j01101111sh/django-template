"""Tests for logging in."""

import secrets

from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import DEFAULT_PASSWORD, UserFactory


class LoginViewTests(TestCase):
    """The login page."""

    def test_login_page_renders(self) -> None:
        """Test that the login page renders correctly."""
        response = self.client.get(reverse("login"))
        assert response.status_code == 200
        self.assertTemplateUsed(response, "registration/login.html")
        self.assertContains(response, "Log In")

    def test_login_page_shows_the_site_name(self) -> None:
        """The page has the site's name, not the host that Django would show."""
        response = self.client.get(reverse("login"))
        self.assertContains(response, "Log In - Django Template")

    def test_login_successful(self) -> None:
        """Test that a user can log in with valid credentials."""
        # Create a user using the factory
        user = UserFactory.create(username="login_user")

        url = reverse("login")
        data = {
            "username": user.username,
            "password": DEFAULT_PASSWORD,
        }
        response = self.client.post(url, data)

        # Should redirect to LOGIN_REDIRECT_URL (default "/")
        self.assertRedirects(response, "/")

        # Check that the user is authenticated in the session
        assert int(self.client.session["_auth_user_id"]) == user.pk

    def test_login_failure(self) -> None:
        """Test that login fails with invalid credentials."""
        user = UserFactory.create(username="fail_user")

        url = reverse("login")
        data = {
            "username": user.username,
            "password": secrets.token_urlsafe(16),
        }
        response = self.client.post(url, data)

        # Should return 200 (re-render form) instead of redirect
        assert response.status_code == 200
        self.assertTemplateUsed(response, "registration/login.html")

        # Ensure user is NOT logged in
        assert "_auth_user_id" not in self.client.session
