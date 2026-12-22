"""Tests for the pre-commit hook that makes suppressions give a reason."""

import re
from pathlib import Path

import pytest
from django.conf import settings


def _suppression_pattern() -> re.Pattern[str]:
    """Return the pattern of the ``suppression-reason`` pre-commit hook."""
    config = (Path(settings.BASE_DIR) / ".pre-commit-config.yaml").read_text(
        encoding="utf-8",
    )
    entry = re.search(r"id: suppression-reason\n.*?entry: '([^']+)'", config, re.DOTALL)
    assert entry is not None
    return re.compile(entry[1])


@pytest.mark.parametrize(
    ("line", "flagged"),
    [
        ("import x  # noqa: F401", True),
        ("import x  # NOQA: F401", True),
        ("import x  # noqa: F401  #", True),
        ("# ruff: noqa: F401", True),
        ("x = 1  # type: ignore[assignment]", True),
        ("x = 1  # ty: ignore[invalid-assignment]", True),
        ("run(x)  # nosec B603", True),
        ("run(x)  # noqa: S603  # nosec B603", True),
        ("import x  # noqa: F401  # registers the receivers", False),
        ("x = 1  # type: ignore[assignment]  # the stub is too narrow", False),
        ("run(x)  # nosec B603  # fixed command", False),
        ("x = 1  # an ordinary comment", False),
    ],
)
def test_suppression_reason_hook_pattern(line: str, flagged: bool) -> None:
    """The hook flags a suppression only when it has no reason after it."""
    assert (_suppression_pattern().search(line) is not None) is flagged
