"""Middleware that hides the pages of features that are switched off."""

from collections.abc import Callable

from django.http import Http404, HttpRequest, HttpResponse

from core.services import features


class FeatureGateMiddleware:
    """Return 404 for a page whose feature is off, as if it did not exist."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Wrap ``get_response``, the next layer."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Pass the request on; ``process_view`` does the work."""
        return self.get_response(request)

    def process_view(
        self,
        request: HttpRequest,
        view_func: Callable[..., HttpResponse],
        view_args: tuple[object, ...],
        view_kwargs: dict[str, object],
    ) -> None:
        """Raise ``Http404`` if the matched URL belongs to a feature that is off."""
        match = request.resolver_match
        feature = features.feature_for(match) if match is not None else None
        if feature is not None and not features.is_enabled(feature.name):
            raise Http404("This feature is switched off.")
