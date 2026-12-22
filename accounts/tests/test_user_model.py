"""Tests for the user model."""

import secrets

from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.tests.factories import UserFactory


class UserModelTests(TestCase):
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
