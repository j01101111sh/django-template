"""URL routes for ``core``."""

from django.urls import path

from .views import (
    OpsDashboardView,
    OpsPanelView,
    SplashView,
    UiKitView,
)

urlpatterns = [
    path("", SplashView.as_view(), name="splash"),
    path("ui-kit/", UiKitView.as_view(), name="ui_kit"),
    path("ops/", OpsDashboardView.as_view(), name="ops_dashboard"),
    path("ops/panels/<slug:slug>/", OpsPanelView.as_view(), name="ops_panel"),
]
