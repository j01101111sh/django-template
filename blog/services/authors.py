"""Who may be the author of a post."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractUser
from django.db.models import QuerySet


def can_author_posts(user: AbstractUser) -> bool:
    """Return whether ``user`` may be a post's author: staff only."""
    return user.is_staff


def eligible_authors() -> QuerySet[AbstractUser]:
    """Return every user that ``can_author_posts`` accepts."""
    return get_user_model().objects.filter(is_staff=True)
