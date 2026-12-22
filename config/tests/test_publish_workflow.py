"""Tests for the promises that ``docs/releasing.md`` makes about published images."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from django.conf import settings

BASE_DIR = Path(settings.BASE_DIR)
NOT_A_PULL_REQUEST = "github.event_name != 'pull_request'"


@pytest.fixture
def jobs() -> dict[str, dict[str, Any]]:
    """Return the jobs of the publishing workflow."""
    path = BASE_DIR / ".github/workflows/publish.yml"
    return dict(yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"])


def _step(job: dict[str, Any], text: str) -> dict[str, Any]:
    """Return the only step whose action or command starts with ``text``."""
    [step] = [
        step
        for step in job["steps"]
        if step.get("uses", step.get("run", "")).startswith(text)
    ]
    return dict(step)


def test_image_is_named_after_the_repository() -> None:
    """A project made from the template publishes its own image without edits."""
    for name in ("compose.image.yaml", ".github/workflows/publish.yml"):
        text = (BASE_DIR / name).read_text(encoding="utf-8").lower()
        assert "django-template" not in text
        assert "j01101111sh" not in text


def test_pull_requests_publish_nothing(jobs: dict[str, dict[str, Any]]) -> None:
    """A pull request cannot log in to the registry or reach the tagging job."""
    assert _step(jobs["build"], "docker/login-action")["if"] == NOT_A_PULL_REQUEST
    assert jobs["publish"]["if"] == NOT_A_PULL_REQUEST


def test_images_are_tested_before_they_are_tagged(
    jobs: dict[str, dict[str, Any]],
) -> None:
    """Both platforms are tested, and pushed without a tag until they pass."""
    build = jobs["build"]
    platforms = {entry["arch"] for entry in build["strategy"]["matrix"]["include"]}
    assert platforms == {"amd64", "arm64"}
    pushed = _step(build, "docker/build-push-action")["with"]
    assert "push-by-digest=true" in pushed["outputs"]
    assert "tags" not in pushed
    assert "continue-on-error" not in _step(build, "scripts/smoke_test_image.sh")
    assert "build" in jobs["publish"]["needs"]


def test_image_knows_its_version_and_commit(jobs: dict[str, dict[str, Any]]) -> None:
    """The build passes the arguments that the Dockerfile declares."""
    arguments = _step(jobs["build"], "docker/build-push-action")["with"]["build-args"]
    dockerfile = (BASE_DIR / "Dockerfile").read_text(encoding="utf-8")
    for name in ("APP_VERSION", "APP_COMMIT"):
        assert f"{name}=" in arguments
        assert f"\nARG {name}=" in dockerfile
