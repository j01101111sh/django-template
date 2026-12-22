"""Signal receiver that logs new users."""

import logging

from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import User

logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def log_user_creation(
    sender: type[User],
    instance: User,
    created: bool,
    **kwargs: object,
) -> None:
    """Log a message whenever a new user is created."""
    if created:
        logger.info("User created (signal): %s", instance.username)
