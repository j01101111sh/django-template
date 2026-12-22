"""Tests for the container entrypoint."""

import json
import signal
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings

from config import entrypoint
from config.entrypoint import main, parse_args, role_command
from core.services.startup import DatabaseUnavailableError

WEB = [
    sys.executable,
    "-m",
    "gunicorn",
    "--config",
    "python:config.gunicorn",
    "config.wsgi",
]


class Recorder:
    """Records the steps that ``main`` takes instead of taking them."""

    def __init__(self) -> None:
        """Start with no steps, and nothing failing."""
        self.steps: list[object] = []
        self.key_error: ImproperlyConfigured | None = None
        self.database_error: DatabaseUnavailableError | None = None

    def ensure_secret_keys(self) -> None:
        """Record the key step, or fail."""
        if self.key_error is not None:
            raise self.key_error
        self.steps.append("keys")

    def prepare_database(self, wait_seconds: float) -> None:
        """Record the database step, or fail."""
        if self.database_error is not None:
            raise self.database_error
        self.steps.append(("database", wait_seconds))

    def execv(self, path: str, args: Sequence[str]) -> None:
        """Record the command that would replace this process."""
        assert path == args[0]
        self.steps.append(list(args))


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> Iterator[Recorder]:
    """Replace every step of ``main``, and restore the SIGTERM handler afterwards."""
    recorder = Recorder()
    monkeypatch.setattr(entrypoint, "load_dotenv", lambda path: False)
    monkeypatch.setattr(entrypoint, "ensure_secret_keys", recorder.ensure_secret_keys)
    monkeypatch.setattr(entrypoint, "prepare_database", recorder.prepare_database)
    monkeypatch.setattr("os.execv", recorder.execv)
    previous = signal.getsignal(signal.SIGTERM)
    yield recorder
    signal.signal(signal.SIGTERM, previous)


def test_web_role_runs_gunicorn() -> None:
    """``web`` runs Gunicorn with the project's configuration, then extra arguments."""
    assert role_command("web", []) == WEB
    assert role_command("web", ["--workers", "3"]) == [*WEB, "--workers", "3"]


def test_runserver_role_listens_outside_the_container() -> None:
    """``runserver`` accepts connections from the published port, not only localhost."""
    command = role_command("runserver", [])
    assert command == [sys.executable, "manage.py", "runserver", "0.0.0.0:8000"]


def test_options_after_the_role_belong_to_it() -> None:
    """The entrypoint does not read options meant for the role."""
    assert parse_args(["web", "--workers", "3"]) == ("web", ["--workers", "3"])


@pytest.mark.parametrize("argv", [[], ["cron"]])
def test_missing_or_unknown_role_lists_the_roles(
    argv: list[str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The usage error names the roles there are."""
    with pytest.raises(SystemExit):
        parse_args(argv)
    assert "web" in capsys.readouterr().err


@override_settings(DB_WAIT_SECONDS=12)
def test_steps_run_in_order(recorder: Recorder) -> None:
    """Keys come first, then the database, then the role."""
    main(["web"])
    assert recorder.steps == ["keys", ("database", 12), WEB]


def test_sigterm_during_preparation_exits(recorder: Recorder) -> None:
    """While preparing, SIGTERM exits with 143 instead of being ignored by PID 1."""
    main(["web"])
    assert signal.getsignal(signal.SIGTERM) is entrypoint.exit_on_signal
    with pytest.raises(SystemExit) as caught:
        entrypoint.exit_on_signal(signal.SIGTERM, None)
    assert caught.value.code == 143


def test_bad_configuration_exits_2(
    recorder: Recorder,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The role does not start, and the log holds the message only."""
    recorder.key_error = ImproperlyConfigured("Cannot save generated keys.")
    assert main(["web"]) == 2
    assert recorder.steps == []
    assert caplog.messages == ["Cannot save generated keys."]


def test_unavailable_database_exits_1(
    recorder: Recorder,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The role does not start, and the log holds the message only."""
    recorder.database_error = DatabaseUnavailableError("No connection.")
    assert main(["web"]) == 1
    assert recorder.steps == ["keys"]
    assert caplog.messages == ["No connection."]


def test_railway_starts_the_entrypoint() -> None:
    """Railway replaces the image's entrypoint, so its command has to name it."""
    path = Path(settings.BASE_DIR) / "railway.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    assert config["deploy"]["startCommand"] == "python -m config.entrypoint web"
