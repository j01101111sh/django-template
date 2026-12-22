"""Tests for the counters behind the sign-in and reset limits."""

import pytest
import time_machine
from django.core.cache import caches
from django.core.cache.backends.locmem import LocMemCache
from django.core.management import call_command

from accounts.services import rate_limit
from accounts.services.rate_limit import RateLimit, ip_subject

# Without Redis the cache is a database table.
pytestmark = pytest.mark.django_db

LIMIT = RateLimit(scope="test", limit=2, window_seconds=60)


def test_the_limit_is_reached_per_subject_and_scope() -> None:
    """One subject's events count neither for another nor for another limit."""
    assert [LIMIT.record("a"), LIMIT.record("a")] == [1, 2]
    assert LIMIT.is_reached("a")
    assert not LIMIT.is_reached("b")
    assert not RateLimit(scope="other", limit=2, window_seconds=60).is_reached("a")


def test_clear_starts_over() -> None:
    """A cleared subject has no events."""
    LIMIT.record("a")
    LIMIT.clear("a")
    assert LIMIT.count("a") == 0
    assert LIMIT.record("a") == 1


def test_later_events_do_not_extend_the_window(
    monkeypatch: pytest.MonkeyPatch,
    clock: time_machine.Traveller,
) -> None:
    """The window ends a fixed time after its first event."""
    monkeypatch.setattr(rate_limit, "cache", LocMemCache("rate-limit-window", {}))
    LIMIT.record("a")
    clock.shift(50)
    LIMIT.record("a")
    assert LIMIT.is_reached("a")
    clock.shift(11)
    assert LIMIT.count("a") == 0


def test_the_window_is_fixed_on_the_database_cache_too(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The cache used without Redis renews a counter's timeout at every increment."""
    monkeypatch.setitem(
        caches.settings,
        "limits",
        {
            "BACKEND": "django.core.cache.backends.db.DatabaseCache",
            "LOCATION": "rate_limit_test_cache",
        },
    )
    database_cache = caches["limits"]
    call_command("createcachetable", "rate_limit_test_cache", verbosity=0)
    monkeypatch.setattr(rate_limit, "cache", database_cache)
    assert [LIMIT.record("a") for _ in range(3)] == [1, 2, 3]
    assert LIMIT.is_reached("a")
    database_cache.delete(LIMIT._key("a"))
    assert LIMIT.record("a") == 1


def test_a_counter_that_expires_midway_starts_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An event is still counted if the counter goes away while it is recorded."""

    def expired(key: str) -> int:
        """Fail as ``incr`` does for a key that is gone."""
        raise ValueError(key)

    monkeypatch.setattr(rate_limit.cache, "incr", expired, raising=False)
    assert LIMIT.record("a") == 1
    assert LIMIT.count("a") == 1


@pytest.mark.parametrize(
    ("ip", "subject"),
    [
        ("192.0.2.1", "192.0.2.1"),
        ("2001:db8:1:2:3::4", "2001:db8:1:2::/64"),
    ],
)
def test_an_ipv6_network_counts_as_one_subject(ip: str, subject: str) -> None:
    """Moving within a /64 does not get around a limit."""
    assert ip_subject(ip) == subject
