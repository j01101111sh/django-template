"""Views for ``core``."""

from .healthz import HealthzView
from .ops_dashboard import OpsDashboardView, OpsPanelView
from .readyz import ReadyzView
from .splash import SplashView
from .ui_kit import UiKitView

__all__ = [
    "HealthzView",
    "OpsDashboardView",
    "OpsPanelView",
    "ReadyzView",
    "SplashView",
    "UiKitView",
]
