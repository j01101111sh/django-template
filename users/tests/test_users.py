"""Tests for the user model, sign-up and login."""

import secrets

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from config.tests.factories import UserFactory


class CustomUserModelTests(TestCase):
    """The custom user model."""

    def test_create_user(self) -> None:
        """Test that a user can be created with a username and password."""
        user, _ = UserFactory.create(
            username="testuser",
        )
        assert user.username == "testuser"
        assert user.is_active
        assert not user.is_staff
        assert not user.is_superuser

    def test_create_superuser(self) -> None:
        """Test that a superuser can be created."""
        User = get_user_model()
        admin_user = User.objects.create_superuser(
            username="adminuser",
            password=secrets.token_urlsafe(16),
            email=None,
        )
        assert admin_user.username == "adminuser"
        assert admin_user.is_active
        assert admin_user.is_staff
        assert admin_user.is_superuser

    def test_profile_fields(self) -> None:
        """Test that custom profile fields can be saved."""
        user, _ = UserFactory.create(
            bio="I love mystery movies.",
            location="Baker Street",
            website="https://example.com",
        )
        assert user.bio == "I love mystery movies."
        assert user.location == "Baker Street"
        assert user.website == "https://example.com"

    def test_test_user_flag(self) -> None:
        """Test the is_test_user flag."""
        # Test default is False
        user_normal, _ = UserFactory.create()
        assert not user_normal.is_test_user

        # Test setting to True
        user_test, _ = UserFactory.create(
            is_test_user=True,
        )
        assert user_test.is_test_user

    def test_string_representation(self) -> None:
        """Test the model's string representation uses the username."""
        user, _ = UserFactory.create(
            username="testuser2",
        )
        assert str(user) == "testuser2"


class SignUpViewTests(TestCase):
    """The sign-up page and the log entry for new users."""

    def test_user_creation_logging(self) -> None:
        """Test that user creation triggers a log message via signals."""
        with self.assertLogs("users.signals", level="INFO") as cm:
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


class LoginViewTests(TestCase):
    """The login page."""

    def test_login_page_renders(self) -> None:
        """Test that the login page renders correctly."""
        response = self.client.get(reverse("login"))
        assert response.status_code == 200
        self.assertTemplateUsed(response, "registration/login.html")
        self.assertContains(response, "Log In")

    def test_login_successful(self) -> None:
        """Test that a user can log in with valid credentials."""
        # Create a user using the factory
        user, password = UserFactory.create(username="login_user")

        url = reverse("login")
        data = {
            "username": user.username,
            "password": password,
        }
        response = self.client.post(url, data)

        # Should redirect to LOGIN_REDIRECT_URL (default "/")
        self.assertRedirects(response, "/")

        # Check that the user is authenticated in the session
        assert int(self.client.session["_auth_user_id"]) == user.pk

    def test_login_failure(self) -> None:
        """Test that login fails with invalid credentials."""
        user, _ = UserFactory.create(username="fail_user")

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
