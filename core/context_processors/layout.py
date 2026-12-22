"""Context every page needs to render the base layout."""

from django.conf import settings
from django.http import HttpRequest


def layout(request: HttpRequest) -> dict[str, str]:
    """Add the site's display name."""
    return {"site_name": settings.SITE_NAME}
