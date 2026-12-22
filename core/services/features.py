"""Optional features that staff can switch off.

Each one is a boolean runtime setting. While it is off, ``FeatureGateMiddleware``
returns 404 for its pages, and templates hide its links by checking
``features.<name>``. Nothing it has saved is deleted.
"""

from dataclasses import dataclass

from django.urls import ResolverMatch

from core.services import runtime_settings


@dataclass(frozen=True, slots=True, kw_only=True)
class Feature:
    """A feature, the setting that switches it, and the pages it owns."""

    name: str
    setting_key: str
    # URL names such as "blog:post_list", or "blog:*" for a whole namespace.
    urls: frozenset[str]


FEATURES: tuple[Feature, ...] = (
    Feature(
        name="announcements",
        setting_key="FEATURE_ANNOUNCEMENTS",
        urls=frozenset({"blog:*"}),
    ),
    Feature(
        name="notifications",
        setting_key="FEATURE_NOTIFICATIONS",
        urls=frozenset({"notifications:*"}),
    ),
)


def is_enabled(name: str) -> bool:
    """Return whether the feature called ``name`` is on."""
    feature = next(feature for feature in FEATURES if feature.name == name)
    return runtime_settings.get_bool(feature.setting_key)


def feature_for(match: ResolverMatch) -> Feature | None:
    """Return the feature that owns a matched URL, or ``None`` if none does."""
    names = {match.view_name, f"{match.namespace}:*"}
    return next((feature for feature in FEATURES if feature.urls & names), None)
