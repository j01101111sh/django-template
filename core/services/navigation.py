"""The main navigation, shown in the header and in the menu on small screens."""

from collections.abc import Mapping
from dataclasses import dataclass

from django.urls import NoReverseMatch, reverse


@dataclass(frozen=True, slots=True, kw_only=True)
class NavEntry:
    """A configured link, before its URL is resolved."""

    label: str
    url_name: str
    # Name of the feature (core.services.features) that must be on for the link.
    feature: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class NavItem:
    """A resolved link, ready for a template."""

    label: str
    url: str
    current: bool


# The site's sections, in display order.
PRIMARY_NAV: tuple[NavEntry, ...] = (
    NavEntry(label="Home", url_name="splash"),
    NavEntry(
        label="Announcements",
        url_name="blog:post_list",
        feature="announcements",
    ),
)


def is_current(url: str, path: str) -> bool:
    """Return whether ``path`` is the page at ``url`` or a page below it.

    ``/`` only matches itself, otherwise it would mark every page current.
    """
    if url == "/":
        return path == "/"
    return path == url or path.startswith(url.rstrip("/") + "/")


def build_nav(
    path: str,
    features: Mapping[str, object],
    entries: tuple[NavEntry, ...] = PRIMARY_NAV,
) -> list[NavItem]:
    """Resolve ``entries`` into links, marking the one that contains ``path``.

    Leaves out an entry whose feature is off in ``features``, or whose URL name
    does not exist, so that removing an app cannot break every page.
    """
    items: list[NavItem] = []
    for entry in entries:
        if entry.feature and not features.get(entry.feature):
            continue
        try:
            url = reverse(entry.url_name)
        except NoReverseMatch:
            continue
        items.append(
            NavItem(label=entry.label, url=url, current=is_current(url, path)),
        )
    return items
