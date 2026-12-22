"""Tests that Dependabot covers every file that pins a version."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from django.conf import settings

BASE_DIR = Path(settings.BASE_DIR)


def _updates() -> list[dict[str, Any]]:
    """Return the entries of ``.github/dependabot.yml``."""
    text = (BASE_DIR / ".github" / "dependabot.yml").read_text(encoding="utf-8")
    return list(yaml.safe_load(text)["updates"])


def _covered(ecosystem: str) -> set[str]:
    """Return the directories that Dependabot watches for ``ecosystem``."""
    return {
        directory
        for update in _updates()
        if update["package-ecosystem"] == ecosystem
        for directory in update.get("directories", [update.get("directory")])
    }


@pytest.mark.parametrize(
    ("ecosystem", "pattern"),
    [
        ("uv", "uv.lock"),
        ("npm", "package-lock.json"),
        ("docker", "Dockerfile"),
        ("docker-compose", "compose.yaml"),
        ("pre-commit", ".pre-commit-config.yaml"),
    ],
)
def test_every_pinned_file_is_covered(ecosystem: str, pattern: str) -> None:
    """Each folder that holds such a file has an entry for its ecosystem."""
    folders = {
        f"/{folder}" if folder else "/"
        for folder in ("", ".devcontainer")
        if (BASE_DIR / folder / pattern).exists()
    }
    assert folders
    assert _covered(ecosystem) == folders


def test_updates_are_weekly_and_grouped() -> None:
    """Nothing runs daily, and minor and patch updates share a pull request."""
    for update in _updates():
        assert update["schedule"] == {"interval": "weekly"}
        if update["package-ecosystem"] == "devcontainers":
            continue  # features have no groups worth making
        (group,) = update["groups"].values()
        assert group["update-types"] == ["minor", "patch"]
