"""The operations dashboard, and the URL that each of its panels refreshes from."""

from typing import Any, override

from django.contrib.auth.mixins import UserPassesTestMixin
from django.http import Http404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

from core.services.ops_dashboard import (
    OpsPanel,
    can_view_ops_dashboard,
    render_panel,
    visible_panels,
)
from core.views.htmx_partial import HtmxPartialMixin


@method_decorator(never_cache, name="dispatch")
class OpsDashboardView(UserPassesTestMixin, HtmxPartialMixin, TemplateView):
    """Show staff every panel they may see.

    Anonymous visitors are sent to log in; other users get a 403.
    """

    template_name = "core/ops_dashboard.html"
    partial_name = "ops_panels"

    @override
    def test_func(self) -> bool:
        """Ask the access service."""
        return can_view_ops_dashboard(self.request.user)

    def get_panels(self) -> list[OpsPanel]:
        """Return the panels this response needs."""
        return visible_panels(self.request.user)

    @override
    def get_context_data(self, **kwargs: object) -> dict[str, Any]:
        """Render the panels."""
        context = super().get_context_data(**kwargs)
        context["panels"] = [
            render_panel(panel, self.request) for panel in self.get_panels()
        ]
        return context


class OpsPanelView(OpsDashboardView):
    """Return one panel to htmx.

    Anything else gets the whole dashboard. Logging in again after a session ended on
    an open dashboard leads here.
    """

    @override
    def get_panels(self) -> list[OpsPanel]:
        """Return the panel in the URL, or all of them for a whole page.

        Raises:
            Http404: If there is no such panel, or the user may not see it.
        """
        panels = super().get_panels()
        named = [panel for panel in panels if panel.slug == self.kwargs["slug"]]
        if not named:
            raise Http404("There is no such panel.")
        return named if self.wants_partial() else panels
