"""Context every page needs to render the base layout."""

from django.http import HttpRequest

from config.runtime_settings import RegistrationMode
from core.services.features import FEATURES
from core.services.navigation import build_nav
from core.services.runtime_settings import resolve_many


def layout(request: HttpRequest) -> dict[str, object]:
    """Add the site's display name, which features are on, and the links."""
    settings = resolve_many(
        ["SITE_NAME", "REGISTRATION_MODE", *(f.setting_key for f in FEATURES)],
    )
    features = {f.name: settings[f.setting_key].value for f in FEATURES}
    return {
        "site_name": settings["SITE_NAME"].value,
        "features": features,
        "signup_open": settings["REGISTRATION_MODE"].value == RegistrationMode.OPEN,
        "primary_nav": build_nav(request.path, features),
    }
