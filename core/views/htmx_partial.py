"""Shared behaviour for pages that htmx updates in part (ADR 0004)."""

from typing import override

from django.http import HttpRequest, HttpResponse
from django.utils.cache import patch_vary_headers
from django.views.generic import View
from django.views.generic.base import TemplateResponseMixin

# htmx sends "partial" to update a region, and "full" for a page or for Back.
REQUEST_TYPE_HEADER = "HX-Request-Type"


class HtmxPartialMixin(TemplateResponseMixin, View):
    """Render only the template partial ``partial_name`` when htmx asks for part.

    Put it before the generic view: ``class Posts(HtmxPartialMixin, ListView)``.
    """

    partial_name: str

    def wants_partial(self) -> bool:
        """Return whether htmx asked for part of the page."""
        return self.request.headers.get(REQUEST_TYPE_HEADER) == "partial"

    @override
    def get_template_names(self) -> list[str]:
        """Return the partial's name for a partial request, else the page's."""
        names = super().get_template_names()
        if self.wants_partial():
            return [f"{name}#{self.partial_name}" for name in names]
        return names

    @override
    def dispatch(
        self,
        request: HttpRequest,
        *args: object,
        **kwargs: object,
    ) -> HttpResponse:
        """Vary on the header, so Back never shows a cached partial as a page."""
        response = super().dispatch(request, *args, **kwargs)
        patch_vary_headers(response, (REQUEST_TYPE_HEADER,))
        return response
