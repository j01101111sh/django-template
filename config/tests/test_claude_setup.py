"""Tests that the shared Claude Code setup matches the repository."""

import json
import os
import re
import subprocess  # nosec B404  # runs the project's own script
from pathlib import Path
from typing import Any

import pytest
import yaml
from django.conf import settings

BASE_DIR = Path(settings.BASE_DIR)
CLAUDE_DIR = BASE_DIR / ".claude"
HOOK = BASE_DIR / "scripts" / "cloud_session_start.sh"

RULES = sorted(CLAUDE_DIR.glob("rules/*.md"))
AGENTS = sorted(CLAUDE_DIR.glob("agents/*.md"))
SKILLS = sorted(CLAUDE_DIR.glob("skills/*/SKILL.md"))
GUIDES = [BASE_DIR / "CLAUDE.md", *RULES, *AGENTS, *SKILLS]

# A path in backticks that starts in one of these folders names a real file.
_PATH = re.compile(r"`((?:\.claude|\.github|config|docs|scripts|templates)/[\w./-]+)`")


def _name(path: Path) -> str:
    """Return ``path`` from the repository root, as a readable test id."""
    return path.relative_to(BASE_DIR).as_posix()


def _front_matter(path: Path) -> dict[str, Any]:
    """Return the YAML between the ``---`` lines at the top of ``path``."""
    _, front_matter, _ = path.read_text(encoding="utf-8").split("---\n", 2)
    return dict(yaml.safe_load(front_matter))


def test_the_setup_is_complete() -> None:
    """The rules, agents and skill that the project relies on are there."""
    assert [path.stem for path in RULES] == ["ci", "frontend", "migrations", "testing"]
    assert [path.stem for path in AGENTS] == [
        "codebase-explorer",
        "pr-diff-reviewer",
        "test-triage",
    ]
    assert [path.parent.name for path in SKILLS] == ["pr-workflow"]


@pytest.mark.parametrize("rule", RULES, ids=_name)
def test_rule_paths_match_files(rule: Path) -> None:
    """Every pattern matches a file. One that matches nothing never loads its rule."""
    patterns = _front_matter(rule)["paths"]
    assert patterns
    unmatched = [
        pattern
        for pattern in patterns
        if not any(path.is_file() for path in BASE_DIR.glob(pattern))
    ]
    assert unmatched == []


@pytest.mark.parametrize("path", [*AGENTS, *SKILLS], ids=_name)
def test_agents_and_skills_are_named_after_their_file(path: Path) -> None:
    """The name matches the file or folder, and the description is not empty."""
    front_matter = _front_matter(path)
    expected = path.parent.name if path.name == "SKILL.md" else path.stem
    assert front_matter["name"] == expected
    assert front_matter["description"]


@pytest.mark.parametrize("guide", GUIDES, ids=_name)
def test_guides_name_files_that_exist(guide: Path) -> None:
    """Paths in the guides exist, so moving a file means updating them."""
    paths = _PATH.findall(guide.read_text(encoding="utf-8"))
    assert [path for path in paths if not (BASE_DIR / path).exists()] == []


def test_session_start_runs_the_cloud_script() -> None:
    """The hook in the settings points at the script, which can be executed."""
    config = json.loads((CLAUDE_DIR / "settings.json").read_text(encoding="utf-8"))
    commands = [
        hook["command"]
        for group in config["hooks"]["SessionStart"]
        for hook in group["hooks"]
    ]
    assert commands == [f'"$CLAUDE_PROJECT_DIR"/{_name(HOOK)}']
    assert os.access(HOOK, os.X_OK)


def test_cloud_script_does_nothing_on_other_machines() -> None:
    """Outside a cloud session the script stops at once and prints nothing."""
    environ = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_REMOTE"}
    result = subprocess.run(  # nosec B603  # fixed command
        [str(HOOK)],
        env=environ,
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
