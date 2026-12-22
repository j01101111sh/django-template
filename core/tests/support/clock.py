"""A frozen clock, for tests of anything that depends on the time."""

from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime

import time_machine

DEFAULT_FROZEN_AT = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)


@contextmanager
def frozen_clock(at: datetime = DEFAULT_FROZEN_AT) -> Generator[time_machine.Traveller]:
    """Stop the clock at ``at`` until the block ends.

    The traveller's ``move_to`` and ``shift`` change the time.

    Raises:
        ValueError: If ``at`` has no timezone.
    """
    if at.tzinfo is None:
        raise ValueError("frozen_clock needs an aware datetime, such as tzinfo=UTC.")
    with time_machine.travel(at, tick=False) as traveller:
        yield traveller
