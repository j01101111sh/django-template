"""Tests for ``scripts/backup.sh``, with stand-ins for the PostgreSQL tools.

``scripts/check_backup.sh`` runs it against a real server.
"""

import os
import subprocess  # nosec B404  # runs only this repository's own script
from pathlib import Path

import pytest
from django.conf import settings

SCRIPT = Path(settings.BASE_DIR) / "scripts" / "backup.sh"

# ``psql`` leaves a file behind, so a test can tell whether a restore began.
STAND_INS = {
    "pg_dump": 'for arg; do case $arg in --file=*) echo dump > "${arg#--file=}";; esac; done',
    "pg_restore": ":",
    "psql": 'touch "$BACKUP_ROOT/../psql-ran"',
}


class Sandbox:
    """Temporary ``/backups`` and ``/data`` folders, and the stand-in tools."""

    def __init__(self, root: Path) -> None:
        """Create the folders, one secret key and the tools under ``root``."""
        self.root = root
        self.backups = root / "backups"
        self.data = root / "data"
        self.tools = root / "bin"
        for folder in (self.backups, self.data, self.tools):
            folder.mkdir()
        (self.data / "secret_key").write_text("original", encoding="utf-8")
        for name, body in STAND_INS.items():
            self.replace_tool(name, body)

    def replace_tool(self, name: str, body: str) -> None:
        """Make the command ``name`` run the shell code ``body``."""
        path = self.tools / name
        path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        path.chmod(0o755)

    def run(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        """Run the script with ``args`` and extra environment variables."""
        return subprocess.run(  # nosec B603 B607  # fixed script, arguments from tests
            ["sh", str(SCRIPT), *args],
            env={
                "PATH": f"{self.tools}:{os.environ['PATH']}",
                "BACKUP_ROOT": str(self.backups),
                "BACKUP_DATA": str(self.data),
                **env,
            },
            capture_output=True,
            text=True,
            check=False,
        )

    @property
    def restore_began(self) -> bool:
        """Whether the database was touched."""
        return (self.root / "psql-ran").exists()


@pytest.fixture
def sandbox(tmp_path: Path) -> Sandbox:
    """Return a sandbox without backups."""
    return Sandbox(tmp_path)


def test_backup_is_complete_and_private(sandbox: Sandbox) -> None:
    """It holds both files, which only their owner can read."""
    assert sandbox.run("once").returncode == 0
    (name,) = sandbox.run("list").stdout.split()
    files = list((sandbox.backups / name).iterdir())
    assert {file.name for file in files} == {"database.dump", "data.tar.gz"}
    assert all(file.stat().st_mode & 0o077 == 0 for file in files)


def test_only_the_newest_are_kept(sandbox: Sandbox) -> None:
    """Older backups go, and other files stay."""
    for name in ("20250101T000000Z", "20250102T000000Z", "20250103T000000Z", "notes"):
        (sandbox.backups / name).mkdir()
    assert sandbox.run("once", BACKUP_KEEP="2").returncode == 0
    kept = sandbox.run("list").stdout.split()
    assert len(kept) == 2
    assert kept[0] == "20250103T000000Z"
    assert (sandbox.backups / "notes").exists()


def test_failed_dump_leaves_nothing_and_deletes_nothing(sandbox: Sandbox) -> None:
    """A failure is reported, and the older backups are not touched."""
    for name in ("20250101T000000Z", "20250102T000000Z"):
        (sandbox.backups / name).mkdir()
    sandbox.replace_tool("pg_dump", "exit 1")
    result = sandbox.run("once", BACKUP_KEEP="1")
    assert result.returncode == 1
    assert "failed" in result.stderr
    assert len(list(sandbox.backups.iterdir())) == 2


def test_restore_replaces_the_files(sandbox: Sandbox) -> None:
    """``/data`` ends up as it was, without files that were added later."""
    sandbox.run("once")
    (sandbox.data / "secret_key").write_text("changed", encoding="utf-8")
    (sandbox.data / "added").touch()
    assert sandbox.run("restore").returncode == 0
    assert sandbox.restore_began
    assert [path.name for path in sandbox.data.iterdir()] == ["secret_key"]
    assert (sandbox.data / "secret_key").read_text(encoding="utf-8") == "original"


@pytest.mark.parametrize("name", ["", "../data", "20250101", "20250101T000000Z"])
def test_restore_without_a_usable_backup_changes_nothing(
    sandbox: Sandbox,
    name: str,
) -> None:
    """No backups, a path, a bad name and an unknown name all stop at once."""
    assert sandbox.run("restore", name).returncode == 1
    assert not sandbox.restore_began
    assert (sandbox.data / "secret_key").exists()


@pytest.mark.parametrize("damaged", ["database.dump", "data.tar.gz"])
def test_restore_reads_the_whole_backup_first(sandbox: Sandbox, damaged: str) -> None:
    """A damaged file is found before anything is replaced."""
    sandbox.run("once")
    (name,) = sandbox.run("list").stdout.split()
    (sandbox.backups / name / damaged).write_bytes(b"damaged")
    sandbox.replace_tool("pg_restore", 'for file; do :; done; grep -q "^dump" "$file"')
    result = sandbox.run("restore")
    assert result.returncode == 1
    assert "damaged" in result.stderr
    assert not sandbox.restore_began
    assert (sandbox.data / "secret_key").exists()


@pytest.mark.parametrize(
    ("name", "value"),
    [("BACKUP_KEEP", "0"), ("BACKUP_KEEP", "all"), ("BACKUP_INTERVAL", "-5")],
)
def test_bad_settings_are_errors(sandbox: Sandbox, name: str, value: str) -> None:
    """A typing mistake must not delete backups."""
    result = sandbox.run("once", **{name: value})
    assert result.returncode == 1
    assert name in result.stderr


def test_unknown_command_is_an_error(sandbox: Sandbox) -> None:
    """The message lists the commands."""
    result = sandbox.run("backup")
    assert result.returncode == 1
    assert "restore" in result.stderr
