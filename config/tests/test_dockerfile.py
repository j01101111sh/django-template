"""Tests for what the Docker build has to keep in step with the project.

``scripts/smoke_test_image.sh`` tests the built image itself.
"""

from pathlib import Path

import pytest
from django.conf import settings

BASE_DIR = Path(settings.BASE_DIR)


def test_python_version_matches_the_project() -> None:
    """The image runs the Python version that ``.python-version`` pins."""
    version = (BASE_DIR / ".python-version").read_text(encoding="utf-8").strip()
    dockerfile = (BASE_DIR / "Dockerfile").read_text(encoding="utf-8")
    assert f"\nFROM python:{version}-slim-" in dockerfile


@pytest.mark.parametrize(
    "pattern",
    [".git", ".env", ".env.*", "*.sqlite3", "/secret_key", "/field_encryption_key"],
)
def test_secrets_and_local_data_stay_out_of_the_image(pattern: str) -> None:
    """``COPY . .`` must not pick up keys, databases or history."""
    lines = (BASE_DIR / ".dockerignore").read_text(encoding="utf-8").splitlines()
    assert pattern in lines
