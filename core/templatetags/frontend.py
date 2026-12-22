"""Template tags that link the built TypeScript and Tailwind bundle.

Usage::

    {% load frontend %}
    {% frontend_entry "frontend/src/styles/main.css" %}
    {% frontend_entry "frontend/src/main.ts" %}

The tags emit only external ``<script src>`` and ``<link href>`` elements, so
pages need no inline script or style.
"""

from django import template
from django.utils.html import format_html, format_html_join
from django.utils.safestring import SafeString

from core.services.frontend_manifest import asset_url, entry_assets

register = template.Library()


@register.simple_tag
def frontend_entry(name: str) -> SafeString:
    """Render the stylesheet, preload and module script tags for entry ``name``."""
    assets = entry_assets(name)
    tags = [
        *(
            format_html('<link rel="stylesheet" href="{}">', url)
            for url in assets.stylesheets
        ),
        *(
            format_html('<link rel="modulepreload" href="{}">', url)
            for url in assets.preloads
        ),
        *(
            format_html('<script type="module" src="{}"></script>', url)
            for url in assets.scripts
        ),
    ]
    # Each tag is already escaped by format_html, so "{}" passes it through.
    return format_html_join("\n", "{}", ((tag,) for tag in tags))


@register.simple_tag
def frontend_blocking_script(name: str) -> SafeString:
    """Render a script that runs before the page is drawn.

    Module scripts wait for the whole document. Use this only for a small entry
    that would otherwise make the page flash, and that imports nothing.
    """
    return format_html('<script src="{}"></script>', asset_url(name))


@register.simple_tag
def frontend_asset(name: str) -> str:
    """Return the static URL of the built file for manifest entry ``name``."""
    return asset_url(name)
