"""Tests for what the Docker builds have to keep in step with the project.

``scripts/smoke_test_image.sh`` tests the built image itself.
"""

import re
from pathlib import Path

import pytest
from django.conf import settings

BASE_DIR = Path(settings.BASE_DIR)


@pytest.mark.parametrize(
    ("dockerfile", "image"),
    [
        ("Dockerfile", "python:{version}-slim-"),
        (".devcontainer/Dockerfile", "ghcr.io/astral-sh/uv:python{version}-"),
    ],
)
def test_python_version_matches_the_project(dockerfile: str, image: str) -> None:
    """Both images use the Python version that ``.python-version`` pins."""
    version = (BASE_DIR / ".python-version").read_text(encoding="utf-8").strip()
    text = (BASE_DIR / dockerfile).read_text(encoding="utf-8")
    assert f"\nFROM {image.format(version=version)}" in f"\n{text}"


@pytest.mark.parametrize(
    "path",
    ["Dockerfile", ".devcontainer/Dockerfile", "compose.dev.yaml"],
)
def test_node_version_matches_the_project(path: str) -> None:
    """Every image uses the Node version that ``.nvmrc`` pins and CI uses."""
    version = (BASE_DIR / ".nvmrc").read_text(encoding="utf-8").strip()
    text = (BASE_DIR / path).read_text(encoding="utf-8")
    assert set(re.findall(r"\bnode:(\d+)", text)) == {version}


@pytest.mark.parametrize(
    "pattern",
    [".git", ".env", ".env.*", "*.sqlite3", "/secret_key", "/field_encryption_key"],
)
def test_secrets_and_local_data_stay_out_of_the_image(pattern: str) -> None:
    """``COPY . .`` must not pick up keys, databases or history."""
    lines = (BASE_DIR / ".dockerignore").read_text(encoding="utf-8").splitlines()
    assert pattern in lines
