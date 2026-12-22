"""Tests that the pull request template repeats the Definition of Done."""

import re
from pathlib import Path

from django.conf import settings


def _checklist(path: str) -> list[str]:
    """Return the checklist items in the file at ``path``, each on one line."""
    text = (Path(settings.BASE_DIR) / path).read_text(encoding="utf-8")
    items = re.findall(r"^- \[ \] (.+(?:\n {6}.+)*)", text, re.MULTILINE)
    return [" ".join(item.split()) for item in items]


def test_pull_request_template_repeats_the_definition_of_done() -> None:
    """Both files hold the same items in the same order."""
    expected = _checklist("docs/definition-of-done.md")
    assert expected
    assert _checklist(".github/pull_request_template.md") == expected
