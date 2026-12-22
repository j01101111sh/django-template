"""Readiness endpoint: can this instance serve real traffic?"""

from http import HTTPStatus

from django.http import HttpRequest, JsonResponse
from django.utils.cache import add_never_cache_headers
from django.views import View

from core.services.readiness import run_readiness_checks


class ReadyzView(View):
    """Report each readiness check: 200 if all pass, otherwise 503."""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Run the checks and return their results as JSON."""
        results = run_readiness_checks()
        ready = all(result.ok for result in results)
        checks = {
            result.name: {"ok": True}
            if result.ok
            else {"ok": False, "reason": result.reason}
            for result in results
        }
        response = JsonResponse(
            {"status": "ok" if ready else "unavailable", "checks": checks},
            status=HTTPStatus.OK if ready else HTTPStatus.SERVICE_UNAVAILABLE,
        )
        add_never_cache_headers(response)
        return response
