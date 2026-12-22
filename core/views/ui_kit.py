"""The UI kit page."""

from typing import Any, override

from django.contrib.auth.mixins import UserPassesTestMixin
from django.views.generic import TemplateView

from core.services.ui_kit import build_samples, can_view_ui_kit
from core.views.htmx_partial import HtmxPartialMixin


class UiKitView(UserPassesTestMixin, HtmxPartialMixin, TemplateView):
    """Show staff every shared component with sample data.

    Anonymous visitors are sent to log in; other users get a 403.
    """

    template_name = "core/ui_kit.html"
    partial_name = "sample_table"

    @override
    def test_func(self) -> bool:
        """Ask the access service."""
        return can_view_ui_kit(self.request.user)

    @override
    def get_context_data(self, **kwargs: object) -> dict[str, Any]:
        """Add the samples."""
        context = super().get_context_data(**kwargs)
        samples = build_samples(self.request.GET)
        context.update(
            table=samples.table,
            page_obj=samples.page,
            empty_table=samples.empty_table,
            sample_toasts=samples.toasts,
        )
        return context
