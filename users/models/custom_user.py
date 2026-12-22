"""The project's user model."""

import logging
from typing import override

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse

logger = logging.getLogger(__name__)


class CustomUser(AbstractUser):
    """Custom user model.

    Includes additional profile fields for public display.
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
        """Return the URL of the user's profile page."""
        return reverse("user_detail", kwargs={"username": self.username})

    @override
    def __str__(self) -> str:
        """Return the username."""
        return self.username
