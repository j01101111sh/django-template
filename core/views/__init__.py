"""Views for ``core``."""

from .healthz import HealthzView
from .readyz import ReadyzView
from .splash import SplashView
from .ui_kit import UiKitView

__all__ = ["HealthzView", "ReadyzView", "SplashView", "UiKitView"]
