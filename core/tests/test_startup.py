"""Tests for preparing the database when a container starts."""

import threading
import time
from pathlib import Path

import pytest
from django.contrib.auth.models import Group
from django.db import OperationalError, connection
from django.test import override_settings

from core.services import startup
from core.services.startup import (
    DatabaseUnavailableError,
    advisory_lock,
    open_sqlite,
    prepare_database,
    wait_for_database,
)

SEED_HOOK = "core.tests.test_startup.seed_group"
SLOW_HOOK = "core.tests.test_startup.slow_hook"

postgres_only = pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="SQLite has no server to wait for and no advisory locks",
)

slow_hook_runs: list[tuple[float, float]] = []


def seed_group() -> None:
    """Add a group unless it is there, as an idempotent startup hook does."""
    Group.objects.get_or_create(name="seeded")


def slow_hook() -> None:
    """Record when this hook started and ended."""
    started = time.monotonic()
    time.sleep(0.2)
    slow_hook_runs.append((started, time.monotonic()))


class FakeServer:
    """A database that refuses some connections, and a clock that only sleep moves."""

    def __init__(self, *, failures: int) -> None:
        """Refuse the first ``failures`` connections."""
        self.failures = failures
        self.now = 0.0
        self.sleeps: list[float] = []

    def ensure_connection(self) -> None:
        """Connect, or raise as a server that is still starting does."""
        if self.failures:
            self.failures -= 1
            raise OperationalError("connection to me:hunter2@db refused")

    def close(self) -> None:
        """Do nothing."""

    def monotonic(self) -> float:
        """Return the fake time."""
        return self.now

    def sleep(self, seconds: float) -> None:
        """Move the fake time on."""
        self.sleeps.append(seconds)
        self.now += seconds

    def wait(self, timeout: float) -> None:
        """Run ``wait_for_database`` against this server and clock."""
        wait_for_database(
            timeout,
            connection=self,
            sleep=self.sleep,
            monotonic=self.monotonic,
        )


def test_wait_retries_with_growing_delays(caplog: pytest.LogCaptureFixture) -> None:
    """Delays double up to five seconds, and the log holds no connection details."""
    server = FakeServer(failures=6)
    server.wait(60)
    assert server.sleeps == [0.5, 1, 2, 4, 5, 5]
    assert "not ready" in caplog.text
    assert "hunter2" not in caplog.text


def test_wait_gives_up_after_the_timeout() -> None:
    """The wait ends at the timeout, not after it."""
    server = FakeServer(failures=1000)
    with pytest.raises(DatabaseUnavailableError, match="within 10 seconds"):
        server.wait(10)
    assert server.now == pytest.approx(10)


@pytest.mark.django_db(transaction=True)
@override_settings(STARTUP_HOOKS=[SEED_HOOK])
def test_preparing_twice_changes_nothing() -> None:
    """A second start leaves one seeded row. Runs on both databases."""
    prepare_database(5)
    prepare_database(5)
    assert Group.objects.filter(name="seeded").count() == 1


@pytest.mark.django_db
def test_sqlite_skips_the_wait_and_the_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    """On SQLite only the migrations and hooks run."""
    calls: list[str] = []
    monkeypatch.setattr(connection, "vendor", "sqlite")
    monkeypatch.setattr(startup, "open_sqlite", lambda: calls.append("open"))
    monkeypatch.setattr(startup, "wait_for_database", lambda _: calls.append("wait"))
    monkeypatch.setattr(startup, "advisory_lock", lambda: calls.append("lock"))
    monkeypatch.setattr(
        startup,
        "migrate_and_run_hooks",
        lambda _: calls.append("migrate"),
    )
    prepare_database(5)
    assert calls == ["open", "migrate"]


def test_unusable_sqlite_path_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    """The error names the file that cannot be opened."""

    def refuse() -> None:
        """Fail as SQLite does when the folder is missing or not writable."""
        raise OperationalError("unable to open database file")

    monkeypatch.setattr(connection, "ensure_connection", refuse)
    monkeypatch.setitem(connection.settings_dict, "NAME", str(Path("/data/db.sqlite3")))
    with pytest.raises(DatabaseUnavailableError, match=r"/data/db\.sqlite3"):
        open_sqlite()


@postgres_only
@pytest.mark.django_db(transaction=True)
def test_lock_is_released_after_an_error() -> None:
    """A failed migration does not leave the next container waiting."""
    with pytest.raises(RuntimeError), advisory_lock():
        raise RuntimeError

    acquired: list[object] = []

    def try_lock() -> None:
        """Ask for the lock from another session."""
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT pg_try_advisory_xact_lock(%s)",
                    [startup.PREPARE_LOCK_KEY],
                )
                acquired.append(cursor.fetchone())
        finally:
            connection.close()

    thread = threading.Thread(target=try_lock)
    thread.start()
    thread.join()
    assert acquired == [(True,)]


@postgres_only
@pytest.mark.django_db(transaction=True)
@override_settings(STARTUP_HOOKS=[SLOW_HOOK])
def test_containers_that_start_together_take_turns() -> None:
    """The hooks of two simultaneous starts never overlap."""
    slow_hook_runs.clear()
    barrier = threading.Barrier(2)

    def start() -> None:
        """Prepare the database as one container does."""
        try:
            barrier.wait(10)
            prepare_database(5)
        finally:
            connection.close()

    threads = [threading.Thread(target=start) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    first, second = sorted(slow_hook_runs)
    assert first[1] <= second[0]
