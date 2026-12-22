"""Tests that the type-check settings stay strict."""

import re
import tomllib
from pathlib import Path
from typing import Any

import yaml
from django.conf import settings
from django.test import SimpleTestCase

BASE_DIR = Path(settings.BASE_DIR)


def _ty_settings() -> dict[str, Any]:
    """Return the ``[tool.ty]`` table from ``pyproject.toml``."""
    with (BASE_DIR / "pyproject.toml").open("rb") as handle:
        settings_table: dict[str, Any] = tomllib.load(handle)["tool"]["ty"]
    return settings_table


def _local_hooks() -> dict[str, dict[str, Any]]:
    """Return the ``repo: local`` pre-commit hooks, keyed by hook id."""
    config = yaml.safe_load((BASE_DIR / ".pre-commit-config.yaml").read_text())
    return {
        hook["id"]: hook
        for repo in config["repos"]
        if repo["repo"] == "local"
        for hook in repo["hooks"]
    }


class ToolingConfigTests(SimpleTestCase):
    """The type-check settings and hooks stay in place."""

    def test_ty_treats_every_rule_as_an_error(self) -> None:
        """All rules are errors, warnings fail, and ``type: ignore`` does nothing."""
        ty = _ty_settings()
        self.assertEqual(ty["rules"], {"all": "error"})
        self.assertIs(ty["terminal"]["error-on-warning"], True)
        self.assertIs(ty["analysis"]["respect-type-ignore-comments"], False)

    def test_pre_commit_runs_required_hooks(self) -> None:
        """Each required check is a pre-commit hook that runs at commit time."""
        hooks = _local_hooks()
        for hook_id in ("ty", "suppression-reason"):
            with self.subTest(hook=hook_id):
                stages = hooks[hook_id].get("stages", ["pre-commit"])
                self.assertIn("pre-commit", stages)

    def test_suppression_reason_hook_pattern(self) -> None:
        """The hook flags a suppression only when it has no trailing reason."""
        pattern = re.compile(_local_hooks()["suppression-reason"]["entry"])
        cases = {
            "x = 1  # ty: ignore[invalid-assignment]": True,
            "x = 1  # type: ignore[assignment]": True,
            "x = 1  # ty: ignore[invalid-assignment]  # stub is too narrow": False,
            "x = 1  # an ordinary comment": False,
        }
        for line, flagged in cases.items():
            with self.subTest(line=line):
                self.assertEqual(pattern.search(line) is not None, flagged)
