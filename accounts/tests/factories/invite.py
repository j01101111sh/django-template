"""Factory for invites."""

from datetime import timedelta

import factory
from django.utils import timezone
from factory.django import DjangoModelFactory

from accounts.models import Invite
from accounts.services.link_tokens import hash_token, new_token


class InviteFactory(DjangoModelFactory[Invite]):
    """Builds an invite for one account. Its token is not kept."""

    class Meta:
        """What to build."""

        model = Invite

    token_hash = factory.LazyFunction(lambda: hash_token(new_token()))
    expires_at = factory.LazyFunction(lambda: timezone.now() + timedelta(days=7))
