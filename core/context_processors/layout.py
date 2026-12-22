"""Context every page needs to render the base layout."""

from django.http import HttpRequest

from core.services.features import FEATURES
from core.services.runtime_settings import resolve_many


def layout(request: HttpRequest) -> dict[str, object]:
    """Add the site's display name, and which features are on."""
    settings = resolve_many(["SITE_NAME", *(f.setting_key for f in FEATURES)])
    return {
        "site_name": settings["SITE_NAME"].value,
        "features": {f.name: settings[f.setting_key].value for f in FEATURES},
    }
