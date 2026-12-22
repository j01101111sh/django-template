"""Tests for the frozen clock."""

from datetime import UTC, datetime, timedelta

import pytest
import time_machine
from django.utils import timezone

from blog.tests.factories import PostFactory
from core.tests.support.clock import DEFAULT_FROZEN_AT, frozen_clock


@pytest.mark.django_db
def test_the_clock_stands_still(frozen_now: datetime) -> None:
    """Django's own timestamps use it as well."""
    assert timezone.now() == timezone.now() == frozen_now
    assert PostFactory.create().created_at == frozen_now


def test_a_test_moves_the_clock(clock: time_machine.Traveller) -> None:
    """Time passes only when the test says so."""
    clock.shift(timedelta(hours=1))
    assert timezone.now() == DEFAULT_FROZEN_AT + timedelta(hours=1)


def test_the_clock_can_start_at_any_aware_time() -> None:
    """A time without a timezone is refused, because the app stores UTC."""
    at = datetime(2030, 1, 1, tzinfo=UTC)
    with frozen_clock(at):
        assert timezone.now() == at
    with pytest.raises(ValueError, match="aware"), frozen_clock(datetime(2030, 1, 1)):
        pass
