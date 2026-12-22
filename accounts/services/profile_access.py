"""Who may edit a profile."""

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import AnonymousUser


def can_edit_profile(
    user: AbstractBaseUser | AnonymousUser,
    profile: AbstractBaseUser,
) -> bool:
    """Return whether ``user`` may edit ``profile``: only their own."""
    return user == profile
