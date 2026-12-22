"""Who may edit a profile."""

from django.contrib.auth.models import AbstractUser, AnonymousUser


def can_edit_profile(
    user: AbstractUser | AnonymousUser,
    profile: AbstractUser,
) -> bool:
    """Return whether ``user`` may edit ``profile``: only their own."""
    return user == profile
