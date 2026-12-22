"""Tests for generating secret keys and keeping them in the data directory."""

import os
import threading
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from django.core.exceptions import ImproperlyConfigured

from config import secret_keys
from config.secret_keys import (
    ensure_secret_keys,
    is_on_volume,
    load_saved_keys,
    read_key_file,
    write_key_file,
)

KEY_NAMES = ("SECRET_KEY", "FIELD_ENCRYPTION_KEY")


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    """Return a data directory that does not exist yet."""
    return tmp_path / "data"


@pytest.fixture
def environ(data_dir: Path) -> dict[str, str]:
    """Return an environment with a data directory and no keys."""
    return {"DATA_DIR": str(data_dir)}


@pytest.fixture
def on_volume(monkeypatch: pytest.MonkeyPatch) -> None:
    """Treat every directory as a mounted volume."""
    monkeypatch.setattr(secret_keys, "is_on_volume", lambda directory: True)


@pytest.fixture
def not_on_volume(monkeypatch: pytest.MonkeyPatch) -> None:
    """Treat every directory as part of the container."""
    monkeypatch.setattr(secret_keys, "is_on_volume", lambda directory: False)


@pytest.mark.usefixtures("on_volume")
def test_missing_keys_are_generated_once(
    environ: dict[str, str],
    data_dir: Path,
) -> None:
    """The first start saves both keys privately, and the next start reuses them."""
    restarted = dict(environ)
    ensure_secret_keys(environ)
    saved = {path.name: path for path in data_dir.iterdir()}
    assert set(saved) == {"secret_key", "field_encryption_key"}
    assert all(path.stat().st_mode & 0o777 == 0o600 for path in saved.values())
    Fernet(environ["FIELD_ENCRYPTION_KEY"])

    ensure_secret_keys(restarted)
    assert restarted == environ


@pytest.mark.usefixtures("on_volume")
def test_environment_wins(environ: dict[str, str], data_dir: Path) -> None:
    """A key from the environment is used as it is and never saved."""
    environ["SECRET_KEY"] = "from-the-environment"  # nosec B105  # test value
    ensure_secret_keys(environ)
    assert environ["SECRET_KEY"] == "from-the-environment"  # nosec B105  # test value
    assert not (data_dir / "secret_key").exists()


@pytest.mark.usefixtures("on_volume")
def test_blank_value_counts_as_unset(environ: dict[str, str]) -> None:
    """A variable that is set but blank gets a generated key."""
    environ["SECRET_KEY"] = "  "  # nosec B105  # blank on purpose
    ensure_secret_keys(environ)
    assert environ["SECRET_KEY"].strip()


@pytest.mark.usefixtures("not_on_volume")
def test_encryption_key_is_not_generated_without_a_volume(
    environ: dict[str, str],
    data_dir: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Without a volume, only the key whose loss is harmless is generated."""
    ensure_secret_keys(environ)
    assert "FIELD_ENCRYPTION_KEY" not in environ
    assert [path.name for path in data_dir.iterdir()] == ["secret_key"]
    assert "FIELD_ENCRYPTION_KEY is not set" in caplog.text
    assert "lost with this container" in caplog.text


@pytest.mark.usefixtures("on_volume")
def test_keys_are_not_logged(
    environ: dict[str, str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The log says where the keys are, not what they are."""
    ensure_secret_keys(environ)
    for name in KEY_NAMES:
        assert f"Generated {name}" in caplog.text
        assert environ[name] not in caplog.text


def test_nothing_is_written_when_every_key_is_set(
    environ: dict[str, str],
    data_dir: Path,
) -> None:
    """A host that sets both keys needs no data directory."""
    ensure_secret_keys(environ | dict.fromkeys(KEY_NAMES, "set"))
    assert not data_dir.exists()


def test_empty_key_file_is_an_error(environ: dict[str, str], data_dir: Path) -> None:
    """An empty key file stops startup instead of being replaced."""
    data_dir.mkdir()
    (data_dir / "field_encryption_key").write_text("\n", encoding="ascii")
    with pytest.raises(ImproperlyConfigured, match="is empty"):
        ensure_secret_keys(environ)


def test_unreadable_key_file_is_an_error(tmp_path: Path) -> None:
    """The error gives the reason, not the contents."""
    path = tmp_path / "secret_key"
    path.write_text("schlüssel", encoding="utf-8")
    with pytest.raises(ImproperlyConfigured, match="UnicodeDecodeError") as caught:
        read_key_file(path)
    assert "schl" not in str(caught.value)


def test_unwritable_data_dir_names_the_fix(
    environ: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The error says to mount a writable volume or set the keys."""

    def deny(*args: object) -> int:
        """Fail as ``os.open`` does in a directory another user owns."""
        raise PermissionError(13, "Permission denied")

    # Patched, because file modes do not stop root, who may be running the tests.
    monkeypatch.setattr(os, "open", deny)
    with pytest.raises(ImproperlyConfigured, match=r"Permission denied\. Mount"):
        ensure_secret_keys(environ)


def test_first_saved_key_wins(tmp_path: Path) -> None:
    """A second writer gets the first one's key and leaves nothing behind."""
    path = tmp_path / "secret_key"
    assert write_key_file(path, "first") == "first"
    assert write_key_file(path, "second") == "first"
    assert [entry.name for entry in tmp_path.iterdir()] == ["secret_key"]


@pytest.mark.usefixtures("on_volume")
def test_simultaneous_starts_agree(environ: dict[str, str]) -> None:
    """Containers that start together on one volume use the same keys."""
    environs = [dict(environ) for _ in range(8)]
    barrier = threading.Barrier(len(environs))

    def start(target: dict[str, str]) -> None:
        """Wait for the others, then look for the keys."""
        barrier.wait(10)
        ensure_secret_keys(target)

    threads = [threading.Thread(target=start, args=(each,)) for each in environs]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    for name in KEY_NAMES:
        assert len({each[name] for each in environs}) == 1


def test_loading_generates_nothing(data_dir: Path) -> None:
    """The settings only read keys, and a set variable wins there too."""
    environ: dict[str, str] = {}
    load_saved_keys(data_dir, environ)
    assert environ == {}
    assert not data_dir.exists()

    data_dir.mkdir()
    for name in ("secret_key", "field_encryption_key"):
        (data_dir / name).write_text("saved\n", encoding="ascii")
    environ["SECRET_KEY"] = "set"  # nosec B105  # test value
    load_saved_keys(data_dir, environ)
    assert [environ[name] for name in KEY_NAMES] == ["set", "saved"]


def test_root_filesystem_is_not_a_volume() -> None:
    """A directory on the same filesystem as ``/`` goes away with the container."""
    assert not is_on_volume(Path("/"))
