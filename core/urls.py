"""URL routes for ``core``."""

from django.urls import path

from .views import (
    SplashView,
    UiKitView,
)

urlpatterns = [
    path("", SplashView.as_view(), name="splash"),
    path("ui-kit/", UiKitView.as_view(), name="ui_kit"),
]
