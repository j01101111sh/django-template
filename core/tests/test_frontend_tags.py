"""Tests for the ``frontend`` template tags."""

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.template import Context, Template

from core.services.frontend_manifest import FrontendManifestError


def render(source: str) -> str:
    """Render ``source`` with the ``frontend`` library loaded."""
    return Template("{% load frontend %}" + source).render(Context())


def test_entry_renders_script() -> None:
    """A script entry renders stylesheets, then preloads, then the module."""
    assert render('{% frontend_entry "frontend/src/main.ts" %}').splitlines() == [
        '<link rel="stylesheet" href="/static/dist/assets/main-Cq9aA1bB.css">',
        '<link rel="stylesheet" href="/static/dist/assets/shared-Kk2LmN3o.css">',
        '<link rel="modulepreload" href="/static/dist/assets/shared-Bx1yQ2aZ.js">',
        '<link rel="modulepreload" href="/static/dist/assets/util-Q7r8S9tU.js">',
        '<script type="module" src="/static/dist/assets/main-D26Jiqou.js"></script>',
    ]


def test_entry_renders_stylesheet() -> None:
    """A CSS entry renders a single stylesheet link."""
    assert (
        render('{% frontend_entry "frontend/src/styles/main.css" %}')
        == '<link rel="stylesheet" href="/static/dist/assets/main-BoNrWLly.css">'
    )


def test_blocking_script_is_not_a_module() -> None:
    """A module would run after the page is drawn, too late to set the theme."""
    assert (
        render('{% frontend_blocking_script "frontend/src/head.ts" %}')
        == '<script src="/static/dist/assets/head-T4u5V6w7.js"></script>'
    )


def test_asset_renders_url() -> None:
    """``frontend_asset`` renders the static URL of one file."""
    assert (
        render('{% frontend_asset "frontend/src/img/logo.svg" %}')
        == "/static/dist/assets/logo-H1i2J3k4.svg"
    )


def test_unknown_entry_raises() -> None:
    """A missing entry fails loudly instead of leaving the page unstyled."""
    with pytest.raises(FrontendManifestError):
        render('{% frontend_entry "frontend/src/missing.ts" %}')


def test_templates_only_name_entries_that_vite_builds() -> None:
    """The recorded manifest cannot hide an entry missing from ``vite.config.ts``."""
    root = Path(settings.BASE_DIR)
    config = (root / "vite.config.ts").read_text(encoding="utf-8")
    used = {
        name
        for path in (root / "templates").rglob("*.html")
        for name in re.findall(
            r'{% frontend_(?:entry|blocking_script) "([^"]+)"',
            path.read_text(encoding="utf-8"),
        )
    }
    assert used
    for name in used:
        assert f'"{name}"' in config
        assert (root / name).is_file()
