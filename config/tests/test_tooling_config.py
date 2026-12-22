"""Tests that type checking stays strict and suppressions give a reason."""

import re
import tomllib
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


def test_ty_treats_every_rule_as_an_error() -> None:
    """All rules are errors, warnings fail, and bare ``type: ignore`` does nothing."""
    pyproject = (Path(settings.BASE_DIR) / "pyproject.toml").read_text(encoding="utf-8")
    ty = tomllib.loads(pyproject)["tool"]["ty"]
    assert ty["rules"] == {"all": "error"}
    assert ty["terminal"]["error-on-warning"] is True
    assert ty["analysis"]["respect-type-ignore-comments"] is False


def test_pre_commit_runs_ty() -> None:
    """The ty check is a pre-commit hook."""
    config = (Path(settings.BASE_DIR) / ".pre-commit-config.yaml").read_text(
        encoding="utf-8",
    )
    assert "entry: uv run ty check\n" in config


def test_markdownlint_hook_checks_the_files_it_is_given() -> None:
    """``--`` ends the list of disabled rules, so it does not take the file names."""
    config = (Path(settings.BASE_DIR) / ".pre-commit-config.yaml").read_text(
        encoding="utf-8",
    )
    hook = re.search(r"id: markdownlint-fix\n(?:\s+#.*\n)*\s+args: \[(.*)\]", config)
    assert hook is not None
    assert hook[1].endswith('"--"')
