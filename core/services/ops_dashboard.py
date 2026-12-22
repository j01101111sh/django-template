"""Access rule and panels of the operations dashboard at ``/ops/``.

Apps add panels with ``register_panel`` in their ``AppConfig.ready``. See
docs/operations-dashboard.md.
"""

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import AbstractUser, AnonymousUser
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.safestring import SafeString

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True, kw_only=True)
class OpsPanel:
    """One panel of the dashboard.

    Attributes:
        slug: Names the panel in its URL and its element's ``id``.
        title: The heading.
        template_name: Renders what goes below the heading.
        build: Returns the template's context. It runs on every page load and refresh.
        permission: What staff need to see it, such as ``blog.view_post``. Empty lets
            all staff see it.
        refresh_seconds: How often an open page asks for it again.
    """

    slug: str
    title: str
    template_name: str
    build: Callable[[], Mapping[str, object]]
    permission: str = ""
    refresh_seconds: int = 60


@dataclass(frozen=True, slots=True, kw_only=True)
class RenderedPanel:
    """A panel with its content as of ``updated_at``. ``body`` is ``None`` if it failed."""

    panel: OpsPanel
    body: SafeString | None
    updated_at: datetime


# By slug, in display order.
_panels: dict[str, OpsPanel] = {}


def register_panel(panel: OpsPanel) -> None:
    """Add ``panel`` below the ones already there. Adding it again changes nothing.

    Raises:
        ValueError: If a different panel has the same slug.
    """
    if _panels.setdefault(panel.slug, panel) != panel:
        raise ValueError(f"There is already an operations panel called {panel.slug}")


def can_view_ops_dashboard(user: AbstractBaseUser | AnonymousUser) -> bool:
    """Return whether ``user`` may open the dashboard: active staff only."""
    return isinstance(user, AbstractUser) and user.is_active and user.is_staff


def visible_panels(user: AbstractBaseUser | AnonymousUser) -> list[OpsPanel]:
    """Return the panels that ``user`` may see, in display order."""
    if not isinstance(user, AbstractUser) or not can_view_ops_dashboard(user):
        return []
    return [
        panel
        for panel in _panels.values()
        if not panel.permission or user.has_perm(panel.permission)
    ]


def render_panel(panel: OpsPanel, request: HttpRequest) -> RenderedPanel:
    """Build and render ``panel``. An error is logged, and leaves its body ``None``."""
    body: SafeString | None
    try:
        body = render_to_string(panel.template_name, dict(panel.build()), request)
    except Exception:  # One broken panel, whatever its error, must not hide the rest.
        logger.exception("The operations panel %s failed", panel.slug)
        body = None
    return RenderedPanel(panel=panel, body=body, updated_at=timezone.now())
