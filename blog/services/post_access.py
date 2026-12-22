"""Who may see and edit posts."""

from django.contrib.auth.models import AbstractUser, AnonymousUser
from django.db.models import QuerySet

from blog.models import Post


def can_edit_posts(user: AbstractUser | AnonymousUser) -> bool:
    """Return whether to offer ``user`` the edit link: staff only."""
    return user.is_staff


def visible_posts(user: AbstractUser | AnonymousUser) -> QuerySet[Post]:
    """Return the posts ``user`` may read: drafts are for staff only."""
    if user.is_staff:
        return Post.objects.all()
    return Post.objects.filter(is_published=True)
