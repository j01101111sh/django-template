"""The unread count that the header shows on every page."""

from django.http import HttpRequest
from django.utils.functional import SimpleLazyObject

from notifications.services.inbox import unread_count


def unread_notifications(request: HttpRequest) -> dict[str, object]:
    """Add the number of unread notifications, counted only if a template uses it."""
    return {
        "unread_notifications": SimpleLazyObject(lambda: unread_count(request.user)),
    }
