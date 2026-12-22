"""Tests for signing up."""

import pytest
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import UserFactory


@pytest.mark.usefixtures("open_registration")
class SignUpViewTests(TestCase):
    """The sign-up page and the log entry for new users."""

    def test_user_creation_logging(self) -> None:
        """Test that user creation triggers a log message via signals."""
        with self.assertLogs("accounts.signals", level="INFO") as cm:
            _ = UserFactory.create(
                username="signal_test_user",
            )
            assert any(
                "User created (signal): signal_test_user" in o for o in cm.output
            )

    def test_signup_page_renders(self) -> None:
        """Test that the signup page renders correctly."""
        response = self.client.get(reverse("signup"))
        assert response.status_code == 200
        self.assertTemplateUsed(response, "registration/signup.html")
        self.assertContains(response, "Sign Up")

    def test_signup_successful(self) -> None:
        """Test that a user can sign up successfully."""
        url = reverse("signup")
        data = {
            "username": "new_signup_user",
            "email": "new@example.com",
            # Django's UserCreationForm requires two password fields
            "password1": "ComplexPass123!",
            "password2": "ComplexPass123!",
            "bio": "New adventurer",
            "location": "The Shire",
            "website": "http://shire.com",
        }
        response = self.client.post(url, data)

        # Should redirect to login page upon success
        self.assertRedirects(response, reverse("login"))

        # Verify user was created
        User = get_user_model()
        assert User.objects.filter(username="new_signup_user").exists()
