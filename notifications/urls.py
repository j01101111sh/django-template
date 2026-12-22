"""URL routes for notifications."""

from django.urls import path

from notifications.views import (
    NotificationDeleteView,
    NotificationListView,
    NotificationOpenView,
    NotificationReadAllView,
    NotificationReadView,
    NotificationSettingsView,
)

app_name = "notifications"

urlpatterns = [
    path("", NotificationListView.as_view(), name="list"),
    path("settings/", NotificationSettingsView.as_view(), name="settings"),
    path("read/", NotificationReadAllView.as_view(), name="read_all"),
    path("<int:pk>/open/", NotificationOpenView.as_view(), name="open"),
    path("<int:pk>/read/", NotificationReadView.as_view(), name="read"),
    path("<int:pk>/delete/", NotificationDeleteView.as_view(), name="delete"),
]
