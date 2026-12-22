"""Views for the notifications app."""

from .actions import (
    NotificationDeleteView,
    NotificationOpenView,
    NotificationReadAllView,
    NotificationReadView,
)
from .notification_list import NotificationListView
from .settings import NotificationSettingsView

__all__ = [
    "NotificationDeleteView",
    "NotificationListView",
    "NotificationOpenView",
    "NotificationReadAllView",
    "NotificationReadView",
    "NotificationSettingsView",
]
