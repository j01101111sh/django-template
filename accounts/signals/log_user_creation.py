"""Signal receiver that logs and records new users."""

import logging

from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import AccountEventKind, User
from accounts.services.audit_log import record_event

logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def log_user_creation(
    sender: type[User],
    instance: User,
    created: bool,
    raw: bool = False,
    **kwargs: object,
) -> None:
    """Log and record every new user, except those that ``loaddata`` brings back."""
    if created and not raw:
        logger.info("User created (signal): %s", instance.username)
        record_event(AccountEventKind.CREATED, user_id=instance.pk)
