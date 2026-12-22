"""Tests for what the Compose files have to keep in step with the project.

``scripts/smoke_test_compose.sh`` starts the stacks themselves, and
``scripts/check_backup.sh`` tests a real backup.
"""

import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from django.conf import settings

from config.entrypoint import ROLES

BASE_DIR = Path(settings.BASE_DIR)


def _services(path: str) -> dict[str, dict[str, Any]]:
    """Return the services in the Compose file at ``path``."""
    text = (BASE_DIR / path).read_text(encoding="utf-8")
    return dict(yaml.safe_load(text)["services"])


def test_only_the_site_is_published() -> None:
    """PostgreSQL and Redis cannot be reached from outside the stack."""
    services = _services("compose.yaml")
    assert [name for name, service in services.items() if "ports" in service] == ["web"]


def test_development_ports_are_local() -> None:
    """The development stack opens PostgreSQL and Redis to this machine only."""
    for service in _services("compose.dev.yaml").values():
        for port in service.get("ports", []):
            assert port.startswith("127.0.0.1:")


@pytest.mark.parametrize("path", ["compose.yaml", "compose.dev.yaml"])
def test_web_runs_a_role_of_the_entrypoint(path: str) -> None:
    """The command is a role that exists."""
    assert _services(path)["web"]["command"] in ROLES


@pytest.mark.parametrize("name", ["DATA_DIR", "PORT", "DATABASE_URL", "REDIS_URL"])
def test_env_file_cannot_break_the_container(name: str) -> None:
    """``.env`` may hold values for local development, so the stack sets its own."""
    assert _services("compose.yaml")["web"]["environment"][name]


@pytest.mark.parametrize("name", ["postgres", "redis"])
def test_same_versions_as_the_dev_container_and_ci(name: str) -> None:
    """The stack, the dev container and CI run the same PostgreSQL and Redis."""
    image = _services("compose.yaml")[name]["image"]
    assert _services(".devcontainer/compose.yaml")[name]["image"] == image
    workflow = (BASE_DIR / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert re.findall(rf"{name}-image: ({name}:\S+)", workflow) == [image]


def test_backup_matches_the_server() -> None:
    """``pg_dump`` refuses to back up a server newer than itself."""
    services = _services("compose.yaml")
    assert services["backup"]["image"] == services["postgres"]["image"]
    assert services["backup"]["profiles"] == ["backup"]
