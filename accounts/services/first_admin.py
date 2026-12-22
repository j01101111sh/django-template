"""Create the first administrator of a new site. See docs/accounts.md.

A starting container creates it from ``ADMIN_USERNAME`` and ``ADMIN_PASSWORD``. Without
them, ``manage.py create_setup_link`` prints a link on which someone chooses the details.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from accounts.models import SetupToken, User
from accounts.services.link_tokens import hash_token, new_token

logger = logging.getLogger(__name__)

SETUP_LINK_LIFETIME = timedelta(hours=24)


class AdminExistsError(Exception):
    """The site has an administrator already."""


class InvalidSetupLinkError(Exception):
    """The link is unknown, used or expired, or the site has an administrator."""


def admin_exists() -> bool:
    """Return whether anyone can administer the site."""
    return User.objects.filter(is_superuser=True, is_active=True).exists()


def ensure_first_admin() -> None:
    """Create the administrator that the environment names, if the site has none.

    A startup hook. It never changes an existing account, and a mistake in the
    variables is logged rather than raised, because the site works without an
    administrator.
    """
    if admin_exists():
        return
    username, password = settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD
    if not (username and password):
        logger.warning(
            "This site has no administrator. Set ADMIN_USERNAME and ADMIN_PASSWORD "
            "and restart, or run: python manage.py create_setup_link",
        )
        return
    user = User(username=username, is_staff=True, is_superuser=True)
    try:
        # Also refuses a username that is taken.
        user.full_clean(exclude=["password"])
        validate_password(password, user)
    except ValidationError as error:
        logger.error(
            "Could not create the administrator from ADMIN_USERNAME and "
            "ADMIN_PASSWORD: %s",
            " ".join(error.messages),
        )
        return
    user.set_password(password)
    user.save()
    logger.info("Created the first administrator: user_id=%s", user.pk)


def create_setup_link() -> str:
    """Return a new link for creating the administrator. Earlier links stop working.

    Raises:
        AdminExistsError: If the site has an administrator.
    """
    if admin_exists():
        raise AdminExistsError
    token = new_token()
    with transaction.atomic():
        SetupToken.objects.all().delete()
        SetupToken.objects.create(
            token_hash=hash_token(token),
            expires_at=timezone.now() + SETUP_LINK_LIFETIME,
        )
    return f"{settings.APP_BASE_URL}{reverse('setup', kwargs={'token': token})}"


def setup_link_works(token: str) -> bool:
    """Return whether the link with ``token`` can still create the administrator."""
    return (
        SetupToken.objects.filter(
            token_hash=hash_token(token),
            expires_at__gt=timezone.now(),
        ).exists()
        and not admin_exists()
    )


@transaction.atomic
def claim_first_admin(token: str, user: User) -> None:
    """Save ``user``, a new account, as the administrator, and use up the link.

    Raises:
        InvalidSetupLinkError: If the link does not work any more.
    """
    # Deleting comes first and decides: of two visitors at once, one deletes the row.
    deleted, _ = SetupToken.objects.filter(
        token_hash=hash_token(token),
        expires_at__gt=timezone.now(),
    ).delete()
    if not deleted or admin_exists():
        raise InvalidSetupLinkError
    user.is_staff = True
    user.is_superuser = True
    user.save()
    logger.info("Created the first administrator from a link: user_id=%s", user.pk)
