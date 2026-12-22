"""Context every page needs to render the base layout."""

from django.http import HttpRequest

from core.services.build_info import get_build_info
from core.services.features import FEATURES
from core.services.navigation import build_nav
from core.services.runtime_settings import resolve_many


def layout(request: HttpRequest) -> dict[str, object]:
    """Add the site's name, its version, which features are on, and the navigation."""
    settings = resolve_many(["SITE_NAME", *(f.setting_key for f in FEATURES)])
    features = {f.name: settings[f.setting_key].value for f in FEATURES}
    return {
        "site_name": settings["SITE_NAME"].value,
        "build_info": get_build_info(),
        "features": features,
        "primary_nav": build_nav(request.path, features),
    }
