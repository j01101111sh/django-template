"""Count events per subject in a fixed window, in the cache."""

import hashlib
import time
from dataclasses import dataclass
from ipaddress import ip_network

from django.core.cache import cache


def ip_subject(ip: str) -> str:
    """Return what an address is counted under.

    One IPv6 customer usually has at least a /64 network, so that counts as one.
    """
    return str(ip_network(f"{ip}/64", strict=False)) if ":" in ip else ip


@dataclass(frozen=True, slots=True, kw_only=True)
class RateLimit:
    """Allow ``limit`` events per subject in ``window_seconds``.

    The first event starts the window and later ones do not extend it.
    """

    # Keeps the counters of different limits apart.
    scope: str
    limit: int
    window_seconds: int

    def _key(self, subject: str) -> str:
        """Return the cache key for ``subject``, hashed so that any text is valid."""
        digest = hashlib.sha256(subject.encode()).hexdigest()
        return f"rate-limit:{self.scope}:{digest}"

    def count(self, subject: str) -> int:
        """Return the events recorded in the current window."""
        key = self._key(subject)
        started = cache.get(key)
        return 0 if started is None else int(cache.get(f"{key}:{started}", 0))

    def is_reached(self, subject: str) -> bool:
        """Return whether ``subject`` has used up its events."""
        return self.count(subject) >= self.limit

    def record(self, subject: str) -> int:
        """Count one event and return the new total.

        The window's start has a key of its own, which alone decides when the window
        ends: Django's database cache gives a counter a new timeout at every increment.
        """
        key = self._key(subject)
        started = cache.get_or_set(key, time.time_ns, timeout=self.window_seconds)
        counter = f"{key}:{started}"
        cache.add(counter, 0, timeout=self.window_seconds)
        try:
            total = int(cache.incr(counter))
        except ValueError:
            # It expired since the line before, so this event starts from nothing.
            total = 1
            cache.set(counter, total)
        cache.touch(counter, self.window_seconds)
        return total

    def clear(self, subject: str) -> None:
        """Forget what ``subject`` did."""
        cache.delete(self._key(subject))
