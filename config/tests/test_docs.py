"""Tests for links in the Markdown files that the documentation build does not read."""

import re
from pathlib import Path

import pytest
from django.conf import settings

BASE_DIR = Path(settings.BASE_DIR)
# A Markdown link to a file, without the ones to websites and to the same page.
_LINK = re.compile(r"\]\((?!https?://|#)(?P<path>[^)#\s]+)")


@pytest.mark.parametrize("page", sorted(BASE_DIR.glob("*.md")), ids=lambda p: p.name)
def test_links_lead_to_files_that_exist(page: Path) -> None:
    """The Sphinx build checks the links in ``docs/``; this checks the others."""
    paths = _LINK.findall(page.read_text(encoding="utf-8"))
    assert [path for path in paths if not (BASE_DIR / path).exists()] == []
