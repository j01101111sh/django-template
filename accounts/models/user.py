"""The project's user model."""

from typing import override

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse


class User(AbstractUser):
    """A person who can sign in, with extra profile fields for public display.

    Refer to it through ``settings.AUTH_USER_MODEL`` or ``get_user_model()``,
    never Django's default ``auth.User``.
    """

    bio = models.TextField(
        blank=True,
        help_text="A short bio about yourself.",
    )
    location = models.CharField(
        max_length=100,
        blank=True,
        help_text="Where you are from.",
    )
    website = models.URLField(
        blank=True,
        help_text="A link to your personal website or blog.",
    )
    is_test_user = models.BooleanField(
        default=False,
        help_text="Designates whether this user is a test user.",
    )

    def get_absolute_url(self) -> str:
        """Return the address of the user's public profile."""
        return reverse("user_detail", kwargs={"username": self.username})

    @override
    def __str__(self) -> str:
        """Return the username."""
        return self.username
