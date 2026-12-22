"""Signal receiver that creates the database cache table."""

from django.core.management import call_command


def create_cache_table(sender: object, *, using: str, **kwargs: object) -> None:
    """Create the cache table after ``migrate``, if the database cache is used.

    Development and production both migrate before they start, so neither needs a
    separate step. It does nothing when the table exists or the cache is Redis.
    """
    call_command("createcachetable", database=using, verbosity=0)
