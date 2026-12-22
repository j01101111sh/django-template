"""Signal receiver that makes saved runtime settings take effect."""

from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from core.models import SiteSetting
from core.services.runtime_settings import invalidate_cache


@receiver([post_save, post_delete], sender=SiteSetting)
def refresh_runtime_settings(sender: type[SiteSetting], **kwargs: object) -> None:
    """Drop the cached values once the change is committed.

    Any earlier, and another process could cache the old values again.
    """
    transaction.on_commit(invalidate_cache)
